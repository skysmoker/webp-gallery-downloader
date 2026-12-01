"""Главное окно приложения: поля ввода, выбор папки и формата, кнопка выгрузки."""

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.utils import normalize_url
from app.workers import DownloadWorker

# Форматы результата: подпись в интерфейсе и внутреннее значение.
OUTPUT_FORMATS = (
    ("Выберите формат", None),
    ("JPG", "jpg"),
    ("PNG", "png"),
    ("WEBP", "webp"),
)

# Пояснения к причине, по которой не сохранилось ни одного файла.
FAILURE_HINTS = {
    "write": "Windows не разрешил запись в выбранную папку. Выберите другую папку "
    "или разрешите доступ приложению в настройках безопасности Windows.",
    "convert": "Сервер отдал файлы, которые не удалось прочитать как изображения.",
    "download": "Не удалось скачать файлы: проверьте подключение к интернету.",
}


def _failure_explanation(reason: str) -> str:
    return FAILURE_HINTS.get(reason, "Проверьте ссылку, подключение к интернету и папку сохранения.")


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("WebP Gallery Downloader")
        self.setMinimumSize(640, 440)
        self.resize(720, 480)

        self.worker: DownloadWorker | None = None

        self._build_ui()
        self._connect_signals()
        self._lock_minimum_height()

    def _lock_minimum_height(self) -> None:
        """Фиксирует высоту окна, при которой поля не сжимаются при показе прогресса."""
        self.progress.setVisible(True)
        required = self.centralWidget().minimumSizeHint().height()
        self.progress.setVisible(False)

        self.setMinimumHeight(max(440, required))
        if self.height() < required:
            self.resize(self.width(), required)

    # ------------------------------------------------------------------ UI

    def _build_ui(self) -> None:
        root_widget = QWidget()
        root_widget.setObjectName("Root")
        self.setCentralWidget(root_widget)

        root = QVBoxLayout(root_widget)
        root.setContentsMargins(28, 26, 28, 16)
        root.setSpacing(18)

        root.addLayout(self._build_header())
        root.addWidget(self._build_card())
        root.addStretch(1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setValue(0)
        self.progress.setFormat("0 из 0")
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        root.addLayout(self._build_footer())
        root.addLayout(self._build_copyright())

    def _build_header(self) -> QVBoxLayout:
        header = QVBoxLayout()
        header.setSpacing(4)

        title = QLabel("WebP Gallery Downloader")
        title.setObjectName("Title")

        subtitle = QLabel("Скачивание изображений галереи в JPG, PNG или WEBP")
        subtitle.setObjectName("Subtitle")

        header.addWidget(title)
        header.addWidget(subtitle)
        return header

    def _build_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        # Карточка не должна сжиматься, когда внизу появляется индикатор прогресса.
        card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(8)

        # Ссылка на страницу
        layout.addWidget(self._field_label("Ссылка на страницу"))
        self.url_edit = QLineEdit()
        self.url_edit.setClearButtonEnabled(True)
        layout.addWidget(self.url_edit)

        hint = QLabel("Например: https://site.com/news/1")
        hint.setObjectName("Hint")
        layout.addWidget(hint)
        layout.addSpacing(6)

        # Папка сохранения
        layout.addWidget(self._field_label("Папка сохранения"))
        folder_row = QHBoxLayout()
        folder_row.setSpacing(8)

        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText("Папка не выбрана")
        self.folder_edit.setReadOnly(True)
        self._style_field(self.folder_edit)

        self.choose_folder_button = QPushButton("Выбрать папку")
        self.choose_folder_button.setObjectName("Secondary")
        self.choose_folder_button.setCursor(Qt.CursorShape.PointingHandCursor)

        folder_row.addWidget(self.folder_edit, 1)
        folder_row.addWidget(self.choose_folder_button)
        layout.addLayout(folder_row)
        layout.addSpacing(6)

        # Формат результата
        layout.addWidget(self._field_label("Формат"))
        self.format_combo = QComboBox()
        self.format_combo.setMinimumWidth(150)
        for label, value in OUTPUT_FORMATS:
            self.format_combo.addItem(label, value)
        layout.addWidget(self.format_combo, 0, Qt.AlignmentFlag.AlignLeft)

        return card

    def _build_footer(self) -> QHBoxLayout:
        footer = QHBoxLayout()
        footer.setSpacing(12)

        self.status_label = QLabel("Готов к работе")
        self.status_label.setObjectName("Status")

        self.upload_button = QPushButton("Выгрузить")
        self.upload_button.setObjectName("Primary")
        self.upload_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.upload_button.setMinimumWidth(150)
        self.upload_button.setFixedHeight(44)

        footer.addWidget(self.status_label, 1, Qt.AlignmentFlag.AlignVCenter)
        footer.addWidget(self.upload_button, 0, Qt.AlignmentFlag.AlignVCenter)
        return footer

    def _build_copyright(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        author = QLabel("© Ivan Cherkez")
        author.setObjectName("Copyright")

        links = QLabel(
            '<a href="https://t.me/SkySmoker" style="color:#6B7280;text-decoration:none;">'
            "@SkySmoker</a>"
            '<span style="color:#C4C9D1;"> | </span>'
            '<a href="https://github.com/skysmoker/" style="color:#6B7280;text-decoration:none;">'
            "GitHub</a>"
        )
        links.setObjectName("Copyright")
        links.setOpenExternalLinks(True)
        links.setCursor(Qt.CursorShape.PointingHandCursor)

        row.addWidget(author, 0, Qt.AlignmentFlag.AlignLeft)
        row.addStretch(1)
        row.addWidget(links, 0, Qt.AlignmentFlag.AlignRight)
        return row

    def _field_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("FieldLabel")
        return label

    def _style_field(self, field: QLineEdit) -> None:
        """Задаёт цвета текста и подсказки через палитру: QSS перекрывает placeholder."""
        palette = field.palette()
        palette.setColor(QPalette.ColorRole.Text, QColor("#16191D"))
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#9AA1AB"))
        field.setPalette(palette)

    def _connect_signals(self) -> None:
        self.choose_folder_button.clicked.connect(self._on_choose_folder)
        self.upload_button.clicked.connect(self._on_upload_clicked)

    # ------------------------------------------------------------- Действия

    def _on_choose_folder(self) -> None:
        """Открывает системный диалог выбора папки сохранения."""
        start_dir = self.folder_edit.text() or str(Path.home() / "Pictures")
        folder = QFileDialog.getExistingDirectory(
            self,
            "Выберите папку для сохранения изображений",
            start_dir,
        )
        if folder:
            self.folder_edit.setText(folder)
            self.folder_edit.setCursorPosition(0)

    def _on_upload_clicked(self) -> None:
        """Проверяет заполнение полей перед запуском выгрузки."""
        raw_url = self.url_edit.text().strip()
        if not raw_url:
            self._warn("Укажите ссылку на страницу")
            return

        url = normalize_url(raw_url)
        if url is None:
            self._warn("Укажите корректную ссылку на страницу (http или https)", "Неверная ссылка")
            return

        if not self.folder_edit.text().strip():
            self._warn("Выберите папку для сохранения изображений")
            return

        if self.output_format is None:
            self._warn("Выберите формат изображений")
            return

        folder = Path(self.folder_edit.text().strip())
        if not folder.is_dir():
            self._warn("Папка не найдена — выберите другую", "Папка недоступна")
            return

        if not self._folder_is_writable(folder):
            self._warn(
                "Windows не разрешает запись в эту папку.\n"
                "Выберите другую папку — например, создайте её на диске C: или D:.",
                "Нет доступа к папке",
            )
            return

        self.url_edit.setText(url)
        self.url_edit.setCursorPosition(0)
        self._start_download(url, folder)

    def _folder_is_writable(self, folder: Path) -> bool:
        """Проверяет запись в папку до начала работы, чтобы не терять все файлы."""
        probe = folder / ".wgd_access_check.tmp"
        try:
            probe.write_bytes(b"")
            return True
        except OSError:
            return False
        finally:
            try:
                probe.unlink()
            except OSError:
                pass

    def _start_download(self, url: str, folder: Path) -> None:
        """Запускает фоновый поток и переводит интерфейс в режим работы."""
        self.upload_button.setEnabled(False)
        self.choose_folder_button.setEnabled(False)
        self.progress.setRange(0, 0)
        self.progress.setFormat("Подготовка…")
        self.progress.setVisible(True)
        self._set_status("Подключение к странице…")

        self.worker = DownloadWorker(url, folder, self.output_format, self)
        self.worker.status.connect(self._set_status)
        self.worker.progress.connect(self._on_progress)
        self.worker.error.connect(self._on_error)
        self.worker.completed.connect(self._on_completed)
        self.worker.finished.connect(self._on_thread_finished)
        self.worker.start()

    def _on_progress(self, done: int, total: int) -> None:
        self.progress.setRange(0, total)
        self.progress.setValue(done)
        self.progress.setFormat(f"{done} из {total}")

    def _on_error(self, message: str) -> None:
        self._set_status("Выгрузка не выполнена")
        QMessageBox.warning(self, "Не удалось выгрузить", message)

    def _on_completed(self, saved: int, skipped: int, reason: str) -> None:
        total = self.progress.maximum()
        if saved == 0:
            self._set_status("Не удалось сохранить ни одного изображения")
            QMessageBox.warning(
                self,
                "Выгрузка не выполнена",
                "Не удалось сохранить ни одно изображение.\n\n" + _failure_explanation(reason),
            )
            return

        self._set_status(f"Готово: сохранено {saved} из {total}")
        text = f"Сохранено изображений: {saved} из {total}."
        if skipped:
            text += f"\nПропущено (ошибка загрузки или формата): {skipped}."
        text += f"\n\nПапка: {self.folder_edit.text()}"
        QMessageBox.information(self, "Загрузка завершена", text)

    def _on_thread_finished(self) -> None:
        self.worker = None
        self.upload_button.setEnabled(True)
        self.choose_folder_button.setEnabled(True)
        self.progress.setVisible(False)
        self.progress.setFormat("0 из 0")

    def closeEvent(self, event) -> None:
        """Не даёт закрыть окно, пока рабочий поток не остановлен."""
        if self.worker is not None and self.worker.isRunning():
            self.worker.request_stop()
            if not self.worker.wait(3000):
                self.worker.terminate()
                self.worker.wait(1000)
        event.accept()

    def _warn(self, message: str, title: str = "Не хватает данных") -> None:
        QMessageBox.warning(self, title, message)

    def _set_status(self, text: str) -> None:
        self.status_label.setText(text)

    # ------------------------------------------------------------ Свойства

    @property
    def output_format(self) -> str | None:
        """Выбранный формат результата или None, пока формат не выбран."""
        return self.format_combo.currentData()
