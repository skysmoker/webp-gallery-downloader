"""Конвертация изображений и сохранение файлов через Pillow."""

from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

JPEG_QUALITY = 90
WEBP_QUALITY = 90

EXTENSIONS = {"jpg": ".jpg", "png": ".png", "webp": ".webp"}
JPEG_BACKGROUND = (255, 255, 255)


class ConversionError(Exception):
    """Ошибка конвертации с понятным пользователю текстом."""


def convert_and_save(data: bytes, folder: Path, stem: str, target_format: str) -> Path:
    """Проверяет, конвертирует и сохраняет изображение. Возвращает путь файла."""
    if target_format not in EXTENSIONS:
        raise ConversionError("Неизвестный формат результата")

    source_format = _check_image(data)

    # WebP в WebP не перекодируется: сохраняем исходные байты без потери качества.
    if target_format == "webp" and source_format == "WEBP":
        path = _unique_path(folder, stem, EXTENSIONS["webp"])
        path.write_bytes(data)
        return path

    with Image.open(BytesIO(data)) as image:
        image.load()

        if target_format == "jpg":
            result = _flatten_to_rgb(image)
        elif target_format == "png":
            result = _to_png_mode(image)
        else:
            result = image.convert("RGBA") if _has_alpha(image) else image.convert("RGB")

        path = _unique_path(folder, stem, EXTENSIONS[target_format])
        _save(result, path, target_format)

    return path


def _check_image(data: bytes) -> str:
    """Убеждается, что байты — корректное изображение, возвращает его формат."""
    if not data:
        raise ConversionError("Файл пустой")

    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
            return image.format or ""
    except (UnidentifiedImageError, OSError, ValueError):
        raise ConversionError("Файл не является изображением") from None


def _has_alpha(image: Image.Image) -> bool:
    return image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)


def _flatten_to_rgb(image: Image.Image) -> Image.Image:
    """Для JPEG: прозрачность заменяется белым фоном."""
    if not _has_alpha(image):
        return image.convert("RGB")

    rgba = image.convert("RGBA")
    background = Image.new("RGB", rgba.size, JPEG_BACKGROUND)
    background.paste(rgba, mask=rgba.getchannel("A"))
    return background


def _to_png_mode(image: Image.Image) -> Image.Image:
    """Для PNG: прозрачность сохраняется, несовместимые режимы приводятся к RGBA/RGB."""
    if _has_alpha(image):
        return image.convert("RGBA")
    if image.mode in ("RGB", "L", "LA", "P"):
        return image
    return image.convert("RGB")


def _save(image: Image.Image, path: Path, target_format: str) -> None:
    try:
        if target_format == "jpg":
            image.save(path, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        elif target_format == "png":
            image.save(path, format="PNG", optimize=True)
        else:
            image.save(path, format="WEBP", quality=WEBP_QUALITY, method=4)
    except OSError:
        raise ConversionError("Не удалось сохранить изображение") from None


def _unique_path(folder: Path, stem: str, extension: str) -> Path:
    """Подбирает свободное имя: photo.webp → photo_1.webp → photo_2.webp."""
    candidate = folder / f"{stem}{extension}"
    counter = 1
    while candidate.exists():
        candidate = folder / f"{stem}_{counter}{extension}"
        counter += 1
    return candidate
