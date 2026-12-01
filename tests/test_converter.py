"""Тесты конвертации и сохранения изображений."""

import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image

from services.image_converter import ConversionError, convert_and_save


def make_image(mode: str, size=(40, 30), color=(255, 0, 0, 0), image_format="PNG", **save_options) -> bytes:
    """Создаёт тестовое изображение и возвращает его байты."""
    image = Image.new(mode, size, color)
    buffer = BytesIO()
    image.save(buffer, format=image_format, **save_options)
    return buffer.getvalue()


class JpegConversionTest(unittest.TestCase):
    def test_transparency_becomes_white(self):
        source = make_image("RGBA", color=(255, 0, 0, 0))

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "jpg")

            with Image.open(path) as result:
                self.assertEqual(result.format, "JPEG")
                self.assertEqual(result.mode, "RGB")
                self.assertEqual(result.size, (40, 30))
                self.assertEqual(result.getpixel((5, 5)), (255, 255, 255))

    def test_opaque_pixels_keep_color(self):
        source = make_image("RGBA", color=(10, 120, 200, 255))

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "jpg")
            with Image.open(path) as result:
                self.assertLess(abs(result.getpixel((5, 5))[2] - 200), 6)

    def test_resolution_preserved(self):
        source = make_image("RGB", size=(123, 45), color=(0, 0, 0), image_format="PNG")

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "jpg")
            with Image.open(path) as result:
                self.assertEqual(result.size, (123, 45))


class PngConversionTest(unittest.TestCase):
    def test_transparency_preserved(self):
        source = make_image("RGBA", color=(0, 0, 0, 0))

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "png")

            with Image.open(path) as result:
                self.assertEqual(result.format, "PNG")
                self.assertIn("A", result.mode)
                self.assertEqual(result.getpixel((5, 5))[3], 0)


class WebpConversionTest(unittest.TestCase):
    def test_webp_to_webp_is_byte_identical(self):
        source = make_image("RGB", color=(30, 60, 90), image_format="WEBP")

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "webp")
            self.assertEqual(path.read_bytes(), source)

    def test_webp_to_jpg(self):
        source = make_image("RGB", color=(30, 60, 90), image_format="WEBP")

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "jpg")
            with Image.open(path) as result:
                self.assertEqual(result.format, "JPEG")

    def test_png_to_webp(self):
        source = make_image("RGB", color=(200, 10, 10), image_format="PNG")

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "webp")
            with Image.open(path) as result:
                self.assertEqual(result.format, "WEBP")


class FileNameTest(unittest.TestCase):
    def test_second_file_gets_counter(self):
        source = make_image("RGB", color=(1, 2, 3))

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            first = convert_and_save(source, folder, "photo", "png")
            second = convert_and_save(source, folder, "photo", "png")

            self.assertEqual(first.name, "photo.png")
            self.assertEqual(second.name, "photo_1.png")

    def test_extension_follows_target_format(self):
        source = make_image("RGB", color=(1, 2, 3), image_format="WEBP")

        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source, Path(tmp), "photo", "png")
            self.assertEqual(path.suffix, ".png")


class SourceFormatTest(unittest.TestCase):
    """Разные исходные форматы конвертируются в выбранный пользователем."""

    def _convert(self, source_bytes: bytes, target_format: str) -> Image.Image:
        with tempfile.TemporaryDirectory() as tmp:
            path = convert_and_save(source_bytes, Path(tmp), "01", target_format)
            image = Image.open(path)
            image.load()
            return image

    def test_gif_to_jpg(self):
        result = self._convert(make_image("RGB", color=(10, 20, 30), image_format="GIF"), "jpg")
        self.assertEqual(result.format, "JPEG")

    def test_bmp_to_png(self):
        result = self._convert(make_image("RGB", color=(10, 20, 30), image_format="BMP"), "png")
        self.assertEqual(result.format, "PNG")

    def test_tiff_to_webp(self):
        result = self._convert(make_image("RGB", color=(10, 20, 30), image_format="TIFF"), "webp")
        self.assertEqual(result.format, "WEBP")

    def test_avif_to_jpg(self):
        result = self._convert(make_image("RGB", color=(10, 20, 30), image_format="AVIF"), "jpg")
        self.assertEqual(result.format, "JPEG")

    def test_jpeg_to_png(self):
        result = self._convert(make_image("RGB", color=(10, 20, 30), image_format="JPEG"), "png")
        self.assertEqual(result.format, "PNG")

    def test_size_is_preserved_for_all_sources(self):
        for source_format in ("GIF", "BMP", "TIFF", "AVIF", "JPEG", "PNG", "WEBP"):
            with self.subTest(source_format=source_format):
                result = self._convert(make_image("RGB", size=(64, 48), image_format=source_format), "jpg")
                self.assertEqual(result.size, (64, 48))


class InvalidInputTest(unittest.TestCase):
    def test_broken_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConversionError):
                convert_and_save(b"\x89PNG\r\n\x1a\n broken", Path(tmp), "photo", "jpg")

    def test_plain_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConversionError):
                convert_and_save(b"not an image at all", Path(tmp), "photo", "jpg")

    def test_empty_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConversionError):
                convert_and_save(b"", Path(tmp), "photo", "png")

    def test_unknown_format(self):
        source = make_image("RGB", color=(1, 2, 3))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ConversionError):
                convert_and_save(source, Path(tmp), "photo", "gif")


if __name__ == "__main__":
    unittest.main()
