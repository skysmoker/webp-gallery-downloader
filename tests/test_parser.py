"""Тесты поиска изображений (без обращения к сети)."""

import unittest
from pathlib import Path

from services.page_parser import find_gallery_images

FIXTURES = Path(__file__).parent / "fixtures"
PAGE_URL = "https://example.com/news/1"


class GalleryFixtureTest(unittest.TestCase):
    def test_full_size_images_from_fotorama(self):
        """Из галереи берутся полноразмерные href, миниатюры и дубликаты отбрасываются."""
        html = (FIXTURES / "fotorama_gallery.html").read_text(encoding="utf-8")

        urls = find_gallery_images(html, PAGE_URL)

        self.assertEqual(
            urls,
            [
                "https://example.com/img/news/1/full/aaa111.webp",
                "https://example.com/img/news/1/full/bbb222.webp",
                "https://example.com/img/news/1/full/ccc333.webp",
                "https://example.com/img/news/1/full/ddd444.jpg",
            ],
        )


class AttributeSearchTest(unittest.TestCase):
    def test_lazy_attributes(self):
        html = """
        <div class="gallery">
          <img src="/img/placeholder.webp"
               data-src="/img/photo-a.webp"
               data-original="/img/photo-b.webp">
        </div>
        """
        urls = find_gallery_images(html, PAGE_URL)
        self.assertEqual(urls, ["https://example.com/img/photo-b.webp"])

    def test_srcset_prefers_largest(self):
        html = """
        <div class="gallery">
          <img srcset="/img/a-400.webp 400w, /img/a-1600.webp 1600w">
        </div>
        """
        urls = find_gallery_images(html, PAGE_URL)
        self.assertEqual(urls, ["https://example.com/img/a-1600.webp"])

    def test_supported_formats_are_found(self):
        html = """
        <div class="gallery">
          <img src="/img/one.jpg">
          <img src="/img/two.jpeg">
          <img src="/img/three.png">
          <img src="/img/four.gif">
          <img src="/img/five.bmp">
          <img src="/img/six.tif">
          <img src="/img/seven.tiff">
          <img src="/img/eight.avif">
          <img src="/img/nine.webp">
        </div>
        """
        urls = find_gallery_images(html, PAGE_URL)
        self.assertEqual(
            urls,
            [
                "https://example.com/img/one.jpg",
                "https://example.com/img/two.jpeg",
                "https://example.com/img/three.png",
                "https://example.com/img/four.gif",
                "https://example.com/img/five.bmp",
                "https://example.com/img/six.tif",
                "https://example.com/img/seven.tiff",
                "https://example.com/img/eight.avif",
                "https://example.com/img/nine.webp",
            ],
        )

    def test_image_without_extension_in_gallery(self):
        """Адрес без расширения допускается: формат проверится по содержимому."""
        html = '<div class="gallery"><img data-src="/img/photo/12345"></div>'
        self.assertEqual(find_gallery_images(html, PAGE_URL), ["https://example.com/img/photo/12345"])

    def test_extensionless_link_is_not_followed(self):
        """Ссылка без расширения может вести на страницу — её не скачиваем."""
        html = '<div class="gallery"><a href="/news/42"><img src="/img/thumb.webp"></a></div>'
        self.assertEqual(find_gallery_images(html, PAGE_URL), ["https://example.com/img/thumb.webp"])

    def test_picture_source_is_preferred(self):
        html = """
        <div class="gallery">
          <picture>
            <source type="image/avif" srcset="/img/photo-800.avif 800w, /img/photo-1600.avif 1600w">
            <img src="/img/photo.jpg" alt="">
          </picture>
        </div>
        """
        urls = find_gallery_images(html, PAGE_URL)
        self.assertEqual(urls, ["https://example.com/img/photo-1600.avif"])

    def test_svg_is_ignored(self):
        html = """
        <div class="gallery">
          <img src="/img/picture.svg">
          <img src="/img/photo.png">
        </div>
        """
        self.assertEqual(find_gallery_images(html, PAGE_URL), ["https://example.com/img/photo.png"])

    def test_duplicates_removed(self):
        html = """
        <div class="gallery">
          <img data-src="/img/dup.webp">
          <img data-src="/img/dup.webp">
        </div>
        <div class="gallery">
          <img data-src="/img/dup.webp">
        </div>
        """
        self.assertEqual(find_gallery_images(html, PAGE_URL), ["https://example.com/img/dup.webp"])

    def test_fragment_stripped(self):
        html = '<div class="gallery"><img data-src="/img/photo.webp?v=2#frag"></div>'
        urls = find_gallery_images(html, PAGE_URL)
        self.assertEqual(urls, ["https://example.com/img/photo.webp?v=2"])


class FallbackTest(unittest.TestCase):
    def test_page_without_gallery_container(self):
        """Без контейнера галереи поиск идёт по странице, но служебная графика отсекается."""
        html = """
        <body>
          <img src="/assets/logo.webp">
          <img src="/assets/icons/arrow.webp">
          <img src="/img/photo-1.webp">
          <img src="/img/icon-close.webp">
          <img src="/img/photo-2.webp" width="64" height="64">
          <img src="/img/photo-3.webp">
        </body>
        """
        urls = find_gallery_images(html, PAGE_URL)
        self.assertEqual(
            urls,
            [
                "https://example.com/img/photo-1.webp",
                "https://example.com/img/photo-3.webp",
            ],
        )


class EmptyInputTest(unittest.TestCase):
    def test_empty_html(self):
        self.assertEqual(find_gallery_images("", PAGE_URL), [])

    def test_empty_page_url(self):
        self.assertEqual(find_gallery_images("<div class='gallery'></div>", ""), [])


if __name__ == "__main__":
    unittest.main()
