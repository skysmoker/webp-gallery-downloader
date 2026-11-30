"""Вспомогательные функции: проверка URL и уникальные имена файлов."""

import re
from urllib.parse import unquote, urlparse, urlsplit, urlunparse

# Символы, недопустимые в именах файлов Windows.
INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
MAX_STEM_LENGTH = 80


def normalize_url(raw: str) -> str | None:
    """Приводит адрес к виду http(s)://host/... или возвращает None, если адрес некорректен.

    Если схема не указана, подставляется https.
    """
    value = (raw or "").strip()
    if not value:
        return None

    if "://" not in value:
        value = "https://" + value

    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https"):
        return None
    if not parsed.netloc or "." not in parsed.netloc.split(":")[0]:
        return None

    return urlunparse(parsed)


def filename_stem(url: str) -> str:
    """Возвращает имя файла из ссылки без расширения, безопасное для Windows."""
    name = urlsplit(url).path.rsplit("/", 1)[-1]
    name = unquote(name)
    stem = name.rsplit(".", 1)[0] if "." in name else name

    stem = INVALID_FILENAME_CHARS.sub("_", stem).strip(" .")
    if len(stem) > MAX_STEM_LENGTH:
        stem = stem[:MAX_STEM_LENGTH].rstrip(" .")

    return stem or "image"
