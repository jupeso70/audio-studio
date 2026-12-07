# Audio Studio

![Version](https://img.shields.io/badge/version-1.0.1-blue)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![GUI](https://img.shields.io/badge/GUI-PyQt5-green)
[![License](https://img.shields.io/badge/license-GPL--3.0-orange)](LICENSE)
[![Release](https://img.shields.io/badge/Release-Latest-brightgreen)](https://github.com/jupeso70/audio-studio/releases/latest)

Audio Studio is a Windows desktop music player, audio CD ripper and metadata editor built with Python, PyQt5 and miniaudio.

The application combines local music playback, playlist management, audio CD extraction and music metadata editing in a single graphical interface.

## Features

### Music Player

- Play MP3, FLAC, WAV, OGG Vorbis and audio CDs.
- Playback controls with seeking, shuffle and repeat.
- Load and save M3U/M3U8 playlists.
- Search, sort and reorder tracks using drag and drop.
- View playlist statistics and remove duplicate entries.
- Restore playlists, playback position and window settings without autoplay.

### CD Ripper

- Rip audio CDs to MP3 (128–320 kbps), FLAC or WAV.
- Monitor ripping progress and cancel an active operation.
- Optionally include metadata tags and album artwork.
- Look up album information and artwork using MusicBrainz and Cover Art Archive.

### Metadata Editor

- Edit metadata for MP3, FLAC, WAV and OGG files.
- Edit individual tracks, selected tracks or entire albums.

## Screenshots

Screenshots prepared during development; minor color and menu differences may exist.

### Music Player

<p align="left">
  <img src="pics/screenshot_music_player.png" alt="Music Player" width="850">
</p>

### CD Ripper

<p align="left">
  <img src="pics/screenshot_cd_ripper.png" alt="CD Ripper" width="850">
</p>

### Metadata Editor

<p align="left">
  <img src="pics/screenshot_metadata_editor.png" alt="Metadata Editor" width="650">
</p>

## Supported audio formats

| Format | Playback | CD ripping output | File metadata editing |
| --- | --- | --- | --- |
| MP3 (`.mp3`) | Yes | Yes | Yes |
| FLAC (`.flac`) | Yes | Yes | Yes |
| WAV (`.wav`) | Yes | Yes | Yes |
| OGG Vorbis (`.ogg`) | Yes | No | Yes |
| Audio CD | Yes | Source disc | — |

Supported playlist formats: M3U and M3U8.

## Requirements

- Windows 11 (target platform).
- Python 3.11 or newer for running from source (a version compatible with the installed dependencies).
- PyQt5 and miniaudio, together with the dependencies listed in `requirements.txt`.
- An optical drive for audio CD functions.
- PyInstaller for building the standalone executable.

Internet access is needed for online metadata searches, not local playback.

## Installation

Open a terminal in the project directory and install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

Start the application:

```powershell
python src/main.py
```

## Usage

### Music Player

1. Add local audio files or load an existing playlist.
2. Select a track and start playback.
3. Use the playback controls, seek bar, shuffle and repeat as needed.
4. Search, sort or reorder the playlist and save it for later use.

### CD Ripper

1. Insert an audio CD into the optical drive.
2. Review the track list and available album metadata.
3. Choose MP3, FLAC or WAV as the output format.
4. Select the destination folder and optional metadata settings.
5. Start ripping the selected tracks or the entire disc.
6. Review the ripping progress and results.

### Metadata Editor

1. Select the track or tracks to edit.
2. Open the metadata editor and choose the appropriate editing scope.
3. Review and update the metadata and save the changes.

See the [User guide](USER_GUIDE.md) for detailed instructions.

## Build a standalone Windows executable

Run the included script from the project directory:

```powershell
.\build_exe.bat
```

The executable is created at:

```text
dist/AudioStudio.exe
```

The executable is portable and requires no separate Python installation. Before public binary distribution, complete the checks in [Third-party notices](THIRD_PARTY_NOTICES.md) and test on a clean Windows x64 system.

## Project structure

```text
audio-studio/
├── src/
│   └── main.py
├── pics/
│   ├── screenshot_music_player.png
│   ├── screenshot_cd_ripper.png
│   └── screenshot_metadata_editor.png
├── build_exe.bat
├── requirements.txt
├── README.md
├── USER_GUIDE.md
├── CHANGELOG.md
├── THIRD_PARTY_NOTICES.md
├── LICENSE
└── .gitignore
```

The tree shows the main application and documentation files, rather than every repository entry.

## Technologies

- **Python** — application logic.
- **PyQt5** — graphical user interface.
- **miniaudio** — audio playback.
- **MusicBrainz** — online music metadata lookup.
- **Cover Art Archive** — online album artwork lookup.
- **PyInstaller** — standalone Windows executable packaging.

## Version history

### v1.0.1 — Documentation and licensing improvements

- Improved About dialog with licensing information and links.
- Expanded README and consolidated third-party license and source documentation.
- Removed redundant documentation files.

### v1.0.0 — Initial stable public release

- Local music and audio CD playback.
- Playlist management, search, sorting and session restoration.
- MP3, FLAC and WAV CD ripping.
- Online album metadata and artwork lookup.
- Track and album metadata editing.
- Standalone Windows executable build support.

See [CHANGELOG.md](CHANGELOG.md) for the complete development history and [GitHub Releases](https://github.com/jupeso70/audio-studio/releases) for published releases.

## Documentation

- [User guide](USER_GUIDE.md)
- [Changelog](CHANGELOG.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [License](LICENSE)

## Feedback

Bug reports and feature suggestions are welcome through [GitHub Issues](https://github.com/jupeso70/audio-studio/issues).

## License and source code

Copyright (C) 2026 [jupeso70](https://github.com/jupeso70).

Audio Studio is free and open-source software licensed under the GNU General Public License version 3 only (GPL-3.0-only).

You are free to:

- Download and use Audio Studio free of charge under the terms of the GPL-3.0 license.
- Study and modify the source code.
- Build your own executable.
- Redistribute original or modified versions under the terms of the GPL-3.0 license.

The application source code and build instructions for this release are available at https://github.com/jupeso70/audio-studio/tree/v1.0.1.

Third-party components retain their respective licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the `licenses/` directory for license and corresponding source details. This software is provided without warranty, as described in the [LICENSE](LICENSE) file.
