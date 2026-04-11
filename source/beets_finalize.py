import subprocess
import os
import re
from pathlib import Path
from mutagen import File as MutagenFile

SUPPORTED_EXTS = (".opus", ".ogg", ".flac", ".m4a", ".mp3")
AUTHOR_TITLE_RE = re.compile(r"^.+\s[-–]\s.+$")
CONFIG_PATH = os.path.join("source", "config", "config.yaml")

def run_beets_acoustid(incoming_dir):
    print("\n=== Pass 1: AcoustID fingerprint import ===\n")
    subprocess.run(["beet",  "--config", CONFIG_PATH, "import", "--quiet", incoming_dir])


def run_beets_from_filename(incoming_dir):
    print("\n=== Pass 2: Filename-based import ===\n")
    subprocess.run(["beet",  "--config", CONFIG_PATH, "import", "--noautotag", "--quiet", incoming_dir])


def collect_remaining_files(incoming_dir) -> list[Path]:
    files = []
    for root, _, filenames in os.walk(incoming_dir):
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


def manual_review(incoming_dir):
    files = collect_remaining_files(incoming_dir)
    if not files:
        print("\nNo files remaining in Incoming.")
        return

    print(f"\n=== Manual review: {len(files)} file(s) ===")
    print("Press Enter to accept, or type a new name'\n")

    try:
        for filepath in files:
            print(f"{filepath.name}")
            
            stem = filepath.stem
            ext = filepath.suffix

            if filepath.name.count("-") == 0:
                old_artist, old_title = "", filepath.name
            else:
                old_artist, old_title = filepath.name.split(" - ")
            
            new_artist = input(f"  > Artist (current: {old_artist}): ").strip()
            new_artist = old_artist if not new_artist else new_artist

            new_title = input(f"  > Title (current: {old_title}): ").strip()
            new_title = old_title if not new_title else new_title

            new_stem = f"{new_artist} - {new_title}"

            if new_stem == stem:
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
    incoming_dir = input("Incoming dir:\n-")
    if not os.path.isdir(incoming_dir):
        raise SystemExit(f"Incoming dir not found: {incoming_dir}")

    run_beets_acoustid(incoming_dir)
    manual_review(incoming_dir)
    run_beets_from_filename(incoming_dir)

    print("\nDone.")


if __name__ == "__main__":
    main()