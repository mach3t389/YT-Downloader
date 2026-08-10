import os
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

YT_DLP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yt-dlp")
DEFAULT_DEST = os.path.join(os.path.expanduser("~"), "Music", "Youtube Downloads")


class App:
    def __init__(self, root):
        self.root = root
        root.title("YT Downloader")
        root.geometry("520x260")
        root.resizable(False, False)

        tk.Label(root, text="Lien YouTube (vidéo ou playlist) :").pack(anchor="w", padx=12, pady=(12, 0))
        self.url_entry = tk.Entry(root, width=70)
        self.url_entry.pack(padx=12, pady=(0, 10))

        tk.Label(root, text="Dossier de destination :").pack(anchor="w", padx=12)
        dest_frame = tk.Frame(root)
        dest_frame.pack(fill="x", padx=12, pady=(0, 10))
        self.dest_entry = tk.Entry(dest_frame, width=55)
        self.dest_entry.insert(0, DEFAULT_DEST)
        self.dest_entry.pack(side="left", fill="x", expand=True)
        tk.Button(dest_frame, text="Parcourir...", command=self.browse_folder).pack(side="left", padx=(6, 0))

        self.download_btn = tk.Button(root, text="Télécharger (MP3)", command=self.start_download, bg="#c00", fg="white", height=2)
        self.download_btn.pack(fill="x", padx=12, pady=10)

        self.status = tk.Label(root, text="Prêt.", anchor="w", justify="left", wraplength=490)
        self.status.pack(fill="x", padx=12, pady=(0, 12))

    def browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.dest_entry.get() or os.path.expanduser("~"))
        if folder:
            self.dest_entry.delete(0, tk.END)
            self.dest_entry.insert(0, folder)

    def start_download(self):
        url = self.url_entry.get().strip()
        dest = self.dest_entry.get().strip() or DEFAULT_DEST

        if not url:
            messagebox.showwarning("YT Downloader", "Colle un lien YouTube d'abord.")
            return

        os.makedirs(dest, exist_ok=True)
        self.download_btn.config(state="disabled", text="Téléchargement en cours...")
        self.status.config(text="Démarrage...")
        threading.Thread(target=self.run_download, args=(url, dest), daemon=True).start()

    def detect_playlist(self, url):
        try:
            result = subprocess.run(
                [sys.executable, "-m", "yt_dlp", "--flat-playlist", "--playlist-end", "1",
                 "--print", "%(playlist)s", "--skip-download", url],
                cwd=YT_DLP_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=30,
            )
            for line in result.stdout.splitlines():
                line = line.strip()
                if line and line != "NA":
                    return re.sub(r'[<>:"/\\|?*]', "", line).rstrip(" .")
        except Exception:
            pass
        return None

    def run_download(self, url, dest):
        playlist_name = self.detect_playlist(url)
        if playlist_name:
            out_template = os.path.join(dest, playlist_name, "%(playlist_index)s - %(title)s.%(ext)s")
        else:
            out_template = os.path.join(dest, "%(title)s.%(ext)s")

        cmd = [
            sys.executable, "-m", "yt_dlp",
            "-x", "--audio-format", "mp3",
            "--windows-filenames",
            "-o", out_template,
            url,
        ]
        try:
            process = subprocess.Popen(
                cmd, cwd=YT_DLP_DIR,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
            )
            for line in process.stdout:
                line = line.strip()
                if line:
                    self.root.after(0, self.status.config, {"text": line[:120]})
            process.wait()
            if process.returncode == 0:
                self.root.after(0, self.status.config, {"text": f"Terminé. Fichiers dans : {dest}"})
            else:
                self.root.after(0, self.status.config, {"text": "Terminé avec des erreurs (voir dernier message ci-dessus)."})
        except Exception as e:
            self.root.after(0, self.status.config, {"text": f"Erreur : {e}"})
        finally:
            self.root.after(0, self.download_btn.config, {"state": "normal", "text": "Télécharger (MP3)"})


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
