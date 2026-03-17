import subprocess
import os
import re
from pathlib import Path
from mutagen import File as MutagenFile

INCOMING_DIR = "/mnt/Share/Media/Music/Incoming"
SUPPORTED_EXTS = (".opus", ".ogg", ".flac", ".m4a", ".mp3")
AUTHOR_TITLE_RE = re.compile(r"^.+\s[-–]\s.+$")


def run_beets_acoustid():
    print("\n=== Pass 1: AcoustID fingerprint import ===\n")
    subprocess.run(["beet", "import", "--quiet", INCOMING_DIR])


def run_beets_from_filename():
    print("\n=== Pass 2: Filename-based import ===\n")
    subprocess.run(["beet", "import", "--noautotag", "--quiet", INCOMING_DIR])


def collect_remaining_files():
    files = []
    for root, _, filenames in os.walk(INCOMING_DIR):
        for f in filenames:
            if f.lower().endswith(SUPPORTED_EXTS):
                files.append(Path(root) / f)
    return sorted(files)


def parse_artist_title(stem):
    m = re.match(r"^(.+?)\s[-–]\s(.+)$", stem)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, stem


def write_tags(path):
    artist, title = parse_artist_title(path.stem)
    try:
        audio = MutagenFile(path, easy=True)
        if audio is None:
            return
        if artist:
            audio["artist"] = artist
        audio["title"] = title
        audio.save()
    except Exception as e:
        print(f"  [WARN] Could not write tags: {e}")


def manual_review():
    files = collect_remaining_files()
    if not files:
        print("\nNo files remaining in Incoming.")
        return

    print(f"\n=== Manual review: {len(files)} file(s) ===")
    print("Press Enter to accept, or type a new name as 'Artist - Title'\n")

    try:
        for filepath in files:
            stem = filepath.stem
            ext = filepath.suffix

            print(f"  {filepath.name}")
            new_stem = input("  > ").strip()

            if not new_stem or new_stem == stem:
                write_tags(filepath)
                continue

            new_path = filepath.parent / f"{new_stem}{ext}"
            if new_path.exists():
                print(f"  WARNING: '{new_path.name}' already exists, skipping.")
                continue

            filepath.rename(new_path)
            write_tags(new_path)
            print(f"  → {new_path.name}\n")

    except KeyboardInterrupt:
        print("\n\nReview interrupted.")


def main():
    if not os.path.isdir(INCOMING_DIR):
        raise SystemExit(f"Incoming dir not found: {INCOMING_DIR}")

    run_beets_acoustid()
    manual_review()
    run_beets_from_filename()

    print("\nDone.")


if __name__ == "__main__":
    main()