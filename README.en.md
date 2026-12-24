# Keyboard typing tutor (Nauka pisania)

[Polska wersja](README.md)

A free, offline Windows typing tutor designed for blind and low-vision learners as well as anyone learning to touch-type. The application and its 582 lessons are currently in Polish. This repository contains the NVDA and Windows SAPI variant, not the older multi-screen-reader build.

## Try the test build

1. Open [GitHub Actions](https://github.com/jakubsobczuk/nauka-pisania-open/actions).
2. Select a successful Windows build and download the artifact named NaukaPisania-Publiczna-TEST.
3. Extract the downloaded archive. Run the Setup EXE for a per-user installation, or extract the entire portable ZIP into a permanent folder and start NaukaPisania.exe. Keep nvdaControllerClient.dll and the license files alongside the executable.
4. Start NVDA before using the tutor if you want NVDA speech and braille. Without NVDA, the app uses installed Windows SAPI voices. The test build is unsigned; do not disable Windows security. The MSIX is a build test, not a Store-ready installer.

This repository is private during review. A stable release is not available yet. The [Releases page](https://github.com/jakubsobczuk/nauka-pisania-open/releases) is the intended future download location.

## Features

- 582 typing lessons, including Polish letters, numbers, punctuation and everyday texts.
- Dictation, one-hand practice, keyboard shortcuts, adaptive practice and difficult-key drills.
- Learning centre, learner profiles, progress statistics, teacher reports, backup and custom lessons.
- Native Windows controls, keyboard navigation, NVDA speech and braille integration, high-contrast themes and adjustable font size.

## Keyboard shortcuts

- Tab / Shift+Tab — navigate controls.
- Enter — activate the focused control.
- F1 — help; Shift+F1 — first steps.
- Ctrl+F — find a lesson; Ctrl+R — repeat the current lesson.
- Ctrl+Shift+H — home screen; Ctrl+Shift+M — learning centre.
- Ctrl+Shift+K — back up progress; Ctrl+Shift+A — manually check for updates.

The [Polish user manual](PODRECZNIK.md) describes all exercise modes and shortcuts. No account is needed. Learning data remains on the device; manual update checks contact GitHub. See [privacy](PRIVACY.md).

## Build and contribute

Windows x64, Python 3.12 and Inno Setup 6:

```powershell
python -m venv .venv-publiczna
.\.venv-publiczna\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-publiczna\Scripts\python.exe src/main.py
```

See the [build instructions](docs/PUBLIKACJA.md), [manual accessibility test plan](docs/TESTY-RECZNE.md), and [contribution guidelines](CONTRIBUTING.md). Use [Issues](https://github.com/jakubsobczuk/nauka-pisania-open/issues) for feedback, without sharing learner records or personal logs.

The project's own code is under [MIT](LICENSE). Third-party components retain their respective licenses; see [notices](THIRD_PARTY_NOTICES.md).

Author: Jakub Sobczuk.
