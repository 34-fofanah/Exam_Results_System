# main.py - Digital Exam & Results Management System
# PyQt6 GUI

# A modern window with:
#   - a log in / sign up screen for Admin, Staff, Lecturer and Student accounts
#   - pages that change with the role: lecturers can only view their own
#     courses, students see "My Results" with a printable result slip
#   - an Accounts page (Admin) and a Settings page (profile picture,
#     password, theme, accent colour, school name and logo)
#   - a sidebar menu (Dashboard, Students, Lecturers, Courses,
#     Assessments, Results, Student Report)
#   - a Dashboard with summary cards, a bar chart and top students
#   - record pages with a form, a searchable table and CSV export
#   - a Student Report page that shows one student's results
#   - dark / light theme and a "larger text" option (accessibility)
# The GUI only talks to ExamManager. It never changes the data directly.
# When the app starts it connects to PostgreSQL, so every change is saved.

import csv
import faulthandler
import sys
import traceback
from datetime import datetime
from html import escape
from string import Template

from PyQt6.QtCore import (QBuffer, QByteArray, QDate, QIODevice, QPointF, QRectF, QSettings,
                          QPropertyAnimation, QSize, QStringListModel, Qt, QTimer, QUrl)
from PyQt6.QtGui import (QBrush, QColor, QDoubleValidator, QFont, QIcon, QImage, QIntValidator,
                         QKeySequence, QLinearGradient, QPageSize, QPainter, QPainterPath,
                         QPalette, QPen, QPixmap, QShortcut, QTextDocument, QTextOption)
from PyQt6.QtPrintSupport import QPrinter, QPrintPreviewDialog
try:
    from PyQt6.QtSvg import QSvgRenderer
except ImportError:          # without QtSvg the app still works, just without icons
    QSvgRenderer = None
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QCompleter, QDateEdit,
    QFileDialog, QFormLayout, QFrame, QGraphicsDropShadowEffect, QGraphicsOpacityEffect,
    QGridLayout, QHBoxLayout,
    QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
    QSplashScreen, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget,
)

from auth import AuthService, Scope, User, scope_for
from database import Database, DatabaseError
from manager import ExamManager
from models import Student, Lecturer, Course, Exam, Coursework, Result
from settings import AppSettings

APP_VERSION = "1.0"


# THEMES (colours for dark and light mode)

DARK = {
    "bg": "#0b1120", "surface": "#111a2e", "surface2": "#1a2540", "input": "#0d1526",
    "border": "#26345a", "text": "#e6ebf5", "muted": "#9aa7c0",
    "accent": "#4f46e5", "accent2": "#7c3aed", "accent_hover": "#4338ca",
    "focus": "#a5b4fc", "link": "#a5b4fc",
    "success": "#34d399", "success_bg": "rgba(52, 211, 153, 35)",
    "warning": "#fbbf24", "warning_bg": "rgba(251, 191, 36, 35)",
    "danger": "#f87171", "danger_bg": "rgba(248, 113, 113, 30)",
    "chart": "#6366f1", "chart2": "#a78bfa", "grid": "#26345a",
}
LIGHT = {
    "bg": "#f4f6fb", "surface": "#ffffff", "surface2": "#eef1f8", "input": "#ffffff",
    "border": "#d5dbe8", "text": "#0f172a", "muted": "#4b5568",
    "accent": "#4f46e5", "accent2": "#7c3aed", "accent_hover": "#4338ca",
    "focus": "#312e81", "link": "#4338ca",
    "success": "#047857", "success_bg": "rgba(16, 185, 129, 30)",
    "warning": "#b45309", "warning_bg": "rgba(217, 119, 6, 30)",
    "danger": "#dc2626", "danger_bg": "rgba(220, 38, 38, 20)",
    "chart": "#4f46e5", "chart2": "#8b5cf6", "grid": "#e5e9f2",
}

# Accent colours the user can pick on the Settings page.
# All of them keep white button text easy to read.
ACCENTS = {
    "Indigo": {"accent": "#4f46e5", "accent2": "#7c3aed", "accent_hover": "#4338ca",
               "chart": "#6366f1", "chart2": "#a78bfa", "soft": "#a5b4fc", "hero_deep": "#1e1b4b"},
    "Blue": {"accent": "#2563eb", "accent2": "#0369a1", "accent_hover": "#1d4ed8",
             "chart": "#3b82f6", "chart2": "#7dd3fc", "soft": "#93c5fd", "hero_deep": "#0b1d3a"},
    "Teal": {"accent": "#0f766e", "accent2": "#0e7490", "accent_hover": "#115e59",
             "chart": "#14b8a6", "chart2": "#67e8f9", "soft": "#5eead4", "hero_deep": "#042f2e"},
    "Rose": {"accent": "#be123c", "accent2": "#9d174d", "accent_hover": "#9f1239",
             "chart": "#f43f5e", "chart2": "#f9a8d4", "soft": "#fda4af", "hero_deep": "#3f0d1c"},
    "Amber": {"accent": "#b45309", "accent2": "#c2410c", "accent_hover": "#92400e",
              "chart": "#f59e0b", "chart2": "#fcd34d", "soft": "#fcd34d", "hero_deep": "#3a1d04"},
}


def build_theme(dark, accent_name):
    """Dark or light colours, with the chosen accent colour mixed in."""
    theme = dict(DARK if dark else LIGHT)
    accent = ACCENTS.get(accent_name, ACCENTS["Indigo"])
    for key in ("accent", "accent2", "accent_hover", "chart", "chart2", "hero_deep"):
        theme[key] = accent[key]
    theme["link"] = theme["focus"] = accent["soft"] if dark else accent["accent_hover"]
    return theme


# Colours for the dashboard icons (the same in both themes)
ICON_COLOURS = ("#3b82f6", "#8b5cf6", "#14b8a6", "#f59e0b", "#ec4899", "#22c55e")


# LINE ICONS
# Our own simple outline icons, written as SVG shapes on a 24 x 24 grid.
# Each icon is coloured when it is drawn, so it always matches the theme.
ICONS = {
    "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1.5"/>'
                 '<rect x="14" y="3" width="7" height="5" rx="1.5"/>'
                 '<rect x="14" y="12" width="7" height="9" rx="1.5"/>'
                 '<rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    "students": '<path d="M2 9l10-5 10 5-10 5z"/>'
                '<path d="M6 11.2V16c0 1.7 2.7 3 6 3s6-1.3 6-3v-4.8"/><path d="M22 9v6"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.2 3.6-7 8-7s8 2.8 8 7"/>',
    "book": '<path d="M4 4.5A1.5 1.5 0 0 1 5.5 3H20v15H5.5A1.5 1.5 0 0 0 4 19.5z"/>'
            '<path d="M4 19.5A1.5 1.5 0 0 0 5.5 21H20"/><path d="M8 7h8"/>',
    "clipboard": '<rect x="5" y="4" width="14" height="17" rx="2"/>'
                 '<rect x="9" y="2" width="6" height="4" rx="1"/><path d="M9 11h6M9 15h6M9 19h3"/>',
    "chart": '<path d="M4 20h16"/><path d="M7 16v-5"/><path d="M12 16V6"/><path d="M17 16V9"/>',
    "report": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
              '<path d="M14 3v5h5"/><path d="M9 13h6M9 17h6"/>',
    "file_check": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
                  '<path d="M14 3v5h5"/><path d="M9 15l2 2 4-4"/>',
    "database": '<ellipse cx="12" cy="5" rx="8" ry="3"/>'
                '<path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/>'
                '<path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/>'
              '<circle cx="12" cy="10" r="2.5"/><path d="M8 16.5c.8-1.6 2.3-2.5 4-2.5s3.2.9 4 2.5"/>',
    "sliders": '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/>'
               '<circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/>'
               '<circle cx="18" cy="18" r="2"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "logout": '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3"/><path d="M10 17l-5-5 5-5"/>'
              '<path d="M5 12h11"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4'
           'M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "eye": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/>'
           '<circle cx="12" cy="12" r="3"/>',
    "eye_off": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/>'
               '<circle cx="12" cy="12" r="3"/><path d="M4 4l16 16"/>',
    "award": '<circle cx="12" cy="9" r="6"/><path d="M8.5 14L7 22l5-3 5 3-1.5-8"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>',
    "alert": '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5"/><path d="M12 16.5v.01"/>',
    "star": '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9z"/>',
}


def icon_pixmap(name, colour, size=20):
    """Draw one of our icons in the given colour. It is drawn at twice the size
    so it stays sharp on high-resolution screens."""
    scale = 2
    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(QColor(0, 0, 0, 0))
    if QSvgRenderer is not None and name in ICONS:
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
               f'stroke="{colour}" stroke-width="1.8" stroke-linecap="round" '
               f'stroke-linejoin="round">{ICONS[name]}</svg>')
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
    pixmap.setDevicePixelRatio(scale)
    return pixmap


def make_icon(name, colour, checked_colour=None, size=20):
    """A QIcon for a button. checked_colour is used when the button is selected
    (for example the open page in the menu)."""
    icon = QIcon()
    icon.addPixmap(icon_pixmap(name, colour, size), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(icon_pixmap(name, checked_colour or colour, size),
                   QIcon.Mode.Normal, QIcon.State.On)
    return icon

STYLE = Template("""
QWidget { color: $text; font-size: ${pt}pt; }
QMainWindow { background: $bg; }

QFrame#Sidebar { background: $surface; border: none; }
QLabel#Brand { font-size: ${pt_xl}pt; font-weight: 800; }
QLabel#BrandSub, QLabel#SectionLabel { color: $muted; font-size: ${pt_sm}pt; }
QLabel#SectionLabel { font-weight: 700; padding: 0 6px; }
QScrollArea#SidebarScroll { background: $surface; border: none; border-right: 1px solid $border; }
QPushButton#NavButton {
    text-align: left; padding: 8px 14px; border: 2px solid transparent;
    border-radius: 10px; background: transparent; color: $muted; font-weight: 600;
}
QPushButton#NavButton:hover { background: $surface2; color: $text; }
QPushButton#NavButton:checked { color: #ffffff; background: $accent; }
QPushButton#NavButton:focus { border: 2px solid $focus; }
QFrame#UserBox { background: $surface2; border: 1px solid $border; border-radius: 12px; }
QLabel#Avatar {
    color: #ffffff; font-weight: 800; border-radius: 20px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $accent, stop:1 $accent2);
}
QLabel#UserName { font-weight: 700; }
QLabel#UserRole { color: $muted; font-size: ${pt_sm}pt; }
QPushButton#LogoutButton {
    background: transparent; border: 1px solid $border; border-radius: 18px;
    padding: 0; color: $danger; font-size: ${pt_lg}pt;
}
QPushButton#LogoutButton:hover { background: $danger_bg; border-color: $danger; }
QPushButton#LogoutButton:focus { border: 2px solid $focus; }

QLabel#PageTitle { font-size: ${pt_xxl}pt; font-weight: 800; }
QLabel#PageSubtitle { color: $muted; }
QLabel#PillOk, QLabel#PillWarn { border-radius: 14px; padding: 5px 14px; font-weight: 600; }
QLabel#PillOk { background: $success_bg; color: $success; border: 1px solid $success; }
QLabel#PillWarn { background: $warning_bg; color: $warning; border: 1px solid $warning; }

QFrame#Card { background: $surface; border: 1px solid $border; border-radius: 14px; }
QLabel#CardTitle { font-size: ${pt_lg}pt; font-weight: 700; }
QLabel#CardHint, QLabel#StatLabel, QLabel#CountLabel { color: $muted; }
QLabel#StatValue { font-size: ${pt_stat}pt; font-weight: 800; }
QLabel#StatIcon { font-size: ${pt_lg}pt; border-radius: 12px; }

QLabel#AuthTitle { font-size: ${pt_xxl}pt; font-weight: 800; }
QLabel#FieldLabel { color: $muted; font-weight: 600; }
QLabel#ErrorLabel {
    color: $danger; background: $danger_bg; border: 1px solid $danger;
    border-radius: 8px; padding: 8px 10px;
}
QLabel#InfoLabel {
    color: $warning; background: $warning_bg; border: 1px solid $warning;
    border-radius: 8px; padding: 8px 10px;
}
QLabel#RuleOk { color: $success; font-weight: 600; }
QLabel#SuccessLabel {
    color: $success; background: $success_bg; border: 1px solid $success;
    border-radius: 8px; padding: 8px 10px;
}
QLabel#ReadOnlyBadge {
    color: $warning; background: $warning_bg; border: 1px solid $warning;
    border-radius: 12px; padding: 4px 12px; font-weight: 700;
}
QLabel#LogoLabel { background: transparent; }
QLabel#AboutText { color: $muted; }
QScrollArea#SettingsScroll { background: transparent; border: none; }
QScrollArea#SettingsScroll > QWidget > QWidget { background: transparent; }
QLabel#RuleBad { color: $muted; }
QPushButton#LinkButton {
    background: transparent; border: none; border-bottom: 2px solid transparent;
    border-radius: 0; padding: 2px 0; color: $link; font-weight: 700;
}
QPushButton#LinkButton:hover { color: $text; }
QPushButton#LinkButton:focus { border-bottom: 2px solid $focus; }
QCheckBox { color: $muted; spacing: 8px; }
QLineEdit#GlobalSearch {
    background: $surface; border: 1px solid $border; border-radius: 19px; padding: 8px 16px;
}
QLineEdit#GlobalSearch:focus { border: 2px solid $accent; }
QLineEdit#PageSearch { border-radius: 10px; padding: 8px 12px; }
QLabel#SearchHint { color: $muted; font-size: ${pt_sm}pt; }
QLabel#EmptyLabel {
    color: $muted; background: $surface2; border: 1px dashed $border;
    border-radius: 10px; padding: 18px;
}
QListView {
    background: $surface; border: 1px solid $border; border-radius: 8px; padding: 4px;
    selection-background-color: $accent; selection-color: #ffffff;
}
QListView::item { padding: 6px 8px; }

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
    background: $input; border: 1px solid $border; border-radius: 8px;
    padding: 7px 10px; selection-background-color: $accent; selection-color: #ffffff;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {
    border: 2px solid $accent;
}
QLineEdit:read-only { background: $surface2; color: $muted; }
QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QDateEdit:disabled {
    background: $surface2; color: $muted;
}
QComboBox QAbstractItemView {
    background: $surface; border: 1px solid $border;
    selection-background-color: $accent; selection-color: #ffffff;
}

QPushButton {
    background: $surface2; border: 1px solid $border; border-radius: 10px;
    padding: 8px 16px; font-weight: 600;
}
QPushButton:hover { border-color: $accent; }
QPushButton:focus { border: 2px solid $focus; }
QPushButton:disabled { color: $muted; background: transparent; border-color: $border; }
QPushButton#PrimaryButton {
    color: #ffffff; border: 1px solid $accent;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $accent, stop:1 $accent2);
}
QPushButton#PrimaryButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $accent_hover, stop:1 $accent);
}
QPushButton#PrimaryButton:focus { border: 2px solid $focus; }
QPushButton#PrimaryButton:disabled { background: $surface2; color: $muted; border-color: $border; }
QPushButton#DangerButton { background: transparent; color: $danger; border: 1px solid $danger; }
QPushButton#DangerButton:hover { background: $danger; color: #ffffff; }
QPushButton#DangerButton:disabled { color: $muted; border-color: $border; }

QTableWidget {
    background: $surface; alternate-background-color: $surface2; border: none;
    gridline-color: $border; selection-background-color: $accent; selection-color: #ffffff;
}
QTableWidget::item:hover { background: $surface2; }
QTableWidget::item:selected { background: $accent; color: #ffffff; }
QHeaderView::section {
    background: $surface2; color: $muted; padding: 8px; border: none;
    border-bottom: 1px solid $border; font-weight: 700;
}
QTableCornerButton::section { background: $surface2; border: none; }

QStatusBar { background: $surface; border-top: 1px solid $border; }
QFrame#Toast { background: $surface; border: 1px solid $border; border-radius: 12px; }
QLabel#ToastText { font-weight: 600; background: transparent; }
QStatusBar QLabel { color: $muted; padding: 0 8px; }
QToolTip { background: $surface2; color: $text; border: 1px solid $border; padding: 6px; }
QMessageBox, QDialog { background: $surface; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: $border; border-radius: 5px; min-height: 30px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QScrollBar::handle:horizontal { background: $border; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
""")


def build_style(theme, pt):
    """Fill the stylesheet template with the theme colours and text sizes."""
    return STYLE.substitute(theme, pt=pt, pt_sm=pt - 1, pt_lg=pt + 2, pt_xl=pt + 4,
                            pt_xxl=pt + 8, pt_stat=pt + 11, pt_hero=pt + 15)


def build_palette(theme):
    """Colours for the parts the stylesheet doesn't reach (pop-ups, calendar)."""
    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: "bg", QPalette.ColorRole.WindowText: "text",
        QPalette.ColorRole.Base: "input", QPalette.ColorRole.AlternateBase: "surface2",
        QPalette.ColorRole.Text: "text", QPalette.ColorRole.Button: "surface2",
        QPalette.ColorRole.ButtonText: "text", QPalette.ColorRole.Highlight: "accent",
        QPalette.ColorRole.ToolTipBase: "surface2", QPalette.ColorRole.ToolTipText: "text",
        QPalette.ColorRole.PlaceholderText: "muted",
    }
    for role, key in roles.items():
        palette.setColor(role, QColor(theme[key]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText,
                 QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(theme["muted"]))
    return palette


# Small reusable building blocks

def make_card():
    """A rounded panel. Its look comes from 'QFrame#Card' in the stylesheet."""
    card = QFrame()
    card.setObjectName("Card")
    return card


def make_label(text, object_name):
    label = QLabel(text)
    label.setObjectName(object_name)
    return label


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(list(headers))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(38)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    table.horizontalHeader().setStretchLastSection(True)
    return table


def fill_table(table, rows):
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(str(value)))


def write_csv(parent, default_name, sections):
    """Save tables to a CSV file. sections = [(title or None, headers, rows), ...]"""
    path, _ = QFileDialog.getSaveFileName(parent, "Export to CSV", default_name,
                                          "CSV files (*.csv)")
    if not path:
        return None
    try:
        # utf-8-sig lets Excel open names with special letters correctly
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            for index, (title, headers, rows) in enumerate(sections):
                if index:
                    writer.writerow([])
                if title:
                    writer.writerow([title])
                writer.writerow(headers)
                writer.writerows(rows)
    except OSError as error:
        QMessageBox.warning(parent, "Export failed", f"The file could not be saved.\n{error}")
        return None
    return path


def restyle(widget, object_name):
    """Change a widget's style name and make Qt apply the new look straight away."""
    widget.setObjectName(object_name)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def greeting(first_name):
    """Good morning / afternoon / evening, by the computer's clock."""
    hour = datetime.now().hour
    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    return f"Good {part}, {first_name}"


def today_text():
    now = datetime.now()
    return f"{now:%A}, {now.day} {now:%B %Y}"


def time_ago(when):
    """Turn a date and time into "just now", "5 min ago", "2 h ago", "yesterday"..."""
    if not hasattr(when, "year"):
        try:
            when = datetime.fromisoformat(str(when)[:19])
        except ValueError:
            return str(when)
    seconds = (datetime.now() - when).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    if seconds < 172800:
        return "yesterday"
    return f"{when.day} {when:%b %Y}"


def notify(widget, message):
    """Show a message in the main window's status bar."""
    window = widget.window()
    if hasattr(window, "show_status"):
        window.show_status(message)


# Pictures: profile photos and the school logo

def picture_file_to_png(path, max_side):
    """Open a picture file, shrink it if it is big, and return it as PNG bytes."""
    image = QImage(path)
    if image.isNull():
        raise ValueError("That file could not be opened as a picture. Try a PNG or JPG file.")
    if max(image.width(), image.height()) > max_side:
        image = image.scaled(max_side, max_side, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    buffer.close()
    return bytes(data.data())


def choose_picture(parent, title):
    path, _ = QFileDialog.getOpenFileName(parent, title, "",
                                          "Pictures (*.png *.jpg *.jpeg *.bmp *.gif)")
    return path or None


def pixmap_from_png(data):
    pixmap = QPixmap()
    pixmap.loadFromData(data)
    return pixmap


def round_pixmap(data, size):
    """A picture cropped into a circle, for profile photos."""
    source = pixmap_from_png(data).scaled(size, size,
                                          Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
    result = QPixmap(size, size)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addEllipse(0, 0, size, size)
    painter.setClipPath(path)
    painter.drawPixmap((size - source.width()) // 2, (size - source.height()) // 2, source)
    painter.end()
    return result


def show_avatar(label, user, size):
    """Show the user's photo in a label, or their initials if they have no photo."""
    if user is not None and user.avatar:
        label.setText("")
        label.setPixmap(round_pixmap(user.avatar, size))
    else:
        label.setPixmap(QPixmap())
        label.setText(user.initials if user else "")


def app_icon(logo):
    """The logo centred on a square, for the window and the Windows taskbar
    (a wide logo squeezed into a square icon would be tiny)."""
    if not logo:
        return QIcon()
    size = 256
    square = QPixmap(size, size)
    square.fill(QColor(0, 0, 0, 0))
    image = pixmap_from_png(logo).scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
    painter = QPainter(square)
    painter.drawPixmap((size - image.width()) // 2, (size - image.height()) // 2, image)
    painter.end()
    return QIcon(square)


def show_logo(label, logo, width, height=None, fallback="🎓"):
    """Show the school logo in a label (fitted inside width x height),
    or the 🎓 icon if there is no logo at all."""
    if logo:
        label.setText("")
        label.setPixmap(pixmap_from_png(logo).scaled(
            width, height or width, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
    else:
        label.setPixmap(QPixmap())
        label.setText(fallback)


# Printing: result slips and tables (print, or save as PDF)

SLIP_STYLE = """
<style>
  body { font-family: Arial; font-size: 10pt; color: #0f172a; }
  h1 { font-size: 14pt; margin: 0; }
  .empty { color: #64748b; font-style: italic; text-align: center; }
  h2 { font-size: 12pt; margin-top: 14px; margin-bottom: 4px; color: #312e81; }
  .muted { color: #475569; }
  th { background-color: #eef2ff; color: #1e1b4b; text-align: left; }
  td, th { border: 1px solid #cbd5e1; padding: 5px; }
  table { border-collapse: collapse; }
</style>
"""


def document_header(settings, title, subtitle):
    """The top of every printout: logo, school name, title and date."""
    logo = '<img src="logo.png" width="120">' if settings.logo else "<h1>&#127891;</h1>"
    return f"""
    <table width="100%" cellpadding="4" style="border: none;">
      <tr>
        <td width="130" style="border: none;">{logo}</td>
        <td width="52%" style="border: none;">
          <h1>{escape(settings.school_name)}</h1>
          <div class="muted">{escape(settings.faculty)}</div>
          <div class="muted">Academic year {escape(settings.academic_year)} &middot;
               {escape(settings.semester)}</div>
        </td>
        <td align="right" style="border: none;">
          <b>{escape(title)}</b><br>
          <span class="muted">{escape(subtitle)}</span><br>
          <span class="muted">Printed {datetime.now():%d %B %Y, %H:%M}</span>
        </td>
      </tr>
    </table>
    <hr>"""


def html_table(headers, rows, empty_text="No records."):
    head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(v))}</td>" for v in row) + "</tr>"
                   for row in rows)
    if not rows:            # an empty table should SAY it is empty, not look broken
        body = (f'<tr><td colspan="{len(headers)}" class="empty">'
                f'{escape(empty_text)}</td></tr>')
    return (f'<table width="100%" border="1" cellspacing="0" cellpadding="5" '
            f'style="border-collapse: collapse;"><tr>{head}</tr>{body}</table>')


def slip_html(settings, student, result_headers, result_rows, course_headers, course_rows,
              average, printed_by, scope_note=""):
    """A student's result slip as HTML (Qt can print or save it as a PDF)."""
    details = [("Student name", student.full_name), ("Campus ID", student.person_id),
               ("Programme", student.programme), ("Level", student.level),
               ("Email", student.email),
               ("Average score", f"{average:.1f}%" if average is not None else "No results yet")]
    detail_rows = "".join(f"<tr><th width='30%'>{escape(k)}</th><td>{escape(str(v))}</td></tr>"
                          for k, v in details)
    note = f"<p class='muted'>{escape(scope_note)}</p>" if scope_note else ""
    return f"""<html><head>{SLIP_STYLE}</head><body>
    {document_header(settings, "STUDENT RESULT SLIP", student.person_id)}
    <table width="100%" border="1" cellspacing="0" cellpadding="5"
           style="border-collapse: collapse;">{detail_rows}</table>
    {note}
    <h2>Results</h2>{html_table(result_headers, result_rows,
                                  "No results have been recorded for this student yet.")}
    <h2>Course totals</h2>{html_table(course_headers, course_rows,
                                      "No course totals yet - they appear once results are added.")}
    <p class="muted">{escape(settings.slip_note)}</p>
    <br><br>
    <table width="100%" style="border: none;"><tr>
      <td style="border: none;">______________________________<br>Examinations Officer</td>
      <td align="right" style="border: none;">Printed by {escape(printed_by)}</td>
    </tr></table>
    </body></html>"""


def table_report_html(settings, title, subtitle, headers, rows, printed_by):
    return f"""<html><head>{SLIP_STYLE}</head><body>
    {document_header(settings, title.upper(), subtitle)}
    <p class="muted">{len(rows)} record(s) &middot; printed by {escape(printed_by)}</p>
    {html_table(headers, rows)}
    </body></html>"""


def make_document(html, settings):
    document = QTextDocument()
    if settings.logo:
        document.addResource(QTextDocument.ResourceType.ImageResource.value, QUrl("logo.png"),
                             QImage.fromData(settings.logo))
    document.setHtml(html)
    return document


def new_printer():
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    return printer


def send_to_printer(document, printer):
    # PyQt6 calls this method print(); some older versions call it print_()
    (getattr(document, "print", None) or getattr(document, "print_"))(printer)


def print_with_preview(parent, document, title):
    """Show a print preview; the user can print from there.

    IMPORTANT: the printer is kept in its own variable. The preview window
    does NOT keep the printer alive by itself - if we wrote
    QPrintPreviewDialog(new_printer(), parent), Python would delete the
    printer straight away and the whole app would crash (close silently)."""
    printer = new_printer()
    preview = QPrintPreviewDialog(printer, parent)
    preview.setWindowTitle(title)
    preview.resize(900, 700)
    preview.paintRequested.connect(lambda target: send_to_printer(document, target))
    preview.exec()


def save_as_pdf(parent, document, default_name):
    path, _ = QFileDialog.getSaveFileName(parent, "Save as PDF", default_name, "PDF files (*.pdf)")
    if not path:
        return None
    if not path.lower().endswith(".pdf"):
        path += ".pdf"
    printer = new_printer()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(path)
    send_to_printer(document, printer)
    return path


class NumberField(QLineEdit):
    """A box for typing a number. It only accepts numbers in its range,
    looks like every other box, and the Up / Down arrow keys change the value."""

    def __init__(self, label, low, high, decimals=0):
        super().__init__()
        self.label, self.low, self.high, self.decimals = label, low, high, decimals
        if decimals:
            validator = QDoubleValidator(low, high, decimals, self)
            validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        else:
            validator = QIntValidator(low, high, self)
        self.setValidator(validator)
        self.setPlaceholderText(f"{low:g} to {high:g}")
        self.setToolTip(f"Type a number from {low:g} to {high:g}, or use the Up / Down keys")
        self.setAccessibleName(label)

    def value(self):
        """The number in the box, or a clear error if the box is empty or out of range."""
        text = self.text().strip()
        try:
            number = float(text) if self.decimals else int(text)
        except ValueError:
            raise ValueError(f"Please type a number for {self.label} "
                             f"({self.low:g} to {self.high:g}).") from None
        if not self.low <= number <= self.high:
            raise ValueError(f"{self.label} must be between {self.low:g} and {self.high:g}.")
        return number

    def setValue(self, number):
        self.setText(f"{float(number):g}" if self.decimals else str(int(number)))

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            step = 1 if event.key() == Qt.Key.Key_Up else -1
            try:
                current = self.value()
            except ValueError:
                current = self.low - step if step > 0 else self.high - step
            self.setValue(min(max(current + step, self.low), self.high))
        else:
            super().keyPressEvent(event)


class StatCard(QFrame):
    """A dashboard card: an icon, a big number and a caption."""

    def __init__(self, icon, caption, colour="#6366f1"):
        """icon is the name of one of our line icons, e.g. "students"."""
        super().__init__()
        self.setObjectName("Card")
        self.setMinimumHeight(110)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        text = QVBoxLayout()
        self.value_label = make_label("0", "StatValue")
        self.caption = caption
        text.addWidget(self.value_label)
        text.addWidget(make_label(caption, "StatLabel"))
        layout.addLayout(text)
        layout.addStretch()
        badge = make_label("", "StatIcon")
        badge.setFixedSize(48, 48)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setPixmap(icon_pixmap(icon, colour, 24))
        red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
        badge.setStyleSheet(f"background: rgba({red}, {green}, {blue}, 45);")
        layout.addWidget(badge, alignment=Qt.AlignmentFlag.AlignTop)

    def set_value(self, value):
        self.value_label.setText(str(value))
        self.setAccessibleName(f"{self.caption}: {value}")


class BarChart(QWidget):
    """A simple bar chart drawn with QPainter (no extra packages needed)."""

    def __init__(self):
        super().__init__()
        self.data = []                  # list of (label, value 0-100)
        self.theme = DARK
        self.setMinimumHeight(260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_data(self, data):
        self.data = data
        summary = ", ".join(f"{label} {value:.0f}%" for label, value in data)
        self.setAccessibleName("Average score by course")
        self.setAccessibleDescription(summary or "No results yet")
        self.setToolTip(summary or "No results yet")
        self.update()                   # ask Qt to repaint

    def set_theme(self, theme):
        self.theme = theme
        self.update()

    def paintEvent(self, event):
        t = self.theme
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height()
        left, right, top, bottom = 52, 16, 24, 44
        plot_w, plot_h = width - left - right, height - top - bottom

        if not self.data:
            painter.setPen(QColor(t["muted"]))
            painter.drawText(QRectF(0, 0, width, height), "No results yet",
                             QTextOption(Qt.AlignmentFlag.AlignCenter))
            painter.end()
            return

        # Grid lines and the 0-100% scale
        for value in (0, 25, 50, 75, 100):
            y = top + plot_h * (1 - value / 100)
            painter.setPen(QPen(QColor(t["grid"]), 1))
            painter.drawLine(QPointF(left, y), QPointF(width - right, y))
            painter.setPen(QColor(t["muted"]))
            painter.drawText(QRectF(0, y - 10, left - 10, 20), f"{value}%",
                             QTextOption(Qt.AlignmentFlag.AlignRight
                                         | Qt.AlignmentFlag.AlignVCenter))

        # One bar per course
        slot = plot_w / len(self.data)
        bar_w = min(64.0, slot * 0.55)
        for i, (label, value) in enumerate(self.data):
            x = left + slot * i + (slot - bar_w) / 2
            bar_h = plot_h * max(0.0, min(value, 100.0)) / 100
            y = top + plot_h - bar_h
            gradient = QLinearGradient(QPointF(x, y), QPointF(x, y + max(bar_h, 1.0)))
            gradient.setColorAt(0, QColor(t["chart2"]))
            gradient.setColorAt(1, QColor(t["chart"]))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(gradient))
            painter.drawRoundedRect(QRectF(x, y, bar_w, bar_h), 6, 6)
            painter.setPen(QColor(t["text"]))
            painter.drawText(QRectF(x - 30, y - 22, bar_w + 60, 20), f"{value:.0f}%",
                             QTextOption(Qt.AlignmentFlag.AlignCenter))
            painter.setPen(QColor(t["muted"]))
            painter.drawText(QRectF(left + slot * i, top + plot_h + 8, slot, 22), label,
                             QTextOption(Qt.AlignmentFlag.AlignCenter))
        painter.end()


# DASHBOARD PAGE

class DashboardPage(QWidget):
    """Summary of the whole system: totals, a chart and the top students."""

    ACTIVITY = {"INSERT": "Result added", "UPDATE": "Score changed", "DELETE": "Result deleted"}

    def __init__(self, manager, database=None):
        super().__init__()
        self.manager = manager
        self.database = database         # for the Recent activity list
        self.scope = Scope()             # which records are counted (see auth.py)

        self.cards = {
            "students": StatCard("students", "Students", ICON_COLOURS[0]),
            "lecturers": StatCard("user", "Lecturers", ICON_COLOURS[1]),
            "courses": StatCard("book", "Courses", ICON_COLOURS[2]),
            "assessments": StatCard("clipboard", "Assessments", ICON_COLOURS[3]),
            "results": StatCard("award", "Results recorded", ICON_COLOURS[4]),
            "average": StatCard("trend", "Average score", ICON_COLOURS[5]),
        }
        grid = QGridLayout()
        grid.setSpacing(16)
        for index, card in enumerate(self.cards.values()):
            grid.addWidget(card, index // 3, index % 3)

        # Chart card
        chart_card = make_card()
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(20, 18, 20, 18)
        chart_layout.addWidget(make_label("Average score by course", "CardTitle"))
        chart_layout.addWidget(make_label("Mean percentage of all results in each course",
                                          "CardHint"))
        self.chart = BarChart()
        self.chart.setMinimumHeight(300)
        chart_layout.addWidget(self.chart, 1)

        # Top students and recent results
        self.top_table = make_table(("#", "Student", "Average"))
        self.recent_table = make_table(("Activity", "Details", "When"))
        side = QVBoxLayout()
        side.setSpacing(16)
        for title, hint, table in (
                ("Top students", "Highest average percentage", self.top_table),
                ("Recent activity", "The latest changes to results", self.recent_table)):
            card = make_card()
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 18, 20, 18)
            card_layout.addWidget(make_label(title, "CardTitle"))
            card_layout.addWidget(make_label(hint, "CardHint"))
            table.setMinimumHeight(190)
            table.setAccessibleName(title)
            card_layout.addWidget(table)
            side.addWidget(card)

        lower = QHBoxLayout()
        lower.setSpacing(16)
        lower.addWidget(chart_card, 3)
        lower.addLayout(side, 2)

        # Everything sits in a scroll area, so nothing is squeezed on small screens
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 10, 4)
        layout.setSpacing(16)
        layout.addLayout(grid)
        layout.addLayout(lower, 1)
        scroll = QScrollArea()
        scroll.setObjectName("SettingsScroll")       # transparent, no border
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.refresh()

    def set_scope(self, scope):
        self.scope = scope
        self.refresh()

    def refresh(self):
        m, sc = self.manager, self.scope
        results = [r for r in m.get_all_results() if sc.result(r)]
        courses = [c for c in m.get_all_courses() if sc.course(c)]
        self.cards["students"].set_value(len([s for s in m.get_all_students() if sc.student(s)]))
        self.cards["lecturers"].set_value(len([l for l in m.get_all_lecturers() if sc.lecturer(l)]))
        self.cards["courses"].set_value(len(courses))
        self.cards["assessments"].set_value(len([a for a in m.get_all_assessments()
                                                 if sc.assessment(a)]))
        self.cards["results"].set_value(len(results))
        average = sum(r.percentage for r in results) / len(results) if results else 0
        self.cards["average"].set_value(f"{average:.1f}%")

        # Average percentage per course (only courses that have results)
        chart_data = []
        for course in courses:
            scores = [r.percentage for r in results if r.assessment.course is course]
            if scores:
                chart_data.append((course.course_code, sum(scores) / len(scores)))
        self.chart.set_data(chart_data)

        # Top five students by average percentage
        per_student = {}
        for r in results:
            per_student.setdefault(r.student, []).append(r.percentage)
        ranking = sorted(per_student.items(),
                         key=lambda item: sum(item[1]) / len(item[1]), reverse=True)
        fill_table(self.top_table, [
            (rank, student.full_name, f"{sum(scores) / len(scores):.1f}%")
            for rank, (student, scores) in enumerate(ranking[:5], start=1)])

        fill_table(self.recent_table, self.recent_activity(results))

    def recent_activity(self, results, count=6):
        """The latest changes to results, from the audit log the database keeps.
        Without a database, the last results added are shown instead."""
        if self.database is None or not self.database.is_connected:
            return [("Result added", f"{r.student.full_name} · {r.assessment.assessment_id}", "-")
                    for r in reversed(results[-count:])]
        try:
            log = self.database.load_audit_log(limit=60)
        except DatabaseError:
            return []
        rows = []
        for when, action, _result_id, student_id, assessment_id, old, new, _user in log:
            assessment = self.manager.find_assessment(assessment_id)
            if assessment is None or not self.scope.assessment(assessment):
                continue                              # not one this user may see
            student = self.manager.find_student(student_id)
            name = student.full_name if student else student_id
            if action == "UPDATE":
                change = f"{float(old):g} → {float(new):g}"
            elif action == "INSERT":
                change = f"{float(new):g}"
            else:
                change = f"was {float(old):g}"
            rows.append((self.ACTIVITY.get(action, action),
                         f"{name} · {assessment_id} · {change}", time_ago(when)))
            if len(rows) == count:
                break
        return rows

    def set_theme(self, theme):
        self.chart.set_theme(theme)


# RecordPage: the shared layout and button logic for every record page.
# Each page below inherits from it and only fills in its own details.

class RecordPage(QWidget):
    """Parent class for the record pages. Child classes override the methods marked 'OVERRIDE'."""

    HEADERS = ()          # column titles (a tuple, because they never change)
    RECORD_NAME = "Record"
    SEARCH_COLUMNS = (0, 1)            # the "name or ID" columns of this table
    SEARCH_WORDS = "name or ID"        # shown in the search box

    def __init__(self, manager, on_change, **services):
        super().__init__()
        self.manager = manager
        self.on_change = on_change      # tells the main window that data changed
        for name, service in services.items():    # extra helpers a page needs (e.g. auth)
            setattr(self, name, service)
        self.scope = Scope()            # which records this user may see (see auth.py)
        self.read_only = False          # True for lecturers: they can only view
        self.selected_key = None        # ID of the row being edited (None = adding)
        self._line_inputs = []
        self._number_inputs = []        # (spin box, default value)

        # ---------- Form card (left) ----------
        self.form = QFormLayout()
        self.form.setHorizontalSpacing(14)
        self.form.setVerticalSpacing(10)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.build_form()

        self.add_button = self.make_button("Add", f"Save a new {self.RECORD_NAME.lower()}",
                                           self.handle_add, "PrimaryButton")
        self.update_button = self.make_button("Update", "Save changes to the selected row",
                                              self.handle_update, "PrimaryButton")
        self.delete_button = self.make_button("Delete", "Delete the selected row",
                                              self.handle_delete, "DangerButton")
        self.clear_button = self.make_button("Clear", "Empty the form and start again (Ctrl+N)",
                                             self.clear_form)
        buttons = QGridLayout()
        buttons.setSpacing(10)
        buttons.addWidget(self.add_button, 0, 0)
        buttons.addWidget(self.update_button, 0, 1)
        buttons.addWidget(self.delete_button, 1, 0)
        buttons.addWidget(self.clear_button, 1, 1)

        self.mode_label = make_label("", "CardHint")
        self.mode_label.setWordWrap(True)

        form_card = make_card()
        self.form_card = form_card
        form_card.setMinimumWidth(340)
        form_card.setMaximumWidth(500)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(22, 20, 22, 20)
        form_layout.setSpacing(12)
        form_layout.addWidget(make_label(f"{self.RECORD_NAME} details", "CardTitle"))
        form_layout.addWidget(self.mode_label)
        form_layout.addLayout(self.form)
        form_layout.addSpacing(6)
        form_layout.addLayout(buttons)
        form_layout.addStretch()

        # ---------- Table card (right) ----------
        plural = self.RECORD_NAME.lower() + "s"
        self.search_input = QLineEdit()
        self.search_icon = self.search_input.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        self.search_input.setObjectName("PageSearch")
        self.search_input.setPlaceholderText(f"Search by {self.SEARCH_WORDS}…")
        self.search_input.setAccessibleName(f"Search {plural} by {self.SEARCH_WORDS}")
        self.search_input.setToolTip(f"Type part of a {self.SEARCH_WORDS}. "
                                     "Press Enter to open the first match. (Ctrl+F)")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.apply_filter)
        self.search_input.returnPressed.connect(self.open_first_match)
        # Search only the name/ID columns, or every column
        self.search_scope = QComboBox()
        self.search_scope.addItems((self.SEARCH_WORDS[0].upper() + self.SEARCH_WORDS[1:],
                                    "All columns"))
        self.search_scope.setAccessibleName("Search in")
        self.search_scope.setToolTip("Choose what the search looks at")
        self.search_scope.currentIndexChanged.connect(self.apply_filter)
        self.count_label = make_label("", "CountLabel")
        export_button = self.make_button("Export CSV",
                                         "Save the rows shown in the table as a CSV file",
                                         self.export_csv)
        print_button = self.make_button("Print",
                                        "Print the rows shown in the table, or save them as PDF",
                                        self.print_table)
        self.read_only_badge = make_label("View only", "ReadOnlyBadge")
        self.read_only_badge.setToolTip("Your account can view these records but not change them.")
        self.read_only_badge.setVisible(False)
        # Row 1: the search box gets the whole width
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(make_label("in", "SearchHint"))
        toolbar.addWidget(self.search_scope)
        # Row 2: a tip, the record count and the export button
        self.search_tip = make_label(f"Tip: search by {self.SEARCH_WORDS}, then press Enter "
                                     "to open the first match.", "SearchHint")
        self.search_tip.setWordWrap(True)
        info_row = QHBoxLayout()
        info_row.setSpacing(12)
        info_row.addWidget(self.search_tip, 1)
        info_row.addWidget(self.read_only_badge)
        info_row.addWidget(self.count_label)
        info_row.addWidget(print_button)
        info_row.addWidget(export_button)
        self.empty_label = make_label("", "EmptyLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.empty_label.setVisible(False)

        self.table = make_table(self.HEADERS)
        self.table.setAccessibleName(f"{self.RECORD_NAME} table")
        self.table.itemSelectionChanged.connect(self.handle_select)

        table_card = make_card()
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(20, 18, 20, 18)
        table_layout.setSpacing(12)
        table_layout.addLayout(toolbar)
        table_layout.addLayout(info_row)
        table_layout.addWidget(self.empty_label)
        table_layout.addWidget(self.table, 1)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.addWidget(form_card)
        layout.addWidget(table_card, 1)

        self.refresh()

    def set_access(self, scope, read_only):
        """Called after log in: which records to show, and whether they can be changed."""
        self.scope = scope
        self.read_only = read_only
        self.form_card.setVisible(not read_only)
        self.read_only_badge.setVisible(read_only)
        self.refresh()

    # ---------- Helpers to build form fields ----------
    def make_button(self, text, tooltip, action, style=None):
        button = QPushButton(text)
        if style:
            button.setObjectName(style)
        button.setToolTip(tooltip)
        button.setAccessibleName(text.split("  ")[-1])
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(action)
        return button

    def add_line(self, label, placeholder):
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        field.setAccessibleName(label)
        self.form.addRow(f"{label}:", field)
        self._line_inputs.append(field)
        return field

    def add_whole_number(self, label, low, high, default):
        field = NumberField(label, low, high)
        field.setValue(default)
        self.form.addRow(f"{label}:", field)
        self._number_inputs.append((field, default))
        return field

    def add_decimal(self, label, low, high, default):
        field = NumberField(label, low, high, decimals=1)
        field.setValue(default)
        self.form.addRow(f"{label}:", field)
        self._number_inputs.append((field, default))
        return field

    def add_choice(self, label):
        field = QComboBox()
        field.setAccessibleName(label)
        self.form.addRow(f"{label}:", field)
        return field

    @staticmethod
    def select_by_data(combo, value):
        index = combo.findData(value)
        combo.setCurrentIndex(index if index >= 0 else 0)

    # ---------- Shared behaviour ----------
    def refresh(self):
        """Reload drop-down choices and the table, then empty the form."""
        self.reload_choices()
        self.table.blockSignals(True)
        fill_table(self.table, self.get_rows())
        self.table.blockSignals(False)
        self.apply_filter()
        self.clear_form()

    def apply_filter(self):
        """Hide the rows whose name or ID (or any column) doesn't contain the search text."""
        text = self.search_input.text().strip().lower()
        if self.search_scope.currentIndex() == 0:
            columns = self.SEARCH_COLUMNS
            where = self.SEARCH_WORDS
        else:
            columns = range(self.table.columnCount())
            where = "any column"
        total = self.table.rowCount()
        shown = 0
        for r in range(total):
            row_text = " ".join(self.table.item(r, c).text().lower() for c in columns)
            hide = bool(text) and text not in row_text
            self.table.setRowHidden(r, hide)
            shown += not hide
        word = self.RECORD_NAME.lower() + ("" if total == 1 else "s")
        self.count_label.setText(f"{shown} of {total} {word}" if text else f"{total} {word}")
        no_match = bool(text) and shown == 0
        self.empty_label.setText(f"No {self.RECORD_NAME.lower()}s match "
                                 f"\u201c{self.search_input.text().strip()}\u201d by {where}.\n"
                                 "Check the spelling, or switch the search to All columns.")
        self.empty_label.setVisible(no_match)
        self.table.setVisible(not no_match)

    def open_first_match(self):
        """Enter in the search box: open the first row that is still showing."""
        for r in range(self.table.rowCount()):
            if not self.table.isRowHidden(r):
                self.table.selectRow(r)
                return

    def select_key(self, key):
        """Show and open one record by its ID (used by Quick find)."""
        self.search_input.clear()
        for r in range(self.table.rowCount()):
            if self.table.item(r, 0).text() == key:
                self.table.selectRow(r)
                self.table.scrollToItem(self.table.item(r, 0))
                return True
        return False

    def clear_form(self):
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.blockSignals(False)
        self.selected_key = None
        for field in self._line_inputs:
            field.clear()
        for field, default in self._number_inputs:
            field.setValue(default)
        self.reset_extra_fields()
        self.lock_key_fields(False)
        self.mode_label.setText(f"Fill in the form, then click Add to save a new "
                                f"{self.RECORD_NAME.lower()}.")
        self.update_buttons()

    def update_buttons(self):
        editing = self.selected_key is not None
        self.add_button.setEnabled(not editing)
        self.update_button.setEnabled(editing)
        self.delete_button.setEnabled(editing)

    def handle_select(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        self.selected_key = self.table.item(rows[0].row(), 0).text()
        self.fill_form(self.selected_key)
        self.lock_key_fields(True)
        self.mode_label.setText(f"Editing {self.selected_key}. Change the fields, then click "
                                "Update, or click Clear to add a new one.")
        self.update_buttons()

    def handle_add(self):
        try:
            self.add_record()
        except (ValueError, TypeError, DatabaseError) as error:
            self.show_error(error)
            return
        self.on_change(f"✓ {self.RECORD_NAME} added.")

    def handle_update(self):
        if self.selected_key is None:
            return
        key = self.selected_key
        try:
            self.update_record(key)
        except (ValueError, TypeError, DatabaseError) as error:
            self.show_error(error)
            return
        self.on_change(f"✓ {self.RECORD_NAME} {key} updated.")

    def handle_delete(self):
        if self.selected_key is None:
            return
        key = self.selected_key
        answer = QMessageBox.question(
            self, "Confirm delete",
            f"Are you sure you want to delete {key}?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.delete_record(key)
        except (ValueError, TypeError, DatabaseError) as error:
            self.show_error(error)
            return
        self.on_change(f"✓ {self.RECORD_NAME} {key} deleted.")

    def export_csv(self):
        rows = self.visible_rows()
        path = write_csv(self, f"{self.RECORD_NAME.lower()}s.csv",
                         [(None, self.HEADERS, rows)])
        if path:
            notify(self, f"✓ Exported {len(rows)} {self.RECORD_NAME.lower()}(s) to {path}")

    def visible_rows(self):
        return [[self.table.item(r, c).text() for c in range(self.table.columnCount())]
                for r in range(self.table.rowCount()) if not self.table.isRowHidden(r)]

    def print_table(self):
        window = self.window()
        if hasattr(window, "print_report"):
            window.print_report(f"{self.RECORD_NAME}s", self.HEADERS, self.visible_rows(),
                                f"{self.RECORD_NAME.lower()}s")

    def show_error(self, error):
        QMessageBox.warning(self, "Please check your input", str(error))

    # ---------- OVERRIDE these in each page ----------
    def build_form(self):
        raise NotImplementedError

    def get_rows(self):
        raise NotImplementedError

    def fill_form(self, key):
        raise NotImplementedError

    def add_record(self):
        raise NotImplementedError

    def update_record(self, key):
        raise NotImplementedError

    def delete_record(self, key):
        raise NotImplementedError

    def lock_key_fields(self, locked):
        raise NotImplementedError

    def reload_choices(self):
        pass        # only pages with drop-down lists need this

    def reset_extra_fields(self):
        pass        # only pages with drop-downs or dates need this


# STUDENTS PAGE

class StudentPage(RecordPage):
    HEADERS = ("ID", "Name", "Email", "Programme", "Level")
    RECORD_NAME = "Student"

    def build_form(self):
        self.id_input = self.add_line("Student ID", "e.g. 905005535")
        self.first_input = self.add_line("First name", "e.g. Ibrahim Kabba")
        self.last_input = self.add_line("Last name", "e.g. Sumah")
        self.email_input = self.add_line("Email", "e.g. name@gmail.com")
        self.programme_input = self.add_line("Programme", "e.g. BSc IT")
        self.level_input = self.add_whole_number("Level", 1, 4, 1)

    def get_rows(self):
        return [(s.person_id, s.full_name, s.email, s.programme, s.level)
                for s in self.manager.get_all_students() if self.scope.student(s)]

    def fill_form(self, key):
        s = self.manager.find_student(key)
        self.id_input.setText(s.person_id)
        self.first_input.setText(s.first_name)
        self.last_input.setText(s.last_name)
        self.email_input.setText(s.email)
        self.programme_input.setText(s.programme)
        self.level_input.setValue(s.level)

    def add_record(self):
        self.manager.add_student(Student(
            self.id_input.text(), self.first_input.text(), self.last_input.text(),
            self.email_input.text(), self.programme_input.text(), self.level_input.value()))

    def update_record(self, key):
        self.manager.update_student(
            key, first_name=self.first_input.text(), last_name=self.last_input.text(),
            email=self.email_input.text(), programme=self.programme_input.text(),
            level=self.level_input.value())

    def delete_record(self, key):
        self.manager.delete_student(key)

    def lock_key_fields(self, locked):
        self.id_input.setReadOnly(locked)


# LECTURERS PAGE

class LecturerPage(RecordPage):
    HEADERS = ("ID", "Name", "Email", "Department", "Specialisation")
    RECORD_NAME = "Lecturer"

    def build_form(self):
        self.id_input = self.add_line("Lecturer ID", "e.g. LEC005")
        self.first_input = self.add_line("First name", "e.g. Ahmed Jelil")
        self.last_input = self.add_line("Last name", "e.g. Conteh")
        self.email_input = self.add_line("Email", "e.g. name@example.com")
        self.department_input = self.add_line("Department", "e.g. ICT")
        self.specialisation_input = self.add_line("Specialisation", "e.g. Programming")

    def get_rows(self):
        return [(l.person_id, l.full_name, l.email, l.department, l.specialisation)
                for l in self.manager.get_all_lecturers() if self.scope.lecturer(l)]

    def fill_form(self, key):
        l = self.manager.find_lecturer(key)
        self.id_input.setText(l.person_id)
        self.first_input.setText(l.first_name)
        self.last_input.setText(l.last_name)
        self.email_input.setText(l.email)
        self.department_input.setText(l.department)
        self.specialisation_input.setText(l.specialisation)

    def add_record(self):
        self.manager.add_lecturer(Lecturer(
            self.id_input.text(), self.first_input.text(), self.last_input.text(),
            self.email_input.text(), self.department_input.text(),
            self.specialisation_input.text()))

    def update_record(self, key):
        self.manager.update_lecturer(
            key, first_name=self.first_input.text(), last_name=self.last_input.text(),
            email=self.email_input.text(), department=self.department_input.text(),
            specialisation=self.specialisation_input.text())

    def delete_record(self, key):
        self.manager.delete_lecturer(key)

    def lock_key_fields(self, locked):
        self.id_input.setReadOnly(locked)


# COURSES PAGE

class CoursePage(RecordPage):
    HEADERS = ("Code", "Title", "Credit hours", "Lecturer")
    RECORD_NAME = "Course"
    SEARCH_WORDS = "title or code"

    def build_form(self):
        self.code_input = self.add_line("Course code", "e.g. PROG211")
        self.title_input = self.add_line("Title", "e.g. Web Design")
        self.credits_input = self.add_whole_number("Credit hours", 1, 10, 3)
        self.lecturer_input = self.add_choice("Lecturer")

    def reload_choices(self):
        self.lecturer_input.clear()
        self.lecturer_input.addItem("Not assigned", "")
        for l in self.manager.get_all_lecturers():
            self.lecturer_input.addItem(f"{l.full_name} ({l.person_id})", l.person_id)

    def reset_extra_fields(self):
        self.lecturer_input.setCurrentIndex(0)

    def get_rows(self):
        return [(c.course_code, c.title, c.credit_hours,
                 c.lecturer.full_name if c.lecturer else "Not assigned")
                for c in self.manager.get_all_courses() if self.scope.course(c)]

    def fill_form(self, key):
        c = self.manager.find_course(key)
        self.code_input.setText(c.course_code)
        self.title_input.setText(c.title)
        self.credits_input.setValue(c.credit_hours)
        self.select_by_data(self.lecturer_input, c.lecturer.person_id if c.lecturer else "")

    def add_record(self):
        code, title = self.code_input.text().strip(), self.title_input.text().strip()
        # Friendly check: did the user type the code and the title in each other's box?
        if (not Course.is_valid_code(code.replace(" ", "").upper())
                and Course.is_valid_code(title.replace(" ", "").upper())):
            raise ValueError(f"It looks like the code and the title are swapped.\n\n"
                             f"Put '{title}' in the Course code box and '{code}' in the "
                             "Title box, then click Add again.")
        lecturer_id = self.lecturer_input.currentData()
        lecturer = self.manager.find_lecturer(lecturer_id) if lecturer_id else None
        self.manager.add_course(Course(
            self.code_input.text(), self.title_input.text(),
            self.credits_input.value(), lecturer))

    def update_record(self, key):
        self.manager.update_course(key, title=self.title_input.text(),
                                   credit_hours=self.credits_input.value())
        lecturer_id = self.lecturer_input.currentData()
        if lecturer_id:
            self.manager.assign_lecturer_to_course(key, lecturer_id)
        else:
            self.manager.unassign_lecturer_from_course(key)

    def delete_record(self, key):
        self.manager.delete_course(key)

    def lock_key_fields(self, locked):
        self.code_input.setReadOnly(locked)


# ASSESSMENTS PAGE (Exam and Coursework)

class AssessmentPage(RecordPage):
    HEADERS = ("ID", "Type", "Title", "Course", "Max score", "Weight %", "Details")
    RECORD_NAME = "Assessment"
    SEARCH_COLUMNS = (0, 2)            # ID and title
    SEARCH_WORDS = "title or ID"
    TYPES = ("Exam", "Coursework")

    def build_form(self):
        self.id_input = self.add_line("Assessment ID", "e.g. EXM005")
        self.type_input = self.add_choice("Type")
        self.type_input.addItems(self.TYPES)
        self.title_input = self.add_line("Title", "e.g. OOP Final Exam")
        self.course_input = self.add_choice("Course")
        self.max_input = self.add_decimal("Max score", 1, 1000, 100)
        self.weight_input = self.add_decimal("Weight (%)", 1, 100, 50)
        # Exam only
        self.duration_input = self.add_whole_number("Duration (minutes)", 1, 600, 120)
        self.venue_input = self.add_line("Venue", "e.g. Hall A")
        # Coursework only
        self.due_input = QDateEdit()
        self.due_input.setCalendarPopup(True)
        self.due_input.setDisplayFormat("yyyy-MM-dd")
        self.due_input.setDate(QDate.currentDate())
        self.due_input.setAccessibleName("Due date")
        self.form.addRow("Due date:", self.due_input)
        self.penalty_input = self.add_decimal("Late penalty (%)", 0, 100, 0)

        self.type_input.currentTextChanged.connect(self.show_type_fields)
        self.show_type_fields(self.type_input.currentText())

    def show_type_fields(self, assessment_type):
        """Show only the fields that belong to an Exam or to Coursework."""
        is_exam = assessment_type == "Exam"
        self.form.setRowVisible(self.duration_input, is_exam)
        self.form.setRowVisible(self.venue_input, is_exam)
        self.form.setRowVisible(self.due_input, not is_exam)
        self.form.setRowVisible(self.penalty_input, not is_exam)

    def reload_choices(self):
        self.course_input.clear()
        for c in self.manager.get_all_courses():
            self.course_input.addItem(f"{c.course_code} - {c.title}", c.course_code)

    def reset_extra_fields(self):
        self.type_input.setCurrentIndex(0)
        if self.course_input.count():
            self.course_input.setCurrentIndex(0)
        self.due_input.setDate(QDate.currentDate())

    def get_rows(self):
        rows = []
        for a in self.manager.get_all_assessments():
            if not self.scope.assessment(a):
                continue
            if isinstance(a, Exam):
                details = f"{a.duration_minutes} min, {a.venue}"
            else:
                details = f"Due {a.due_date}, penalty {a.late_penalty:g}%"
            rows.append((a.assessment_id, a.get_type(), a.title, a.course.course_code,
                         f"{a.max_score:g}", f"{a.weight:g}", details))
        return rows

    def fill_form(self, key):
        a = self.manager.find_assessment(key)
        self.id_input.setText(a.assessment_id)
        self.type_input.setCurrentText(a.get_type())
        self.title_input.setText(a.title)
        self.select_by_data(self.course_input, a.course.course_code)
        self.max_input.setValue(a.max_score)
        self.weight_input.setValue(a.weight)
        if isinstance(a, Exam):
            self.duration_input.setValue(a.duration_minutes)
            self.venue_input.setText(a.venue)
        else:
            d = a.due_date
            self.due_input.setDate(QDate(d.year, d.month, d.day))
            self.penalty_input.setValue(a.late_penalty)

    def add_record(self):
        course = self.manager.find_course(self.course_input.currentData() or "")
        if course is None:
            raise ValueError("Please add a course first, then choose it here.")
        common = (self.id_input.text(), self.title_input.text(), course,
                  self.max_input.value(), self.weight_input.value())
        if self.type_input.currentText() == "Exam":
            assessment = Exam(*common, self.duration_input.value(), self.venue_input.text())
        else:
            assessment = Coursework(*common, self.due_input.date().toPyDate(),
                                    self.penalty_input.value())
        self.manager.add_assessment(assessment)

    def update_record(self, key):
        changes = {"title": self.title_input.text(),
                   "max_score": self.max_input.value(),
                   "weight": self.weight_input.value()}
        if self.type_input.currentText() == "Exam":
            changes["duration_minutes"] = self.duration_input.value()
            changes["venue"] = self.venue_input.text()
        else:
            changes["due_date"] = self.due_input.date().toPyDate()
            changes["late_penalty"] = self.penalty_input.value()
        self.manager.update_assessment(key, **changes)

    def delete_record(self, key):
        self.manager.delete_assessment(key)

    def lock_key_fields(self, locked):
        # ID, type and course can't change after an assessment is created
        self.id_input.setReadOnly(locked)
        self.type_input.setEnabled(not locked)
        self.course_input.setEnabled(not locked)


# RESULTS PAGE

class ResultPage(RecordPage):
    HEADERS = ("ID", "Student ID", "Student", "Assessment", "Score", "Percentage",
               "Weighted score")
    RECORD_NAME = "Result"
    SEARCH_COLUMNS = (0, 1, 2)         # result ID, student ID and student name
    SEARCH_WORDS = "student name or ID"

    def build_form(self):
        self.id_input = self.add_line("Result ID", "e.g. RES011")
        self.student_input = self.add_choice("Student")
        self.assessment_input = self.add_choice("Assessment")
        self.score_input = self.add_decimal("Score", 0, 1000, 0)

    def reload_choices(self):
        self.student_input.clear()
        for s in self.manager.get_all_students():
            self.student_input.addItem(f"{s.full_name} ({s.person_id})", s.person_id)
        self.assessment_input.clear()
        for a in self.manager.get_all_assessments():
            self.assessment_input.addItem(
                f"{a.assessment_id} - {a.title} (out of {a.max_score:g})", a.assessment_id)

    def reset_extra_fields(self):
        for combo in (self.student_input, self.assessment_input):
            if combo.count():
                combo.setCurrentIndex(0)

    def get_rows(self):
        return [(r.result_id, r.student.person_id, r.student.full_name,
                 f"{r.assessment.assessment_id} - {r.assessment.title}",
                 f"{r.raw_score:g} / {r.assessment.max_score:g}",
                 f"{r.percentage:g}%", f"{r.weighted_score:g}")
                for r in self.manager.get_all_results() if self.scope.result(r)]

    def fill_form(self, key):
        r = self.manager.find_result(key)
        self.id_input.setText(r.result_id)
        self.select_by_data(self.student_input, r.student.person_id)
        self.select_by_data(self.assessment_input, r.assessment.assessment_id)
        self.score_input.setValue(r.raw_score)

    def add_record(self):
        student = self.manager.find_student(self.student_input.currentData() or "")
        assessment = self.manager.find_assessment(self.assessment_input.currentData() or "")
        if student is None or assessment is None:
            raise ValueError("Please choose a student and an assessment.")
        self.manager.add_result(Result(self.id_input.text(), student, assessment,
                                       self.score_input.value()))

    def update_record(self, key):
        self.manager.update_result(key, self.score_input.value())

    def delete_record(self, key):
        self.manager.delete_result(key)

    def lock_key_fields(self, locked):
        # Only the score can be changed on an existing result
        self.id_input.setReadOnly(locked)
        self.student_input.setEnabled(not locked)
        self.assessment_input.setEnabled(not locked)


# STUDENT REPORT PAGE (also used as "My Results" for students)

class ReportPage(QWidget):
    """Everything about one student: results, course totals, an average, and a
    printable result slip. Staff pick any student; a student sees only themself."""

    RESULT_HEADERS = ("Assessment", "Course", "Type", "Score", "Percentage", "Weighted")
    COURSE_HEADERS = ("Course", "Lecturer", "Weighted total", "Weight assessed")

    def __init__(self, manager, my_results=False):
        super().__init__()
        self.manager = manager
        self.my_results = my_results         # True: the page belongs to one student
        self.fixed_student_id = None
        self.scope = Scope()

        # ---------- Picker (staff) or name (student) ----------
        self.student_input = QComboBox()
        self.student_input.setAccessibleName("Choose a student by name or ID")
        self.student_input.setToolTip("Pick from the list, or type part of a name or ID")
        self.student_input.setMinimumWidth(360)
        self.student_input.setEditable(True)
        self.student_input.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.student_input.lineEdit().setPlaceholderText("Type a name or ID…")
        self.student_input.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.student_input.completer().setCompletionMode(
            QCompleter.CompletionMode.PopupCompletion)
        self.student_input.currentIndexChanged.connect(self.show_student)
        self.picker_label = make_label("Student (name or ID):", "CardTitle")
        self.student_name = make_label("", "CardTitle")
        self.details_label = make_label("", "CardHint")
        self.details_label.setWordWrap(True)

        buttons = []
        for text, tip, action, style in (
                ("Print slip", "Preview and print this student's result slip (Ctrl+P)",
                 lambda: self.print_slip(False), "PrimaryButton"),
                ("Save as PDF", "Save the result slip as a PDF file",
                 lambda: self.print_slip(True), None),
                ("Export CSV", "Save the report as a CSV file for Excel", self.export_csv, None)):
            button = QPushButton(text)
            if style:
                button.setObjectName(style)
            button.setToolTip(tip)
            button.setAccessibleName(text.split("  ")[-1])
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(action)
            buttons.append(button)

        picker_card = make_card()
        picker = QHBoxLayout(picker_card)
        picker.setContentsMargins(20, 14, 20, 14)
        picker.setSpacing(12)
        picker.addWidget(self.picker_label)
        picker.addWidget(self.student_input)
        picker.addWidget(self.student_name)
        picker.addWidget(self.details_label, 1)
        for button in buttons:
            picker.addWidget(button)
        self.picker_label.setVisible(not my_results)
        self.student_input.setVisible(not my_results)
        self.student_name.setVisible(my_results)

        # ---------- Summary cards ----------
        self.cards = {
            "results": StatCard("clipboard", "Results", ICON_COLOURS[3]),
            "average": StatCard("trend", "Average score", ICON_COLOURS[5]),
            "courses": StatCard("book", "Courses taken", ICON_COLOURS[2]),
            "best": StatCard("star", "Best course", ICON_COLOURS[4]),
        }
        cards_row = QHBoxLayout()
        cards_row.setSpacing(16)
        for card in self.cards.values():
            cards_row.addWidget(card)

        # ---------- Tables ----------
        self.results_table = make_table(self.RESULT_HEADERS)
        self.results_table.setAccessibleName("Student results")
        self.course_table = make_table(self.COURSE_HEADERS)
        self.course_table.setAccessibleName("Course totals")
        tables = QHBoxLayout()
        tables.setSpacing(16)
        for title, hint, table, stretch in (
                ("All results", "Every assessment with a recorded score", self.results_table, 3),
                ("Course totals", "Weighted scores added up for each course",
                 self.course_table, 2)):
            card = make_card()
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 18, 20, 18)
            card_layout.addWidget(make_label(title, "CardTitle"))
            card_layout.addWidget(make_label(hint, "CardHint"))
            card_layout.addWidget(table, 1)
            tables.addWidget(card, stretch)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.addWidget(picker_card)
        layout.addLayout(cards_row)
        layout.addLayout(tables, 1)
        self.refresh()

    def set_scope(self, scope):
        self.scope = scope
        self.refresh()

    def set_student(self, student_id):
        """My Results: always show this one student."""
        self.fixed_student_id = student_id
        self.refresh()

    def refresh(self):
        if self.my_results:
            self.show_student()
            return
        current = self.student_input.currentData()
        self.student_input.blockSignals(True)
        self.student_input.clear()
        for s in self.manager.get_all_students():
            if self.scope.student(s):
                self.student_input.addItem(f"{s.full_name} ({s.person_id})", s.person_id)
        index = self.student_input.findData(current)
        self.student_input.setCurrentIndex(index if index >= 0 else 0)
        self.student_input.blockSignals(False)
        self.show_student()

    def selected_student(self):
        if self.my_results:
            return self.manager.find_student(self.fixed_student_id or "")
        student_id = self.student_input.currentData()
        return self.manager.find_student(student_id) if student_id else None

    def build_rows(self, student):
        """Return (result rows, course rows, average %, best course) for one student."""
        results = [r for r in self.manager.get_results_for_student(student.person_id)
                   if self.scope.result(r)]
        result_rows = [(f"{r.assessment.assessment_id} - {r.assessment.title}",
                        r.assessment.course.course_code, r.assessment.get_type(),
                        f"{r.raw_score:g} / {r.assessment.max_score:g}",
                        f"{r.percentage:g}%", f"{r.weighted_score:g}") for r in results]
        courses = {}                       # course -> total weight assessed
        for r in results:
            course = r.assessment.course
            courses[course] = courses.get(course, 0) + r.assessment.weight
        course_rows, best, best_ratio = [], "–", -1
        for course, weight in courses.items():
            total = sum(r.weighted_score for r in results if r.assessment.course is course)
            lecturer = course.lecturer.full_name if course.lecturer else "Not assigned"
            course_rows.append((f"{course.course_code} - {course.title}", lecturer,
                                f"{total:g}", f"{weight:g}%"))
            if total / weight > best_ratio:
                best, best_ratio = course.course_code, total / weight
        average = sum(r.percentage for r in results) / len(results) if results else None
        return result_rows, course_rows, average, best

    def show_student(self):
        student = self.selected_student()
        if student is None:
            fill_table(self.results_table, [])
            fill_table(self.course_table, [])
            if self.my_results:
                self.student_name.setText("Record not found")
                self.details_label.setText(f"No student record has the ID "
                                           f"{self.fixed_student_id}. Please contact the Admin.")
            else:
                self.details_label.setText("No students to show.")
            for card in self.cards.values():
                card.set_value("–")
            return
        result_rows, course_rows, average, best = self.build_rows(student)
        fill_table(self.results_table, result_rows)
        fill_table(self.course_table, course_rows)
        self.student_name.setText(f"{student.full_name}  ·  {student.person_id}")
        self.details_label.setText(f"{student.programme}  ·  Level {student.level}  ·  "
                                   f"{student.email}")
        self.cards["results"].set_value(len(result_rows))
        self.cards["average"].set_value(f"{average:.1f}%" if average is not None else "–")
        self.cards["courses"].set_value(len(course_rows))
        self.cards["best"].set_value(best)

    def print_slip(self, as_pdf):
        student = self.selected_student()
        window = self.window()
        if student is None or not hasattr(window, "print_slip"):
            return
        result_rows, course_rows, average, _ = self.build_rows(student)
        if not result_rows:
            answer = QMessageBox.question(
                self, "No results yet",
                f"{student.full_name} ({student.person_id}) has no results recorded yet, "
                "so the slip will be empty.\n\nAdd their scores on the Results page first, "
                "or print the empty slip anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        window.print_slip(student, self.RESULT_HEADERS, result_rows, self.COURSE_HEADERS,
                          course_rows, average, as_pdf)

    def export_csv(self):
        student = self.selected_student()
        if student is None:
            return
        result_rows, course_rows, average, best = self.build_rows(student)
        summary = [("Student", student.full_name), ("ID", student.person_id),
                   ("Programme", student.programme), ("Level", student.level),
                   ("Average score", f"{average:.1f}%" if average is not None else "-")]
        path = write_csv(self, f"report_{student.person_id}.csv", [
            ("Student report", ("Field", "Value"), summary),
            ("All results", self.RESULT_HEADERS, result_rows),
            ("Course totals", self.COURSE_HEADERS, course_rows)])
        if path:
            notify(self, f"✓ Report for {student.full_name} saved to {path}")



# ACCOUNTS PAGE (Admin only): create accounts, reset passwords, delete

class DatabasePage(QWidget):
    """Course summary, top students and the history of every result change, read
    straight from PostgreSQL: the view v_course_summary, the function
    fn_student_average() and the results_audit table filled by a trigger.
    (Admin and Staff only.)"""

    SUMMARY_HEADERS = ("Course", "Title", "Lecturer", "Students", "Average %")
    AVERAGE_HEADERS = ("Student", "Average %")
    AUDIT_HEADERS = ("Date and time", "Action", "Result", "Student ID", "Assessment",
                     "Old score", "New score", "Database user")
    ACTIONS = {"INSERT": "Added", "UPDATE": "Changed", "DELETE": "Deleted"}

    def __init__(self, database):
        super().__init__()
        self.database = database
        self.summary_table = make_table(self.SUMMARY_HEADERS)
        self.summary_table.setAccessibleName("Course summary")
        self.average_table = make_table(self.AVERAGE_HEADERS)
        self.average_table.setAccessibleName("Top 10 students by average score")
        self.audit_table = make_table(self.AUDIT_HEADERS)
        self.audit_table.setAccessibleName("Change history of results")
        self.message = make_label("", "EmptyLabel")
        self.message.setWordWrap(True)

        refresh_button = QPushButton("Refresh")
        refresh_button.setToolTip("Read the latest data from the database again")
        refresh_button.setAccessibleName("Refresh")
        refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_button.clicked.connect(self.refresh)

        def card(title, hint, table, extra=None):
            box = make_card()
            box_layout = QVBoxLayout(box)
            box_layout.setContentsMargins(20, 18, 20, 18)
            title_row = QHBoxLayout()
            title_row.addWidget(make_label(title, "CardTitle"))
            title_row.addStretch()
            if extra is not None:
                title_row.addWidget(extra)
            box_layout.addLayout(title_row)
            box_layout.addWidget(make_label(hint, "CardHint"))
            box_layout.addWidget(table, 1)
            return box

        row = QHBoxLayout()
        row.setSpacing(16)
        row.addWidget(card("Course summary",
                           "Lecturer, number of students and average score for each course",
                           self.summary_table), 3)
        row.addWidget(card("Top 10 students", "Highest average score across all results",
                           self.average_table), 2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.addWidget(self.message)
        layout.addLayout(row, 1)
        layout.addWidget(card("Change history",
                              "Every result added, changed or deleted, with the old and new score",
                              self.audit_table, refresh_button), 1)
        self.refresh()

    @staticmethod
    def number(value):
        return "-" if value is None else f"{float(value):g}"

    def refresh(self):
        tables = (self.summary_table, self.average_table, self.audit_table)
        if self.database is None or not self.database.is_connected:
            self.message.setText("Not connected to the database, so there is nothing to show "
                                 "here. Check db_config.ini and restart the app.")
            self.message.setVisible(True)
            for table in tables:
                fill_table(table, [])
            return
        try:
            summary = self.database.load_course_summary()
            averages = self.database.load_student_averages()
            audit = self.database.load_audit_log()
        except DatabaseError as error:
            self.message.setText(f"Could not read from the database: {error}")
            self.message.setVisible(True)
            return
        self.message.setVisible(False)
        fill_table(self.summary_table, [
            (code, title, lecturer, students, self.number(average))
            for code, title, lecturer, students, _results, average in summary])
        fill_table(self.average_table, [
            (f"{name} ({sid})", self.number(average))
            for sid, name, _programme, average in averages])
        fill_table(self.audit_table, [
            (when.strftime("%d %b %Y  %H:%M") if hasattr(when, "strftime") else str(when)[:16],
             self.ACTIONS.get(action, action), result_id, student_id, assessment_id,
             self.number(old), self.number(new), changed_by)
            for when, action, result_id, student_id, assessment_id, old, new, changed_by
            in audit])


class AccountPage(RecordPage):
    """Uses the same form + table layout as the record pages (inheritance)."""

    HEADERS = ("Username", "Full name", "Role", "Linked ID", "Email")
    RECORD_NAME = "Account"
    SEARCH_WORDS = "name or username"

    def build_form(self):
        self.role_input = self.add_choice("Role")
        self.role_input.addItems(User.ROLES)
        self.record_input = self.add_choice("Linked record")
        self.username_input = self.add_line("Username", "e.g. jeneba")
        self.name_input = self.add_line("Full name", "e.g. Exam Office")
        self.email_input = self.add_line("Email", "e.g. name@gmail.com")
        self.password_input = self.add_line("Password", "Starting password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setToolTip("At least 8 characters, with a letter and a number")
        self.role_input.currentTextChanged.connect(self.role_changed)
        self.record_input.currentIndexChanged.connect(self.record_chosen)
        self.role_input.setCurrentText("Student")

    def role_changed(self, role=None):
        self.reload_choices()
        linked = self.role_input.currentText() in User.LINKED_ROLES
        # Students and lecturers get their name from their record
        self.name_input.setReadOnly(linked)

    def reload_choices(self):
        role = self.role_input.currentText()
        self.record_input.blockSignals(True)
        self.record_input.clear()
        if role == "Student":
            self.record_input.addItem("Choose a student…", "")
            for s in self.manager.get_all_students():
                self.record_input.addItem(f"{s.full_name} ({s.person_id})", s.person_id)
        elif role == "Lecturer":
            self.record_input.addItem("Choose a lecturer…", "")
            for l in self.manager.get_all_lecturers():
                self.record_input.addItem(f"{l.full_name} ({l.person_id})", l.person_id)
        else:
            self.record_input.addItem("Not needed for this role", "")
        self.record_input.setEnabled(role in User.LINKED_ROLES and self.selected_key is None)
        self.record_input.blockSignals(False)

    def record_chosen(self, index=None):
        record_id = self.record_input.currentData()
        if not record_id:
            return
        record = (self.manager.find_student(record_id) or
                  self.manager.find_lecturer(record_id))
        if record:
            self.name_input.setText(record.full_name)
            self.email_input.setText(record.email)

    def reset_extra_fields(self):
        self.role_input.setCurrentText("Student")
        self.role_changed()

    def get_rows(self):
        return [(u.username, u.full_name, u.role, u.linked_id or "—", u.email)
                for u in self.auth.all_users()]

    def fill_form(self, key):
        user = self.auth.find_user(key)
        self.role_input.setCurrentText(user.role)
        self.select_by_data(self.record_input, user.linked_id or "")
        self.username_input.setText(user.username)
        self.name_input.setText(user.full_name)
        self.email_input.setText(user.email)
        self.password_input.clear()

    def add_record(self):
        self.auth.create_account(self.get_admin(), self.role_input.currentText(),
                                 self.username_input.text(), self.name_input.text(),
                                 self.email_input.text(), self.password_input.text(),
                                 self.record_input.currentData() or "")

    def update_record(self, key):
        user = self.auth.find_user(key)
        self.auth.update_profile(user, self.name_input.text(), self.email_input.text(),
                                 user.avatar)
        if self.password_input.text():
            self.auth.reset_password(self.get_admin(), key, self.password_input.text())

    def delete_record(self, key):
        self.auth.delete_account(self.get_admin(), key)

    def lock_key_fields(self, locked):
        self.username_input.setReadOnly(locked)
        self.role_input.setEnabled(not locked)
        self.record_input.setEnabled(not locked and
                                     self.role_input.currentText() in User.LINKED_ROLES)
        self.password_input.setPlaceholderText(
            "Type a new password to reset it" if locked else "Starting password")


# SETTINGS PAGE: profile, password, appearance, institution, about

class SettingsPage(QWidget):
    INSTITUTION_FIELDS = (
        ("school_name", "School name"),
        ("app_name", "App name (shown in the sidebar)"),
        ("faculty", "Faculty"),
        ("academic_year", "Academic year"),
        ("semester", "Semester"),
        ("slip_note", "Note printed at the bottom of result slips"),
    )

    def __init__(self, auth, app_settings, app):
        super().__init__()
        self.auth = auth
        self.app_settings = app_settings
        self.app = app                       # the main window (theme, current user, ...)
        self.pending_avatar = None           # None = unchanged, b"" = remove, bytes = new
        self.pending_logo = None

        left, right = QVBoxLayout(), QVBoxLayout()
        for column in (left, right):
            column.setSpacing(16)

        # ---------- My profile ----------
        card, box = self.make_section("My profile", "Your photo, name and email")
        photo_row = QHBoxLayout()
        photo_row.setSpacing(16)
        self.avatar_preview = make_label("", "Avatar")
        self.avatar_preview.setFixedSize(96, 96)
        self.avatar_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.avatar_preview.setStyleSheet("border-radius: 48px; font-size: 26pt;")
        photo_buttons = QVBoxLayout()
        upload = self.make_button("Upload photo", self.upload_avatar, "PrimaryButton")
        remove = self.make_button("Remove photo", self.remove_avatar)
        self.account_info = make_label("", "CardHint")
        self.account_info.setWordWrap(True)
        photo_buttons.addWidget(upload)
        photo_buttons.addWidget(remove)
        photo_buttons.addWidget(self.account_info)
        photo_row.addWidget(self.avatar_preview)
        photo_row.addLayout(photo_buttons, 1)
        box.addLayout(photo_row)
        self.name_input = self.add_field(box, "Full name")
        self.email_input = self.add_field(box, "Email")
        self.profile_status = self.make_status()
        box.addWidget(self.profile_status)
        box.addWidget(self.make_button("Save profile", self.save_profile, "PrimaryButton"))
        left.addWidget(card)

        # ---------- Password ----------
        card, box = self.make_section("Change password",
                                      "Use at least 8 characters with a letter and a number")
        self.current_password = self.add_field(box, "Current password", password=True)
        self.new_password = self.add_field(box, "New password", password=True)
        self.confirm_password = self.add_field(box, "Confirm new password", password=True)
        self.rule_labels = [make_label("", "RuleBad") for _ in range(3)]
        for rule in self.rule_labels:
            box.addWidget(rule)
        self.new_password.textChanged.connect(self.update_rules)
        self.password_status = self.make_status()
        box.addWidget(self.password_status)
        box.addWidget(self.make_button("Change password", self.save_password, "PrimaryButton"))
        left.addWidget(card)
        left.addStretch()

        # ---------- Appearance ----------
        card, box = self.make_section("Appearance", "Saved on this computer")
        self.theme_input = self.add_choice(box, "Theme", ("Dark", "Light"))
        self.accent_input = QComboBox()
        for name, colours in ACCENTS.items():
            swatch = QPixmap(16, 16)
            swatch.fill(QColor(colours["accent"]))
            self.accent_input.addItem(QIcon(swatch), name)
        self.accent_input.setAccessibleName("Accent colour")
        box.addWidget(make_label("Accent colour", "FieldLabel"))
        box.addWidget(self.accent_input)
        self.text_input = self.add_choice(box, "Text size", ("Normal", "Larger"))
        for combo in (self.theme_input, self.accent_input, self.text_input):
            combo.currentIndexChanged.connect(self.appearance_changed)
        right.addWidget(card)

        # ---------- Institution (Admin only) ----------
        self.institution_card, box = self.make_section(
            "Institution", "Shown to everyone and printed on result slips (Admin only)")
        logo_row = QHBoxLayout()
        logo_row.setSpacing(16)
        self.logo_preview = make_label("", "LogoLabel")
        self.logo_preview.setFixedSize(150, 100)
        self.logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_preview.setStyleSheet("font-size: 40pt;")
        logo_buttons = QVBoxLayout()
        logo_buttons.addWidget(self.make_button("Upload logo", self.upload_logo,
                                                "PrimaryButton"))
        logo_buttons.addWidget(self.make_button("Use Limkokwing logo", self.remove_logo))
        logo_row.addWidget(self.logo_preview)
        logo_row.addLayout(logo_buttons, 1)
        box.addLayout(logo_row)
        self.institution_inputs = {key: self.add_field(box, label)
                                   for key, label in SettingsPage.INSTITUTION_FIELDS}
        self.institution_status = self.make_status()
        box.addWidget(self.institution_status)
        box.addWidget(self.make_button("Save institution settings", self.save_institution,
                                       "PrimaryButton"))
        right.addWidget(self.institution_card)

        # ---------- About ----------
        card, box = self.make_section("About", f"Version {APP_VERSION}")
        about = make_label(
            "Digital Exam & Results Management System — group project for PROG211 "
            "Object-Oriented Programming 1 and DCOMP114 Database Systems.\n\n"
            "Built with Python, PyQt6 and PostgreSQL. "
            "Open source under the MIT License. Supports UN Sustainable Development "
            "Goal 4: Quality Education.\n\nGroup: Alusine Fofanah, Ibrahim Kabba "
            "Sumah, Jeneba Fambuleh, Khadijah Azizer Bangura, Isata Momoh, Alfred Ndanema.",
            "AboutText")
        about.setWordWrap(True)
        box.addWidget(about)
        right.addWidget(card)
        right.addStretch()

        content = QWidget()
        columns = QHBoxLayout(content)
        columns.setContentsMargins(0, 0, 8, 0)
        columns.setSpacing(16)
        columns.addLayout(left, 1)
        columns.addLayout(right, 1)
        scroll = QScrollArea()
        scroll.setObjectName("SettingsScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.update_rules()

    # ---------- Building blocks ----------
    @staticmethod
    def make_section(title, hint):
        card = make_card()
        box = QVBoxLayout(card)
        box.setContentsMargins(22, 20, 22, 20)
        box.setSpacing(8)
        box.addWidget(make_label(title, "CardTitle"))
        hint_label = make_label(hint, "CardHint")
        hint_label.setWordWrap(True)
        box.addWidget(hint_label)
        box.addSpacing(4)
        return card, box

    @staticmethod
    def add_field(box, label, password=False):
        box.addWidget(make_label(label, "FieldLabel"))
        field = QLineEdit()
        field.setAccessibleName(label)
        if password:
            field.setEchoMode(QLineEdit.EchoMode.Password)
        box.addWidget(field)
        return field

    @staticmethod
    def add_choice(box, label, options):
        box.addWidget(make_label(label, "FieldLabel"))
        combo = QComboBox()
        combo.addItems(options)
        combo.setAccessibleName(label)
        box.addWidget(combo)
        return combo

    @staticmethod
    def make_button(text, action, style=None):
        button = QPushButton(text)
        if style:
            button.setObjectName(style)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setAccessibleName(text.split("  ")[-1])
        button.clicked.connect(action)
        return button

    @staticmethod
    def make_status():
        label = make_label("", "SuccessLabel")
        label.setWordWrap(True)
        label.setVisible(False)
        return label

    @staticmethod
    def set_status(label, message, ok=True):
        label.setText(message)
        restyle(label, "SuccessLabel" if ok else "ErrorLabel")
        label.setVisible(bool(message))

    # ---------- Loading the current values ----------
    def load(self):
        user = self.app.current_user
        if user is None:
            return
        self.pending_avatar = None
        self.pending_logo = None
        show_avatar(self.avatar_preview, user, 96)
        linked = f" · linked to {user.linked_id}" if user.linked_id else ""
        self.account_info.setText(f"{user.role} account · @{user.username}{linked}")
        self.name_input.setText(user.full_name)
        self.email_input.setText(user.email)
        for field in (self.current_password, self.new_password, self.confirm_password):
            field.clear()
        for label in (self.profile_status, self.password_status, self.institution_status):
            label.setVisible(False)
        for combo, value in ((self.theme_input, "Dark" if self.app.dark_mode else "Light"),
                             (self.accent_input, self.app.accent),
                             (self.text_input, "Larger" if self.app.large_text else "Normal")):
            combo.blockSignals(True)
            combo.setCurrentText(value)
            combo.blockSignals(False)
        self.institution_card.setVisible(user.is_admin)
        for key, field in self.institution_inputs.items():
            field.setText(self.app_settings.get(key))
        show_logo(self.logo_preview, self.app_settings.logo, 150, 100)

    def refresh(self):
        pass        # nothing here depends on the student/result records

    # ---------- Profile ----------
    def upload_avatar(self):
        path = choose_picture(self, "Choose a profile photo")
        if not path:
            return
        try:
            self.pending_avatar = picture_file_to_png(path, 256)
        except ValueError as error:
            self.set_status(self.profile_status, str(error), ok=False)
            return
        self.avatar_preview.setText("")
        self.avatar_preview.setPixmap(round_pixmap(self.pending_avatar, 96))
        self.set_status(self.profile_status, "Photo ready. Click Save profile to keep it.")

    def remove_avatar(self):
        self.pending_avatar = b""
        self.avatar_preview.setPixmap(QPixmap())
        self.avatar_preview.setText(self.app.current_user.initials)
        self.set_status(self.profile_status, "Photo removed. Click Save profile to confirm.")

    def save_profile(self):
        user = self.app.current_user
        avatar = user.avatar if self.pending_avatar is None else (self.pending_avatar or None)
        try:
            self.auth.update_profile(user, self.name_input.text(), self.email_input.text(),
                                     avatar)
        except (ValueError, DatabaseError) as error:
            self.set_status(self.profile_status, str(error), ok=False)
            return
        self.pending_avatar = None
        self.set_status(self.profile_status, "✓ Your profile has been saved.")
        self.app.refresh_identity()

    # ---------- Password ----------
    def update_rules(self, text=""):
        for label, (rule, passed) in zip(self.rule_labels,
                                         User.password_rules(self.new_password.text())):
            label.setText(("✓  " if passed else "○  ") + rule)
            restyle(label, "RuleOk" if passed else "RuleBad")

    def save_password(self):
        try:
            self.auth.change_password(self.app.current_user, self.current_password.text(),
                                      self.new_password.text(), self.confirm_password.text())
        except (ValueError, DatabaseError) as error:
            self.set_status(self.password_status, str(error), ok=False)
            return
        for field in (self.current_password, self.new_password, self.confirm_password):
            field.clear()
        self.set_status(self.password_status, "✓ Your password has been changed.")

    # ---------- Appearance ----------
    def appearance_changed(self, index=None):
        self.app.set_appearance(self.theme_input.currentText() == "Dark",
                                self.accent_input.currentText(),
                                self.text_input.currentText() == "Larger")

    # ---------- Institution ----------
    def upload_logo(self):
        path = choose_picture(self, "Choose the school or app logo")
        if not path:
            return
        try:
            self.pending_logo = picture_file_to_png(path, 512)
        except ValueError as error:
            self.set_status(self.institution_status, str(error), ok=False)
            return
        show_logo(self.logo_preview, self.pending_logo, 150, 100)
        self.set_status(self.institution_status,
                        "Logo ready. Click Save institution settings to use it.")

    def remove_logo(self):
        self.pending_logo = b""
        show_logo(self.logo_preview, AppSettings.default_logo(), 150, 100)
        self.set_status(self.institution_status,
                        "The Limkokwing logo will be used. Click Save institution settings "
                        "to confirm.")

    def save_institution(self):
        try:
            self.app_settings.update({key: field.text()
                                      for key, field in self.institution_inputs.items()})
            if self.pending_logo is not None:
                self.app_settings.logo = self.pending_logo or None
        except (ValueError, DatabaseError) as error:
            self.set_status(self.institution_status, str(error), ok=False)
            return
        self.pending_logo = None
        self.set_status(self.institution_status, "✓ Institution settings saved for everyone.")
        self.app.refresh_identity()


# LOG IN / SIGN UP SCREEN

def line_icon(kind, color, size=20):
    """The small icons inside the log in boxes (person, lock, eye)."""
    return make_icon("user" if kind == "person" else kind, color, size=size)


class AuthScreen(QWidget):
    """The first screen: the logo, then a log in or sign up form in the middle
    of a dark blue background with soft circles."""

    ADMIN_CHOICE = "Administrator (first account)"
    ORANGE = "#f97316"

    # Colours for the dark and the light look of this screen
    LOOKS = {
        True: {"top": "#0a1033", "bottom": "#121c52", "ring": (59, 91, 219, 150),
               "title": "#ffffff", "muted": "#94a3b8", "text": "#e2e8f0",
               "field": "rgba(255, 255, 255, 16)", "border": "#2c3b7a",
               "toggle": "rgba(255, 255, 255, 26)", "error": "#fca5a5",
               "icon": "#94a3b8", "glow": (255, 255, 255, 150)},
        False: {"top": "#eef2ff", "bottom": "#dbe4ff", "ring": (79, 70, 229, 90),
                "title": "#1e1b4b", "muted": "#475569", "text": "#1e293b",
                "field": "#ffffff", "border": "#c7d2fe",
                "toggle": "rgba(30, 27, 75, 20)", "error": "#b91c1c",
                "icon": "#64748b", "glow": (30, 27, 75, 70)},
    }

    def __init__(self, auth, app_settings, on_login):
        super().__init__()
        self.auth = auth
        self.app_settings = app_settings
        self.on_login = on_login            # called with the User who logged in
        self.field_labels = {}
        self.memory = QSettings("PROG211", "ExamResultsSystem")   # "Remember me" and the look
        self.dark = self.memory.value("login_dark", True, type=bool)

        # Light / dark switch in the top-right corner
        self.theme_button = QPushButton()
        self.theme_button.setObjectName("AuthToggle")
        self.theme_button.setFixedSize(42, 42)
        self.theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.setAccessibleName("Switch between dark and light mode")
        self.theme_button.setToolTip("Switch between dark and light mode")
        self.theme_button.clicked.connect(self.toggle_look)
        top_row = QHBoxLayout()
        top_row.addStretch()
        top_row.addWidget(self.theme_button)

        # The logo with a soft glow
        self.hero_logo = make_label("", "LogoLabel")
        self.hero_logo.setFixedSize(190, 126)
        self.hero_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hero_logo.setStyleSheet("font-size: 40pt;")
        self.glow = QGraphicsDropShadowEffect(self.hero_logo)
        self.glow.setBlurRadius(60)
        self.glow.setOffset(0, 0)
        self.hero_logo.setGraphicsEffect(self.glow)
        self.hero_brand = make_label("", "AuthBrand")
        self.hero_brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        AuthScreen.space_letters(self.hero_brand, 4)

        # The two forms (log in and sign up)
        self.forms = QStackedWidget()
        self.forms.setObjectName("AuthForms")
        self.forms.addWidget(self.build_login_form())
        self.forms.addWidget(self.build_signup_form())

        column = QWidget()
        column.setObjectName("AuthColumn")
        column.setFixedWidth(420)
        column_layout = QVBoxLayout(column)
        column_layout.setContentsMargins(0, 0, 0, 0)
        column_layout.setSpacing(6)
        column_layout.addWidget(self.hero_logo, 0, Qt.AlignmentFlag.AlignHCenter)
        column_layout.addSpacing(14)
        column_layout.addWidget(self.hero_brand)
        column_layout.addWidget(self.forms)
        if auth.is_offline:
            offline = make_label("⚠  Offline: the database is not connected, so new accounts "
                                 "only last until the app is closed.", "AuthError")
            offline.setWordWrap(True)
            column_layout.addWidget(offline)
        self.hero_school = make_label("", "AuthFooter")
        self.hero_school.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hero_school.setWordWrap(True)

        # Scrolls only if the window is too short (the sign up form is longer)
        centre = QWidget()
        centre.setObjectName("AuthCentre")
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(20, 10, 20, 20)
        centre_layout.addStretch()
        centre_layout.addWidget(column, 0, Qt.AlignmentFlag.AlignHCenter)
        centre_layout.addStretch()
        centre_layout.addWidget(self.hero_school)
        scroll = QScrollArea()
        scroll.setObjectName("AuthScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(centre)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 24, 0)
        layout.setSpacing(0)
        layout.addLayout(top_row)
        layout.addWidget(scroll, 1)
        self.apply_look(self.dark)
        self.refresh_identity()
        self.reset()

    @staticmethod
    def space_letters(label, pixels):
        """Spread the letters of a small heading apart (EXAM RESULTS)."""
        font = label.font()
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, pixels)
        label.setFont(font)

    def refresh_identity(self):
        show_logo(self.hero_logo, self.app_settings.logo, 190, 126)
        self.hero_brand.setText(self.app_settings.app_name.upper())
        self.hero_school.setText(self.app_settings.school_name)

    # ---------- The look of this screen ----------
    def paintEvent(self, event):
        """Paint the background: a dark blue (or light) fade with soft rings."""
        look = AuthScreen.LOOKS[self.dark]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height()
        fade = QLinearGradient(0, 0, 0, height)
        fade.setColorAt(0, QColor(look["top"]))
        fade.setColorAt(1, QColor(look["bottom"]))
        painter.fillRect(self.rect(), QBrush(fade))
        pen = QPen(QColor(*look["ring"]))
        pen.setWidthF(2.5)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for x, y, radius in ((60, 70, 230), (width - 30, height - 120, 210),
                             (120, height + 10, 140), (width - 150, 40, 60)):
            painter.drawEllipse(QPointF(x, y), radius, radius)
        painter.end()

    def apply_look(self, dark):
        self.dark = dark
        look = AuthScreen.LOOKS[dark]
        self.glow.setColor(QColor(*look["glow"]))
        self.theme_button.setIcon(make_icon("sun" if dark else "moon", look["title"]))
        self.theme_button.setIconSize(QSize(20, 20))
        orange = AuthScreen.ORANGE
        self.setStyleSheet(f"""
            QScrollArea#AuthScroll, QWidget#AuthCentre, QWidget#AuthColumn,
            QStackedWidget#AuthForms, QStackedWidget#AuthForms > QWidget {{
                background: transparent; }}
            QLabel {{ background: transparent; color: {look['text']}; }}
            QLabel#AuthBrand {{ color: {orange}; font-size: 9pt; font-weight: 800; }}
            QLabel#AuthTitle {{ color: {look['title']}; font-size: 24pt; font-weight: 800; }}
            QLabel#AuthSubtitle {{ color: {look['muted']}; font-size: 9pt; }}
            QLabel#FieldLabel {{ color: {look['muted']}; font-weight: 600; }}
            QLabel#CardHint {{ color: {look['muted']}; }}
            QLabel#AuthFooter {{ color: {look['muted']}; font-size: 9pt; }}
            QLabel#ErrorLabel, QLabel#AuthError {{ color: {look['error']};
                background: transparent; border: none; }}
            QLabel#RuleOk {{ color: #22c55e; }}
            QLabel#RuleBad {{ color: {look['muted']}; }}
            QLineEdit, QComboBox {{ background: {look['field']}; color: {look['title']};
                border: 1px solid {look['border']}; border-radius: 12px;
                padding: 10px 12px; min-height: 22px; }}
            QLineEdit:focus, QComboBox:focus {{ border: 1px solid {orange}; }}
            QComboBox::drop-down {{ border: none; width: 30px; }}
            QComboBox QAbstractItemView {{ background: {look['bottom']};
                color: {look['title']}; selection-background-color: {orange}; }}
            QCheckBox {{ color: {look['text']}; background: transparent; spacing: 8px; }}
            QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px;
                border: 1px solid {look['border']}; background: {look['field']}; }}
            QCheckBox::indicator:checked {{ background: {orange};
                border: 1px solid {orange}; }}
            QPushButton#AuthLink {{ background: transparent; border: none; padding: 2px;
                color: {orange}; font-weight: 700; }}
            QPushButton#AuthLink:hover {{ text-decoration: underline; }}
            QPushButton#AuthLink:focus {{ border-bottom: 2px solid {orange}; }}
            QPushButton#AuthPrimary {{ color: #ffffff; font-size: 11pt; font-weight: 800;
                border: none; border-radius: 12px; min-height: 46px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                            stop:0 #fb923c, stop:1 #ea580c); }}
            QPushButton#AuthPrimary:hover {{ background: {orange}; }}
            QPushButton#AuthPrimary:focus {{ border: 2px solid {look['title']}; }}
            QPushButton#AuthToggle {{ background: {look['toggle']}; color: {look['title']};
                border: none; border-radius: 21px; font-size: 14pt; }}
        """)
        icon = look["icon"]
        self.login_user_icon.setIcon(line_icon("person", icon))
        self.login_lock_icon.setIcon(line_icon("lock", icon))
        self.login_show.setIcon(line_icon("eye_off" if self.login_show.isChecked() else "eye",
                                          icon))
        self.update()                     # repaint the background

    def toggle_look(self):
        """Switch this screen between dark and light. It is remembered on this
        computer; the rest of the app keeps the theme chosen in Settings."""
        self.memory.setValue("login_dark", not self.dark)
        self.apply_look(not self.dark)

    def forgot_password(self):
        QMessageBox.information(
            self, "Forgot your password?",
            "For your security, passwords can only be reset by the Admin.\n\n"
            "Ask the exam office (Admin) to open Accounts, choose your account and "
            "click \"Reset password\". Then log in with the new password and change it "
            "in Settings.")

    # ---------- Building the forms ----------
    def add_field(self, layout, label, placeholder, password=False):
        label_widget = make_label(label, "FieldLabel")
        layout.addWidget(label_widget)
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        field.setAccessibleName(label)
        field.setMinimumHeight(38)
        if password:
            field.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(field)
        self.field_labels[field] = label_widget
        return field

    def set_field_visible(self, field, visible):
        field.setVisible(visible)
        self.field_labels[field].setVisible(visible)

    def make_switch_row(self, question, link_text, action):
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(make_label(question, "CardHint"))
        link = QPushButton(link_text)
        link.setObjectName("AuthLink")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
        link.clicked.connect(action)
        row.addWidget(link)
        row.addStretch()
        return row

    def make_error_label(self):
        label = make_label("", "ErrorLabel")
        label.setWordWrap(True)
        label.setVisible(False)
        return label

    def build_login_form(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        title = make_label("Welcome Back", "AuthTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        subtitle = make_label("SIGN IN TO CONTINUE", "AuthSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        AuthScreen.space_letters(subtitle, 3)
        layout.addWidget(subtitle)
        layout.addSpacing(16)

        self.login_user = QLineEdit()
        self.login_user.setPlaceholderText("Username or email")
        self.login_user.setAccessibleName("Username or email")
        self.login_user_icon = self.login_user.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        layout.addWidget(self.login_user)

        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("Password")
        self.login_password.setAccessibleName("Password")
        self.login_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_lock_icon = self.login_password.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        # The eye at the end shows or hides the password
        self.login_show = self.login_password.addAction(
            QIcon(), QLineEdit.ActionPosition.TrailingPosition)
        self.login_show.setCheckable(True)
        self.login_show.setToolTip("Show or hide the password")
        self.login_show.toggled.connect(self.eye_toggled)
        layout.addWidget(self.login_password)

        options = QHBoxLayout()
        self.remember = QCheckBox("Remember me")
        self.remember.setAccessibleName("Remember my username on this computer")
        options.addWidget(self.remember)
        options.addStretch()
        forgot = QPushButton("Forgot Password?")
        forgot.setObjectName("AuthLink")
        forgot.setCursor(Qt.CursorShape.PointingHandCursor)
        forgot.clicked.connect(self.forgot_password)
        options.addWidget(forgot)
        layout.addLayout(options)

        self.login_error = self.make_error_label()
        layout.addWidget(self.login_error)
        layout.addSpacing(6)
        self.login_button = QPushButton("Log in")
        self.login_button.setObjectName("AuthPrimary")
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.clicked.connect(self.do_login)
        layout.addWidget(self.login_button)
        layout.addSpacing(6)
        layout.addLayout(self.make_switch_row("New here?", "Create an account",
                                              lambda: self.switch_to(1)))
        self.login_user.returnPressed.connect(self.do_login)
        self.login_password.returnPressed.connect(self.do_login)
        return page

    def eye_toggled(self, shown):
        self.show_password(shown, self.login_password)
        self.login_show.setIcon(line_icon("eye_off" if shown else "eye",
                                          AuthScreen.LOOKS[self.dark]["icon"]))

    def build_signup_form(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        title = make_label("Create Account", "AuthTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        self.signup_hint = make_label("", "CardHint")
        self.signup_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.signup_hint.setWordWrap(True)
        layout.addWidget(self.signup_hint)
        layout.addSpacing(6)
        layout.addWidget(make_label("I am a", "FieldLabel"))
        self.signup_type = QComboBox()
        self.signup_type.setAccessibleName("Account type")
        self.signup_type.currentTextChanged.connect(self.type_changed)
        layout.addWidget(self.signup_type)
        self.signup_record = self.add_field(layout, "Campus ID", "e.g. 905005535")
        self.signup_name = self.add_field(layout, "Full name", "e.g. Alusine Fofanah")
        self.signup_user = self.add_field(layout, "Choose a username",
                                          "3–30 letters, numbers, _ or .")
        self.signup_email = self.add_field(layout, "Email", "The email the school has for you")
        self.signup_password = self.add_field(layout, "Password", "Create a password",
                                              password=True)
        self.signup_confirm = self.add_field(layout, "Confirm password", "Type it again",
                                             password=True)
        self.rule_labels = []
        for _ in range(3):
            rule = make_label("", "RuleBad")
            layout.addWidget(rule)
            self.rule_labels.append(rule)
        self.signup_password.textChanged.connect(self.update_rules)
        self.signup_show = QCheckBox("Show passwords")
        self.signup_show.toggled.connect(lambda shown: self.show_password(
            shown, self.signup_password, self.signup_confirm))
        layout.addWidget(self.signup_show)
        self.signup_error = self.make_error_label()
        layout.addWidget(self.signup_error)
        layout.addSpacing(4)
        self.signup_button = QPushButton("Create account")
        self.signup_button.setObjectName("AuthPrimary")
        self.signup_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.signup_button.clicked.connect(self.do_signup)
        layout.addWidget(self.signup_button)
        layout.addSpacing(4)
        layout.addLayout(self.make_switch_row("Already have an account?", "Log in",
                                              lambda: self.switch_to(0)))
        self.signup_confirm.returnPressed.connect(self.do_signup)
        return page

    # ---------- Behaviour ----------
    @staticmethod
    def show_password(shown, *fields):
        mode = QLineEdit.EchoMode.Normal if shown else QLineEdit.EchoMode.Password
        for field in fields:
            field.setEchoMode(mode)

    def update_rules(self, password=""):
        for label, (rule, passed) in zip(self.rule_labels,
                                         User.password_rules(self.signup_password.text())):
            label.setText(("✓  " if passed else "○  ") + rule)
            restyle(label, "RuleOk" if passed else "RuleBad")

    def account_type(self):
        text = self.signup_type.currentText()
        return "Admin" if text == AuthScreen.ADMIN_CHOICE else text

    def type_changed(self, text=""):
        kind = self.account_type()
        is_admin = kind == "Admin"
        self.set_field_visible(self.signup_record, not is_admin)
        self.set_field_visible(self.signup_name, is_admin)
        self.field_labels[self.signup_record].setText(
            "Staff ID" if kind == "Lecturer" else "Campus ID")
        self.signup_record.setPlaceholderText("e.g. LEC002" if kind == "Lecturer"
                                              else "e.g. 905005535")
        if is_admin:
            self.signup_hint.setText("You are creating the first account, so it will be the "
                                     "Admin. The Admin can then create staff accounts.")
        else:
            label = "staff ID" if kind == "Lecturer" else "campus ID"
            self.signup_hint.setText(f"Enter your {label} and the email the school has for "
                                     "you. They must match our records.")

    def switch_to(self, index):
        self.forms.setCurrentIndex(index)
        # Let the card shrink or grow to fit the form that is showing
        for i in range(self.forms.count()):
            policy = QSizePolicy.Policy.Preferred if i == index else QSizePolicy.Policy.Ignored
            self.forms.widget(i).setSizePolicy(policy, policy)
        self.fit_form()
        QTimer.singleShot(0, self.fit_form)      # again once the styles are applied
        self.show_error(self.login_error, "")
        self.show_error(self.signup_error, "")
        if index == 0:
            (self.login_password if self.login_user.text() else self.login_user).setFocus()
        else:
            self.type_changed()
            self.signup_record.setFocus()

    def fit_form(self):
        """Make the form area exactly as tall as the form showing, so nothing is
        squeezed or overlaps (the sign up form is much longer than log in)."""
        page = self.forms.currentWidget()
        if page is not None:
            self.forms.setFixedHeight(page.sizeHint().height())

    def show_error(self, label, message):
        label.setText(message)
        label.setVisible(bool(message))
        self.fit_form()

    def reset(self):
        """Empty every box; show sign up if there are no accounts yet, else log in."""
        for field in (self.login_user, self.login_password, self.signup_record,
                      self.signup_name, self.signup_user, self.signup_email,
                      self.signup_password, self.signup_confirm):
            field.clear()
        self.login_show.setChecked(False)
        self.signup_show.setChecked(False)
        remembered = self.memory.value("remember_user", "") or ""
        self.login_user.setText(str(remembered))
        self.remember.setChecked(bool(remembered))
        self.update_rules()
        try:
            has_users = self.auth.has_users()
        except DatabaseError:
            has_users = True
        self.signup_type.blockSignals(True)
        self.signup_type.clear()
        self.signup_type.addItems(("Student", "Lecturer"))
        if not has_users:
            self.signup_type.addItem(AuthScreen.ADMIN_CHOICE)
            self.signup_type.setCurrentText(AuthScreen.ADMIN_CHOICE)
        self.signup_type.blockSignals(False)
        self.switch_to(0 if has_users else 1)

    def do_login(self):
        try:
            user = self.auth.log_in(self.login_user.text(), self.login_password.text())
        except (ValueError, DatabaseError) as error:
            self.show_error(self.login_error, str(error))
            self.login_password.clear()
            self.login_password.setFocus()
            return
        # "Remember me" keeps only the username on this computer, never the password
        self.memory.setValue("remember_user",
                             self.login_user.text().strip() if self.remember.isChecked() else "")
        self.on_login(user)

    def do_signup(self):
        try:
            user = self.auth.sign_up(self.account_type(), self.signup_user.text(),
                                     self.signup_email.text(), self.signup_password.text(),
                                     self.signup_confirm.text(),
                                     full_name=self.signup_name.text(),
                                     record_id=self.signup_record.text())
        except (ValueError, DatabaseError) as error:
            self.show_error(self.signup_error, str(error))
            return
        self.on_login(user, new_account=True)


# POP-UP NOTIFICATION (toast)

class Toast(QFrame):
    """A small message that appears in the bottom-right corner for a few
    seconds ("Student added"), then fades away."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.icon = QLabel()
        self.icon.setFixedSize(22, 22)
        self.text = make_label("", "ToastText")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 20, 12)
        layout.setSpacing(10)
        layout.addWidget(self.icon)
        layout.addWidget(self.text)
        self.opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity)
        self.fade = QPropertyAnimation(self.opacity, b"opacity", self)
        self.fade.setDuration(450)
        self.fade.finished.connect(self.fade_finished)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.fade_out)
        self.hide()

    def show_message(self, text, colour):
        self.icon.setPixmap(icon_pixmap("check_circle", colour, 22))
        self.text.setText(text)
        self.setAccessibleName(text)
        self.adjustSize()
        self.place()
        self.fade.stop()
        self.opacity.setOpacity(1.0)
        self.show()
        self.raise_()
        self.timer.start(3500)

    def place(self):
        """Bottom-right corner of the window, just above the status bar."""
        parent = self.parentWidget()
        if parent is not None:
            self.move(parent.width() - self.width() - 28, parent.height() - self.height() - 52)

    def fade_out(self):
        self.fade.setStartValue(1.0)
        self.fade.setEndValue(0.0)
        self.fade.start()

    def fade_finished(self):
        if self.opacity.opacity() < 0.05:
            self.hide()


# SPLASH SCREEN (shown while the app starts)

class Splash(QSplashScreen):
    """The logo, the app name and a progress bar, shown while the app connects
    to the database and loads the records."""

    WIDTH, HEIGHT = 560, 320

    def __init__(self):
        # Frameless, but NOT "always on top", so an error message box during
        # start-up can still appear in front of it
        super().__init__(QPixmap(), Qt.WindowType.FramelessWindowHint)
        self.step("Starting…", 0.05)

    def step(self, text, fraction):
        pixmap = QPixmap(self.WIDTH, self.HEIGHT)
        pixmap.fill(QColor("#0d1538"))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # soft rings, like the log in screen
        painter.setPen(QPen(QColor(59, 91, 219, 120), 2))
        painter.drawEllipse(QPointF(30, 20), 120, 120)
        painter.drawEllipse(QPointF(self.WIDTH - 10, self.HEIGHT - 30), 110, 110)
        # the logo
        logo = AppSettings.default_logo()
        if logo:
            image = pixmap_from_png(logo).scaled(
                170, 112, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
            painter.drawPixmap((self.WIDTH - image.width()) // 2, 34, image)
        # the name
        font = QFont()
        font.setPointSize(17)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#ffffff"))
        painter.drawText(QRectF(0, 160, self.WIDTH, 34), Qt.AlignmentFlag.AlignCenter,
                         "Digital Exam & Results")
        font.setPointSize(9)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(0, 194, self.WIDTH, 22), Qt.AlignmentFlag.AlignCenter,
                         "Management System")
        # the progress bar
        bar_x, bar_y, bar_width = 80, 252, self.WIDTH - 160
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 30))
        painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_width, 6), 3, 3)
        painter.setBrush(QColor("#f97316"))
        painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_width * max(0.02, fraction), 6), 3, 3)
        painter.setPen(QColor("#94a3b8"))
        painter.drawText(QRectF(0, 266, self.WIDTH, 22), Qt.AlignmentFlag.AlignCenter, text)
        painter.drawText(QRectF(0, self.HEIGHT - 26, self.WIDTH - 16, 20),
                         Qt.AlignmentFlag.AlignRight, f"Version {APP_VERSION}")
        painter.end()
        self.setPixmap(pixmap)
        QApplication.processEvents()          # draw it now, before the next step


# MAIN WINDOW

class MainWindow(QMainWindow):
    STAFF = ("Admin", "Staff")
    VIEWERS = ("Admin", "Staff", "Lecturer")
    # (key, icon name, menu name, subtitle, roles that can open it)
    PAGES = (
        ("dashboard", "dashboard", "Dashboard", "An overview of students, assessments and results",
         VIEWERS),
        ("students", "students", "Students", "Register, edit and remove students", VIEWERS),
        ("lecturers", "user", "Lecturers", "Manage the teaching staff", STAFF),
        ("courses", "book", "Courses", "Courses and the lecturers who teach them", VIEWERS),
        ("assessments", "clipboard", "Assessments", "Exams and coursework for each course", VIEWERS),
        ("results", "chart", "Results",
         "Record scores; percentages and weighted scores are calculated", VIEWERS),
        ("report", "report", "Student Report",
         "All results and course totals for one student, ready to print", VIEWERS),
        ("myresults", "file_check", "My Results",
         "Your results, course totals and printable result slip", ("Student",)),
        ("database", "database", "Database",
         "Course summary, top students and the history of every result change", STAFF),
        ("accounts", "shield", "Accounts", "Create accounts, reset passwords and remove users",
         ("Admin",)),
        ("settings", "sliders", "Settings", "Your profile, password, appearance and school details",
         User.ROLES),
    )

    def __init__(self, progress=None):
        super().__init__()
        self.progress = progress or (lambda text, fraction: None)   # the splash screen
        self.resize(1280, 760)
        self.setMinimumSize(1080, 640)

        # Remember the look between runs (on this computer)
        self.settings = QSettings("PROG211", "ExamResultsSystem")
        self.dark_mode = self.settings.value("dark_mode", True, type=bool)
        self.large_text = self.settings.value("large_text", False, type=bool)
        self.accent = self.settings.value("accent", "Indigo")
        if self.accent not in ACCENTS:
            self.accent = "Indigo"
        self.apply_style()

        self.progress("Connecting to the database…", 0.25)
        self.database = self.connect_database()
        self.progress("Loading students, courses and results…", 0.55)
        self.manager, self.start_message = self.create_manager()
        self.progress("Preparing the screens…", 0.8)
        self.app_settings = self.load_app_settings()
        self.auth = AuthService(self.database, self.manager)
        self.current_user = None
        self.scope = Scope()
        self.visible_keys = []
        self.quick_find_targets = {}

        # ---------- Pages ----------
        m, changed = self.manager, self.data_changed
        self.dashboard = DashboardPage(m, self.database)
        self.record_pages = {
            "students": StudentPage(m, changed),
            "lecturers": LecturerPage(m, changed),
            "courses": CoursePage(m, changed),
            "assessments": AssessmentPage(m, changed),
            "results": ResultPage(m, changed),
        }
        self.report = ReportPage(m)
        self.my_results = ReportPage(m, my_results=True)
        self.accounts = AccountPage(m, changed, auth=self.auth,
                                    get_admin=lambda: self.current_user)
        self.settings_page = SettingsPage(self.auth, self.app_settings, self)
        self.database_page = DatabasePage(self.database)
        self.pages = {"dashboard": self.dashboard, **self.record_pages, "report": self.report,
                      "myresults": self.my_results, "database": self.database_page,
                      "accounts": self.accounts, "settings": self.settings_page}
        self.stack = QStackedWidget()
        for key, *_ in self.PAGES:
            self.stack.addWidget(self.pages[key])

        # ---------- Sidebar ----------
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 18, 16, 14)
        side.setSpacing(3)
        self.logo_label = make_label("", "LogoLabel")       # the university logo
        self.logo_label.setFixedSize(150, 100)
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_label.setStyleSheet("font-size: 30pt;")
        side.addWidget(self.logo_label, 0, Qt.AlignmentFlag.AlignHCenter)
        side.addSpacing(8)
        self.brand_label = make_label("", "Brand")
        side.addWidget(self.brand_label)
        side.addWidget(make_label("Digital Exam & Results Management", "BrandSub"))
        side.addSpacing(14)
        side.addWidget(make_label("MENU", "SectionLabel"))
        self.nav_buttons = {}
        for key, icon, name, _, _ in self.PAGES:
            button = QPushButton(f"  {name}")
            button.setObjectName("NavButton")
            button.setIconSize(QSize(18, 18))
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setAccessibleName(name)
            button.clicked.connect(lambda checked=False, key=key: self.go_to(key))
            side.addWidget(button)
            self.nav_buttons[key] = button
        side.addStretch()
        side.addSpacing(10)

        # The logged-in user, with a Log out button
        user_box = QFrame()
        user_box.setObjectName("UserBox")
        user_row = QHBoxLayout(user_box)
        user_row.setContentsMargins(10, 10, 8, 10)
        user_row.setSpacing(10)
        self.avatar = make_label("", "Avatar")
        self.avatar.setFixedSize(40, 40)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        names = QVBoxLayout()
        names.setSpacing(2)
        self.user_name = make_label("", "UserName")
        self.user_role = make_label("", "UserRole")
        for label in (self.user_name, self.user_role):
            label.setMinimumHeight(label.sizeHint().height())
        names.addWidget(self.user_name)
        names.addWidget(self.user_role)
        logout_button = QPushButton()
        self.logout_button = logout_button
        logout_button.setIconSize(QSize(18, 18))
        logout_button.setObjectName("LogoutButton")
        logout_button.setFixedSize(36, 36)
        logout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_button.setToolTip("Log out and return to the log in screen")
        logout_button.setAccessibleName("Log out")
        logout_button.clicked.connect(self.log_out)
        user_row.addWidget(self.avatar)
        user_row.addLayout(names, 1)
        user_row.addWidget(logout_button)
        side.addWidget(user_box)

        sidebar_scroll = QScrollArea()
        sidebar_scroll.setObjectName("SidebarScroll")
        sidebar_scroll.setWidget(sidebar)
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setFixedWidth(262)
        sidebar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # ---------- Top bar ----------
        self.page_title = make_label("", "PageTitle")
        self.page_subtitle = make_label("", "PageSubtitle")
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(self.page_title)
        titles.addWidget(self.page_subtitle)
        if self.database:
            self.db_pill = make_label("●  Connected to PostgreSQL", "PillOk")
            self.db_pill.setToolTip("Every change is saved in the exam_results_db database.")
        else:
            self.db_pill = make_label("●  Offline: changes are not saved", "PillWarn")
            self.db_pill.setToolTip("The app could not reach PostgreSQL. Run "
                                    "'py database.py' to see why.")

        # Quick find: search the whole system by name or ID
        self.quick_find = QLineEdit()
        self.quick_find.setObjectName("GlobalSearch")
        self.quick_find_icon = self.quick_find.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        self.quick_find.setPlaceholderText("Quick find by name or ID   (Ctrl+K)")
        self.quick_find.setAccessibleName("Quick find a student, lecturer, course or "
                                          "assessment by name or ID")
        self.quick_find.setToolTip("Type a name or an ID (for example 905005535 or Jeneba), "
                                   "pick a suggestion or press Enter.")
        self.quick_find.setMinimumWidth(340)
        self.quick_find.setClearButtonEnabled(True)
        self.quick_find_model = QStringListModel()
        completer = QCompleter(self.quick_find_model, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setMaxVisibleItems(8)
        self.quick_find.setCompleter(completer)
        try:                                 # the text version of the "activated" signal
            completer.activated[str].connect(self.run_quick_find)
        except (KeyError, TypeError):
            completer.activated.connect(self.run_quick_find)
        self.quick_find.returnPressed.connect(self.run_quick_find)

        top = QHBoxLayout()
        top.setSpacing(16)
        top.addLayout(titles)
        top.addStretch()
        top.addWidget(self.quick_find, alignment=Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.db_pill, alignment=Qt.AlignmentFlag.AlignVCenter)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 22, 28, 18)
        content_layout.setSpacing(18)
        content_layout.addLayout(top)
        content_layout.addWidget(self.stack, 1)

        app_shell = QWidget()
        shell_layout = QHBoxLayout(app_shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(sidebar_scroll)
        shell_layout.addWidget(content, 1)

        # ---------- The window shows either the log in screen or the app ----------
        self.auth_screen = AuthScreen(self.auth, self.app_settings, self.on_login)
        self.root = QStackedWidget()
        self.root.addWidget(self.auth_screen)
        self.root.addWidget(app_shell)
        self.setCentralWidget(self.root)

        self.count_label = QLabel()
        self.statusBar().addPermanentWidget(self.count_label)

        # ---------- Keyboard shortcuts ----------
        self.shortcuts = []
        for i in range(9):
            self.add_shortcut(f"Ctrl+{i + 1}", lambda i=i: self.go_to(i))
        self.add_shortcut("Ctrl+F", self.focus_search)
        self.add_shortcut("Ctrl+K", self.focus_quick_find)
        self.add_shortcut("Ctrl+N", self.clear_current_form)
        self.add_shortcut("Ctrl+P", self.print_current_page)

        self.dashboard.set_theme(self.current_theme())
        self.toast = Toast(self)
        self.icons_ready = True
        self.refresh_icons()
        self.refresh_identity()
        self.show_status(self.start_message)

    # ---------- Database ----------
    def connect_database(self):
        """Connect to PostgreSQL. Returns the Database, or None if it can't connect."""
        try:
            database = Database()
            database.connect()
            database.create_tables()
            return database
        except DatabaseError as error:
            QMessageBox.warning(
                self, "Database not connected",
                f"{error}\n\nThe app will open with sample data, "
                "but your changes will NOT be saved.")
            return None

    def create_manager(self):
        """Load the saved data. Falls back to sample data in memory when offline."""
        if self.database is None:
            manager = ExamManager()
            manager.load_sample_data()
            return manager, "NOT connected to the database: changes will not be saved."

        manager = ExamManager(self.database)
        try:
            manager.load_from_database()
            if manager.is_empty():
                manager.load_sample_data()      # first run: fill the empty database
                return manager, "Connected to PostgreSQL. Sample data was added to the database."
        except (ValueError, TypeError, DatabaseError) as error:
            QMessageBox.warning(self, "Problem loading data", str(error))
        return manager, "Connected to PostgreSQL. All changes are saved."

    def load_app_settings(self):
        try:
            return AppSettings(self.database)
        except DatabaseError:
            return AppSettings(None)

    def closeEvent(self, event):
        """Runs when the window is closed: close the database connection."""
        self.manager.close()
        super().closeEvent(event)

    # ---------- Log in and log out ----------
    def on_login(self, user, new_account=False):
        self.current_user = user
        self.scope = scope_for(user, self.manager)
        read_only = not user.can_edit_records
        for page in self.record_pages.values():
            page.set_access(self.scope, read_only)
        self.dashboard.set_scope(self.scope)
        self.report.set_scope(self.scope)
        if user.role == "Student":
            self.my_results.set_scope(self.scope)
            self.my_results.set_student(user.linked_id)
        self.visible_keys = [key for key, _, _, _, roles in self.PAGES if user.role in roles]
        for key, button in self.nav_buttons.items():
            button.setVisible(key in self.visible_keys)
            position = self.visible_keys.index(key) + 1 if key in self.visible_keys else 0
            name = next(p[2] for p in self.PAGES if p[0] == key)
            button.setToolTip(f"{name}  (Ctrl+{position})" if 0 < position < 10 else name)
        if user.is_admin:
            self.accounts.refresh()
        self.quick_find.setVisible(user.role != "Student")
        self.build_quick_find()
        self.refresh_identity()
        self.settings_page.load()
        self.root.setCurrentIndex(1)
        self.go_to(self.visible_keys[0])
        if new_account:
            self.show_status(f"✓ Account created. Welcome, {user.first_name}! "
                             f"You are signed in as {user.role}.")
        else:
            self.show_status(f"✓ Logged in as {user.full_name} ({user.role}).")

    def log_out(self):
        answer = QMessageBox.question(
            self, "Log out", "Do you want to log out?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        if answer != QMessageBox.StandardButton.Yes:
            return
        name = self.current_user.first_name
        self.current_user = None
        self.scope = Scope()
        self.quick_find.clear()
        self.auth_screen.reset()
        self.root.setCurrentIndex(0)
        self.show_status(f"Goodbye, {name}. You have been logged out.")

    def refresh_identity(self):
        """Show the current logo, app name and user (after log in or a settings change)."""
        settings = self.app_settings
        self.setWindowTitle(f"{settings.app_name} – Digital Exam & Results Management System")
        show_logo(self.logo_label, settings.logo, 150, 100)
        self.brand_label.setText(settings.app_name)
        icon = app_icon(settings.logo)
        self.setWindowIcon(icon)
        QApplication.instance().setWindowIcon(icon)      # also used for the taskbar
        self.auth_screen.refresh_identity() if hasattr(self, "auth_screen") else None
        user = self.current_user
        if user is not None:
            show_avatar(self.avatar, user, 40)
            self.user_name.setText(user.full_name)
            detail = user.linked_id if user.linked_id else f"@{user.username}"
            self.user_role.setText(f"{user.role}  ·  {detail}")

    # ---------- Navigation ----------
    def go_to(self, key):
        if self.current_user is None:          # nothing to open before logging in
            return
        if isinstance(key, int):              # Ctrl+1, Ctrl+2, ... use the visible order
            if key >= len(self.visible_keys):
                return
            key = self.visible_keys[key]
        if key not in self.visible_keys:
            return
        self.stack.setCurrentWidget(self.pages[key])
        self.nav_buttons[key].setChecked(True)
        _, _, name, subtitle, _ = next(p for p in self.PAGES if p[0] == key)
        user = self.current_user
        if key == "dashboard":
            name = greeting(user.first_name)
            subtitle = f"{today_text()}  ·  {subtitle}"
        elif user.role == "Lecturer" and key in self.record_pages or (
                user.role == "Lecturer" and key == "report"):
            subtitle = f"View only · showing {self.scope.description}"
        self.page_title.setText(name)
        self.page_subtitle.setText(subtitle)

    def add_shortcut(self, keys, action):
        shortcut = QShortcut(QKeySequence(keys), self)
        shortcut.activated.connect(action)
        self.shortcuts.append(shortcut)

    # ---------- Quick find ----------
    def build_quick_find(self):
        """Suggestions: every student, lecturer, course and assessment this user may see."""
        m, sc, visible = self.manager, self.scope, self.visible_keys
        targets = {}
        if "students" in visible:
            for s in m.get_all_students():
                if sc.student(s):
                    targets[f"{s.full_name}  ·  {s.person_id}  ·  Student"] = (
                        "students", s.person_id)
        if "lecturers" in visible:
            for l in m.get_all_lecturers():
                targets[f"{l.full_name}  ·  {l.person_id}  ·  Lecturer"] = (
                    "lecturers", l.person_id)
        if "courses" in visible:
            for c in m.get_all_courses():
                if sc.course(c):
                    targets[f"{c.title}  ·  {c.course_code}  ·  Course"] = (
                        "courses", c.course_code)
        if "assessments" in visible:
            for a in m.get_all_assessments():
                if sc.assessment(a):
                    targets[f"{a.title}  ·  {a.assessment_id}  ·  {a.get_type()}"] = (
                        "assessments", a.assessment_id)
        self.quick_find_targets = targets
        self.quick_find_model.setStringList(list(targets))

    def run_quick_find(self, text=None):
        """Open the record that matches the typed name or ID."""
        query = (text if isinstance(text, str) and text else self.quick_find.text()).strip()
        if not query or self.current_user is None:
            return
        target = self.quick_find_targets.get(query)
        if target is None:                 # typed text: first suggestion that contains it
            lowered = query.lower()
            matches = [t for label, t in self.quick_find_targets.items()
                       if lowered in label.lower()]
            if not matches:
                self.show_status(f"No student, lecturer, course or assessment matches "
                                 f"“{query}”. Try another name or ID.")
                return
            target = matches[0]
        key, record_id = target
        self.go_to(key)
        self.pages[key].select_key(record_id)
        self.quick_find.clear()
        name = next(p[2] for p in self.PAGES if p[0] == key)
        self.show_status(f"Found {record_id}: opened on the {name} page.")

    def focus_quick_find(self):
        if self.current_user and self.quick_find.isVisible():
            self.quick_find.setFocus()
            self.quick_find.selectAll()

    def focus_search(self):
        page = self.stack.currentWidget()
        if self.current_user and isinstance(page, RecordPage):
            page.search_input.setFocus()
            page.search_input.selectAll()

    def clear_current_form(self):
        page = self.stack.currentWidget()
        if self.current_user and isinstance(page, RecordPage) and not page.read_only:
            page.clear_form()

    # ---------- Printing ----------
    def print_current_page(self):
        page = self.stack.currentWidget()
        if self.current_user is None:
            return
        if isinstance(page, ReportPage):
            page.print_slip(False)
        elif isinstance(page, RecordPage):
            page.print_table()

    def ask_print_or_pdf(self, what):
        """Ask whether to print or save a PDF. Returns 'print', 'pdf' or None."""
        box = QMessageBox(self)
        box.setWindowTitle("Print")
        box.setText(f"How would you like to output {what}?")
        print_button = box.addButton("Print…", QMessageBox.ButtonRole.AcceptRole)
        pdf_button = box.addButton("Save as PDF", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        clicked = box.clickedButton()
        return "print" if clicked is print_button else "pdf" if clicked is pdf_button else None

    def output_document(self, html, title, file_name, as_pdf):
        self.last_document = make_document(html, self.app_settings)   # keep it alive
        try:
            if as_pdf:
                path = save_as_pdf(self, self.last_document, f"{file_name}.pdf")
                if path:
                    self.show_status(f"✓ Saved {title} as {path}")
            else:
                print_with_preview(self, self.last_document, title)
        except Exception as error:      # never let printing close the app
            QMessageBox.warning(self, "Printing problem",
                                f"Could not print {title.lower()}.\n\n{error}\n\n"
                                "Tip: try 'Save as PDF' and print the PDF instead.")

    def print_report(self, title, headers, rows, file_name):
        """Print (or save as PDF) the rows showing in a table."""
        choice = self.ask_print_or_pdf(f"the {title.lower()} list ({len(rows)} rows)")
        if choice is None:
            return
        subtitle = f"Showing {self.scope.description}"
        html = table_report_html(self.app_settings, title, subtitle, headers, rows,
                                 self.current_user.full_name)
        self.output_document(html, title, file_name, choice == "pdf")

    def print_slip(self, student, result_headers, result_rows, course_headers, course_rows,
                   average, as_pdf):
        note = ""
        if self.current_user.role == "Lecturer":
            note = (f"This slip only shows courses taught by {self.current_user.full_name}.")
        html = slip_html(self.app_settings, student, result_headers, result_rows,
                         course_headers, course_rows, average, self.current_user.full_name,
                         note)
        self.output_document(html, "Result slip", f"result_slip_{student.person_id}", as_pdf)

    # ---------- Updating every page ----------
    def data_changed(self, message):
        """Called by any page after Add, Update or Delete: refresh every page."""
        for page in self.pages.values():
            page.refresh()
        if self.current_user is not None:       # your own account may have been edited
            self.current_user = self.auth.find_user(self.current_user.username) or \
                self.current_user
        self.build_quick_find()
        self.refresh_identity()
        self.show_status(message)

    def show_status(self, message):
        m, sc, user = self.manager, self.scope, self.current_user
        if user is not None and user.role == "Student":
            self.count_label.setText(f"Signed in as {user.full_name} · {user.linked_id}")
        else:
            self.count_label.setText(
                f"Students {len([s for s in m.get_all_students() if sc.student(s)])}  ·  "
                f"Courses {len([c for c in m.get_all_courses() if sc.course(c)])}  ·  "
                f"Assessments {len([a for a in m.get_all_assessments() if sc.assessment(a)])}"
                f"  ·  Results {len([r for r in m.get_all_results() if sc.result(r)])}")
        self.statusBar().showMessage(message, 10000)
        if message.startswith("✓") and "toast" in self.__dict__:
            self.toast.show_message(message.lstrip("✓ "), self.current_theme()["success"])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if "toast" in self.__dict__:
            self.toast.place()

    # ---------- Theme, accent colour and text size (accessibility) ----------
    def current_theme(self):
        return build_theme(self.dark_mode, self.accent)

    def apply_style(self):
        app = QApplication.instance()
        app.setPalette(build_palette(self.current_theme()))
        app.setStyleSheet(build_style(self.current_theme(), 13 if self.large_text else 11))
        self.refresh_icons()

    def refresh_icons(self):
        """Colour the line icons to match the current theme."""
        if not self.__dict__.get("icons_ready"):     # the window is still being built
            return
        theme = self.current_theme()
        for key, icon_name, *_ in self.PAGES:
            self.nav_buttons[key].setIcon(make_icon(icon_name, theme["muted"], "#ffffff"))
        self.logout_button.setIcon(make_icon("logout", theme["danger"]))
        search = make_icon("search", theme["muted"])
        self.quick_find_icon.setIcon(search)
        for page in (*self.record_pages.values(), self.accounts):
            page.search_icon.setIcon(search)

    def set_appearance(self, dark, accent, large):
        self.dark_mode, self.accent, self.large_text = dark, accent, large
        for key, value in (("dark_mode", dark), ("accent", accent), ("large_text", large)):
            self.settings.setValue(key, value)
        self.apply_style()
        self.dashboard.set_theme(self.current_theme())


def show_unexpected_error(kind, error, trace):
    """Safety net: if any button causes an error we did not expect, show it in a
    message box (and in the terminal) instead of closing the whole app."""
    traceback.print_exception(kind, error, trace)
    QMessageBox.critical(None, "Something went wrong",
                         f"{kind.__name__}: {error}\n\nThe app is still running. "
                         "The full details are in the VS Code terminal.")


def main():
    if sys.platform == "win32":
        # Tell Windows this is its own app, so the taskbar shows OUR logo
        # instead of the Python icon (python.exe runs the app)
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "Limkokwing.ExamResultsSystem.1")
        except (AttributeError, OSError):
            pass
    faulthandler.enable()               # if the app ever crashes, print WHERE in the terminal
    sys.excepthook = show_unexpected_error
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Digital Exam & Results Management System")
    splash = Splash()
    splash.show()
    window = MainWindow(progress=splash.step)
    splash.step("Ready", 1.0)
    window.showMaximized()          # fill the screen, on small laptops too
    splash.finish(window)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()