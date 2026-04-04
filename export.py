from mutagen import File
from pathlib import Path
import os

def extract_youtube_id(path):
    audio = File(path)
    return audio.get("YOUTUBE_ID", [None])[0] # type: ignore

def export_m3u(playlist_name, video_ids, library_root, out_dir):
    out = Path(out_dir) / f"{playlist_name}.m3u"
    with out.open("w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for vid in video_ids:
            for file in Path(library_root).rglob("*.opus"):
                if extract_youtube_id(file) == vid:
                    rel = os.path.relpath(file, out.parent)
                    print("Found: ", rel)
                    f.write(str(rel) + "\n")
                    break
            else:
                print("Could not find: ", vid)

if __name__ == '__main__':
    with open("last_download.txt", "r") as f:
        video_ids = f.read().splitlines()

    print(video_ids)
    LIB_ROOT = "/mnt/Share/Media/Music/Library/"
    OUT_DIR = "/mnt/Share/Media/Music/Playlists/"

    export_m3u("Peak Redoslijed", video_ids, LIB_ROOT, OUT_DIR)