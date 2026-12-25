# Keyboard typing tutor (Nauka pisania)

[Polska wersja](README.md)

A free, offline Windows typing tutor designed for blind and low-vision learners as well as anyone learning to touch-type. The application and its 582 lessons are currently in Polish. This repository contains the NVDA and Windows SAPI variant, not the older multi-screen-reader build.

## Download

1. Open the [latest release](https://github.com/jakubsobczuk/nauka-pisania-open/releases/latest).
2. Download the installer, whose name ends with `Setup-x64.exe`. It does not need administrator rights. Alternatively, download the portable ZIP named in the release notes and extract all of it into a permanent folder.
3. Keep `nvdaControllerClient.dll` and the license files next to `NaukaPisania.exe`. Without the DLL the app uses a Windows voice instead of NVDA and sends nothing to a braille display.
4. Start NVDA before the tutor if you want NVDA speech and braille. Without NVDA, the app picks an installed Polish Windows voice. You can choose the voice and its rate in the settings.

The program is not digitally signed, so Windows may show a warning. Do not disable Windows security. SHA-256 checksums are part of the release.

## Features

- 582 typing lessons in seven levels, from the first keys through Polish letters, numbers and spelling to longer texts. Lessons can be filtered by level, topic and name.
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
