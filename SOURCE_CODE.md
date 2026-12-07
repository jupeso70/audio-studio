# Corresponding source — preparation draft

Do not distribute the binary until this record is complete.

Application source: https://github.com/jupeso70/audio-studio/tree/v1.0.0 (verify exact v1.0.0 commit and build scripts against the executable).

Candidate upstream source locations (not verified as exact corresponding source):
- PyQt5: https://www.riverbankcomputing.com/software/pyqt/download5 — 5.15.11
- Qt: https://download.qt.io/archive/qt/ — 5.15.2, including shipped plugins and any wheel-specific patches/build configuration
- Mutagen: https://github.com/quodlibet/mutagen — 1.48.1
- lameenc: https://github.com/chrisstaite/lameenc — 1.9.0; identify embedded LAME revision and build scripts
- libsndfile: https://github.com/libsndfile/libsndfile — identify exact wheel DLL source and codec dependencies
- PyInstaller: https://github.com/pyinstaller/pyinstaller — 6.22.3; review bootloader exception

Provide exact corresponding source, applicable build scripts and any required relinking/replacement mechanism under the applicable license terms. Generic upstream links alone are not evidence of compliance. The one-file executable extracts bundled libraries at runtime; verify that modified LGPL libraries can actually be used, or provide another compliant method. Consider a one-directory build if necessary. Host corresponding source alongside binary downloads with clear instructions and no additional charge as applicable.
