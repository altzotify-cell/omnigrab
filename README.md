<div align="center">

# OmniGrab Studio
[![License: MIT](https://img.shields.io/github/license/altzotify-cell/omnigrab)](LICENSE)

**A friendly local web UI for downloading video, audio and images from almost any site.**
Paste links, pick what you want, hit Download. Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp), [gallery-dl](https://github.com/mikf/gallery-dl) and [ffmpeg](https://ffmpeg.org/).

*Made by **altzotify***

![OmniGrab demo](docs/demo.gif)

<sub>Smoother, full 1080p version: [docs/demo.mp4](docs/demo.mp4)</sub>

</div>

---

## Why OmniGrab?

yt-dlp is incredibly powerful, but it lives in a terminal with hundreds of flags. OmniGrab puts a clean interface on top of it, and **shows you the exact command it is running** (with a plain-English explanation of every flag), so you get the convenience of a GUI without losing the control of the CLI.

Everything runs **locally on your machine**. No accounts, no cloud, no tracking.

## Features

- **Paste many links at once**, one per line, with instant previews (thumbnail, title, uploader, duration, site)
- **Four modes**: Video + Audio, Audio only, Subtitles & info, and Images (galleries via gallery-dl)
- **One-click presets** (Social Video MP4, 4K Best, MP3 320, Lossless Audio, Transcript only, Images) plus your own saved presets
- **Fine-tuning**: max quality, video codec (H.264 / HEVC / VP9 / AV1), container (mp4 / mkv / webm), audio format (mp3 / flac / m4a / opus / wav) and bitrate
- **Embed** thumbnail, metadata/tags, chapters and subtitles; **split by chapter**
- **Trim**: download only a time range (e.g. `1:30` to `2:45`)
- **Playlists** with auto-detection, folders, numbering, and "skip already downloaded" archive
- **Private / age-gated content** via cookies from your browser or a `cookies.txt` file, plus proxy support
- **Live "What will run" panel**: the real command, explained flag by flag, with a Copy button
- **Download queue** with progress, speed, ETA, cancel, console log, and open-folder
- **Built-in previewer** for finished files: video player with hover-scrub frame preview, audio visualizer, image viewer with filmstrip, subtitle reader
- **Supported sites browser**: searchable list of every site yt-dlp supports
- **Auto-update check**: a banner appears when yt-dlp is outdated, with a one-click update
- **Three themes**: Blue, Dark, Light
- **Zero pip dependencies** for the server itself (just Python's standard library)

## Screenshots

| Main view | Audio mode |
|---|---|
| ![Main view](docs/screenshots/01-main-blue.png) | ![Audio mode](docs/screenshots/02-audio-mode.png) |

| Downloads queue | Supported sites |
|---|---|
| ![Queue](docs/screenshots/03-downloads-queue.png) | ![Sites](docs/screenshots/05-supported-sites.png) |

| Dark theme | Light theme |
|---|---|
| ![Dark](docs/screenshots/04-theme-dark.png) | ![Light](docs/screenshots/04-theme-light.png) |

## Quick start (Windows)

1. **Download** this repo (green **Code** button, then **Download ZIP**) and extract it.
2. Double-click **`setup.bat`**. It installs Python, yt-dlp, gallery-dl and ffmpeg for you using `winget`, and offers to add a Desktop icon (run it again now and then to update).
3. Double-click **`startui.bat`**. OmniGrab opens in your browser at <http://localhost:8765>.

Close the terminal window to stop it.

**Optional:** double-click **`create-shortcut.bat`** once to put an OmniGrab icon on your Desktop, so you never need to open the folder again.

## Quick start (macOS / Linux)

```bash
# 1. Install ffmpeg (examples)
brew install ffmpeg            # macOS
sudo apt install ffmpeg        # Debian / Ubuntu

# 2. Install the downloaders
python3 -m pip install -U "yt-dlp[default]" gallery-dl

# 3. Run
python3 server.py
```

Then open <http://localhost:8765> (it opens automatically).

## Configuration

| Setting | How | Default |
|---|---|---|
| Port | `PORT` environment variable | `8765` |
| Download folder | `OMNI_DIR` environment variable, or the "Save to folder" box in the UI | `~/Downloads/OmniGrab` |

Example: `PORT=9000 OMNI_DIR=/data/grabs python3 server.py`

## Project layout

```
.
├── index.html     # the whole UI (single file, no build step)
├── server.py      # tiny local backend (Python standard library only)
├── setup.bat      # Windows installer / updater
├── startui.bat    # Windows launcher
├── create-shortcut.bat  # adds a Desktop shortcut with the icon
├── omnigrab.ico   # app icon
└── docs/          # demo video and screenshots
```

## Privacy & security

- The server binds to `127.0.0.1` only, so it is not reachable from other devices on your network.
- Requests are checked against DNS-rebinding and cross-site attacks (Host / Origin validation).
- Nothing is sent anywhere except the sites you download from, plus an optional version check against PyPI to tell you when yt-dlp is outdated.

## Responsible use

OmniGrab is a tool. Only download content you have the right to save, and respect each site's terms of service and the copyright of creators. You are responsible for how you use it.

## Credits

- Built by **altzotify**
- Standing on the shoulders of [yt-dlp](https://github.com/yt-dlp/yt-dlp), [gallery-dl](https://github.com/mikf/gallery-dl) and [FFmpeg](https://ffmpeg.org/). Huge thanks to their maintainers.
