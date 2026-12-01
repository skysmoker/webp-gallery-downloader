"""Оформление приложения: палитра и стили (QSS) в одном месте."""

COLORS = {
    "background": "#F5F6F8",
    "card": "#FFFFFF",
    "border": "#E4E7EC",
    "field_border": "#DDE1E7",
    "text": "#16191D",
    "muted": "#6B7280",
    "label": "#4B5563",
    "accent": "#2F6FEB",
}

STYLESHEET = """
QWidget#Root {
    background: %(background)s;
}

QLabel#Title {
    font-size: 21px;
    font-weight: 600;
    color: %(text)s;
}

QLabel#Subtitle {
    font-size: 12px;
    color: %(muted)s;
}

QFrame#Card {
    background: %(card)s;
    border: 1px solid %(border)s;
    border-radius: 14px;
}

QLabel#FieldLabel {
    font-size: 12px;
    font-weight: 600;
    color: %(label)s;
}

QLabel#Hint {
    font-size: 11px;
    color: #9AA1AB;
}

QLineEdit {
    background: %(card)s;
    border: 1px solid %(field_border)s;
    border-radius: 8px;
    padding: 9px 12px;
    font-size: 13px;
    color: #16191D;
    selection-background-color: #D7E3FB;
    selection-color: %(text)s;
}

QLineEdit:focus {
    border: 1px solid %(accent)s;
}

QLineEdit[readOnly="true"] {
    background: #F9FAFB;
    color: %(label)s;
}

QPushButton {
    font-size: 13px;
}

QPushButton#Secondary {
    background: %(card)s;
    border: 1px solid %(field_border)s;
    border-radius: 8px;
    padding: 9px 16px;
    color: %(text)s;
}

QPushButton#Secondary:hover {
    background: #F5F7FA;
}

QPushButton#Secondary:pressed {
    background: #EEF1F5;
}

QPushButton#Primary {
    background: %(accent)s;
    border: none;
    border-radius: 9px;
    padding: 11px 24px;
    font-size: 14px;
    font-weight: 600;
    color: #FFFFFF;
}

QPushButton#Primary:hover {
    background: #2A63D4;
}

QPushButton#Primary:pressed {
    background: #2559BE;
}

QPushButton#Primary:disabled {
    background: #BCCBEA;
    color: #F4F7FD;
}

QComboBox {
    background: %(card)s;
    border: 1px solid %(field_border)s;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: %(text)s;
}

QComboBox:focus {
    border: 1px solid %(accent)s;
}

QComboBox QAbstractItemView {
    background: %(card)s;
    border: 1px solid %(field_border)s;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #EEF3FE;
    selection-color: %(text)s;
    outline: 0;
}

QProgressBar {
    background: #EDF0F4;
    border: none;
    border-radius: 6px;
    height: 22px;
    text-align: center;
    font-size: 11px;
    color: %(label)s;
}

QProgressBar::chunk {
    background: %(accent)s;
    border-radius: 6px;
}

QLabel#Status {
    font-size: 12px;
    color: %(muted)s;
}

QLabel#Copyright {
    font-size: 11px;
    color: #9AA1AB;
}
""" % COLORS
