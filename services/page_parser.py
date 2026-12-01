"""Поиск изображений галереи в HTML-коде страницы.

Модуль не работает с сетью: на вход подаётся HTML и адрес страницы,
на выходе — список абсолютных ссылок на изображения.
"""

import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

# Контейнеры, в которых обычно живут галереи. Если ни один не найден,
# поиск идёт по всей странице (с теми же фильтрами).
GALLERY_SELECTORS = (
    "[class*='foto-cont']",
    "[class*='fotorama']",
    "[class*='gallery']",
    "[class*='carousel']",
    "[class*='slider']",
    "[class*='lightbox']",
    "[class*='photo']",
    "figure",
)

# Атрибуты, в которых встречаются адреса изображений. Порядок важен:
# сначала «полноразмерные» варианты, `src` — в последнюю очередь.
IMAGE_ATTRS = (
    "data-original",
    "data-large",
    "data-full",
    "data-image",
    "data-src",
    "data-lazy-src",
    "src",
)

# Служебная графика: логотипы, иконки, аватары, заглушки.
SKIP_URL_RE = re.compile(
    r"(?:^|[/_.-])(?:logos?|icons?|avatars?|sprites?|favicon|placeholders?|spinners?|loaders?|badges?)"
    r"(?:[/_.-]|$)",
    re.IGNORECASE,
)

# Растровые форматы, которые принимает приложение.
IMAGE_EXTENSIONS = (
    ".webp",
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".tif",
    ".tiff",
    ".avif",
)

# Расширения, которые заведомо не являются растровыми изображениями.
NON_IMAGE_EXTENSIONS = (".svg", ".html", ".htm", ".php", ".js", ".css", ".pdf", ".zip")

# Минимальная сторона, ниже которой изображение считается миниатюрой.
MIN_SIDE = 150


def find_gallery_images(html: str, page_url: str) -> list[str]:
    """Возвращает уникальные абсолютные ссылки на изображения галереи.

    Порядок ссылок совпадает с порядком в документе.
    """
    if not html or not page_url:
        return []

    soup = BeautifulSoup(html, "html.parser")
    containers = _find_containers(soup)

    found: list[str] = []
    for container in containers:
        found.extend(_collect_from_container(container, page_url))

    return _dedupe(found)


def _find_containers(soup: BeautifulSoup) -> list:
    """Ищет контейнеры галерей; при отсутствии — возвращает весь документ."""
    containers = []
    for selector in GALLERY_SELECTORS:
        containers.extend(soup.select(selector))
    return containers or [soup]


def _collect_from_container(container, page_url: str) -> list[str]:
    """Собирает ссылки в порядке документа: ссылки, <source> и <img>."""
    urls: list[str] = []

    for element in container.find_all(["a", "img", "source"]):
        name = element.name

        # Ссылка на полноразмерное изображение: <a href="...jpg"><img ...></a>.
        if name == "a":
            absolute = _prepare_url(element.get("href", ""), page_url, allow_extensionless=False)
            if absolute:
                urls.append(absolute)
            continue

        # Вариант внутри <picture>: обычно AVIF/WebP, а <img> — запасной формат.
        if name == "source":
            if element.find_parent("picture") is None:
                continue
            srcset = element.get("srcset") or element.get("data-srcset")
            candidate = _largest_from_srcset(srcset) if srcset else None
            if candidate and _acceptable_image_url(candidate):
                absolute = _prepare_url(candidate, page_url, allow_extensionless=True)
                if absolute:
                    urls.append(absolute)
            continue

        # <img>: пропускаем, если ссылка-обёртка или <picture> уже дали адрес.
        if _covered_by_container(element):
            continue
        if _too_small(element):
            continue

        candidate = _image_from_attrs(element)
        if candidate:
            absolute = _prepare_url(candidate, page_url, allow_extensionless=True)
            if absolute:
                urls.append(absolute)

    return urls


def _covered_by_container(image) -> bool:
    """Проверяет, что адрес картинки уже получен из ссылки или <picture>."""
    link = image.find_parent("a", href=True)
    if link and _is_image_url(link.get("href", "")):
        return True

    picture = image.find_parent("picture")
    if picture is not None:
        for source in picture.find_all("source"):
            srcset = source.get("srcset") or source.get("data-srcset")
            if srcset and _largest_from_srcset(srcset):
                return True

    return False


def _image_from_attrs(image) -> str | None:
    """Первый подходящий адрес из атрибутов <img>, затем самый крупный из srcset."""
    for attr in IMAGE_ATTRS:
        value = image.get(attr)
        if value and _acceptable_image_url(value):
            return value

    for attr in ("srcset", "data-srcset"):
        value = image.get(attr)
        if value:
            candidate = _largest_from_srcset(value)
            if candidate and _acceptable_image_url(candidate):
                return candidate

    return None


def _largest_from_srcset(srcset: str) -> str | None:
    """Выбирает из srcset вариант с наибольшей шириной (или плотностью)."""
    best_url = None
    best_score = -1.0

    for part in srcset.split(","):
        chunks = part.strip().split()
        if not chunks:
            continue

        url = chunks[0]
        score = 1.0
        if len(chunks) > 1:
            descriptor = chunks[1].lower()
            try:
                if descriptor.endswith("w"):
                    score = float(descriptor[:-1])
                elif descriptor.endswith("x"):
                    score = float(descriptor[:-1]) * 1000
            except ValueError:
                score = 1.0

        if score > best_score:
            best_url, best_score = url, score

    return best_url


def _too_small(image) -> bool:
    """Отсекает миниатюры, у которых явно указаны маленькие размеры."""
    try:
        width = int(str(image.get("width", "")).rstrip("px") or 0)
        height = int(str(image.get("height", "")).rstrip("px") or 0)
    except ValueError:
        return False

    if width and height:
        return max(width, height) < MIN_SIDE
    return False


def _extension(raw_url: str) -> str:
    """Расширение файла в нижнем регистре или пустая строка."""
    name = urlsplit(raw_url).path.rsplit("/", 1)[-1]
    if "." not in name:
        return ""
    return "." + name.rsplit(".", 1)[1].lower()


def _is_image_url(raw_url: str) -> bool:
    return _extension(raw_url) in IMAGE_EXTENSIONS


def _acceptable_image_url(raw_url: str) -> bool:
    """Адрес с известным расширением или вовсе без расширения.

    Формат без расширения подтверждается уже после скачивания — по содержимому.
    """
    extension = _extension(raw_url)
    if extension in IMAGE_EXTENSIONS:
        return True
    return extension == ""


def _prepare_url(raw_url: str, page_url: str, allow_extensionless: bool) -> str | None:
    """Приводит ссылку к абсолютному виду и отбрасывает неподходящие адреса."""
    value = (raw_url or "").strip()
    if not value:
        return None

    absolute = urljoin(page_url, value)
    parts = urlsplit(absolute)

    if parts.scheme not in ("http", "https"):
        return None
    if SKIP_URL_RE.search(parts.path):
        return None

    extension = _extension(absolute)
    if extension in IMAGE_EXTENSIONS:
        return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))
    if extension in NON_IMAGE_EXTENSIONS:
        return None
    if extension == "" and allow_extensionless:
        return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))

    return None


def _dedupe(urls: list[str]) -> list[str]:
    seen = set()
    unique = []
    for url in urls:
        if url in seen:
            continue
        seen.add(url)
        unique.append(url)
    return unique
