# Third-party notices — Audio Studio 1.0.1

DRAFT — not cleared for binary distribution. Package versions and declared licenses below are from the supplied pip inspection. Runtime classification is based on the supplied archive listing. Original collected notices are under licenses/. Reference license texts do not replace component copyright notices.

| Package | Version | Declared license | Bundle evidence |
|---|---|---|---|
| altgraph | 0.17.5 | MIT | Not established; build environment inventory |
| cffi | 2.1.1 | MIT-0 | Present (archive inventory) |
| lameenc | 1.9.0 | LGPL-3.0-or-later | Present (archive inventory) |
| miniaudio | 1.73 | MIT | Present (archive inventory) |
| mutagen | 1.48.1 | GPL-2.0-or-later | Present (archive inventory) |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | Present (archive inventory) |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | Not established; build environment inventory |
| pefile | 2024.8.26 | MIT | Not established; build environment inventory |
| pillow | 13.0.0 | MIT-CMU | Not established; build environment inventory |
| pycparser | 3.12 | BSD-3-Clause | Not established; build environment inventory |
| pyinstaller | 6.22.3 | GPLv2-or-later with a special exception which allows to use PyInstaller to build and distribute non-free programs (including commercial ones) | Present (bootloader) |
| pyinstaller-hooks-contrib | 2026.10 | Not declared | Not established; build environment inventory |
| PyQt5 | 5.15.11 | GPL v3 | Present (archive inventory) |
| PyQt5-Qt5 | 5.15.2 | LGPL v3 | Present (archive inventory) |
| PyQt5_sip | 12.20.1 | BSD-2-Clause | Present (archive inventory) |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause | Not established; build environment inventory |
| setuptools | 84.2.1 | MIT | Not established; build environment inventory |
| soundfile | 0.14.0 | BSD 3-Clause License | Present (archive inventory) |
| typing_extensions | 4.16.0 | PSF-2.0 | Not established; build environment inventory |
| pip | 25.0.1 | MIT | Not established; build environment inventory |

## Native components requiring additional verification
Python 3.12.10 (PSF and bundled third-party notices), Qt plugins and embedded third-party libraries (including software OpenGL, ANGLE, image codecs), LAME, libsndfile and its codecs, OpenBLAS and compiler runtime, OpenSSL 3, libffi, Microsoft redistributables. Exact native versions, copyright notices and applicable redistribution conditions remain to be verified. MusicBrainz and Cover Art Archive are external services; album art rights are separate.

## Application license
Audio Studio is GPL-3.0-only. Users may use, study, modify, build and redistribute it under that license. Third-party licenses and notices remain applicable; the application license does not replace them.

# Corresponding source — preparation draft

Do not distribute the binary until this record is complete.

Application source: https://github.com/jupeso70/audio-studio/tree/v1.0.1 (verify exact v1.0.1 commit and build scripts against the executable).

Candidate upstream source locations (not verified as exact corresponding source):
- PyQt5: https://www.riverbankcomputing.com/software/pyqt/download5 — 5.15.11
- Qt: https://download.qt.io/archive/qt/ — 5.15.2, including shipped plugins and any wheel-specific patches/build configuration
- Mutagen: https://github.com/quodlibet/mutagen — 1.48.1
- lameenc: https://github.com/chrisstaite/lameenc — 1.9.0; identify embedded LAME revision and build scripts
- libsndfile: https://github.com/libsndfile/libsndfile — identify exact wheel DLL source and codec dependencies
- PyInstaller: https://github.com/pyinstaller/pyinstaller — 6.22.3; review bootloader exception

Provide exact corresponding source, applicable build scripts and any required relinking/replacement mechanism under the applicable license terms. Generic upstream links alone are not evidence of compliance. The one-file executable extracts bundled libraries at runtime; verify that modified LGPL libraries can actually be used, or provide another compliant method. Consider a one-directory build if necessary. Host corresponding source alongside binary downloads with clear instructions and no additional charge as applicable.
