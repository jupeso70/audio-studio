## v1.0.1 — 2026-12-07
- Improve About dialog with GPL-3.0 licensing information and links.
- Expand README with features, formats, usage and build instructions.
- Consolidate third-party license and corresponding source documentation.
- Remove redundant documentation files and update Windows executable version resources.

## v1.0.0
- First release version; retain the tested v0.8.1 functionality and GUI.
- Add Windows executable version resources and release documentation.
- Binary publication requires clean Windows testing and completion of dependency compliance checks.

## v0.8.1
- Match empty cover panels and application dialogs to their page themes.
- Distinguish active ripping (orange) from completed tracks (green).

## v0.8.0
- Add Settings and Help menus, offline user guide and license, and About dialog.
- Add confirmed settings reset preserving playlist and CD metadata.
- Rewrite README and include three release preview screenshots.

## v0.7.0
- Multi-format and multi-file metadata editing.
- MusicBrainz album and cover search for local files.

## v0.6.7
- Improve horizontal and vertical scrollbar contrast with page-specific colors.
- Use arrowless scrollbar tracks with draggable handles.

## v0.6.6

- Lighten native captions and active tabs to #777E87.
- Move player and ripper artwork inward by adding right-side spacing.
- Explicitly paint the player page blue.

## v0.6.5

- Reduce main window outer margins to 2 px and remove the tab pane frame.
- Preserve inner page spacing and existing theme colors.

## v0.6.4

- Reapply dialog caption colors after native window mapping and activation.
- Widen input dialogs to avoid clipped captions.

## v0.6.3

- Apply neutral title bar to Qt dialogs on show.
- Use neutral gray outer frame and inactive tabs.

## v0.6.2
- Neutral charcoal title bar and active tab.
- Tinted input fields and lists; move CD metadata button below cover.
- Enlarge and center metadata artwork.

## v0.6.1
- Separate player, ripper and metadata themes; right-side artwork; playback icons; native Windows title colors.

## v0.6.0
- Add blue Fusion theme, bundled player/ripper/editor banners and application icon.
- Persist playlist and CD table header settings.
- Bundle image assets in the experimental executable.

## v0.5.4.1
- Stop polling before executor shutdown and guard against late CD scans and session restoration.

## v0.5.4
- Restore local playlist and playback position without autoplay.
- Persist volume and music/output folders in Qt settings.

## v0.5.3.1
- Add format preferences for duplicate removal, preserving the playing track.
- Hide zero unknown-duration counts.
- Preserve supplied pics assets.

## v0.5.3
- Add playlist statistics and confirmed metadata-based duplicate removal.
- Fix loading dialog size and elide long titles with tooltips.

## v0.5.2.1
- Own the Qt drag lifecycle to prevent automatic source-row deletion after manual reordering.
- Guard playback highlighting against missing rows.

## v0.5.2
- Add column sorting, manual row movement and insertion order restoration.
- Preserve playing track identity during reordering.
- Show total and filtered duration as HH:MM:SS and cell tooltips.

## v0.5.1
- Remove redundant New playlist button.
- Load multiple playlists with Replace or Append.
- Add live search and Album/Year columns.
- Preserve existing unique-path playlist behavior.

## v0.5.0
- Add New, Load and Save playlist controls.
- Support local M3U/M3U8 playlists, relative paths and missing-file reporting.
- Reuse background library loading.

## v0.4.2
- Compact metadata and ripping controls.
- Clear selected/all playlist entries, extended selection and Delete shortcut.
- Preserve playback when removing other tracks; prune shuffle history.

## v0.4.1
- Background library scanning and batched loading with progress and cancellation.
- Grey out CD tracks during ripping; preserve file playback.
- Check encoder imports before ripping; clear ETA on cancellation.

## v0.3.8
- Fix direct-click seeking using a dedicated user-action signal.
- Retry transient MusicBrainz failures with backoff and numeric Retry-After support.
- Show search progress and offer manual Retry without clearing metadata.

## v0.3.7
- Full TOC session lead-out handling; fuzzy and manual metadata search.
- Cache controls, resolved cache path, clickable sliders, read error LBA diagnostics.
- Windows hardware validation pending.

## v0.3.6
- Add CD and MP3 metadata editor, custom artwork and track-list paste.
- Add bitrate column and move playlist controls above the list.
- Preserve file playback when ejecting or ripping CDs.

## v0.3.5
- Preview album art and metadata before playback.
- Add shuffle, navigation history and repeat modes with saved settings.

## v0.3.4
- Disable rip actions during CD scan and metadata/cover lookup; restore after completion or failure.
- Align progress bars and percentages.
- Add Music Player metadata columns, playback highlight and playlist totals.

## v0.3.3
- Keep CD track list scrollable and selectable during ripping.
- Optional automatic scrolling only when a new track starts.

## v0.3.2
- Automatic idle CD detection and playlist synchronization.
- Unified Refresh, album artwork and status in ripper, track columns and saved window geometry.

# Changelog

## v0.1.0
Initial experimental music player. CD ripping is planned.

## v0.2.0
- Windows CD drive detection, TOC reading, digital playback and eject.

## v0.2.1
- MusicBrainz disc lookup, release selection, cover art and local cache.

## v0.3.0
- CD to MP3 ripping with 320 kbps default, track selection, ID3 and cover art.
- Background worker, cancellation, progress and no overwrite.

## v0.3.1
- Live track highlighting, automatic scrolling and per-track result indicators.
- Elapsed time, approximate ETA, average ripping speed and status counts.

## v0.4.0
- MP3, FLAC and WAV ripping with format-specific controls and tags.
- Manual MusicBrainz search includes partial track-count matches.
