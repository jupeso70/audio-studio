# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import sys
from PyQt5.QtCore import Qt, QPointF, QObject, QEvent, QTimer
from PyQt5.QtGui import QPixmap, QIcon, QPainter, QColor, QPen, QPolygonF
from PyQt5.QtWidgets import QLabel, QSizePolicy, QDialog, QInputDialog, QApplication, QMessageBox, QTabWidget, QFileDialog


def asset(name):
    return str(Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)) / 'pics' / name)


class Banner(QLabel):
    def __init__(self, name, height=76, parent=None, width=420):
        super().__init__(parent)
        self.original = QPixmap(asset(name))
        self.setFixedHeight(height)
        self.setMaximumWidth(width)
        self.setMinimumWidth(80)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName('banner')
        if self.original.isNull():
            self.hide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.original.isNull():
            self.setPixmap(self.original.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))


def apply_theme(app):
    app.setStyle('Fusion')
    app.setWindowIcon(QIcon(asset('audio_studio.ico')))
    app.setStyleSheet(STYLE)
    app._title_filter = DialogTitleFilter(app)
    app.installEventFilter(app._title_filter)


STYLE = '''
QWidget { color: #23466f; }
QWidget#mainWindow { background: #E5E7EB; }
QDialog, QMessageBox { background: #e8f0fa; }
QTabWidget::pane { background: #E5E7EB; border: 0; margin: 0; padding: 0; }
QTabBar::tab { background: #E5E7EB; padding: 7px 20px; min-width: 115px; border: 1px solid #a6bbd5; border-top-left-radius: 5px; border-top-right-radius: 5px; }
QTabBar::tab:selected { background: #777E87; color: white; }
QPushButton { background: #d4e4f5; border: 1px solid #a6bbd5; border-radius: 5px; padding: 4px 7px; }
QPushButton:hover { background: #c1d9f1; border-color: #3979b9; }
QPushButton:pressed, QPushButton:checked { background: #3979b9; color: white; }
QPushButton:disabled { background: #edf1f5; color: #8795a5; border-color: #c9d3df; }
QPushButton:focus { border-color: #3979b9; }
QLineEdit, QComboBox, QTreeWidget, QTableWidget, QListWidget { background: #F0F5FB; border: 1px solid #a6bbd5; border-radius: 3px; selection-background-color: #b9d8f6; selection-color: #173a60; }
QLineEdit, QComboBox { padding: 3px; }
QHeaderView::section { background: #d4e4f5; color: #23466f; padding: 4px; border: 0; border-right: 1px solid #a6bbd5; border-bottom: 1px solid #a6bbd5; }
QProgressBar { background: #d0dce9; border: 1px solid #a6bbd5; border-radius: 4px; text-align: center; min-height: 16px; }
QProgressBar::chunk { background: #3979b9; border-radius: 3px; }
QSlider::groove:horizontal { height: 5px; background: #c2d3e6; border-radius: 2px; }
QSlider::handle:horizontal { background: #3979b9; width: 13px; margin: -5px 0; border-radius: 4px; }
QLabel#cover { background: #F0F5FB; border: 1px solid #a6bbd5; border-radius: 4px; }
QLabel#banner { background: transparent; }
QToolTip { background: #f5f8fc; color: #23466f; border: 1px solid #a6bbd5; }
'''

STYLE += """
QWidget#playerPage { background: #E8F0FA; }
QTreeWidget#musicPlaylist { background: #F4F8FD; }
QWidget#ripperPage { background: #FFF3E5; }
QWidget#ripperPage QPushButton, QWidget#ripperPage QHeaderView::section { background: #F5DFC6; border-color: #D7B895; color: #654522; }
QWidget#ripperPage QPushButton:hover { background: #EFD0AC; }
QWidget#ripperPage QPushButton:disabled { background: #F4ECE3; color: #9B9186; }
QWidget#ripperPage QLineEdit, QWidget#ripperPage QComboBox { background: #FFF8F0; border-color: #D7B895; }
QWidget#ripperPage QTreeWidget { background: #FFF8F0; selection-background-color: #F3D5B3; }
QWidget#ripperPage QProgressBar { background: #F5DFC6; border-color: #D7B895; }
QWidget#ripperPage QProgressBar::chunk { background: #C77B30; }
QDialog#metadataEditor { background: #EAF5E8; }
QDialog#metadataEditor QPushButton, QDialog#metadataEditor QHeaderView::section { background: #D6E9D3; border-color: #A8C6A3; color: #315B35; }
QDialog#metadataEditor QPushButton:hover { background: #C4DFC0; }
QDialog#metadataEditor QPushButton:disabled { background: #E4ECE2; color: #899487; }
QDialog#metadataEditor QLineEdit, QDialog#metadataEditor QComboBox { background: #F2F8F0; border-color: #A8C6A3; }
QDialog#metadataEditor QTableWidget { background: #F2F8F0; selection-background-color: #C7E2C2; }
"""

STYLE += """
QScrollBar:horizontal { background: #D4E1EF; height: 15px; margin: 0; border: 0; }
QScrollBar::handle:horizontal { background: #9DB6D0; border-radius: 3px; min-width: 24px; }
QScrollBar::handle:horizontal:hover { background: #809FBE; }
QScrollBar::add-line:horizontal { width: 0px; }
QScrollBar::sub-line:horizontal { width: 0px; }
QScrollBar::add-page:horizontal { background: none; }
QScrollBar::sub-page:horizontal { background: none; }
QScrollBar:vertical { background: #D4E1EF; width: 15px; margin: 0; border: 0; }
QScrollBar::handle:vertical { background: #9DB6D0; border-radius: 3px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #809FBE; }
QScrollBar::add-line:vertical { height: 0px; }
QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical { background: none; }
QScrollBar::sub-page:vertical { background: none; }
QWidget#ripperPage QScrollBar:horizontal { background: #F3DFC7; height: 15px; margin: 0; border: 0; }
QWidget#ripperPage QScrollBar::handle:horizontal { background: #D5B795; border-radius: 3px; min-width: 24px; }
QWidget#ripperPage QScrollBar::handle:horizontal:hover { background: #C39D73; }
QWidget#ripperPage QScrollBar::add-line:horizontal { width: 0px; }
QWidget#ripperPage QScrollBar::sub-line:horizontal { width: 0px; }
QWidget#ripperPage QScrollBar::add-page:horizontal { background: none; }
QWidget#ripperPage QScrollBar::sub-page:horizontal { background: none; }
QWidget#ripperPage QScrollBar:vertical { background: #F3DFC7; width: 15px; margin: 0; border: 0; }
QWidget#ripperPage QScrollBar::handle:vertical { background: #D5B795; border-radius: 3px; min-height: 24px; }
QWidget#ripperPage QScrollBar::handle:vertical:hover { background: #C39D73; }
QWidget#ripperPage QScrollBar::add-line:vertical { height: 0px; }
QWidget#ripperPage QScrollBar::sub-line:vertical { height: 0px; }
QWidget#ripperPage QScrollBar::add-page:vertical { background: none; }
QWidget#ripperPage QScrollBar::sub-page:vertical { background: none; }
QDialog#metadataEditor QScrollBar:horizontal { background: #D5E8D0; height: 15px; margin: 0; border: 0; }
QDialog#metadataEditor QScrollBar::handle:horizontal { background: #A5C29D; border-radius: 3px; min-width: 24px; }
QDialog#metadataEditor QScrollBar::handle:horizontal:hover { background: #88AD80; }
QDialog#metadataEditor QScrollBar::add-line:horizontal { width: 0px; }
QDialog#metadataEditor QScrollBar::sub-line:horizontal { width: 0px; }
QDialog#metadataEditor QScrollBar::add-page:horizontal { background: none; }
QDialog#metadataEditor QScrollBar::sub-page:horizontal { background: none; }
QDialog#metadataEditor QScrollBar:vertical { background: #D5E8D0; width: 15px; margin: 0; border: 0; }
QDialog#metadataEditor QScrollBar::handle:vertical { background: #A5C29D; border-radius: 3px; min-height: 24px; }
QDialog#metadataEditor QScrollBar::handle:vertical:hover { background: #88AD80; }
QDialog#metadataEditor QScrollBar::add-line:vertical { height: 0px; }
QDialog#metadataEditor QScrollBar::sub-line:vertical { height: 0px; }
QDialog#metadataEditor QScrollBar::add-page:vertical { background: none; }
QDialog#metadataEditor QScrollBar::sub-page:vertical { background: none; }
"""

STYLE += """
QWidget#ripperPage QLabel#cover { background: #F3DFC7; border-color: #D5B795; }
QDialog#metadataEditor QLabel#cover { background: #D5E8D0; border-color: #A5C29D; }
"""


def dialog_colors(dialog):
    # Prefer the owning editor/page, then the active main-window tab.
    parent = dialog.parentWidget()
    while parent is not None:
        name = parent.objectName()
        if name == 'metadataEditor':
            return ('#EAF5E8', '#D6E9D3', '#A8C6A3', '#C4DFC0', '#F2F8F0')
        if name == 'ripperPage' or (name == 'mainWindow' and
                (dialog.windowTitle().startswith('Ripping') or
                 (getattr(parent, 'tabs', None) is not None and parent.tabs.currentWidget().objectName() == 'ripperPage'))):
            return ('#FFF3E5', '#F5DFC6', '#D7B895', '#EFD0AC', '#FFF8F0')
        parent = parent.parentWidget()
    return ('#E8F0FA', '#D4E4F5', '#A6BBD5', '#C1D9F1', '#F0F5FB')


def style_popup(dialog):
    if dialog.objectName() == 'metadataEditor' or isinstance(dialog, QFileDialog):
        return
    bg, button, border, hover, field = dialog_colors(dialog)
    dialog.setStyleSheet(f"""
        QDialog, QMessageBox {{ background: {bg}; }}
        QPushButton {{ background: {button}; border-color: {border}; }}
        QPushButton:hover {{ background: {hover}; }}
        QPushButton:disabled {{ background: {bg}; color: #899487; }}
        QLineEdit, QComboBox, QListWidget, QTextBrowser {{ background: {field}; border-color: {border}; }}
    """)


class DialogTitleFilter(QObject):
    def eventFilter(self, obj, event):
        if isinstance(obj, QDialog) and event.type() in (QEvent.Show, QEvent.WindowActivate, QEvent.WinIdChange):
            if event.type() == QEvent.Show:
                style_popup(obj)
                if isinstance(obj, QInputDialog):
                    obj.setMinimumWidth(max(360, obj.minimumWidth()))
            # Show is delivered before the native window is fully mapped.
            # Reapply after mapping and activation, including modal static dialogs.
            QTimer.singleShot(0, self.refresh_visible)
        return False

    def refresh_visible(self):
        for widget in QApplication.topLevelWidgets():
            if isinstance(widget, QDialog) and widget.isVisible():
                dark_title(widget)


def dark_title(widget):
    # Native Windows 11 title bar, preserving system resize and window controls.
    if sys.platform != 'win32': return
    try:
        import ctypes
        from ctypes import wintypes
        hwnd = wintypes.HWND(int(widget.winId()))
        user32 = ctypes.windll.user32
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        hwnd = user32.GetAncestor(hwnd, 2) or hwnd  # GA_ROOT, not owner
        setter = ctypes.windll.dwmapi.DwmSetWindowAttribute
        setter.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        setter.restype = ctypes.c_long
        for attribute, value in ((35, 0x877E77), (36, 0xFFFFFF)):
            data = ctypes.c_uint(value)
            setter(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data))
    except (AttributeError, OSError):
        pass

def playback_icon(name):
    pix=QPixmap(20,20); pix.fill(Qt.transparent)
    p=QPainter(pix); p.setRenderHint(QPainter.Antialiasing); color=QColor('#17365D'); p.setPen(QPen(color,2)); p.setBrush(color)
    def triangle(points): p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in points]))
    if name in ('Play','Next'): triangle([(5,3),(16,10),(5,17)])
    if name=='Previous': triangle([(15,3),(4,10),(15,17)])
    if name=='Next': p.drawLine(17,3,17,17)
    if name=='Previous': p.drawLine(3,3,3,17)
    if name=='Pause / Resume': p.drawRect(5,4,3,12); p.drawRect(12,4,3,12)
    if name=='Stop': p.drawRect(5,5,10,10)
    if name=='Shuffle':
        p.drawLine(2,5,6,5); p.drawLine(6,5,14,15); p.drawLine(14,15,18,15); p.drawLine(2,15,6,15); p.drawLine(6,15,14,5); p.drawLine(14,5,18,5); p.drawLine(15,2,18,5); p.drawLine(15,12,18,15)
    if name=='Repeat':
        p.setBrush(Qt.NoBrush); p.drawRoundedRect(3,5,14,10,3,3); p.drawLine(12,2,16,5); p.drawLine(8,18,4,15)
    p.end(); return QIcon(pix)
