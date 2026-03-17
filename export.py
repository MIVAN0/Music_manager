from mutagen import File
from pathlib import Path

def extract_youtube_id(path):
    audio = File(path)
    return audio.get("YOUTUBE_ID", [None])[0]

def export_m3u(playlist_name, video_ids, library_root, out_dir):
    out = Path(out_dir) / f"{playlist_name}.m3u"
    with out.open("w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for vid in video_ids:
            for file in Path(library_root).rglob("*.opus"):
                if extract_youtube_id(file) == vid:
                    rel = file.relative_to(out.parent)
                    f.write(str(rel) + "\n")
                    break
