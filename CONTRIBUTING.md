# Contributing to ZIKer

Bug reports, suggestions, and fixes are welcome through [Issues](https://github.com/zeroo-crypto/ziker/issues) and pull requests.

Do not attach private documents. If you need to show a problem, make a sample PDF with fictional content.

By contributing, you agree that your changes are shared under the project's license, the [AGPL-3.0](LICENSE).

## Setup

You need Windows and Python 3.12:

```powershell
python -m pip install -r requirements.txt
```

| Command | What it does |
|---|---|
| `python -m desktop.main` | Opens the desktop app from source |
| `python run.py` | Opens the web version at `http://localhost:8765` |
| `python run.py restart` | Restarts the web version's server |
| `python run.py test` | Runs all tests |

If the project folder is on your `PATH`, the short commands `pdf agent`, `pdf restart`, and `pdf agent test` also work.

## Folder layout

| Folder | Contents |
|---|---|
| `backend/app` | PDF engine, agent, API, and interface (`static`) |
| `backend/tests` | All tests |
| `desktop` | The Windows window and its bridge to the page |
| `packaging` | Builds the program and the installer |
| `design` | Design files |
| `docs` | Documents, images, and videos |

## Before you send a change

1. Run `python run.py test` and make sure everything passes.
2. Read the [architecture decisions](docs/DECISIONS.md). The app must keep working offline, and logs must not contain document contents.
3. Write animation durations and curves only in `motion.css`, following the [motion specification](docs/MOTION_SPEC.md).
4. Check `git status`. Do not upload private documents, keys, tokens, or logs.

The app's interface and messages are in Indonesian. Keep new interface text in the same language.

## Building the installer

You need [Inno Setup 6](https://jrsoftware.org/isinfo.php). The script installs PyInstaller and the other libraries, at the versions in `packaging/versions.txt`, into `build\venv` only, so it needs an internet connection the first time it runs:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

The result is in the `dist` folder. The version number comes from `VERSION` in `backend/app/core/config.py`.
