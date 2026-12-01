"""HTTP-часть: загрузка HTML-страницы и файлов изображений."""

import requests

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) WebP-Gallery-Downloader/1.0"
TIMEOUT = (10, 30)
CHUNK_SIZE = 64 * 1024
MAX_IMAGE_BYTES = 50 * 1024 * 1024


class DownloadError(Exception):
    """Ошибка загрузки с понятным пользователю текстом."""


def create_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "image/avif,image/webp,image/*,*/*;q=0.8",
        }
    )
    return session


def fetch_page(session: requests.Session, url: str) -> str:
    """Скачивает HTML страницы и возвращает текст."""
    try:
        response = session.get(
            url,
            timeout=TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
    except requests.Timeout:
        raise DownloadError("Страница не ответила вовремя") from None
    except requests.RequestException:
        raise DownloadError("Не удалось подключиться к странице") from None

    if response.status_code >= 400:
        raise DownloadError(f"Страница недоступна (код ответа {response.status_code})")

    # requests угадывает кодировку по заголовкам; для русских страниц лучше запасной вариант.
    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding or "utf-8"

    return response.text


def download_image(session: requests.Session, url: str) -> bytes:
    """Скачивает изображение потоком и возвращает его байты."""
    try:
        with session.get(url, timeout=TIMEOUT, stream=True) as response:
            if response.status_code >= 400:
                raise DownloadError(f"Изображение недоступно (код ответа {response.status_code})")

            content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
            # Часть серверов отдаёт картинки с неточным типом (octet-stream или без
            # заголовка). Отбрасываем только заведомо не изображения — настоящий
            # формат всё равно проверяется по содержимому после скачивания.
            if content_type.startswith("text/") or content_type in ("application/json", "application/xml"):
                raise DownloadError("Сервер вернул не изображение")

            buffer = bytearray()
            for chunk in response.iter_content(CHUNK_SIZE):
                buffer.extend(chunk)
                if len(buffer) > MAX_IMAGE_BYTES:
                    raise DownloadError("Изображение слишком большое (больше 50 МБ)")
    except requests.Timeout:
        raise DownloadError("Изображение не загрузилось вовремя") from None
    except requests.RequestException:
        raise DownloadError("Не удалось скачать изображение") from None

    if not buffer:
        raise DownloadError("Сервер вернул пустой файл")

    return bytes(buffer)
