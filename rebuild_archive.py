import os
from mutagen.oggopus import OggOpus

MUSIC_ROOT = "/mnt/Share/Media/Music/Incoming"
ARCHIVE_PATH = os.path.join(MUSIC_ROOT, ".downloaded.txt")

SUPPORTED_EXTS = (".opus", ".ogg", ".flac", ".m4a", ".mp3")

def extract_youtube_id(path):
    try:
        audio = OggOpus(path)
        return audio.get("YOUTUBE_ID", [None])[0]
    except Exception:
        return None

def main():
    ids = set()

    for root, _, files in os.walk(MUSIC_ROOT):
        for file in files:
            if file.lower().endswith(SUPPORTED_EXTS):
                full = os.path.join(root, file)
                yt_id = extract_youtube_id(full)
                if yt_id:
                    ids.add(yt_id)

    with open(ARCHIVE_PATH, "w") as f:
        for yt_id in sorted(ids):
            f.write("youtube " + yt_id + "\n")

    print(f"Rebuilt archive with {len(ids)} entries")

if __name__ == "__main__":
    main()
