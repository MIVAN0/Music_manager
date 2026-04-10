import os
from mutagen.oggopus import OggOpus

SUPPORTED_EXTS = (".opus", ".ogg", ".flac", ".m4a", ".mp3")

def extract_youtube_id(path):
    try:
        audio = OggOpus(path)
        return audio.get("YOUTUBE_ID", [None])[0] # type: ignore
    except Exception:
        return None

def rebuild_archive(lib_root):
    ids = set()

    for root, _, files in os.walk(lib_root):
        for file in files:
            if file.lower().endswith(SUPPORTED_EXTS):
                full = os.path.join(root, file)
                yt_id = extract_youtube_id(full)
                if yt_id:
                    ids.add(yt_id)

    archive_path = os.path.join(lib_root, ".downloaded.txt")
    with open(archive_path, "w") as f:
        for yt_id in sorted(ids):
            f.write("youtube " + yt_id + "\n")

    print(f"Rebuilt archive with {len(ids)} entries")

if __name__ == "__main__":
    lib_root = input("Enter library root:\n-")
    rebuild_archive(lib_root)
