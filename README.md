# Audio Studio v0.8.1

Audio Studio is a Windows desktop music player, audio CD ripper and metadata editor built with Python, PyQt5 and miniaudio.

## Features

- Play MP3, FLAC, WAV, OGG Vorbis and audio CDs, with seeking, shuffle and repeat.
- Manage M3U/M3U8 playlists, search, sort, drag and drop, statistics and duplicate removal.
- Restore playlists, playback position and window settings without autoplay.
- Rip audio CDs to MP3 (128–320 kbps), FLAC or WAV with progress, cancellation and optional tags and artwork.
- Look up album information and artwork using MusicBrainz and Cover Art Archive.
- Edit metadata for individual tracks, selected tracks or albums in MP3, FLAC, WAV and OGG files.

## Screenshots

Preview screenshots prepared for the planned v1.0.0 release; the current development version is v0.8.0.

### Music Player
![Music Player](pics/screenshot_music_player.png)

### CD Ripper
![CD Ripper](pics/screenshot_cd_ripper.png)

### Metadata Editor
![Metadata Editor](pics/screenshot_metadata_editor.png)

## Requirements and running from source

Windows 11, Python 3.11 or newer, and an optical drive for CD functions.

```powershell
python -m pip install -r requirements.txt
python src/main.py
```

Internet access is needed for online metadata searches, not local playback.

## Build

Run `build_exe.bat` to create `dist/AudioStudio.exe`. Standalone distribution and clean Windows testing are planned for v0.9.0. Review exact bundled dependency licenses and corresponding-source obligations before distributing binaries.

## Documentation

- [User guide](USER_GUIDE.md)
- [Changelog](CHANGELOG.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [License](LICENSE)

## License

GPL-3.0-only. Copyright (C) 2026 jupeso70.
