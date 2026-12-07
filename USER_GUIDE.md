# Audio Studio v1.0.0 – User Guide

## Music Player

Add files or Add folder to load local music. Double-click a track or select it and press Play. Use Previous, Next, Pause / Resume, Stop, volume and the timeline. Shuffle and Repeat control playback order.

Use Ctrl or Shift to select tracks. Clear selected or Delete removes playlist entries, not files. Clear all empties the playlist. Load playlist supports Replace or Append; Save playlist writes M3U8 without CD entries. Search filters visible rows, not playback or saving. Click headers to sort; drag rows with search cleared to reorder. Restore order returns to insertion order. Statistics summarizes the playlist. Remove duplicates compares metadata and duration, not audio content; it never deletes files.

## Audio CD / Ripper

Insert an audio CD and wait for automatic detection or press Refresh. Select the drive if needed. MusicBrainz and Cover Art Archive supply album details and artwork when available. Choose a matching release if prompted. Play selected or Add CD to playlist adds CD tracks to the player.

Choose an output folder and MP3, FLAC or WAV. MP3 defaults to 320 kbps; FLAC has a compression setting. Choose artist/album folders, metadata and artwork as desired. Select tracks and press Rip selected or use Rip all. Existing files are skipped. Cancel ripping retains completed tracks and removes the unfinished track. Local file playback remains available during ripping; CD playback is blocked. No secure-rip or AccurateRip verification is implemented.

## Metadata Editor

For CDs, Edit Metadata opens the editor directly; overrides are cached locally. For local MP3, FLAC, WAV and OGG files, stop playback, select a track and choose Current track, Selected tracks or Entire album. Edit album fields, titles and artwork. Artwork can be loaded from a file, URL or clipboard. MusicBrainz searches for local files update album details and artwork without replacing track titles automatically. Confirm before writing tags. Back up files before editing; changes are written directly to the files. WAV tags may not be recognized by every player.

## Settings and Help

Session settings are saved locally and restored on startup without autoplay. Settings > Restore default settings resets volume, shuffle, repeat, folders and window layout, while preserving the playlist and CD metadata cache. Help provides this guide, the license, repository and About dialog. The guide and license are available offline.

## License and source code

Copyright (C) 2026 jupeso70.

Audio Studio is free and open-source software licensed under the GNU General Public License version 3 only (GPL-3.0-only).

You are free to:

- Download and use Audio Studio free of charge, for personal or commercial purposes.
- Study and modify the source code.
- Build your own executable.
- Redistribute original or modified versions under the terms of the GPL-3.0 license.

The application source code and build instructions for this release are available at https://github.com/jupeso70/audio-studio/tree/v1.0.0.

Third-party components retain their respective licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), [SOURCE_CODE.md](SOURCE_CODE.md) and the `licenses/` directory in the release preparation package for details. This software is provided without warranty, as described in the [LICENSE](LICENSE) file.
