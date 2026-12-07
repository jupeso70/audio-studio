# Copyright (C) 2026 jupeso70
# SPDX-License-Identifier: GPL-3.0-only
import sys, os
from session_state import encode_session, decode_session
from play_order import PlayOrder
from playlist_manager import save_playlist, load_playlists, matches_filter, sort_key, move_rows, total_duration, duplicate_rows, DUPLICATE_PREFERENCES, describe_statistics
from time import monotonic
from threading import Event
from queue import Queue, Empty
from importlib import import_module
from cd_ripper import rip_tracks
from concurrent.futures import ThreadPoolExecutor
from cd_metadata import lookup, cover, custom_metadata, save_custom, disc_id, CACHE, clear_cache, search_album
from metadata_editor import MetadataEditor
from ui_theme import asset, Banner, apply_theme, dark_title, playback_icon
from pathlib import Path
from array import array
import miniaudio
from cd_reader import CD, Track, drives, stream_track
from mutagen import File
from PyQt5.QtCore import QUrl, Qt, QTimer, pyqtSignal, QSettings, QThread
from PyQt5.QtGui import QDesktopServices, QPixmap, QColor, QBrush, QKeySequence, QDrag
from PyQt5.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QTabWidget,QPushButton,QListWidget,QLabel,QSlider,QFileDialog,QMessageBox,QComboBox,QInputDialog,QCheckBox,QProgressBar,QLineEdit,QAbstractItemView,QTreeWidget,QTreeWidgetItem,QGridLayout,QStyle,QStyleOptionSlider,QDialog,QShortcut,QMenuBar,QTextBrowser)

FORMATS={'.mp3','.wav','.flac','.ogg'}
RATE=44100
VERSION="1.0.0"
PROJECT_URL="https://github.com/jupeso70/audio-studio"
class ClickableSlider(QSlider):
    clicked = pyqtSignal()
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:
            opt=QStyleOptionSlider(); self.initStyleOption(opt)
            handle=self.style().subControlRect(QStyle.CC_Slider,opt,QStyle.SC_SliderHandle,self)
            groove=self.style().subControlRect(QStyle.CC_Slider,opt,QStyle.SC_SliderGroove,self)
            if not handle.contains(event.pos()):
                span=max(1,groove.width()-handle.width())
                value=QStyle.sliderValueFromPosition(self.minimum(),self.maximum(),event.x()-groove.x()-handle.width()//2,span,opt.upsideDown)
                self.setValue(value); event.accept(); self.clicked.emit(); return
        super().mousePressEvent(event)

class CDRow(QTreeWidgetItem):
    def text(self, column=0):
        if column: return super().text(column)
        return self.raw
    def setText(self, *args):
        if len(args)==2: return super().setText(*args)
        self.raw=args[0]
        base, _, status=self.raw.partition('  [')
        title, _, duration=base.rpartition('   ')
        number=self.number
        prefix=f'{number:02d}. '
        if title.startswith(prefix): title=title[len(prefix):]
        super().setText(0,f'{number:02d}')
        super().setText(1,title)
        super().setText(2,duration)
        super().setText(3,status.rstrip(']'))
    def setBackground(self, brush):
        for c in range(4): super().setBackground(c,QBrush(brush))
    def setForeground(self, brush):
        for c in range(4): super().setForeground(c,QBrush(brush))

class CDTable(QTreeWidget):
    def __init__(self):
        super().__init__(); self.setRootIsDecorated(False)
        self.setHeaderLabels(['#','Title','Duration','Status'])
        self.setColumnWidth(0,45); self.setColumnWidth(1,350); self.setColumnWidth(2,90)
    def addItem(self, text, number):
        item=CDRow(); item.number=number; item.setText(text); self.addTopLevelItem(item)
    def item(self,i): return self.topLevelItem(i)
    def currentRow(self): return self.indexOfTopLevelItem(self.currentItem())
    def setCurrentRow(self,i): self.setCurrentItem(self.item(i))
    def selectedIndexes(self): return [self.indexFromItem(i,0) for i in self.selectedItems()]

def duration_text(seconds):
    seconds=max(0,int(seconds))
    return f'{seconds//60:02}:{seconds%60:02}'

class Playlist(QTreeWidget):
    reorder = pyqtSignal(object)
    def startDrag(self, supportedActions):
        # Own the drag lifecycle: Qt must not delete source rows after our reorder.
        if not self.dragEnabled(): return
        indexes=self.selectedIndexes()
        if not indexes: return
        mime=self.model().mimeData(indexes)
        if mime is None: return
        drag=QDrag(self); drag.setMimeData(mime)
        drag.exec_(Qt.MoveAction, Qt.MoveAction)

    def dropEvent(self,event):
        if event.source() is not self or not self.dragEnabled():
            event.ignore(); return
        rows=[self.indexOfTopLevelItem(i) for i in self.selectedItems()]
        item=self.itemAt(event.pos())
        target=self.indexOfTopLevelItem(item) if item else self.topLevelItemCount()
        if item and event.pos().y() >= self.visualItemRect(item).center().y():target+=1
        self.reorder.emit(move_rows(self.topLevelItemCount(),rows,target))
        event.setDropAction(Qt.MoveAction); event.accept()

    def __init__(self):
        super().__init__(); self.setRootIsDecorated(False)
        self.setDragDropMode(QAbstractItemView.InternalMove); self.setDefaultDropAction(Qt.MoveAction); self.setDragEnabled(True); self.setAcceptDrops(True)
        self.header().setSectionsClickable(True); self.header().setSortIndicatorShown(False)
        self.setHeaderLabels(['Track no','Title','Artist','Duration','Format','Bitrate','Album','Year'])
        for i,w in enumerate((75,230,150,80,75,90,190,65)):self.setColumnWidth(i,w)
    def currentRow(self):return self.indexOfTopLevelItem(self.currentItem())
    def setCurrentRow(self,i):self.setCurrentItem(self.topLevelItem(i))
    def item(self,i):return self.topLevelItem(i)
    def takeItem(self,i):return self.takeTopLevelItem(i)

class LibraryLoader(QThread):
    def __init__(self, paths, folder, existing, reader, parent=None):
        super().__init__(parent); self.paths=paths; self.folder=folder; self.existing=existing; self.reader=reader
        self.cancel=Event(); self.messages=Queue(maxsize=8)
    def send(self, message):
        from queue import Full
        while not self.cancel.is_set():
            try:self.messages.put(message,timeout=.1); return True
            except Full:pass
        return False
    def run(self):
        try:
            candidates=[]; seen=set(self.existing)
            for p in (self.folder.rglob('*') if self.folder else self.paths):
                if self.cancel.is_set():return
                p=Path(p)
                if p.suffix.lower() in FORMATS and p not in seen and p.is_file():
                    seen.add(p); candidates.append(p)
            candidates.sort() if self.folder else None
            started=monotonic(); batch=[]
            for i,p in enumerate(candidates,1):
                if self.cancel.is_set():return
                values,seconds=self.reader(p); batch.append((p,values,seconds))
                if len(batch)>=32 or i==len(candidates):
                    if not self.send(('batch',batch,i,len(candidates),started)):return
                    batch=[]
        except Exception as e:self.send(('error',str(e)))

class LoadingDialog(QDialog):
    def __init__(self, cancel, parent):
        super().__init__(parent)
        self.cancel = cancel
        self.setWindowTitle('Loading music library')
        self.setFixedSize(500, 220)
        layout = QVBoxLayout(self)
        self.heading = QLabel('Scanning folders...'); layout.addWidget(self.heading)
        self.track = QLabel(''); self.track.setFixedWidth(460); layout.addWidget(self.track)
        self.count = QLabel(''); layout.addWidget(self.count)
        self.progress = QProgressBar(); self.progress.setRange(0, 0); layout.addWidget(self.progress)
        self.timing = QLabel(''); layout.addWidget(self.timing)
        self.button = QPushButton('Cancel'); self.button.clicked.connect(self.reject)
        layout.addWidget(self.button, 0, Qt.AlignHCenter)
    def reject(self):
        self.cancel.set(); self.button.setEnabled(False); self.heading.setText('Cancelling...')
    def closeEvent(self, event):
        self.reject(); event.ignore()
    def update_progress(self, name, i, total, elapsed):
        self.heading.setText('Loading tracks...')
        self.track.setToolTip(name)
        self.track.setText(self.track.fontMetrics().elidedText(name, Qt.ElideRight, self.track.width()))
        self.count.setText(f'{i} / {total} tracks | {i*100//total}%')
        self.progress.setRange(0, total); self.progress.setValue(i)
        self.timing.setText(f'Elapsed: {duration_text(elapsed)} | ETA: {duration_text(elapsed*(total-i)/i)}')

class Player(QWidget):
    rip_progress=pyqtSignal(object,str,int,int,str,int)
    def __init__(self):
        super().__init__(); self.paths=[]; self.index=-1; self.device=None; self.stream=None; self.frames=0; self.duration=0; self.ended=False; self.error=None; self.paused=False; self.gain=.75
        self.closing=False; self.loader=None; self.load_dialog=None; self.load_buttons=[]; self.serial=0; self.sort_column=-1; self.sort_reverse=False
        self.setObjectName('mainWindow'); self.setWindowTitle(f'Audio Studio v{VERSION}'); self.resize(1050,800)
        self.settings=QSettings('jupeso70','AudioStudio'); geometry=self.settings.value('geometry')
        if geometry is not None:self.restoreGeometry(geometry)
        self.resume_path=None; self.resume_offset=0; self.restoring=None
        self.music_folder=self.settings.value("music_folder",str(Path.home()/"Music"),type=str)
        self.order=PlayOrder(); self.shuffle=self.settings.value("shuffle",False,type=bool); self.repeat=self.settings.value("repeat","OFF")
        if self.repeat not in ("OFF","ALL","ONE"):self.repeat="OFF"
        root=QVBoxLayout(self); root.setContentsMargins(2,2,2,2); root.setSpacing(0); self.setup_menu(root); tabs=QTabWidget(); root.addWidget(tabs)
        page=QWidget(); tabs.addTab(page,'Music Player'); layout=QVBoxLayout(page); page.setObjectName('playerPage'); page.setAttribute(Qt.WA_StyledBackground, True); page.setStyleSheet('QWidget#playerPage { background-color: #E8F0FA; }')
        self.cover=QLabel(); self.cover.setObjectName('cover'); self.cover.setFixedSize(140,140); self.cover.setAlignment(Qt.AlignCenter); self.cover.setText('No cover')
        self.info=QLabel('Add music to begin'); self.info.setWordWrap(True); top=QHBoxLayout(); top.addWidget(self.cover); info_box=QVBoxLayout(); info_box.addWidget(self.info); top.addLayout(info_box,1); top.addWidget(Banner('player_banner.png',140, width=420),2); top.addSpacing(65); layout.addLayout(top)
        self.list=Playlist(); self.list.setObjectName("musicPlaylist"); self.list.setSelectionMode(QAbstractItemView.ExtendedSelection); self.list.itemDoubleClicked.connect(lambda *_:self.start_selected())
        self.list.reorder.connect(self.reorder_playlist); self.list.header().sectionClicked.connect(self.sort_playlist)
        self.playlist_summary=QLabel("0 tracks · 00:00")
        row=QHBoxLayout(); layout.addLayout(row)
        for name,fn in [('Edit Metadata...',lambda:self.edit_metadata(False)),('Add files',self.add_files),('Add folder',self.add_folder),('Clear selected',self.clear_selected),('Clear all',self.clear)]:
            b=QPushButton(name); b.clicked.connect(fn); row.addWidget(b); self.load_buttons.append(b)
        row=QHBoxLayout(); layout.addLayout(row)
        for name,fn in [('Load playlist',self.open_playlist),('Save playlist',self.write_playlist)]:
            b=QPushButton(name); b.clicked.connect(fn); row.addWidget(b); self.load_buttons.append(b)
        restore=QPushButton('Restore order'); restore.clicked.connect(self.restore_order); row.addWidget(restore); self.load_buttons.append(restore)
        for name,fn in [('Remove duplicates',self.remove_duplicates),('Statistics',self.show_statistics)]:
            b=QPushButton(name); b.clicked.connect(fn); row.addWidget(b); self.load_buttons.append(b)
        self.search=QLineEdit(); self.search.setPlaceholderText('Search title, artist, album or year...'); self.search.setClearButtonEnabled(True); row.addWidget(self.search,2); self.search.textChanged.connect(self.update_playlist_summary)
        self.delete_shortcut=QShortcut(QKeySequence(Qt.Key_Delete),self.list); self.delete_shortcut.setContext(Qt.WidgetWithChildrenShortcut); self.delete_shortcut.activated.connect(self.clear_selected)
        layout.addWidget(self.list); layout.addWidget(self.playlist_summary)
        self.seek=ClickableSlider(Qt.Horizontal); self.seek.setRange(0,0); self.seek.sliderReleased.connect(self.seek_to); self.seek.clicked.connect(self.seek_to); layout.addWidget(self.seek)
        self.time=QLabel('00:00 / 00:00'); layout.addWidget(self.time)
        row=QHBoxLayout(); layout.addLayout(row)
        for name,fn in [('Previous',lambda:self.move(-1)),('Play',self.start_selected),('Pause / Resume',self.pause),('Stop',self.stop),('Next',lambda:self.move(1))]:
            b=QPushButton(name); b.setIcon(playback_icon(name)); b.clicked.connect(fn); row.addWidget(b)
        self.shuffle_button=QPushButton("Shuffle: ON" if self.shuffle else "Shuffle: OFF"); self.shuffle_button.setIcon(playback_icon("Shuffle")); self.shuffle_button.setCheckable(True); self.shuffle_button.setChecked(self.shuffle); self.shuffle_button.toggled.connect(self.toggle_shuffle); row.addWidget(self.shuffle_button)
        self.repeat_button=QPushButton("Repeat: "+self.repeat); self.repeat_button.setIcon(playback_icon("Repeat")); self.repeat_button.clicked.connect(self.cycle_repeat); row.addWidget(self.repeat_button)
        self.list.currentItemChanged.connect(self.preview_selection)
        row=QHBoxLayout(); row.addWidget(QLabel('Volume')); volume=ClickableSlider(Qt.Horizontal); volume.setRange(0,100); volume.setValue(max(0,min(100,self.settings.value("volume",75,type=int)))); self.gain=volume.value()/100; self.volume=volume; volume.valueChanged.connect(lambda v:setattr(self,'gain',v/100)); row.addWidget(volume); layout.addLayout(row)
        self.tabs=tabs
        self.executor=ThreadPoolExecutor(max_workers=1); self.pending=None; self.cover_pending=None; self.generation=0; self.metadata={}; self.art={}; self.last_lookup=0
        rip=QWidget(); r=QVBoxLayout(rip); tabs.addTab(rip,'Audio CD / Ripper'); rip.setObjectName('ripperPage')
        row=QHBoxLayout(); r.addLayout(row); row.addWidget(QLabel('CD drive')); self.drive=QComboBox(); row.addWidget(self.drive,1)
        for name,fn in [('Refresh',self.refresh_cd),('Eject',self.eject_cd)]:
            b=QPushButton(name); b.clicked.connect(fn); row.addWidget(b)
        album_row=QHBoxLayout(); r.addLayout(album_row)
        self.cd_cover=QLabel('No cover art'); self.cd_cover.setObjectName('cover'); self.cd_cover.setFixedSize(160,160); self.cd_cover.setAlignment(Qt.AlignCenter); cover_box=QVBoxLayout(); album_row.addLayout(cover_box); cover_box.addWidget(self.cd_cover)
        album_info=QVBoxLayout(); album_row.addLayout(album_info,1)
        self.cd_album=QLabel('No audio CD'); self.cd_album.setWordWrap(True); album_info.addWidget(self.cd_album)
        self.cover_status=QLabel('Cover art: not available'); album_info.addWidget(self.cover_status); edit=QPushButton("Edit Metadata..."); edit.clicked.connect(lambda:self.edit_metadata(True)); edit.setFixedWidth(160); cover_box.addWidget(edit); cover_box.addStretch(); album_info.addStretch(); album_row.addWidget(Banner('ripper_banner.png',160,width=420),2); album_row.addSpacing(65)
        self.follow_rip=QCheckBox("Automatically follow ripping track"); self.follow_rip.setChecked(True); r.addWidget(self.follow_rip)
        self.cd_list=CDTable(); self.cd_list.setSelectionMode(QAbstractItemView.ExtendedSelection); r.addWidget(self.cd_list); self.cd_tracks=[]
        self.cd_list.itemDoubleClicked.connect(lambda _:self.play_cd() if not self.rip_future else None)
        row=QHBoxLayout(); r.addLayout(row)
        for name,fn in [('Play selected',self.play_cd),('Add CD to playlist',self.add_cd),('Stop',self.stop)]:
            b=QPushButton(name); b.clicked.connect(fn); row.addWidget(b)
        self.cd_status=QLabel('Insert an audio CD. Automatic detection is enabled.'); r.addWidget(self.cd_status)
        self.rip_executor=ThreadPoolExecutor(max_workers=1); self.rip_future=None; self.rip_cancel=Event()
        self.rip_panel=QWidget(); r.addWidget(self.rip_panel); panel=QVBoxLayout(self.rip_panel)
        row=QHBoxLayout(); panel.addLayout(row); row.addWidget(QLabel('Output folder'))
        self.output=QLineEdit(self.settings.value('output_folder',str(Path.home()/'Music'),type=str)); row.addWidget(self.output,1)
        b=QPushButton('Browse'); b.clicked.connect(self.browse_output); row.addWidget(b)
        row=QHBoxLayout(); panel.addLayout(row); row.addWidget(QLabel('Output format')); self.output_format=QComboBox(); self.output_format.addItems(['MP3','FLAC','WAV']); row.addWidget(self.output_format); self.bitrate_label=QLabel('MP3 bitrate (kbps)'); row.addWidget(self.bitrate_label)
        self.bitrate=QComboBox(); self.bitrate.addItems(['128','192','256','320']); self.bitrate.setCurrentText('320'); row.addWidget(self.bitrate); self.compression=QComboBox(); self.compression.addItems([str(i) for i in range(9)]); self.compression.setCurrentText('5'); row.addWidget(self.compression); self.compression.hide(); self.output_format.currentTextChanged.connect(self.format_changed)
        self.organize=QCheckBox('Artist / album folders'); self.tags=QCheckBox('Metadata'); self.picture=QCheckBox('Cover art')
        for c in (self.organize,self.tags,self.picture): c.setChecked(True); row.addWidget(c)
        row=QHBoxLayout(); panel.addLayout(row)
        for label,fn in [('Rip selected',lambda:self.start_rip(False)),('Rip all',lambda:self.start_rip(True))]:
            b=QPushButton(label); b.clicked.connect(fn); row.addWidget(b)
            if label=="Rip all":self.rip_all_button=b
            else:self.rip_selected_button=b
            b.setEnabled(False)
        self.cancel_button=QPushButton('Cancel ripping'); self.cancel_button.setEnabled(False); self.cancel_button.clicked.connect(self.rip_cancel.set); row.addWidget(self.cancel_button)
        self.rip_label=QLabel('Ready to rip'); self.rip_label.setWordWrap(True); r.addWidget(self.rip_label)
        self.rip_stats=QLabel('Elapsed: -- | ETA: -- | Speed: --'); r.addWidget(self.rip_stats)
        self.rip_counts=QLabel(''); r.addWidget(self.rip_counts)
        self.track_progress=QProgressBar(); self.total_progress=QProgressBar()
        grid=QGridLayout(); r.addLayout(grid); grid.setColumnStretch(1,1)
        self.progress_labels=[]
        for i,(label,bar) in enumerate([('Current track',self.track_progress),('Total',self.total_progress)]):
            grid.addWidget(QLabel(label),i,0); bar.setTextVisible(False); grid.addWidget(bar,i,1)
            pct=QLabel('0%'); pct.setAlignment(Qt.AlignRight|Qt.AlignVCenter); pct.setMinimumWidth(pct.fontMetrics().horizontalAdvance('100%')+6); grid.addWidget(pct,i,2)
            bar.valueChanged.connect(lambda value,pct=pct:pct.setText(f'{max(0,value)}%')); bar.setValue(0)
        self.rip_progress.connect(self.update_rip_progress)
        self.rip_controls=[w for w in rip.findChildren(QWidget) if isinstance(w,(QPushButton,QComboBox,QTreeWidget,QLineEdit,QCheckBox)) and w not in (self.cancel_button,self.cd_list,self.follow_rip)]

        self.scan_executor=ThreadPoolExecutor(max_workers=1); self.scan_future=None; self.scan_epoch=0; self.next_scan=0; self.force_scan=False
        self.cd_list.itemSelectionChanged.connect(self.update_rip_buttons)
        self.drive.currentIndexChanged.connect(self.drive_changed); self.refresh_cd(); self.update_rip_buttons()
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(200)
        for table,key in ((self.list,'playlist_header'),(self.cd_list,'cd_header')):
            state=self.settings.value(key)
            if state is not None:table.header().restoreState(state)
        self.list.header().setSortIndicatorShown(False)
        QTimer.singleShot(0,self.restore_session)
    def setup_menu(self, root):
        menu=QMenuBar(self); menu.setNativeMenuBar(False); root.setMenuBar(menu)
        settings=menu.addMenu('Settings')
        settings.addAction('Restore default settings', self.reset_settings)
        help_menu=menu.addMenu('Help')
        help_menu.addAction('User Guide', lambda: self.show_document('User Guide','USER_GUIDE.md'))
        help_menu.addAction('GitHub Repository', lambda: QDesktopServices.openUrl(QUrl(PROJECT_URL)))
        help_menu.addAction('License', lambda: self.show_document('License','LICENSE'))
        help_menu.addSeparator(); help_menu.addAction('About Audio Studio', self.show_about)

    def show_document(self, title, filename):
        dialog=QDialog(self); dialog.setWindowTitle(title); dialog.resize(760,600)
        layout=QVBoxLayout(dialog); browser=QTextBrowser(dialog); layout.addWidget(browser)
        base=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent.parent))
        try:
            content=(base/filename).read_text(encoding='utf-8')
            if filename.endswith('.md') and hasattr(browser,'setMarkdown'): browser.setMarkdown(content)
            else: browser.setPlainText(content)
        except OSError as exc: browser.setPlainText(f'Unable to open {filename}: {exc}')
        button=QPushButton('Close'); button.clicked.connect(dialog.accept); layout.addWidget(button); dialog.exec_()

    def show_about(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('About Audio Studio')
        layout = QVBoxLayout(dialog)

        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(
            QPixmap(asset('audio_studio.png')).scaled(
                150, 150,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )
        layout.addWidget(logo)

        info = QLabel(
            f'<h2>Audio Studio v{VERSION}</h2>'
            '<p>Music Player · Audio CD Ripper · Metadata Editor</p>'
            '<p>Copyright © 2026 jupeso70</p>'
            '<p><b>Free and Open-Source Software</b></p>'
            '<p>Licensed under the GNU General Public License v3.0 '
            '(GPL-3.0-only).</p>'
            '<p>Free to download, use, study, modify and redistribute '
            'under the terms of the GPL-3.0 license.</p>'
            '<p>This software is provided without warranty.</p>'
            f'<p><a href="{PROJECT_URL}">GitHub Repository</a> | '
            '<a href="https://www.gnu.org/licenses/gpl-3.0.html">'
            'GPL-3.0 License</a></p>'
        )

        info.setAlignment(Qt.AlignCenter)
        info.setWordWrap(True)
        info.setOpenExternalLinks(True)
        layout.addWidget(info)

        button = QPushButton('Close')
        button.clicked.connect(dialog.accept)
        layout.addWidget(button)

        dialog.setMinimumWidth(480)
        dialog.exec_()

    def reset_settings(self):
        if self.rip_future or self.loader:
            QMessageBox.information(self,'Restore default settings','Wait until ripping or library loading has finished.'); return
        if QMessageBox.question(self,'Restore default settings','Reset volume, shuffle, repeat, folders and window layout? Your playlist and CD metadata will be preserved.',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes: return
        self.volume.setValue(75); self.shuffle_button.setChecked(False)
        self.repeat='OFF'; self.repeat_button.setText('Repeat: OFF'); self.settings.setValue('repeat','OFF'); self.settings.setValue('shuffle',False)
        self.music_folder=str(Path.home()/'Music'); self.output.setText(self.music_folder)
        self.showNormal(); self.resize(1050,800)
        for table, widths in ((self.list,(75,230,150,80,75,90,190,65)),(self.cd_list,(45,350,90,100))):
            for column,width in enumerate(widths): table.setColumnWidth(column,width)
        self.settings.setValue('geometry',self.saveGeometry()); self.settings.setValue('playlist_header',self.list.header().saveState()); self.settings.setValue('cd_header',self.cd_list.header().saveState()); self.save_session()

    def restore_session(self):
        if self.closing:return
        paths, selected, offset=decode_session(self.settings.value('session','',type=str))
        if paths:
            self.restoring=(selected,offset); self.add(paths)
    def finish_restore(self):
        if self.restoring is None:return
        selected,offset=self.restoring; self.restoring=None
        if selected in self.paths:
            i=self.paths.index(selected); self.list.setCurrentRow(i); self.index=i
            self.duration=self.list.item(i).data(0,Qt.UserRole) or 0
            self.resume_path=selected; self.resume_offset=min(offset,max(0,self.duration-1))
            self.frames=int(self.resume_offset*RATE); self.seek.setRange(0,int(self.duration)); self.seek.setValue(int(self.resume_offset))
    def save_session(self):
        i=self.index if self.device is not None else self.list.currentRow()
        selected=self.paths[i] if 0<=i<len(self.paths) and isinstance(self.paths[i],Path) else None
        offset=self.frames/RATE if self.device is not None and selected else self.resume_offset if selected and selected==self.resume_path else 0
        self.settings.setValue('session',encode_session([p for p in self.paths if isinstance(p,Path)],selected,offset))
        self.settings.setValue('volume',self.volume.value()); self.settings.setValue('music_folder',self.music_folder); self.settings.setValue('output_folder',self.output.text()); self.settings.sync()
    def format_changed(self,fmt):
        self.bitrate.setVisible(fmt=="MP3"); self.compression.setVisible(fmt=="FLAC"); self.bitrate_label.setText({"MP3":"MP3 bitrate (kbps)","FLAC":"FLAC compression", "WAV":"PCM 16-bit / 44.1 kHz"}[fmt])

    def update_rip_buttons(self):
        ready=bool(self.cd_tracks) and not (self.pending or self.cover_pending or self.scan_future or self.rip_future or getattr(self,'choosing_release',False))
        self.rip_all_button.setEnabled(ready)
        self.rip_selected_button.setEnabled(ready and bool(self.cd_list.selectedItems()))
    @staticmethod
    def file_row(p):
        return Player.playlist_row(None,p)
    def playlist_row(self,p):
        if isinstance(p,Track):
            m=self.metadata.get(p,{})
            return [str(p.number).zfill(2),self.track_name(p),m.get('artist') or '',duration_text(p.duration),'Audio CD','1411 kbps',m.get('album') or '',(m.get('date') or '')[:4]],p.duration
        tags={}; seconds=None; bitrate=None; mode=""
        try:
            audio=File(p,easy=True)
            if audio is not None:
                tags=audio.tags or {}; seconds=getattr(audio.info,'length',None); bitrate=getattr(audio.info,'bitrate',None); mode=' (VBR)' if getattr(getattr(audio.info,'bitrate_mode',None),'name','')=='VBR' else ''
        except Exception:pass
        if seconds is None:
            try:seconds=miniaudio.get_file_info(str(p)).duration
            except Exception:pass
        if p.suffix.lower()=='.wav':
            try:
                from mutagen.wave import WAVE
                w=WAVE(p); bitrate=w.info.sample_rate*w.info.bits_per_sample*w.info.channels
                tags={k:[str(w.tags.get(v,''))] for k,v in [('title','TIT2'),('artist','TPE1'),('tracknumber','TRCK'),('album','TALB'),('date','TDRC')] } if w.tags else {}
            except Exception:pass
        def tag(key,default=''):
            values=tags.get(key); return str(values[0]) if values else default
        number=tag('tracknumber').split('/')[0]
        if number.isdigit():number=number.zfill(2)
        return [number or '—',tag('title',p.stem),tag('artist'),duration_text(seconds) if seconds is not None else '—',p.suffix[1:].upper(),f"{round(bitrate/1000)} kbps{mode}" if bitrate else "—",tag('album'),tag('date')[:4]],seconds
    def append_playlist(self,p):
        values,seconds=self.playlist_row(p); self.add_playlist_item(values,seconds)
    def add_playlist_item(self,values,seconds):
        item=QTreeWidgetItem(values); item.setData(0,Qt.UserRole,seconds)
        item.setData(0,Qt.UserRole+1,self.serial); self.serial+=1
        item.setFlags(item.flags() & ~Qt.ItemIsDropEnabled)
        self.list.addTopLevelItem(item)
        self.list.header().setSortIndicatorShown(False); self.sort_column=-1
    def sort_playlist(self,column):
        if self.loader:return
        self.sort_reverse=not self.sort_reverse if self.sort_column==column else False
        self.sort_column=column
        rows=sorted(range(len(self.paths)),key=lambda i:sort_key(self.list.item(i).text(column),column,self.list.item(i).data(0,Qt.UserRole)),reverse=self.sort_reverse)
        self.reorder_playlist(rows,True)
        self.list.header().setSortIndicator(column,Qt.DescendingOrder if self.sort_reverse else Qt.AscendingOrder)
        self.list.header().setSortIndicatorShown(True)
    def restore_order(self):
        self.reorder_playlist(sorted(range(len(self.paths)),key=lambda i:self.list.item(i).data(0,Qt.UserRole+1)))
    def reorder_playlist(self,rows,sorting=False):
        if self.loader or (not sorting and self.search.text().strip() and self.sender() is self.list):return
        if sorted(rows)!=list(range(len(self.paths))):return
        current=self.list.currentRow(); selected={self.list.indexOfTopLevelItem(i) for i in self.list.selectedItems()}
        self.list.blockSignals(True); self.list.setUpdatesEnabled(False)
        try:
            items=[self.list.takeTopLevelItem(0) for _ in rows]
            self.paths[:]=[self.paths[i] for i in rows]
            self.index=rows.index(self.index) if self.index in rows else -1
            self.list.addTopLevelItems([items[i] for i in rows])
            if current in rows:self.list.setCurrentRow(rows.index(current))
            for i,old in enumerate(rows):self.list.item(i).setSelected(old in selected)
        finally:self.list.blockSignals(False); self.list.setUpdatesEnabled(True)
        if not sorting:self.sort_column=-1; self.list.header().setSortIndicatorShown(False)
        self.update_playlist_summary(); self.highlight_playing(); self.preview_selection()
    def update_playlist_summary(self):
        durations=[self.list.item(i).data(0,Qt.UserRole) for i in range(len(self.paths))]
        query=self.search.text()
        visible=0; visible_duration=0
        self.list.setDragEnabled(not self.loader and not query.strip())
        for i in range(len(self.paths)):
            item=self.list.item(i); match=matches_filter([item.text(c) for c in (1,2,6,7)],query)
            if not match:item.setSelected(False)
            item.setHidden(not match); visible+=int(match)
            if match:visible_duration+=durations[i] or 0
            for c in range(8):item.setToolTip(c,item.text(c))
        current=self.list.currentItem()
        if query.strip() and (current is None or current.isHidden()):
            first=next((self.list.item(i) for i in range(len(self.paths)) if not self.list.item(i).isHidden() and not self.list.item(i).isDisabled()),None)
            if first is not None:self.list.setCurrentItem(first)
        unknown=sum(d is None for d in durations)
        self.playlist_summary.setText((f'Showing {visible} / ' if query.strip() else '')+f'{len(durations)} tracks · {total_duration(sum(d or 0 for d in durations))}'+(f' (+ {unknown} unknown)' if unknown else '')+(f' · Matches: {total_duration(visible_duration)}' if query.strip() else ''))
    def highlight_playing(self):
        for i in range(len(self.paths)):
            item=self.list.item(i)
            if item is None: continue
            active=i==self.index and self.device is not None
            number=item.text(0).removeprefix('▶ '); item.setText(0,('▶ ' if active else '')+number)
            for c in range(8):
                item.setBackground(c,QBrush(QColor('#d5efda')) if active else QBrush())
                item.setForeground(c,QBrush(QColor('#164d24')) if active else QBrush(QColor('#888888')) if self.cd_busy(self.paths[i]) else QBrush())
            item.setDisabled(self.cd_busy(self.paths[i]))
    def browse_output(self):
        p=QFileDialog.getExistingDirectory(self,'Select output folder',self.output.text())
        if p:self.output.setText(p)
    def cd_busy(self,p):
        return isinstance(p,Track) and bool(self.rip_future)
    def start_rip(self,all_tracks):
        if self.rip_future or getattr(self,"choosing_release",False):return
        tracks=list(self.cd_tracks) if all_tracks else [self.cd_tracks[i.row()] for i in sorted(self.cd_list.selectedIndexes(),key=lambda i:i.row())]
        if not tracks or not self.output.text().strip():
            QMessageBox.warning(self,'Ripping','Select tracks and an output folder.'); return
        if self.pending or self.cover_pending or self.scan_future:
            QMessageBox.information(self,'Ripping','Wait for the metadata and cover lookup to finish.'); return
        try:
            for module in {"MP3":("lameenc",),"FLAC":("soundfile","numpy"),"WAV":()}[self.output_format.currentText()]:import_module(module)
            if self.tags.isChecked() or self.picture.isChecked():import_module("mutagen")
        except Exception as e:
            QMessageBox.warning(self,"Ripping unavailable",f"Required encoder unavailable: {e}\nInstall dependencies: python -m pip install -r requirements.txt"); return
        self.stop_cd_only(); self.rip_cancel.clear(); self.track_progress.setValue(0); self.total_progress.setValue(0)
        self.rip_started=monotonic(); self.rip_read=0; self.rip_total=0; self.rip_jobs=tracks; self.rip_states={t:"pending" for t in tracks}; self.rip_base=[self.cd_list.item(i).text().split("  [")[0] for i in range(len(self.cd_tracks))]
        for i,t in enumerate(self.cd_tracks):
            item=self.cd_list.item(i); item.setText(self.rip_base[i]); item.setBackground(QBrush()); item.setForeground(QBrush())
            if t in self.rip_states:item.setText(self.rip_base[i]+"  [Pending]")
        self.cd_list.clearSelection()
        for w in self.rip_controls:w.setEnabled(False)
        self.update_rip_stats()
        self.cancel_button.setEnabled(True); self.rip_label.setText('Starting...')
        self.rip_future=self.rip_executor.submit(rip_tracks,tracks,dict(self.metadata),dict(self.art),self.output.text(),int(self.bitrate.currentText()),self.organize.isChecked(),self.tags.isChecked(),self.picture.isChecked(),self.rip_cancel,self.rip_progress.emit,self.output_format.currentText(),int(self.compression.currentText()))
        self.highlight_playing()
    def update_rip_progress(self,t,title,track,total,state,read):
        previous_state=self.rip_states.get(t)
        self.rip_read+=read; self.rip_total=total; self.rip_states[t]=state
        i=self.cd_tracks.index(t); item=self.cd_list.item(i)
        labels={"ripping":"Ripping...","completed":"✓ Completed","skipped":"Skipped","failed":"Failed","cancelled":"Cancelled"}
        colors={"ripping":"#EFD2AD","completed":"#D4EDDA","failed":"#f8d7da","skipped":"#eeeeee","cancelled":"#fff0cc"}
        item.setText(self.rip_base[i]+"  ["+labels[state]+"]")
        item.setBackground(QColor(colors[state])); item.setForeground(QColor("#a00000" if state=="failed" else "#795020" if state=="ripping" else "#164d24" if state=="completed" else "#333333"))
        if state=="ripping" and previous_state!="ripping" and self.follow_rip.isChecked():
            self.cd_list.scrollToItem(item,QAbstractItemView.PositionAtCenter)
        self.rip_label.setText(f'{labels[state]} — Track {t.number:02d}: {title} ({self.rip_jobs.index(t)+1}/{len(self.rip_jobs)})')
        self.track_progress.setValue(track); self.total_progress.setValue(total); self.update_rip_stats()
    def update_rip_stats(self):
        elapsed=max(0,monotonic()-self.rip_started)
        fmt=lambda s:f'{int(s)//60:02}:{int(s)%60:02}'
        eta=fmt(elapsed*(100-self.rip_total)/self.rip_total) if self.rip_total>0 else '--'
        speed=f'{self.rip_read/75/elapsed:.1f}x' if elapsed>0 and self.rip_read else '--'
        self.rip_stats.setText(f'Elapsed: {fmt(elapsed)} | ETA: {eta} | Avg. speed: {speed}')
        states=list(self.rip_states.values())
        self.rip_counts.setText(' | '.join(f'{states.count(k)} {k}' for k in ('completed','ripping','pending','skipped','failed','cancelled')))

    def poll_rip(self):
        if not self.rip_future or not self.rip_future.done():return
        future=self.rip_future; self.rip_future=None; self.highlight_playing()
        for w in self.rip_controls:w.setEnabled(True)
        self.cd_list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.format_changed(self.output_format.currentText()); self.update_rip_buttons(); self.update_rip_stats()
        self.tabs.setTabEnabled(0,True); self.cancel_button.setEnabled(False)
        try:
            saved,skipped,errors,cancelled=future.result()
            summary=f'Saved: {saved} | Skipped: {skipped} | Errors: {len(errors)}'
            self.rip_label.setText(('Cancelled. ' if cancelled else 'Finished. ')+summary)
            if cancelled:self.rip_stats.setText(self.rip_stats.text().split(" | ETA:")[0]+" | ETA: -- | Avg. speed: "+self.rip_stats.text().split("Avg. speed: ")[-1])
            elif not errors:self.total_progress.setValue(100)
            QMessageBox.information(self,'Ripping result',self.rip_label.text()+'\n'+'\n'.join(errors))
        except Exception as e:self.rip_label.setText(str(e)); QMessageBox.warning(self,'Ripping error',str(e))
    def invalidate_cd(self):
        self.generation+=1
        for f in (self.pending,self.cover_pending[1] if self.cover_pending else None):
            if f:f.cancel()
        self.pending=None; self.cover_pending=None
        current=self.paths[self.index] if 0<=self.index<len(self.paths) else None
        if isinstance(current,Track):
            self.close_device(); self.ended=False; self.paused=False; self.frames=0; self.duration=0; self.index=-1
            self.cover.clear(); self.cover.setText('No cover'); self.info.setText('CD removed'); self.seek.setRange(0,0)
        self.list.blockSignals(True)
        for i in range(len(self.paths)-1,-1,-1):
            if isinstance(self.paths[i],Track):self.paths.pop(i); self.list.takeItem(i)
        if current is not None and not isinstance(current,Track):self.index=self.paths.index(current)
        self.list.blockSignals(False); self.order.prune(self.paths); self.highlight_playing()
        self.cd_tracks=[]; self.cd_list.clear(); self.metadata.clear(); self.art.clear(); self.update_playlist_summary(); self.update_rip_buttons()
        self.cd_cover.clear(); self.cd_cover.setText('No cover art'); self.cd_album.setText('No audio CD'); self.cover_status.setText('Cover art: not available'); self.preview_selection()
    def drive_changed(self,*args):
        self.scan_epoch+=1; self.invalidate_cd(); self.refresh_cd()
    def refresh_cd(self):
        self.force_scan=True; self.next_scan=0; self.scan_cd()
    @staticmethod
    def read_disc(preferred):
        available=drives(); selected=preferred if preferred in available else (available[0] if available else '')
        if not selected:return available,selected,[], 'No CD drive found.'
        try:
            with CD(selected) as cd: tracks=cd.toc(selected)
            return available,selected,tracks,''
        except Exception as e:return available,selected,[],str(e)
    def scan_cd(self):
        if self.closing:return
        if getattr(self,"choosing_release",False) or self.scan_future or self.rip_future or monotonic()<self.next_scan:return
        # Avoid concurrent raw reads while playing a CD.
        if self.device and 0<=self.index<len(self.paths) and isinstance(self.paths[self.index],Track):return
        self.scan_token=self.scan_epoch; self.scan_forced=self.force_scan; self.force_scan=False
        self.scan_future=self.scan_executor.submit(self.read_disc,self.drive.currentText()); self.update_rip_buttons()
    def poll_scan(self):
        if getattr(self,"choosing_release",False) or not self.scan_future or not self.scan_future.done():return
        f=self.scan_future; self.scan_future=None; self.next_scan=monotonic()+2
        if self.scan_token!=self.scan_epoch or self.rip_future:return
        try: available,selected,tracks,error=f.result()
        except Exception as e:self.cd_status.setText(str(e)); return
        self.drive.blockSignals(True)
        if available!=[self.drive.itemText(i) for i in range(self.drive.count())]:self.drive.clear(); self.drive.addItems(available)
        self.drive.setCurrentText(selected); self.drive.blockSignals(False)
        if tracks==self.cd_tracks:
            if not tracks:self.cd_status.setText('Insert an audio CD.' if selected else 'No CD drive found.')
            elif self.scan_forced and not self.pending and not self.cover_pending:self.lookup_cd()
            return
        self.invalidate_cd(); self.cd_tracks=tracks
        for t in tracks:
            sec=int(t.duration); self.cd_list.addItem(f'{t.name}   {sec//60:02}:{sec%60:02}',t.number)
        if tracks:
            self.cd_list.setCurrentRow(0); self.add_cd(); self.cd_album.setText(f'{len(tracks)} audio tracks'); self.lookup_cd()
        else:self.cd_status.setText('Insert an audio CD.' if selected else 'No CD drive found.')
    def add_cd(self):
        for t in self.cd_tracks:
            if t not in self.paths:self.paths.append(t); self.append_playlist(t)
        if self.list.currentRow()<0 and self.paths:self.list.setCurrentRow(0)
        self.update_playlist_summary(); self.preview_selection()
    def play_cd(self):
        i=self.cd_list.currentRow()
        if 0<=i<len(self.cd_tracks):
            self.add_cd(); self.play(self.paths.index(self.cd_tracks[i])); self.tabs.setCurrentIndex(0)
    def stop_cd_only(self):
        if 0<=self.index<len(self.paths) and isinstance(self.paths[self.index],Track):self.stop()
    def eject_cd(self):
        if self.rip_future:return
        self.stop_cd_only()
        try:
            with CD(self.drive.currentText()) as cd:cd.eject()
            self.scan_epoch+=1; self.invalidate_cd(); self.cd_status.setText('CD ejected.'); self.next_scan=monotonic()+2
        except Exception as e:self.cd_status.setText(str(e))
    def add(self,paths,folder=None):
        if self.loader or (not paths and not folder):return
        self.loader=LibraryLoader(paths,folder,set(self.paths),self.file_row,self)
        self.load_dialog=LoadingDialog(self.loader.cancel,self)
        for b in self.load_buttons:b.setEnabled(False)
        self.list.setDragEnabled(False); self.load_dialog.show()
        self.load_dialog.move(self.frameGeometry().center()-self.load_dialog.rect().center())
        self.loader.start()
    def poll_library(self):
        if not self.loader:return
        for _ in range(2):
            try:message=self.loader.messages.get_nowait()
            except Empty:break
            if message[0]=='error':QMessageBox.warning(self,'Library loading',message[1]); continue
            _,batch,i,total,started=message
            self.list.setUpdatesEnabled(False); self.list.blockSignals(True)
            try:
                for p,values,seconds in batch:
                    self.paths.append(p); self.add_playlist_item(values,seconds)
            finally:self.list.blockSignals(False); self.list.setUpdatesEnabled(True)
            if self.list.currentRow()<0 and self.paths:self.list.setCurrentRow(0)
            elapsed=monotonic()-started
            if not self.loader.cancel.is_set():
                self.load_dialog.update_progress(batch[-1][1][1],i,total,elapsed)
            self.update_playlist_summary()
        if self.loader.isFinished() and self.loader.messages.empty():
            self.load_dialog.hide(); self.load_dialog.deleteLater(); self.loader.deleteLater(); self.loader=None; self.load_dialog=None
            for b in self.load_buttons:b.setEnabled(True)
            self.update_playlist_summary(); self.finish_restore()
    def add_files(self):
        paths=QFileDialog.getOpenFileNames(self,'Select audio files',self.music_folder,'Audio (*.mp3 *.wav *.flac *.ogg)')[0]
        if paths:self.music_folder=str(Path(paths[0]).parent); self.add(paths)
    def add_folder(self):
        p=QFileDialog.getExistingDirectory(self,'Select music folder',self.music_folder)
        if p:self.music_folder=p; self.add([],Path(p))
    def open_playlist(self):
        if self.loader:return
        filenames,_=QFileDialog.getOpenFileNames(self,'Load playlists','','Playlists (*.m3u8 *.m3u)')
        if not filenames:return
        try:paths,skipped=load_playlists(filenames)
        except (OSError,ValueError) as e:
            QMessageBox.warning(self,'Load playlist',str(e)); return
        if skipped:
            QMessageBox.warning(self,'Load playlist',f'{len(skipped)} missing or unsupported entries will be skipped.\n'+'\n'.join(skipped[:10]))
        if not paths:return
        if self.paths:
            dialog=QMessageBox(self); dialog.setWindowTitle('Load playlist'); dialog.setText('Replace the current playlist or append the selected playlists?')
            replace=dialog.addButton('Replace playlist',QMessageBox.DestructiveRole)
            append=dialog.addButton('Append to playlist',QMessageBox.AcceptRole)
            cancel=dialog.addButton(QMessageBox.Cancel); dialog.setDefaultButton(append); dialog.setEscapeButton(cancel); dialog.exec_()
            if dialog.clickedButton()==replace:self.clear()
            elif dialog.clickedButton()!=append:return
        self.add(paths)
    def write_playlist(self):
        if self.loader:return
        paths=[p for p in self.paths if not isinstance(p,Track)]
        if len(paths)!=len(self.paths):
            QMessageBox.information(self,'Save playlist','Audio CD tracks will not be saved. Only local audio files are supported.')
        filename,_=QFileDialog.getSaveFileName(self,'Save playlist','','M3U8 playlist (*.m3u8)')
        if not filename:return
        if not filename.lower().endswith('.m3u8'):
            filename+='.m3u8'
            if Path(filename).exists() and QMessageBox.question(self,'Overwrite playlist','Replace the existing playlist?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
        try:save_playlist(filename,paths)
        except (OSError,ValueError) as e:QMessageBox.warning(self,'Save playlist',str(e))
    def clear(self):
        if self.loader:return
        self.stop(); self.paths.clear(); self.order.reset(); self.list.clear(); self.update_playlist_summary(); self.index=-1; self.info.setText('Add music to begin'); self.cover.clear(); self.cover.setText('No cover'); self.duration=0; self.seek.setRange(0,0)
    def clear_selected(self):
        if self.loader:return
        rows=sorted({self.list.indexOfTopLevelItem(item) for item in self.list.selectedItems() if not item.isHidden()}-{-1})
        self.remove_rows(rows)
    def remove_rows(self,rows):
        if not rows:return
        removed=set(rows); old_index=self.index
        if old_index in removed:
            self.stop(); self.index=-1; self.duration=0; self.seek.setRange(0,0)
        elif old_index>=0:
            self.index=old_index-sum(i<old_index for i in rows)
        self.list.blockSignals(True)
        try:
            for i in reversed(rows):
                self.paths.pop(i); self.list.takeItem(i)
            self.list.clearSelection()
            if self.paths:self.list.setCurrentRow(min(rows[0],len(self.paths)-1))
        finally:self.list.blockSignals(False)
        self.order.prune(self.paths); self.highlight_playing(); self.update_playlist_summary(); self.preview_selection()
    def remove_duplicates(self):
        if self.loader:return
        entries=[]
        for i,p in enumerate(self.paths):
            item=self.list.item(i)
            entries.append(('', '', '', None) if isinstance(p,Track) else (item.text(1),item.text(2),item.text(6),item.data(0,Qt.UserRole),item.text(4)))
        rows=duplicate_rows(entries,self.index if self.device is not None else -1)
        if not rows:
            QMessageBox.information(self,'Remove duplicates','No matching duplicates found.'); return
        choice,ok=QInputDialog.getItem(self,'Remove duplicates','Select which audio format to keep:',list(DUPLICATE_PREFERENCES),0,False)
        if not ok:return
        rows=duplicate_rows(entries,self.index if self.device is not None else -1,DUPLICATE_PREFERENCES[choice])
        preview='\n'.join(f'{self.list.item(i).text(2)} - {self.list.item(i).text(1)} ({self.list.item(i).text(4)})' for i in rows[:10])
        if len(rows)>10:preview+=f'\n... and {len(rows)-10} more'
        if QMessageBox.question(self,'Remove duplicates',f'Remove {len(rows)} possible duplicates from the entire playlist?\nPreference: {choice}\nThe playing track takes priority.\nMatches use title, artist, album and rounded duration, not audio content. Files will not be deleted.\n\n{preview}',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            self.remove_rows(rows)
    def show_statistics(self):
        if self.loader:return
        entries=[]; visible=[]
        for i in range(len(self.paths)):
            item=self.list.item(i); entry=(item.text(2),item.text(6),item.text(4),item.data(0,Qt.UserRole))
            entries.append(entry)
            if not item.isHidden():visible.append(entry)
        message=describe_statistics('Entire playlist',entries)
        if self.search.text().strip():message+='\n\n'+describe_statistics('Filtered playlist',visible)
        QMessageBox.information(self,'Playlist statistics',message)
    def close_device(self):
        if self.device:
            self.device.close(); self.device=None
        if self.stream is not None:self.stream.close()
        self.stream=None; self.highlight_playing()
    def stop(self):
        self.resume_path=None; self.resume_offset=0; self.close_device(); self.frames=0; self.ended=False; self.paused=False; self.seek.setValue(0); self.preview_selection()
    def start_selected(self):
        i=self.list.currentRow()
        if i>=0 and not self.list.item(i).isHidden():self.play(i,self.resume_offset if self.paths[i]==self.resume_path else 0)
    def preview_selection(self,*args):
        # While playing, keep the actual playing track in the Now Playing panel.
        i=self.index if self.device is not None else self.list.currentRow()
        if not 0<=i<len(self.paths):
            self.cover.clear(); self.cover.setText('No cover'); self.info.setText('Add music to begin'); return
        p=self.paths[i]
        if self.device is None and self.resume_path is not None and p!=self.resume_path:
            self.resume_path=None; self.resume_offset=0; self.frames=0; self.duration=0; self.seek.setRange(0,0)
        if isinstance(p,Track):self.show_cd_metadata(p)
        else:self.show_metadata(p)
    def toggle_shuffle(self,enabled):
        self.shuffle=enabled; self.shuffle_button.setText('Shuffle: ON' if enabled else 'Shuffle: OFF')
        self.order.reset(self.paths[self.index] if 0<=self.index<len(self.paths) else None)
        self.settings.setValue('shuffle',enabled)
    def cycle_repeat(self):
        modes=('OFF','ALL','ONE'); self.repeat=modes[(modes.index(self.repeat)+1)%3]
        self.repeat_button.setText('Repeat: '+self.repeat); self.settings.setValue('repeat',self.repeat)
    def move(self,n,automatic=False):
        if not self.paths:return
        if automatic and self.repeat=='ONE' and 0<=self.index<len(self.paths) and not self.cd_busy(self.paths[self.index]):self.play(self.index); return
        if self.shuffle:
            current=self.paths[self.index] if 0<=self.index<len(self.paths) else None
            target=self.order.step([p for p in self.paths if not (self.rip_future and isinstance(p,Track))],current,n,self.repeat=='ALL')
            if target is not None:self.play(self.paths.index(target))
        else:
            i=self.index+n
            if self.repeat=='ALL':i%=len(self.paths)
            for _ in range(len(self.paths)):
                if not 0<=i<len(self.paths):break
                if not (self.rip_future and isinstance(self.paths[i],Track)):
                    self.play(i); break
                i+=n
                if self.repeat=='ALL':i%=len(self.paths)
    def play(self,i,offset=0):
        if not 0<=i<len(self.paths):return
        if self.cd_busy(self.paths[i]):
            QMessageBox.information(self,"Playback","CD drive is busy ripping."); return
        self.resume_path=None; self.resume_offset=0; self.close_device(); self.index=i; self.list.setCurrentRow(i);
        if self.shuffle:self.order.record(self.paths[i])
        self.frames=int(offset*RATE); self.ended=False; self.paused=False
        try:
            p=self.paths[i]
            if isinstance(p,Track):
                self.duration=p.duration; self.show_cd_metadata(p)
                self.stream=stream_track(p,self.frames); next(self.stream)
            else:
                info=miniaudio.get_file_info(str(p)); self.duration=info.duration; self.show_metadata(p)
                self.stream=miniaudio.stream_file(str(p),output_format=miniaudio.SampleFormat.SIGNED16,nchannels=2,sample_rate=RATE,seek_frame=self.frames)
            self.seek.setRange(0,int(self.duration))
            self.device=miniaudio.PlaybackDevice(output_format=miniaudio.SampleFormat.SIGNED16,nchannels=2,sample_rate=RATE)
            generator=self.audio_generator(); next(generator); self.device.start(generator); self.highlight_playing()
        except Exception as e:
            self.close_device(); QMessageBox.warning(self,'Playback error',str(e))
    def audio_generator(self):
        # miniaudio expects a primed generator; the first yield receives frame count.
        requested=yield b''
        while True:
            try: samples=self.stream.send(requested)
            except StopIteration:
                self.ended=True; return
            except Exception as e:
                self.error=str(e); return
            if not samples:self.ended=True; return
            self.frames+=len(samples)//2
            gain=self.gain
            if gain!=1:samples=array('h',(int(s*gain) for s in samples))
            requested=yield samples
    def pause(self):
        if self.device and not self.paused:
            self.device.stop(); self.paused=True
        elif self.paused:self.play(self.index,self.frames/RATE)
    def seek_to(self):
        if self.device is None:
            if self.resume_path is not None and self.list.currentRow()>=0 and self.paths[self.list.currentRow()]==self.resume_path:
                self.resume_offset=self.seek.value(); self.frames=int(self.resume_offset*RATE)
            return
        if self.index>=0:
            paused=self.paused; self.play(self.index,self.seek.value())
            if paused and self.device:self.pause()
    def track_name(self,t):
        return self.metadata.get(t,{}).get('names',{}).get(str(t.number)) or t.name
    def show_cd_metadata(self,t):
        m=self.metadata.get(t,{})
        self.cover.clear(); self.cover.setText('Audio CD')
        self.info.setText('\n'.join(filter(None,[self.track_name(t),m.get('artist'),m.get('album'),m.get('date','')[:4],'Audio CD'])))
        data=self.art.get(m.get('id'))
        if data:
            pix=QPixmap()
            if pix.loadFromData(data):self.cover.setPixmap(pix.scaled(140,140,Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def lookup_cd(self):
        if not self.cd_tracks or self.pending:return
        try:
            saved=custom_metadata(self.cd_tracks)
            if saved:
                self.apply_cd_edit(*saved); return
        except Exception as e:self.cd_status.setText(str(e))
        self.cd_status.setText('Looking up CD metadata...'); self.cover_status.setText('Searching for album metadata...')
        self.pending=self.executor.submit(lookup,tuple(self.cd_tracks)); self.update_rip_buttons()
    def poll_metadata(self):
        if self.pending and self.pending.done():
            future=self.pending; self.pending=None
            try:
                results=future.result()
                if not results:self.cd_status.setText('No matching CD found.'); self.cover_status.setText('Cover art not found'); return
                m=results[0]
                if len(results)>1:
                    labels=[f"{i+1}. {r['artist']} – {r['album']} ({r['date']} {r['country']}, Δ {r.get('score',0):.1f}s)" for i,r in enumerate(results)]
                    self.choosing_release=True; self.update_rip_buttons(); self.next_scan=monotonic()+60
                    choice,ok=QInputDialog.getItem(self,'Select release','Matching CD releases:',labels,0,False)
                    self.choosing_release=False; self.next_scan=monotonic()+2
                    if not ok:self.cd_status.setText('Lookup cancelled.'); self.cover_status.setText('Lookup cancelled'); return
                    m=results[labels.index(choice)]
                for i,t in enumerate(self.cd_tracks):
                    self.metadata[t]=m; sec=int(t.duration)
                    self.cd_list.item(i).setText(f'{t.number:02d}. {self.track_name(t)}   {sec//60:02}:{sec%60:02}')
                for i,t in enumerate(self.paths):
                    if isinstance(t,Track) and t in self.cd_tracks:
                        self.list.item(i).setText(1,self.track_name(t)); self.list.item(i).setText(2,m.get("artist") or ""); self.list.item(i).setText(6,m.get("album") or ""); self.list.item(i).setText(7,(m.get("date") or "")[:4])
                self.cd_status.setText(f"{m['artist']} – {m['album']}")
                self.cd_album.setText(f"{m['album']}\n{m['artist']} · {m['date'][:4]}\n{len(self.cd_tracks)} tracks"); self.cover_status.setText('Searching for cover art...'); self.cd_cover.clear(); self.cd_cover.setText('Searching...')
                self.cover_pending=(m['id'],self.executor.submit(cover,m))
                self.update_playlist_summary(); self.preview_selection()
            except Exception as e:self.cd_status.setText(f'Metadata lookup failed: {e}'); self.cover_status.setText('Metadata lookup failed')
        if self.cover_pending and self.cover_pending[1].done():
            key,future=self.cover_pending; self.cover_pending=None
            try:
                self.art[key]=future.result()
                pix=QPixmap()
                if self.art[key] and pix.loadFromData(self.art[key]):
                    self.cd_cover.setPixmap(pix.scaled(160,160,Qt.KeepAspectRatio,Qt.SmoothTransformation)); self.cover_status.setText('Cover art found · Cover Art Archive')
                else:self.cd_cover.setText('No cover art'); self.cover_status.setText('Cover art not found')
                self.update_playlist_summary(); self.preview_selection()
            except Exception as e:self.cd_status.setText(f'Cover lookup failed: {e}'); self.cd_cover.setText('No cover art'); self.cover_status.setText('Cover lookup failed')
    def apply_cd_edit(self,m,data):
        for i,t in enumerate(self.cd_tracks):
            self.metadata[t]=m; self.cd_list.item(i).setText(f'{t.number:02d}. {self.track_name(t)}   {duration_text(t.duration)}')
        self.art[m['id']]=data
        for i,t in enumerate(self.paths):
            if isinstance(t,Track) and t in self.cd_tracks:
                self.list.item(i).setText(1,self.track_name(t)); self.list.item(i).setText(2,m.get('artist','')); self.list.item(i).setText(6,m.get('album','')); self.list.item(i).setText(7,(m.get('date') or '')[:4])
        self.cd_album.setText(f"{m.get('album','')}\n{m.get('artist','')} · {m.get('date','')}\n{len(self.cd_tracks)} tracks")
        self.cd_status.setText(f"{m.get('artist','')} – {m.get('album','')}"); self.cd_cover.clear(); self.cd_cover.setText('No cover art'); pix=QPixmap()
        if data and pix.loadFromData(data):self.cd_cover.setPixmap(pix.scaled(160,160,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.cover_status.setText('Custom cover art' if data else 'Cover art not found'); self.update_playlist_summary(); self.preview_selection()
    def edit_metadata(self,cd_mode):
        i=self.list.currentRow(); p=self.paths[i] if 0<=i<len(self.paths) else None
        if cd_mode or isinstance(p,Track):
            if not self.cd_tracks or self.pending or self.cover_pending or self.rip_future or self.scan_future:
                QMessageBox.information(self,'Metadata','Wait until the CD is ready.'); return
            tracks=list(self.cd_tracks); m=dict(self.metadata.get(tracks[0],{})); data=self.art.get(m.get('id'),b'')
            self.choosing_release=True
            try:
                dlg=MetadataEditor(self,m,[(t.number,self.track_name(t),duration_text(t.duration)) for t in tracks],data,tracks)
                
                if dlg.exec_():
                    fields,names,data=dlg.values(); m.update(fields); m['id']='custom-'+disc_id(tracks); m['names']={str(t.number):name for t,name in zip(tracks,names)}
                    save_custom(tracks,m,data); self.apply_cd_edit(m,data)
                elif dlg.reload_requested:
                    self.metadata.clear(); self.art.clear(); self.cd_cover.clear(); self.cd_cover.setText('No cover art')
                    self.cd_album.setText(f'{len(tracks)} audio tracks')
                    for j,t in enumerate(tracks):self.cd_list.item(j).setText(f'{t.number:02d}. {t.name}   {duration_text(t.duration)}')
                    for j,t in enumerate(self.paths):
                        if isinstance(t,Track):self.list.item(j).setText(1,t.name); self.list.item(j).setText(2,''); self.list.item(j).setText(6,''); self.list.item(j).setText(7,'')
                    self.lookup_cd()
            except Exception as e:QMessageBox.warning(self,'Metadata',str(e))
            finally:self.choosing_release=False; self.next_scan=monotonic()+2; self.update_rip_buttons()
        elif p is not None and p.suffix.lower() in FORMATS:
            if self.device is not None or self.loader:
                QMessageBox.information(self,'Metadata','Stop playback and wait for loading to finish before editing files.'); return
            from file_metadata import read_file, write_file
            from types import SimpleNamespace
            try:
                fields,art=read_file(p)
                selected=[self.paths[self.list.indexOfTopLevelItem(item)] for item in self.list.selectedItems()]
                selected=[x for x in selected if isinstance(x,Path) and x.suffix.lower() in FORMATS]
                choices=['Current track','Selected tracks','Entire album']
                choice,ok=QInputDialog.getItem(self,'Edit Metadata','Choose files to edit:',choices,0,False)
                if not ok:return
                files=[p]
                if choice==choices[1]:files=list(dict.fromkeys(selected)) or [p]
                elif choice==choices[2] and fields['album']:
                    files=[]
                    for x in self.paths:
                        if not isinstance(x,Path) or x.suffix.lower() not in FORMATS:continue
                        try:
                            f,_=read_file(x)
                            if (f['album'],f['artist'])==(fields['album'],fields['artist']):files.append(x)
                        except Exception:continue
                    files=list(dict.fromkeys(files)) or [p]
                rows=[]; search_tracks=[]
                for j,x in enumerate(files):
                    row,seconds=self.playlist_row(x); rows.append((row[0],row[1],row[3])); search_tracks.append(SimpleNamespace(number=j+1,duration=seconds or 0))
                dlg=MetadataEditor(self,fields,rows,art,search_tracks=search_tracks)
                if not dlg.exec_():return
                updated,names,data=dlg.values()
                changes={k:v for k,v in updated.items() if v!=fields[k]}
                if QMessageBox.question(self,'Save tags',f'Update metadata in {len(files)} audio file(s)?',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
                errors=[]; saved=0
                for x,name in zip(files,names):
                    try:
                        write_file(x,changes,name,data if data!=dlg.original else None); saved+=1
                        item=self.list.item(self.paths.index(x)); values,_=self.playlist_row(x)
                        for c,v in enumerate(values):item.setText(c,v)
                    except Exception as e:errors.append(f'{x.name}: {e}')
                self.highlight_playing(); self.update_playlist_summary(); self.preview_selection()
                if errors:QMessageBox.warning(self,'Save tags',f'Saved {saved}/{len(files)} files.\n'+'\n'.join(errors))
            except Exception as e:QMessageBox.warning(self,'Metadata',str(e))
        else:QMessageBox.information(self,'Metadata','Select an audio CD or supported audio file.')
    def tick(self):
        if self.closing:return
        self.poll_library(); self.poll_metadata(); self.poll_rip(); self.poll_scan(); self.scan_cd(); self.update_rip_buttons()
        if self.rip_future:self.update_rip_stats()
        if self.error:
            error=self.error; self.error=None; self.close_device(); QMessageBox.warning(self,"Playback error",error); return
        if self.ended:
            self.ended=False; self.close_device()
            self.move(1,automatic=True)
        pos=min(self.frames/RATE,self.duration)
        if not self.seek.isSliderDown():self.seek.setValue(int(pos))
        fmt=lambda s:f'{int(s)//60:02}:{int(s)%60:02}'
        self.time.setText(f'{fmt(pos)} / {fmt(self.duration)}')
    def show_metadata(self,p):
        self.cover.clear(); self.cover.setText('No cover'); self.info.setText(p.name)
        try:
            easy=File(p,easy=True); raw=File(p)
            if p.suffix.lower()=='.wav' and raw is not None and raw.tags:
                self.info.setText('\n'.join([str(raw.tags.get(k,default)) for k,default in [('TIT2',p.stem),('TPE1','Unknown artist'),('TALB','Unknown album')]]+['WAV']))
            elif easy:
                self.info.setText('\n'.join([easy.get('title',[p.stem])[0],easy.get('artist',['Unknown artist'])[0],easy.get('album',['Unknown album'])[0],p.suffix.upper()[1:]]))
            pictures=getattr(raw,'pictures',[])
            if p.suffix.lower()=='.ogg':
                from file_metadata import read_file
                _,data=read_file(p)
                if data:
                    pix=QPixmap(); pix.loadFromData(data); self.cover.setPixmap(pix.scaled(140,140,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            if not pictures and getattr(raw,'tags',None) is not None and hasattr(raw.tags,'getall'):pictures=raw.tags.getall('APIC')
            if pictures:
                pix=QPixmap(); pix.loadFromData(pictures[0].data); self.cover.setPixmap(pix.scaled(140,140,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        except Exception:pass
    def closeEvent(self,event):
        if self.closing:event.accept(); return
        if self.rip_future:
            self.rip_cancel.set(); event.ignore(); return
        self.closing=True; self.timer.stop()
        if self.loader:
            self.loader.cancel.set(); self.loader.wait(); self.loader=None
        if self.restoring is None:self.save_session()
        self.settings.setValue('playlist_header',self.list.header().saveState()); self.settings.setValue('cd_header',self.cd_list.header().saveState())
        self.settings.setValue('geometry',self.saveGeometry()); self.scan_executor.shutdown(wait=False,cancel_futures=True); self.close_device(); self.executor.shutdown(wait=False,cancel_futures=True); self.rip_executor.shutdown(wait=False,cancel_futures=True); event.accept()

if __name__=='__main__':
    app=QApplication(sys.argv); apply_theme(app); window=Player(); window.show(); dark_title(window); sys.exit(app.exec_())
