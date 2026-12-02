# YouTube Downloader

A small desktop app: paste a YouTube link, pick video or audio-only, pick a
quality, and download. Built with Python's built-in `tkinter` GUI toolkit and
[yt-dlp](https://github.com/yt-dlp/yt-dlp).

Please only use this on content you have the rights to download — your own
uploads, Creative Commons–licensed videos, or anything else permitted by its
license and by YouTube's Terms of Service.

## Quality variations included

- **Video**: Best available, 1080p, 720p, 480p, 360p (saved as MP4)
- **Audio only**: MP3 at 320 / 192 / 128 kbps, or original-quality M4A

## 1. One-time setup

You'll need **Python 3.9+** and **ffmpeg** (used to merge video+audio streams
and to convert audio to MP3).

```bash
pip install -r requirements.txt
```

Install ffmpeg:
- **Windows**: `winget install ffmpeg` (or download from ffmpeg.org and add
  the `bin` folder to your PATH)
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg`

## 2. Run it directly (no build needed)

```bash
python youtube_downloader.py
```

## 3. Turn it into a Windows .exe

### Option A — you have a Windows machine

Run this directly on Windows (a Windows executable has to be built on
Windows, it can't be produced on a Mac/Linux machine):

```bash
pip install -r requirements.txt pyinstaller
pyinstaller --onefile --windowed --name "YouTube Downloader" youtube_downloader.py
```

When it finishes, your `.exe` is in the new `dist` folder:
`dist\YouTube Downloader.exe`

Notes:
- `--windowed` stops a black console window from popping up behind the GUI.
- The first run of the built exe may take a few seconds longer to start —
  that's normal for PyInstaller one-file bundles.
- If downloads fail with an ffmpeg-related error on a machine that doesn't
  have ffmpeg installed, drop `ffmpeg.exe` in the same folder as the `.exe`,
  or install ffmpeg and make sure it's on the PATH.

### Option B — no Windows machine handy: build it in the cloud, free

This repo includes `.github/workflows/build-exe.yml`, a GitHub Actions
workflow that builds the real `.exe` on one of GitHub's own Windows machines
— no Windows PC required on your end.

1. Create a new repository on github.com and upload all four files,
   keeping `build-exe.yml` at the exact path `.github/workflows/build-exe.yml`.
2. GitHub will start the build automatically (or open the "Actions" tab and
   click "Run workflow" if it doesn't).
3. When the run finishes (usually 1–2 minutes), open that run and download
   the **YouTube-Downloader-exe** artifact — it's a zip containing
   `YouTube Downloader.exe`.

This produces a genuine, natively-compiled Windows executable, built by
GitHub's own Windows runner.

## Keeping it working

YouTube changes things on its end fairly often, which occasionally breaks
yt-dlp until it's updated. If downloads suddenly stop working, update it:

```bash
pip install -U yt-dlp
```

and rebuild the exe if you're using the compiled version.
