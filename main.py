import download_playlist
import scrape_musi
import beets_finalize
import export
import os

LIB_ROOT = "/mnt/Share/Media/Music/Library/"
OUT_DIR = "/mnt/Share/Media/Music/Playlists/"

def get_input(text, validate=None, parse=None):
    # text = input text
    # validate = rule for checking if the input is acceptable
    # parse = parsing input after validating
    while True:
        if text is None:
            raw = input().strip()
        else:
            raw = input(text).strip()
        try:
            if validate:
                validate(raw)
            value = parse(raw) if parse else raw
            break
        except Exception as e:
            print(e)
    
    return value


def download_musi_playlist():
    def not_none(x):
        if x is None:
            raise Exception("No URL given")
    
    playlist_title, video_ids = get_input("Musi playlist URL:\n- ", validate=not_none, parse=scrape_musi.scrape_musi)
    playlist_title = input(f"Enter playlist title (current: {playlist_title}): ").strip() or playlist_title

    download_playlist.download_playlist(video_ids, playlist_title)
    
    return video_ids, playlist_title


def download_single_song():
    def not_none(x):
        if x is None:
            raise Exception("No URL given")
    def get_id(x):
        return x.split('=')[1].split('&')[0]
    video_id = get_input("Youtube URL:\n- ", validate=not_none, parse=get_id)
    
    download_playlist.download_playlist(video_id, "Single downloads")
    
    return [video_id], "Single downloads"


def download_youtube_playlist():
    print("Ong ne radim selenium za ovu glupost")


def download_custom_playlist():
    def extract_urls(path):
        video_ids = []
        try:
            with open(path) as f:
                urls = f.readlines()
            for i in range(len(urls)):
                video_ids.append(urls[i].split("/")[-1])
            
            return urls
        except Exception as e:
            print("Invalid path")
    
    video_ids = get_input("File path (.txt):\n- ", validate=os.path.exists, parse=extract_urls)
    playlist_title = input(f"Enter playlist title:\n- ")

    download_playlist.download_playlist(video_ids, playlist_title)
    
    return video_ids, playlist_title



if __name__ == "__main__":
    mode_options = [("Single song", download_single_song), ("Youtube playlist", download_youtube_playlist), ("Musi playlist", download_musi_playlist), ("Custom playlist", download_custom_playlist)]
    print("Select mode (number): ")
    for i, opt in enumerate(mode_options):
        print(f"{i+1}. {opt[0]}")

    def in_range(x):
        if not(1 <= int(x) <= len(mode_options)):
            raise Exception("Invalid number")
    
    mode = get_input("- ", in_range, lambda x: int(x))
    
    # DOWNLOAD
    print(f"Selected {mode_options[mode-1][0]}") # type: ignore
    video_ids, playlist_title = mode_options[mode-1][1]() # type: ignore

    with open("last_download.txt", "w") as f:
        for id in video_ids:
            f.write(id + '\n')

    # LIBRARY IMPORT
    print("Running beets...")
    os.makedirs(LIB_ROOT, exist_ok=True)
    beets_finalize.run_beets_acoustid()
    beets_finalize.manual_review()
    beets_finalize.run_beets_from_filename()

    # M3U PLAYLIST EXPORT
    print("Exporting playlist to .m3u file...")
    os.makedirs(OUT_DIR, exist_ok=True)
    export.export_m3u(playlist_name=playlist_title, video_ids=video_ids, library_root=LIB_ROOT, out_dir=OUT_DIR)

