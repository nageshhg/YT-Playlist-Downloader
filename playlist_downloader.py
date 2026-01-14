import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess, threading, os, time, shutil, sys, requests
from tqdm import tqdm

APP_NAME = "YT Playlist Downloader"
LOG_FILE = "downloaded_files.txt"
CURRENT_VERSION = "1.1.0"  # Your EXE version

# Multi-source version files
VERSION_SOURCES = [
    "https://raw.githubusercontent.com/nageshhg/YT-Playlist-Downloader/main/version.txt",
    "https://vedavijnana.in/YT%20Playlist%20Downloader/version.txt",
    "https://drive.google.com/uc?export=download&id=1e-u6MtwkvMOlcwjCG7czP-7m1JDuCLoc"
]

# ---------- Utilities ----------
def is_node_installed():
    try:
        subprocess.run(["node", "-v"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except:
        return False

def load_downloaded():
    if not os.path.exists(LOG_FILE):
        return set()
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f.readlines())

def save_downloaded(filename):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(filename + "\n")

downloaded_files = load_downloaded()

# ---------- Updater ----------
def check_for_update():
    new_version = None
    download_url = None
    for url in VERSION_SOURCES:
        try:
            r = requests.get(url, timeout=5)
            if r.status_code == 200:
                remote_version = r.text.strip()
                if remote_version != CURRENT_VERSION:
                    new_version = remote_version
                    # Assume EXE has same base name on each source
                    if "github" in url:
                        download_url = f"https://github.com/nageshhg/YT-Playlist-Downloader/releases/latest/download/YT%20Playlist%20Downloader.exe"
                    elif "vedavijnana.in" in url:
                        download_url = "https://vedavijnana.in/YT%20Playlist%20Downloader/YT Playlist Downloader.exe"
                    else:  # Google Drive
                        download_url = "https://drive.google.com/uc?export=download&id=1rszqauxd54DVNJZ5IxgMNHipIiOnLb5i"
                    break
        except:
            continue
    return new_version, download_url

def download_update(url):
    temp_file = "YT Playlist Downloader_new.exe"
    r = requests.get(url, stream=True)
    total = int(r.headers.get('content-length', 0))
    with open(temp_file, 'wb') as f, tqdm(total=total, unit='B', unit_scale=True, desc="Updating") as pbar:
        for data in r.iter_content(1024*1024):
            f.write(data)
            pbar.update(len(data))
    # Replace current EXE
    try:
        exe_path = sys.executable
        backup = exe_path + ".bak"
        shutil.move(exe_path, backup)
        shutil.move(temp_file, exe_path)
        messagebox.showinfo(APP_NAME, f"Updated to new version successfully!\nOld EXE backed up as .bak")
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Failed to update: {e}")

# ---------- Downloader ----------
def start_download():
    url = url_entry.get().strip()
    folder = folder_var.get()
    mode = mode_var.get()
    quality = quality_var.get()
    shutdown_mode = power_var.get()
    delay = int(delay_var.get())

    if not url:
        messagebox.showerror("Error", "Please enter a YouTube URL or Playlist")
        return
    if not folder:
        messagebox.showerror("Error", "Select download folder")
        return

    os.makedirs(folder, exist_ok=True)

    def run():
        status_label.config(text="Downloading...")
        base_cmd = [
            "yt-dlp",
            "--yes-playlist",
            "--continue",
            "--ignore-errors",
            "--no-overwrites",
            "--download-archive", LOG_FILE,
            "-P", folder
        ]
        if mode == "Video":
            if quality == "Best":
                base_cmd += ["-f", "bestvideo+bestaudio/best"]
            else:
                base_cmd += ["-f", f"bestvideo[height<={quality[:-1]}]+bestaudio/best"]
        else:  # Audio
            base_cmd += [
                "-x",
                "--audio-format", "mp3",
                "--audio-quality", quality.replace("k", "")
            ]
        base_cmd.append(url)

        process = subprocess.Popen(base_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in process.stdout:
            output_box.insert(tk.END, line)
            output_box.see(tk.END)
        status_label.config(text="Download completed!")

        # Power action
        if shutdown_mode != "None":
            status_label.config(text=f"{shutdown_mode} in {delay} minutes...")
            time.sleep(delay * 60)
            if shutdown_mode == "Shutdown":
                os.system("shutdown /s /t 10")
            elif shutdown_mode == "Hibernate":
                os.system("shutdown /h")

    threading.Thread(target=run, daemon=True).start()

# ---------- GUI ----------
root = tk.Tk()
root.title(APP_NAME)
root.geometry("850x650")

frame = ttk.Frame(root, padding=10)
frame.pack(fill="both", expand=True)

# URL
ttk.Label(frame, text="YouTube Playlist / Video URL:").grid(row=0, column=0, sticky="w")
url_entry = ttk.Entry(frame, width=80)
url_entry.grid(row=0, column=1, columnspan=3, pady=5)

# Folder
ttk.Label(frame, text="Download Folder:").grid(row=1, column=0, sticky="w")
folder_var = tk.StringVar()
folder_entry = ttk.Entry(frame, textvariable=folder_var, width=60)
folder_entry.grid(row=1, column=1)

def browse():
    folder = filedialog.askdirectory()
    if folder:
        folder_var.set(folder)
ttk.Button(frame, text="Browse", command=browse).grid(row=1, column=2)

# Mode
mode_var = tk.StringVar(value="Video")
ttk.Label(frame, text="Download Mode:").grid(row=2, column=0, sticky="w")
ttk.Radiobutton(frame, text="Video", variable=mode_var, value="Video").grid(row=2, column=1, sticky="w")
ttk.Radiobutton(frame, text="Audio Only", variable=mode_var, value="Audio").grid(row=2, column=2, sticky="w")

# Quality
quality_var = tk.StringVar(value="Best")
ttk.Label(frame, text="Quality:").grid(row=3, column=0, sticky="w")
quality_combo = ttk.Combobox(frame, textvariable=quality_var, width=20)
quality_combo["values"] = ("Best", "1080p", "720p", "360p", "320k", "192k", "128k", "64k")
quality_combo.grid(row=3, column=1, sticky="w")

# Power options
power_var = tk.StringVar(value="None")
ttk.Label(frame, text="After Download:").grid(row=4, column=0, sticky="w")
ttk.Radiobutton(frame, text="None", variable=power_var, value="None").grid(row=4, column=1, sticky="w")
ttk.Radiobutton(frame, text="Shutdown", variable=power_var, value="Shutdown").grid(row=4, column=2, sticky="w")
ttk.Radiobutton(frame, text="Hibernate", variable=power_var, value="Hibernate").grid(row=4, column=3, sticky="w")

# Delay
ttk.Label(frame, text="Power Delay (minutes):").grid(row=5, column=0, sticky="w")
delay_var = tk.StringVar(value="10")
ttk.Entry(frame, textvariable=delay_var, width=10).grid(row=5, column=1, sticky="w")

# Start Download
ttk.Button(frame, text="Start Download", command=start_download).grid(row=6, column=1, pady=10)

# Check for update button
def updater_thread():
    status_label.config(text="Checking for updates...")
    new_version, url = check_for_update()
    if new_version:
        if messagebox.askyesno(APP_NAME, f"New version {new_version} is available.\nDo you want to update now?"):
            download_update(url)
    else:
        messagebox.showinfo(APP_NAME, "You are using the latest version.")
    status_label.config(text="Idle")

ttk.Button(frame, text="Check for Update", command=lambda: threading.Thread(target=updater_thread).start()).grid(row=6, column=2, pady=10)

# Status and Output
status_label = ttk.Label(frame, text="Idle")
status_label.grid(row=7, column=1, sticky="w")
output_box = tk.Text(frame, height=20)
output_box.grid(row=8, column=0, columnspan=4, pady=10, sticky="nsew")
frame.columnconfigure(1, weight=1)
frame.rowconfigure(8, weight=1)

# ---------- About / Help Menu ----------
def show_about():
    messagebox.showinfo(APP_NAME, 
        f"{APP_NAME}\n\n"
        f"Version {CURRENT_VERSION}\n\n"
        "⚠️ Legal Notice:\n"
        "This software is for personal use only.\n"
        "Only download videos you own, have permission to use,\n"
        "or that are in the public domain / Creative Commons.\n\n"
        "Unauthorized downloading may violate copyright laws\n"
        "and YouTube's Terms of Service. The author is not responsible\n"
        "for misuse.\n\n"
        "Use responsibly and at your own risk."
    )

menu_bar = tk.Menu(root)
help_menu = tk.Menu(menu_bar, tearoff=0)
help_menu.add_command(label="About", command=show_about)
menu_bar.add_cascade(label="Help", menu=help_menu)
root.config(menu=menu_bar)

root.mainloop()
