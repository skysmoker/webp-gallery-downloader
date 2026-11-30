"""Поиск WebP-изображений галереи в HTML-коде страницы.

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

# Расширения, по которым ссылка распознаётся как файл изображения.
IMAGE_EXTENSIONS = (".webp", ".jpg", ".jpeg", ".png", ".gif", ".avif")

# Минимальная сторона, ниже которой изображение считается миниатюрой.
MIN_SIDE = 150


def find_gallery_images(html: str, page_url: str) -> list[str]:
    """Возвращает уникальные абсолютные ссылки на WebP-изображения галереи.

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
    urls: list[str] = []

    # 1. Ссылки на полноразмерные изображения: <a href="...webp"><img ...></a>
    #    Если ссылка ведёт на изображение другого формата, картинка внутри —
    #    миниатюра, её тоже пропускаем.
    linked_images = set()
    for link in container.find_all("a", href=True):
        raw_href = link["href"].strip()
        absolute = _prepare_url(raw_href, page_url)
        if absolute:
            urls.append(absolute)
            linked_images.update(id(img) for img in link.find_all("img"))
        elif _is_image_url(raw_href):
            linked_images.update(id(img) for img in link.find_all("img"))

    # 2. Сами <img>: ссылка на картинку внутри такой же ссылки уже учтена выше.
    for image in container.find_all("img"):
        if id(image) in linked_images:
            continue
        if _too_small(image):
            continue

        candidate = _largest_webp_from_attrs(image)
        if candidate:
            absolute = _prepare_url(candidate, page_url)
            if absolute:
                urls.append(absolute)

    return urls


def _largest_webp_from_attrs(image) -> str | None:
    """Первый подходящий WebP из атрибутов <img>, затем самый крупный из srcset."""
    for attr in IMAGE_ATTRS:
        value = image.get(attr)
        if value and _is_webp(value):
            return value

    for attr in ("srcset", "data-srcset"):
        value = image.get(attr)
        if value:
            candidate = _largest_from_srcset(value)
            if candidate and _is_webp(candidate):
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


def _is_webp(raw_url: str) -> bool:
    path = urlsplit(raw_url).path.lower()
    return path.endswith(".webp")


def _is_image_url(raw_url: str) -> bool:
    """Проверяет, что ссылка указывает на файл изображения любого формата."""
    path = urlsplit(raw_url).path.lower()
    return path.endswith(IMAGE_EXTENSIONS)


def _prepare_url(raw_url: str, page_url: str) -> str | None:
    """Приводит ссылку к абсолютному виду и отбрасывает неподходящие адреса."""
    value = (raw_url or "").strip()
    if not value:
        return None

    absolute = urljoin(page_url, value)
    parts = urlsplit(absolute)

    if parts.scheme not in ("http", "https"):
        return None
    if not _is_webp(absolute):
        return None
    if SKIP_URL_RE.search(parts.path):
        return None

    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))


def _dedupe(urls: list[str]) -> list[str]:
    seen = set()
    unique = []
    for url in urls:
        if url in seen:
            continue
        seen.add(url)
        unique.append(url)
    return unique
