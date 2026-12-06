# Third-party notices

Dependencies: PyQt5 (GPL/commercial), miniaudio Python bindings (MIT), Mutagen (GPL-2.0-or-later), PyInstaller (GPL with bootloader exception). Verify exact installed versions and bundled components before distribution. This is not a complete binary distribution notice.

MusicBrainz and Cover Art Archive: external metadata services; metadata and images retain their respective rights.

- lameenc / LAME: LGPL family; verify exact distributed wheel and bundled library license and corresponding source obligations before binary release.

- SoundFile (BSD), NumPy (BSD), bundled libsndfile (LGPL): verify exact wheel licenses, bundled codecs and corresponding-source obligations before binary distribution.

## Binary release checklist (pending)
- Record exact installed package versions and wheel provenance in the Windows build environment.
- Inspect PyInstaller output for Qt, miniaudio, LAME, libsndfile, NumPy and transitive native libraries; retain their actual license and copyright notices.
- Verify GPL compatibility and applicable corresponding-source, relinking and redistribution obligations for the exact bundled components.
- Review screenshot and album artwork rights separately before public distribution.

This preliminary inventory is not a completed license audit.

## v1.0.0 release gate
The Windows build script records the installed package versions in `dist/build-dependencies.txt` (an environment inventory, not a definitive bundled-component list). Use the actual PyInstaller analysis and Windows wheel contents to identify distributed components, collect their license texts and arrange applicable corresponding source and relinking provisions. Include Qt, PyQt5-sip, Qt plugins, Python, CFFI and other transitive components if bundled. Do not publish the binary until these checks are complete. The source archive is not a substitute for corresponding source of bundled third-party GPL/LGPL components. Review album artwork in screenshots before publishing the source archive as well.
