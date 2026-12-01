"""Фоновый поток: подключение к странице, поиск, загрузка и конвертация."""

from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal

from services.image_converter import ConversionError, convert_and_save
from services.image_downloader import DownloadError, create_session, download_image, fetch_page
from services.page_parser import find_gallery_images

# Предохранитель: страница-каталог с тысячами картинок не должна качать всё подряд.
MAX_IMAGES = 200


class DownloadWorker(QThread):
    """Выполняет полный цикл выгрузки в отдельном потоке.

    Сигналы:
        status(text)      — что происходит сейчас (для строки состояния);
        progress(done, total) — сколько изображений обработано из найденных;
        error(text)       — работа прервана, текст понятен пользователю;
        completed(saved, skipped) — работа завершена.
    """

    status = pyqtSignal(str)
    progress = pyqtSignal(int, int)
    error = pyqtSignal(str)
    # saved, skipped, причина сбоев: "" | "download" | "convert" | "write"
    completed = pyqtSignal(int, int, str)

    def __init__(self, page_url: str, folder: Path, target_format: str, parent=None) -> None:
        super().__init__(parent)
        self._page_url = page_url
        self._folder = folder
        self._target_format = target_format
        self._cancelled = False

    def request_stop(self) -> None:
        """Просит поток завершиться после текущего изображения."""
        self._cancelled = True

    def run(self) -> None:
        session = create_session()
        try:
            self.status.emit("Подключение к странице…")
            try:
                html = fetch_page(session, self._page_url)
            except DownloadError as exc:
                self.error.emit(str(exc))
                return

            if self._cancelled:
                return

            self.status.emit("Поиск изображений…")
            urls = find_gallery_images(html, self._page_url)
            if not urls:
                self.error.emit("На странице не найдено изображений")
                return

            found = len(urls)
            if found > MAX_IMAGES:
                urls = urls[:MAX_IMAGES]
                self.status.emit(f"Найдено {found} изображений, обрабатываются первые {MAX_IMAGES}")
            else:
                self.status.emit(f"Найдено {found} изображений")

            total = len(urls)
            saved = 0
            skipped = 0
            reasons = {"download": 0, "convert": 0, "write": 0}
            self.progress.emit(0, total)

            # Номера назначаются до загрузки: порядок галереи фиксируется заранее
            # и не зависит от скорости скачивания отдельных изображений.
            numbered = [(f"{number:02d}", url) for number, url in enumerate(urls, start=1)]

            for position, (number, url) in enumerate(numbered, start=1):
                if self._cancelled:
                    return

                try:
                    data = download_image(session, url)
                    convert_and_save(data, self._folder, number, self._target_format)
                    saved += 1
                except DownloadError:
                    skipped += 1
                    reasons["download"] += 1
                except ConversionError:
                    skipped += 1
                    reasons["convert"] += 1
                except OSError:
                    # Например, Windows запретил запись в выбранную папку.
                    skipped += 1
                    reasons["write"] += 1

                self.progress.emit(position, total)
                self.status.emit(f"Загрузка: {position} из {total}")

            self.status.emit("Загрузка завершена")
            self.completed.emit(saved, skipped, _main_reason(reasons))
        finally:
            session.close()


def _main_reason(reasons: dict[str, int]) -> str:
    """Возвращает самую частую причину пропуска, если сбои были."""
    if not any(reasons.values()):
        return ""
    return max(reasons, key=reasons.get)
