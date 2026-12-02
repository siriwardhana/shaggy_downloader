#!/usr/bin/env python3
"""
YouTube Downloader - a small desktop GUI for downloading YouTube videos or
audio-only files, with a few quality variations, built on top of yt-dlp.

Run directly with Python:
    pip install -r requirements.txt
    python youtube_downloader.py

Turn it into a Windows .exe (run this ON a Windows machine):
    pip install -r requirements.txt pyinstaller
    pyinstaller --onefile --windowed --name "YouTube Downloader" youtube_downloader.py

The finished .exe will be in the generated "dist" folder.
Note: merging high-quality video+audio and converting to MP3 requires
ffmpeg to be installed and on your PATH (see README.md).
"""

import os
import threading
import traceback
from pathlib import Path

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    import yt_dlp
except ImportError:
    yt_dlp = None


VIDEO_QUALITIES = {
    "Best available": "bestvideo+bestaudio/best",
    "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
    "360p": "bestvideo[height<=360]+bestaudio/best[height<=360]",
}

# Browsers yt-dlp can pull cookies from, to get past YouTube's
# "Sign in to confirm you're not a bot" check. "None" = don't use cookies.
BROWSER_OPTIONS = ["None", "Chrome", "Edge", "Firefox", "Brave", "Opera"]

# label -> (codec, preferred_quality or None for "keep original")
AUDIO_QUALITIES = {
    "MP3 - 320 kbps": ("mp3", "320"),
    "MP3 - 192 kbps": ("mp3", "192"),
    "MP3 - 128 kbps": ("mp3", "128"),
    "M4A - original quality": ("m4a", None),
}


class DownloaderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("YouTube Downloader")
        self.geometry("560x440")
        self.resizable(False, False)

        self.output_dir = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.mode = tk.StringVar(value="video")
        self.video_quality = tk.StringVar(value=list(VIDEO_QUALITIES)[0])
        self.audio_quality = tk.StringVar(value=list(AUDIO_QUALITIES)[0])
        self.browser = tk.StringVar(value=BROWSER_OPTIONS[0])
        self.status = tk.StringVar(value="Paste a YouTube link to begin.")

        self._build_ui()

        if yt_dlp is None:
            self.status.set("yt-dlp is not installed — see README.md.")

    # ---------------------------------------------------------- UI setup --
    def _build_ui(self):
        pad = {"padx": 10, "pady": 6}

        url_frame = ttk.Frame(self)
        url_frame.pack(fill="x", **pad)
        ttk.Label(url_frame, text="YouTube URL:").pack(anchor="w")
        url_row = ttk.Frame(url_frame)
        url_row.pack(fill="x", pady=(4, 0))
        self.url_entry = ttk.Entry(url_row)
        self.url_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(url_row, text="Fetch Info", command=self.fetch_info).pack(
            side="left", padx=(6, 0)
        )

        self.info_label = ttk.Label(self, text="", wraplength=520, foreground="#444")
        self.info_label.pack(fill="x", **pad)

        mode_frame = ttk.LabelFrame(self, text="Download type")
        mode_frame.pack(fill="x", **pad)
        ttk.Radiobutton(
            mode_frame, text="Video (MP4)", variable=self.mode, value="video",
            command=self._refresh_quality_options,
        ).pack(side="left", padx=10, pady=6)
        ttk.Radiobutton(
            mode_frame, text="Audio only", variable=self.mode, value="audio",
            command=self._refresh_quality_options,
        ).pack(side="left", padx=10, pady=6)

        self.quality_frame = ttk.LabelFrame(self, text="Quality")
        self.quality_frame.pack(fill="x", **pad)
        self.video_quality_menu = ttk.OptionMenu(
            self.quality_frame, self.video_quality, list(VIDEO_QUALITIES)[0],
            *VIDEO_QUALITIES,
        )
        self.audio_quality_menu = ttk.OptionMenu(
            self.quality_frame, self.audio_quality, list(AUDIO_QUALITIES)[0],
            *AUDIO_QUALITIES,
        )
        self._refresh_quality_options()

        out_frame = ttk.Frame(self)
        out_frame.pack(fill="x", **pad)
        ttk.Label(out_frame, text="Save to:").pack(anchor="w")
        out_row = ttk.Frame(out_frame)
        out_row.pack(fill="x", pady=(4, 0))
        ttk.Entry(out_row, textvariable=self.output_dir).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(out_row, text="Browse…", command=self.browse_dir).pack(
            side="left", padx=(6, 0)
        )

        cookie_frame = ttk.LabelFrame(
            self, text='Browser cookies (fixes "Sign in to confirm you\'re not a bot")'
        )
        cookie_frame.pack(fill="x", **pad)
        ttk.OptionMenu(
            cookie_frame, self.browser, BROWSER_OPTIONS[0], *BROWSER_OPTIONS
        ).pack(fill="x", padx=10, pady=6)
        ttk.Label(
            cookie_frame,
            text="Pick the browser you're logged into YouTube with. Close that\n"
                 "browser first if the download fails with a cookie-database error.",
            foreground="#666",
            justify="left",
        ).pack(fill="x", padx=10, pady=(0, 6))

        self.progress = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.progress.pack(fill="x", **pad)

        ttk.Label(self, textvariable=self.status, foreground="#555").pack(
            fill="x", padx=10
        )

        self.download_btn = ttk.Button(
            self, text="Download", command=self.start_download
        )
        self.download_btn.pack(pady=12)

    def _refresh_quality_options(self):
        self.video_quality_menu.pack_forget()
        self.audio_quality_menu.pack_forget()
        if self.mode.get() == "video":
            self.video_quality_menu.pack(fill="x", padx=10, pady=6)
        else:
            self.audio_quality_menu.pack(fill="x", padx=10, pady=6)

    def _cookie_opts(self):
        choice = self.browser.get()
        if choice == "None":
            return {}
        return {"cookiesfrombrowser": (choice.lower(),)}

    def browse_dir(self):
        chosen = filedialog.askdirectory(initialdir=self.output_dir.get())
        if chosen:
            self.output_dir.set(chosen)

    # ------------------------------------------------------------ actions --
    def fetch_info(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Paste a YouTube link first.")
            return
        if yt_dlp is None:
            messagebox.showerror(
                "Missing dependency",
                "yt-dlp is not installed. See README.md for setup steps.",
            )
            return

        self.status.set("Fetching video info…")

        def worker():
            try:
                opts = {"quiet": True, "skip_download": True}
                opts.update(self._cookie_opts())
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                duration = info.get("duration") or 0
                mins, secs = divmod(int(duration), 60)
                text = '"{}" — {}:{:02d} — {}'.format(
                    info.get("title", "Unknown title"), mins, secs,
                    info.get("uploader", ""),
                )
                self.after(0, lambda: self.info_label.config(text=text))
                self.after(0, lambda: self.status.set("Ready to download."))
            except Exception as exc:
                self.after(0, lambda: self.status.set("Could not fetch info."))
                self.after(0, lambda e=exc: messagebox.showerror("Error", str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Paste a YouTube link first.")
            return
        if yt_dlp is None:
            messagebox.showerror(
                "Missing dependency",
                "yt-dlp is not installed. See README.md for setup steps.",
            )
            return

        out_dir = self.output_dir.get().strip() or str(Path.home() / "Downloads")
        Path(out_dir).mkdir(parents=True, exist_ok=True)

        self.download_btn.config(state="disabled")
        self.progress["value"] = 0
        self.status.set("Starting download…")

        threading.Thread(
            target=self._download_worker, args=(url, out_dir), daemon=True
        ).start()

    def _progress_hook(self, d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            if total:
                pct = downloaded / total * 100
                self.after(0, lambda p=pct: self.progress.config(value=p))
            speed = d.get("_speed_str", "").strip()
            if speed:
                self.after(0, lambda s=speed: self.status.set(f"Downloading… {s}"))
        elif d.get("status") == "finished":
            self.after(0, lambda: self.status.set("Processing (merging/converting)…"))

    def _download_worker(self, url, out_dir):
        try:
            outtmpl = os.path.join(out_dir, "%(title)s.%(ext)s")
            if self.mode.get() == "video":
                fmt = VIDEO_QUALITIES[self.video_quality.get()]
                ydl_opts = {
                    "format": fmt,
                    "outtmpl": outtmpl,
                    "merge_output_format": "mp4",
                    "progress_hooks": [self._progress_hook],
                    "quiet": True,
                    "noprogress": True,
                }
            else:
                codec, quality = AUDIO_QUALITIES[self.audio_quality.get()]
                postprocessor = {"key": "FFmpegExtractAudio", "preferredcodec": codec}
                if quality:
                    postprocessor["preferredquality"] = quality
                ydl_opts = {
                    "format": "bestaudio/best",
                    "outtmpl": outtmpl,
                    "postprocessors": [postprocessor],
                    "progress_hooks": [self._progress_hook],
                    "quiet": True,
                    "noprogress": True,
                }
            ydl_opts.update(self._cookie_opts())

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            self.after(0, lambda: self.progress.config(value=100))
            self.after(0, lambda: self.status.set("Done! Saved to " + out_dir))
            self.after(
                0, lambda: messagebox.showinfo("Finished", "Download complete.")
            )
        except Exception as exc:
            traceback.print_exc()
            self.after(0, lambda: self.status.set("Download failed."))
            self.after(0, lambda e=exc: messagebox.showerror("Error", str(e)))
        finally:
            self.after(0, lambda: self.download_btn.config(state="normal"))


if __name__ == "__main__":
    app = DownloaderApp()
    app.mainloop()
