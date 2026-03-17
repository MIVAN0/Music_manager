import os
import time
import requests
import json
import re
from yt_dlp import YoutubeDL
from mutagen.oggopus import OggOpus
from concurrent.futures import ThreadPoolExecutor, as_completed
import scrape_musi

# ================= CONFIG =================

DOWNLOAD_MUSIC_ROOT = "/mnt/Share/Media/Music/Incoming"
ARCHIVE_PATH = os.path.join(DOWNLOAD_MUSIC_ROOT, ".downloaded.txt")

AUDIO_CODEC = "opus"
AUDIO_QUALITY = "96"

MAX_WORKERS = 4

# =========================================

class CleanTitleYDL(YoutubeDL):
    def prepare_filename(self, info_dict, *args, **kwargs):
        info_dict["title"] = fix_title(info_dict)
        return super().prepare_filename(info_dict, *args, **kwargs)

def fix_title(info):
    title = info.get("title", "")
    artist = info.get("artist")
    uploader = info.get("uploader")

    JUNK_WORDS = r"(official|video|lyric|lyrics|hd|audio|mv|animated|ncs|copyright free music)"

    # Brisanje svega nakon //
    title = re.sub(r"\s//.*$", "", title, flags=re.IGNORECASE)

    # Brisanje neželjenih djelova
    title = re.sub(rf"[\(\[][^)\]]*{JUNK_WORDS}[^)\]]*[\)\]]", "", title,flags=re.IGNORECASE) # U zagradama
    title = re.sub(rf"\b{JUNK_WORDS}(?:\s+{JUNK_WORDS})*\b", "", title, flags=re.IGNORECASE) # Bez zagrada
    title = re.sub(r"[\(\[]\d{4}[\)\]]", "", title) # (godina)

    # Uklanjanje ostataka
    title = re.sub(r"[\|\-/\\]+$", "", title) # \, |, /
    title = re.sub(r'(["“”‘’]{2,}|^[\'“”‘’]|[\'“”‘’]$)', '', title) # "", '', ‘’, “”
    title = re.sub(r"\s{2,}", " ", title).strip() # nepotrebni razmaci

    # Uklanjanje "- Topic" iz imena autora
    if uploader:
        uploader = re.sub(r"\s*-\s*Topic$", "", uploader, flags=re.IGNORECASE).strip()
    
    # Provjera je li naslov dobar
    def title_contains_artist(t, a):
        if not a:
            return False
        a_esc = re.escape(a)
        return bool(
            re.search(rf"\b{a_esc}\b\s*[-|]", t, flags=re.IGNORECASE) or
            re.search(rf"[-|]\s*\b{a_esc}\b", t, flags=re.IGNORECASE)
        )
    
    # Prepravljanje naslova u "[Autor] - [Naslov]"
    chosen_artist = artist or uploader
    if chosen_artist and title_contains_artist(title, chosen_artist):
        return title
    if re.match(r".+\s[-|]\s.+", title):
        return title
    if chosen_artist:
        return f"{chosen_artist} - {title}"
    
    return title



def write_youtube_id(filepath, video_id):
    # Check if the download is finished
    if not filepath or not filepath.endswith(".opus"):
        return

    try:
        audio = OggOpus(filepath)
        if "YOUTUBE_ID" in audio:
            return
        audio["YOUTUBE_ID"] = video_id
        audio.save()
    except Exception as e:
        print(f"[WARN] Failed writing YOUTUBE_ID: {e}")


def download_musi_playlist(playlist_url, user_playlist_title=None):
    playlist_title, video_ids = scrape_musi.scrape_musi(playlist_url)
    playlist_title = user_playlist_title or playlist_title

    target_folder = os.path.join(DOWNLOAD_MUSIC_ROOT, playlist_title)
    os.makedirs(target_folder, exist_ok=True)

    video_urls = [f"https://youtube.com/watch?v={vid}" for vid in video_ids]

    # ---------- Progress tracker ----------

    progress_state = {
        "done": 0,
        "times": [],
        "last_finish": time.time(),
        "num_videos": len(video_urls)
    }
    
    def metadata_hook(d):
        if d["status"] != "finished":
            return

        info = d["info_dict"]

        new_title = fix_title(info)
        info["title"] = new_title

    def progress_hook(d):
        now = time.time()
        if d["status"] == "finished":
            # update global progress
            progress_state["done"] += 1
            elapsed = now - progress_state["last_finish"]
            progress_state["last_finish"] = now
            if elapsed > 0.5:
                progress_state["times"].append(elapsed)
            if len(progress_state["times"]) > 10:
                progress_state["times"].pop(0)

        elif d["status"] == "downloading":
            if progress_state["times"]:
                avg = sum(progress_state["times"]) / len(progress_state["times"])
                eta_sec = int(avg * (progress_state["num_videos"] - progress_state["done"]))
                eta_str = f"{eta_sec//60}:{eta_sec%60:02d}"
            else:
                eta_str = "Unknown"

            vid = d.get("info_dict", {}).get("id", "????")
            num_digits = len(str(progress_state["num_videos"]))
            print(f"\r[{progress_state['done']+1:{num_digits}}/{progress_state['num_videos']}] Downloading {vid} | ETA: {eta_str}", end="     ", flush=True)


    # ---------- Postprocessor hook ----------

    def yt_id_hook(d):
        if d["status"] != "finished":
            return

        info = d["info_dict"]
        write_youtube_id(info["filepath"], info["id"])

    # ---------- yt-dlp options ----------

    ytdlp_opts = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(target_folder, "%(title)s.%(ext)s"),
        "writethumbnail": True,
        "embedthumbnail": True,

        # Silence noise
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,

        # Speed
        "concurrent_fragment_downloads": 4,

        # Deduplication
        "download_archive": ARCHIVE_PATH,
        "noplaylist": True,

        # Keep filenames readable
        "restrictfilenames": False,

        # Hooks
        "progress_hooks": [progress_hook, metadata_hook],
        "postprocessor_hooks": [yt_id_hook],

        # Postprocessing
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": AUDIO_CODEC,
                "preferredquality": AUDIO_QUALITY,
            },
            {"key": "EmbedThumbnail"},
        ],
    }
    
    def download_worker(url_chunk):
        with CleanTitleYDL(ytdlp_opts) as ydl:
            ydl.download(url_chunk)

    chunk_size = max(1, len(video_urls) // MAX_WORKERS)
    chunks = [video_urls[i:i+chunk_size] for i in range(0, len(video_urls), chunk_size)]
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(download_worker, chunk) for chunk in chunks]
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print("\nDownload failed:", e)


if __name__ == "__main__":
    url = input("Musi playlist URL: ").strip()
    if not url:
        raise SystemExit("No URL given")

    mode_options = ["Single link", "Youtube playlist", "Musi playlist", "Custom playlist"]
    print("Select mode (number): ")
    for i, opt in enumerate(mode_options):
        print(f"{i}. {opt}")

    while True:
        mode = input("-")
        try:
            mode = int(mode)
            if 1 <= mode <= len(mode_options):
                break
        except ValueError:
            pass
        
        print("Invalid number")

    name = input("Custom playlist name (optional): ").strip() or None
    download_musi_playlist(url, name)

#6uzztu
