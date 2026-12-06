# SPDX-License-Identifier: GPL-3.0-only
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
from PyQt5.QtCore import Qt, QBuffer, QIODevice, QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QPushButton,QTableWidget,QTableWidgetItem,QFileDialog,QInputDialog,QMessageBox,QApplication,QDialogButtonBox,QHeaderView)
from cd_metadata import fetch, CACHE, clear_cache, disc_id, search_album, cover
import os
from ui_theme import Banner, dark_title

class MetadataEditor(QDialog):
    def __init__(self,parent,metadata,rows,art,tracks=None,search_tracks=None):
        super().__init__(parent); self.setWindowTitle('Edit Metadata'); self.resize(760,700); self.setObjectName('metadataEditor')
        self.tracks=tracks; self.search_tracks=tracks or search_tracks; self.reload_requested=False; self.search_future=None; self.art=art or b''; self.original=self.art; self.future=None; self.pool=ThreadPoolExecutor(max_workers=1)
        root=QVBoxLayout(self); top=QHBoxLayout(); root.addLayout(top); left=QVBoxLayout(); top.addLayout(left)
        self.preview=QLabel(); self.preview.setObjectName("cover"); self.preview.setFixedSize(160,160); self.preview.setAlignment(Qt.AlignCenter); left.addWidget(self.preview)
        for name,fn in [('Load image...',self.load_file),('Load from URL...',self.load_url),('Paste image',self.paste_image),('Remove cover',lambda:self.set_art(b'')),('Restore cover',lambda:self.set_art(self.original))]:
            b=QPushButton(name); b.clicked.connect(fn); left.addWidget(b)
        right=QVBoxLayout(); top.addLayout(right,1); form=QFormLayout(); right.addLayout(form); self.fields={}
        for key,label in [('artist','Album artist'),('album','Album title'),('date','Release year'),('genre','Genre')]:
            field=QLineEdit(metadata.get(key,'') or ''); self.fields[key]=field; form.addRow(label,field)
        logo_row=QHBoxLayout(); logo_row.addStretch(1); logo_row.addWidget(Banner('metadata_banner.png',250,width=280),4); logo_row.addStretch(1); right.addLayout(logo_row); right.addStretch(); left.addStretch()
        self.table=QTableWidget(len(rows),3); self.table.setHorizontalHeaderLabels(['Track no','Title','Duration']); self.table.horizontalHeader().setStretchLastSection(False); self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        for i,row in enumerate(rows):
            for j,value in enumerate(row):
                item=QTableWidgetItem(str(value)); self.table.setItem(i,j,item)
                if j!=1:item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        root.addWidget(self.table,1); b=QPushButton('Paste track list'); b.clicked.connect(self.paste_tracks); root.addWidget(b)
        if tracks:
            tools=QHBoxLayout(); root.addLayout(tools)
            for name,fn in [('Search MusicBrainz',self.search),('Reload metadata',self.reload),('Clear cached metadata',self.reload),('Open cache folder',self.open_cache),('Disc information',self.disc_info),('Clear all cache',lambda:self.reload(True))]:
                b=QPushButton(name); b.clicked.connect(fn); tools.addWidget(b)
                if name=='Search MusicBrainz':self.search_button=b
        elif search_tracks:
            self.search_button=QPushButton("Search MusicBrainz"); self.search_button.clicked.connect(self.search); root.addWidget(self.search_button)
        self.buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.reject); root.addWidget(self.buttons)
        self.timer=QTimer(self); self.timer.timeout.connect(self.poll); self.timer.start(150); self.finished.connect(lambda _:self.pool.shutdown(wait=False,cancel_futures=True)); self.set_art(self.art)
    def showEvent(self,event):
        super().showEvent(event); dark_title(self)
    def open_cache(self):
        try:CACHE.mkdir(parents=True,exist_ok=True); os.startfile(str(CACHE.resolve()))
        except Exception as e:QMessageBox.warning(self,'Cache',str(e))
    def disc_info(self):
        QMessageBox.information(self,'Disc information',f'Disc ID: {disc_id(self.tracks)}\nCache: {CACHE.resolve()}\n'+ '\n'.join(f'{t.number}: LBA {t.start}–{t.end}' for t in self.tracks))
    def reload(self,all_cache=False):
        if self.future or self.search_future:return
        if QMessageBox.question(self,'Clear metadata','Remove saved metadata and reload from MusicBrainz?')!=QMessageBox.Yes:return
        try:clear_cache(None if all_cache else self.tracks); self.reload_requested=True; self.reject()
        except Exception as e:QMessageBox.warning(self,'Cache',str(e))
    def search(self):
        if self.future or self.search_future:return
        artist=self.fields['artist'].text(); album=self.fields['album'].text()
        if not (artist.strip() or album.strip()):return
        self.search_button.setEnabled(False); self.search_button.setText("Searching..."); self.search_future=self.pool.submit(search_album,self.search_tracks,artist,album); self.buttons.button(QDialogButtonBox.Save).setEnabled(False)
    def set_art(self,data):
        self.art=data; self.preview.clear(); self.preview.setText('No cover art'); pix=QPixmap()
        if data and pix.loadFromData(data):self.preview.setPixmap(pix.scaled(160,160,Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def image_data(self,image):
        if image.isNull():raise ValueError('Invalid image')
        image=image.scaled(1200,1200,Qt.KeepAspectRatio,Qt.SmoothTransformation); buf=QBuffer(); buf.open(QIODevice.WriteOnly); image.save(buf,'PNG'); self.set_art(bytes(buf.data()))
    def load_file(self):
        path,_=QFileDialog.getOpenFileName(self,'Cover image','','Images (*.jpg *.jpeg *.png *.webp *.bmp)')
        if path:
            try:self.image_data(QImage(path))
            except Exception as e:QMessageBox.warning(self,'Cover art',str(e))
    def paste_image(self):
        try:self.image_data(QApplication.clipboard().image())
        except Exception as e:QMessageBox.warning(self,'Cover art',str(e))
    def load_url(self):
        if self.future or self.search_future:return
        url,ok=QInputDialog.getText(self,'Cover URL','HTTP(S) image URL:')
        if ok and urlparse(url).scheme in ('http','https'):
            self.future=self.pool.submit(fetch,url); self.buttons.button(QDialogButtonBox.Save).setEnabled(False)
    def poll(self):
        if self.search_future and self.search_future.done():
            f=self.search_future; self.search_future=None; self.search_button.setEnabled(True); self.search_button.setText("Search MusicBrainz"); self.buttons.button(QDialogButtonBox.Save).setEnabled(True)
            try:
                results=f.result()
                if not results:QMessageBox.information(self,'Search','No album releases found.'); return
                labels=[f"{i+1}. {r['artist']} – {r['album']} ({r['date']}, {r.get('track_count',len(self.search_tracks))} tracks, score {r['score']:.1f})" for i,r in enumerate(results)]
                choice,ok=QInputDialog.getItem(self,'Select release','Compare durations (Δ total difference):',labels,0,False)
                if ok:
                    r=results[labels.index(choice)]
                    if r.get('track_count')!=len(self.search_tracks) and QMessageBox.question(self,'Partial match','Track counts differ. Apply album details only, keeping current track titles?',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
                    for k in ('artist','album','date'):self.fields[k].setText(r[k])
                    if self.tracks and r.get('track_count')==len(self.search_tracks):
                        for i,t in enumerate(self.tracks):self.table.item(i,1).setText(r['names'][str(t.number)])
                    self.future=self.pool.submit(cover,r); self.buttons.button(QDialogButtonBox.Save).setEnabled(False)
            except Exception as e:
                if QMessageBox.warning(self,'MusicBrainz search',str(e),QMessageBox.Retry|QMessageBox.Cancel,QMessageBox.Cancel)==QMessageBox.Retry:self.search()
        if self.future and self.future.done():
            f=self.future; self.future=None; self.buttons.button(QDialogButtonBox.Save).setEnabled(True)
            try:
                data=f.result()
                if data:self.image_data(QImage.fromData(data))
            except Exception as e:QMessageBox.warning(self,'Cover art',str(e))
    def paste_tracks(self):
        lines=[s.strip() for s in QApplication.clipboard().text().splitlines() if s.strip()]
        if len(lines)!=self.table.rowCount():QMessageBox.warning(self,'Track list','Paste one title per track, matching the number of rows.'); return
        for i,line in enumerate(lines):self.table.item(i,1).setText(line)
    def values(self):
        return {k:w.text().strip() for k,w in self.fields.items()},[self.table.item(i,1).text().strip() for i in range(self.table.rowCount())],self.art
