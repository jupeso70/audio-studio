# Audio Studio v0.7.0

Experimental Windows desktop music player using PyQt5 and miniaudio. Supports MP3, WAV, FLAC and OGG Vorbis files, a playlist, playback controls, volume, seeking and basic metadata (embedded MP3/FLAC artwork). Audio CD playback and MP3, FLAC and WAV ripping are supported.

## Interface
Blue Fusion theme, bundled banners and application icon. Playlist and CD column widths are restored through QSettings. The existing playback and ripping controls remain unchanged.

## Development
Use Python 3.11 or newer.

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

## Build
Run `build_exe.bat`. The experimental executable is generated in `dist/`. Test on a clean Windows system before distribution. Review dependency license and corresponding source obligations before distributing binaries.

## License
GPL-3.0-only. Copyright (C) 2026 jupeso70.

## v0.2.1 – Audio CD support
On Windows, insert an audio CD, open Audio CD / Ripper, select the drive if needed; detection is automatic. Play selected adds CD tracks to the music playlist and starts playback. Eject stops playback. Digital reading uses Windows IOCTL_CDROM_RAW_READ and miniaudio. MP3 ripping is supported. Drive compatibility, permissions and real-time playback must be tested on Windows. Old CD entries are removed automatically on disc changes.

### CD metadata
Automatic detection or Refresh looks up the disc in MusicBrainz. Select a release if several match. Refresh retries manually. Cover Art Archive provides the cover when available. Successful results are cached under `%LOCALAPPDATA%/AudioStudio/cd-cache`. Internet access is optional for playback. Disc identification is intended for ordinary audio CDs; mixed-mode discs may not match.

## CD ripping (v0.3.0)
Install updated requirements. Insert a CD, refresh and wait for metadata lookup.
Choose output folder and bitrate (320 kbps default), then Rip selected or Rip all.
Use Ctrl/Shift to select tracks. Playback is stopped during ripping. Existing files
are skipped. Cancellation removes the unfinished track, retaining completed files.
Windows physical CD and standalone build testing are pending. No secure-rip or
AccurateRip verification is implemented.

## v0.3.1 – Ripping status
The active track is highlighted and scrolled into view. Completed, skipped, failed and cancelled tracks have separate statuses. Elapsed time, estimated remaining time and average extraction speed are shown. ETA is approximate and speed includes processing overhead.

## v0.3.2 – Automatic CD detection
The application scans the selected optical drive in a background worker about every two seconds while idle. Refresh combines drive discovery and disc lookup. CD tracks are added automatically without starting playback; local files remain in the playlist. Scanning pauses during CD playback and ripping to avoid concurrent access. The ripper shows album artwork and lookup status, with a four-column track table. Window geometry is saved on exit. Windows hardware and GUI testing remain pending.

## v0.3.3 – Ripping UI fix
The CD track list remains selectable and scrollable during ripping. Automatically follow ripping track is enabled by default and scrolls only when a new track starts. Playback and ripping settings remain locked during ripping.

## v0.3.4 – UI improvements

Rip buttons follow CD scan and metadata readiness. Progress bars share a grid. Music Player shows track number, title, artist, duration, format and playlist totals. Missing tags fall back to filenames.

## v0.3.7
- Preview selected track metadata and cover before playback; keep playing track details during playback.
- Shuffle without repeats per cycle, Previous/Next history, Repeat OFF/ALL/ONE, saved settings.

### Metadata editing
Use Edit Metadata to edit a CD or selected MP3 album. CD overrides are stored locally by disc ID. MP3 tags are written after confirmation; stop playback first. Paste one title per line. Cover images can be loaded from a file, HTTP(S) URL or clipboard. Back up MP3 files before bulk editing.

### v0.3.7
CD session lead-out support (when drive supplies full TOC), fuzzy TOC and manual MusicBrainz search, cache controls and clickable sliders. Windows hardware validation pending.

## v0.3.8
Click the playback timeline to seek directly; dragging remains supported. MusicBrainz requests are serialized and transient failures retried with 2, 4 and 8 second backoff (or a longer numeric Retry-After up to 60 seconds). Manual search runs in the background and offers Retry on failure.

## v0.4.0 – Multi-format ripping
Install updated requirements (`python -m pip install -r requirements.txt`). Select MP3, FLAC or WAV in the ripper. FLAC uses SoundFile/libsndfile with a 0–8 UI compression scale mapped to its normalized compression setting; WAV uses Python wave. Both preserve 44.1 kHz stereo 16-bit PCM. FLAC stores Vorbis comments and pictures; WAV stores ID3 in a RIFF chunk (other players may ignore these tags). The existing metadata editor still edits CD and MP3 only. Manual MusicBrainz search now includes mismatched track counts; selecting a partial match updates album details only after confirmation.

## v0.4.1 – Performance and stability
- Add files/folder scans and reads metadata in a background QThread. Cancel keeps batches already loaded.
- CD tracks are disabled while ripping; file playback remains available.
- Encoder dependencies are checked before starting a rip.
- Windows GUI and physical drive regression testing are required.

## v0.4.2 – Playlist and UI
Use Ctrl or Shift to select multiple tracks. Clear selected or Delete removes playlist entries only; Clear all empties the playlist. Removing the active track stops playback. Other tracks continue playing.

## Playlist management (v0.5.1)
Clear all empties the list. Load playlist accepts multiple local M3U/M3U8 files and offers Replace or Append. Duplicate paths are skipped, as in previous versions. Search filters visible rows by title, artist, album or year; playback and saving still use the full playlist. Save playlist writes UTF-8 M3U8 with relative paths where possible. CD tracks are excluded; missing or unsupported entries are reported and skipped. Loading uses the existing cancellable library loader; cancellation retains the tracks already loaded.

## Sorting and manual order (v0.5.2)
Click a column header to sort, click again to reverse. Drag selected rows to reorder when search is empty and loading is finished. Restore order returns to insertion order. Saving uses the current full order. The summary shows total and matching duration in hours, minutes and seconds. Hover over cells to see full text.

## v0.5.3 – Playlist statistics and improvements
Statistics shows full and filtered playlist counts, known artists/albums, formats and duration. Remove duplicates checks local files across the entire playlist using case-insensitive title, artist, album and rounded duration; it keeps the playing entry or first match, asks for confirmation, and never deletes files. This is a metadata heuristic, not audio fingerprinting. CD entries and incomplete metadata are excluded. The loading dialog has a fixed size, elided titles and cancellation.

## v0.5.3.1 – Duplicate preferences
Choose first occurrence, FLAC, WAV, MP3 or lossless (first FLAC/WAV). The playing track always takes priority; absent preferred formats fall back to the first match. Unknown duration counts are hidden when zero.

## v0.5.4 – Automatic session restore
Local audio playlist order, selected or playing track, playback position, volume, window geometry, shuffle/repeat and music/output folders are restored using local Qt settings. CD entries and missing files are skipped. Playback starts only when requested. Restoring a large playlist uses the existing background loader.

### Advanced metadata
Edit MP3, FLAC, WAV and OGG tags for current, selected or album tracks. MusicBrainz search for files applies album details and cover only, preserving track titles. Confirm before writing tags.
