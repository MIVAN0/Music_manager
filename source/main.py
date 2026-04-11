import download_playlist as download_playlist
import scrape_musi as scrape_musi
import beets_finalize as beets_finalize
import export as export
import os
import toml
from pathlib import Path
from sys import exit

DIR_PATH = os.path.dirname(os.path.realpath(__file__))
CONFIG_DIR = os.path.join(DIR_PATH, "config")
BEETS_CONFIG_PATH = os.path.join(CONFIG_DIR, "config.yaml")
SETTINGS_PATH = os.path.join(CONFIG_DIR, "settings.toml")

def exit_program():
    print("Goodbye")
    exit()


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


def select_option(options):
    print("\nSelect mode (number): ")
    for i, opt in enumerate(options):
        print(f"{i+1}. {opt[0]}")

    def in_range(x):
        if not(1 <= int(x) <= len(options)):
            raise Exception("Invalid number")
    
    mode = get_input("- ", in_range, lambda x: int(x))
    
    print(f"Selected {options[mode-1][0]}") # type: ignore
    return options[mode-1] # type: ignore


def set_root_dir():
    def path_exists(x):
        if x[-1] != '/':
            x += '/'
        if not os.path.isdir(x):
            raise Exception("Path does not exist or is invalid")
    
    root = get_input("Input root directory path ('Incoming', 'Library' and 'Playlist' directories will be made in it)\n- ", validate=path_exists)

    settings = {
        "dirs": {
            "root": root,
            "incoming": os.path.join(root, "Incoming"),
            "library": os.path.join(root, "Library"),
            "playlists": os.path.join(root, "Playlists")
        },
        "paths": {
            "archive": os.path.join(root, "Incoming", ".downloaded.txt")
        }
    }

    Path(SETTINGS_PATH).touch(exist_ok=True)
    with open(SETTINGS_PATH, "w") as f:
        toml.dump(settings, f)


def create_main_tree():
    with open(SETTINGS_PATH, "r") as f:
        settings = toml.load(f)
    
    ROOT = settings["dirs"]["root"]
    INCOMING_DIR = settings["dirs"]["incoming"]
    LIBRARY_DIR = settings["dirs"]["library"]
    PLAYLISTS_DIR = settings["dirs"]["playlists"]
    ARCHIVE_PATH = settings["paths"]["archive"]

    for dir in [ROOT, INCOMING_DIR, LIBRARY_DIR, PLAYLISTS_DIR]:
        if not os.path.isdir(dir):
            os.mkdir(dir)
    
    for path in [ARCHIVE_PATH]:
        if not os.path.exists(path):
            Path(path).touch()


def download_musi_playlist():
    with open(SETTINGS_PATH, "r") as f:
        settings = toml.load(f)
    
    def not_none(x):
        if x is None:
            raise Exception("No URL given")
    
    playlist_title, video_ids = get_input("Musi playlist URL:\n- ", validate=not_none, parse=scrape_musi.scrape_musi)
    playlist_title = input(f"Enter playlist title (current: {playlist_title}): ").strip() or playlist_title

    download_playlist.download_playlist(video_ids, playlist_title, incoming_dir=settings["dirs"]["incoming"], archive_path=settings["paths"]["archive"])
    
    return video_ids, playlist_title


def download_single_song():
    with open(SETTINGS_PATH, "r") as f:
        settings = toml.load(f)
    
    def not_none(x):
        if x is None:
            raise Exception("No URL given")
    def get_id(x):
        return x.split('=')[1].split('&')[0]
    video_ids = [get_input("Youtube URL:\n- ", validate=not_none, parse=get_id)]
    
    download_playlist.download_playlist(video_ids, "Single downloads", incoming_dir=settings["dirs"]["incoming"], archive_path=settings["paths"]["archive"])
    
    return video_ids, "Single downloads"


def download_youtube_playlist():
    print("Ong ne radim selenium za ovu glupost")


def download_custom_playlist():
    with open(SETTINGS_PATH, "r") as f:
        settings = toml.load(f)
    
    def extract_urls(path):
        video_ids = []
        try:
            with open(path) as f:
                urls = f.read().splitlines()
            for i in range(len(urls)):
                video_ids.append(urls[i].split("/")[-1])
            
            return urls
        except Exception as e:
            print("Invalid path")
    
    video_ids = get_input("File path (.txt):\n- ", validate=os.path.exists, parse=extract_urls)
    playlist_title = input(f"Enter playlist title:\n- ")

    download_playlist.download_playlist(video_ids, playlist_title, incoming_dir=settings["dirs"]["incoming"], archive_path=settings["paths"]["archive"])
    
    return video_ids, playlist_title


def download_main():
    with open(SETTINGS_PATH, "r") as f:
        settings = toml.load(f)
    
    mode = select_option([("Single song", download_single_song), 
                          ("Youtube playlist", download_youtube_playlist),
                          ("Musi playlist", download_musi_playlist),
                          ("Custom playlist", download_custom_playlist)])
    # DOWNLOAD
    video_ids, playlist_title = mode[1]() # type: ignore

    with open("last_download.txt", "w") as f:
        for id in video_ids:
            f.write(id + '\n')

    # LIBRARY IMPORT
    lib_import = select_option([("Import to library with beets", True),
                                ("Skip", False)])
    if not lib_import[1]:
        return
    print("Running beets...")
    beets_finalize.run_beets_acoustid(settings["dirs"]["incoming"])
    beets_finalize.manual_review(settings["dirs"]["incoming"])
    beets_finalize.run_beets_from_filename(settings["dirs"]["incoming"])

    # M3U PLAYLIST EXPORT
    playlist_export = select_option([("Export playlist to .m3u file", True),
                                     ("Skip", False)])
    if not playlist_export[1]:
        return
    print("Exporting playlist to .m3u file...")
    export.export_m3u(playlist_name=playlist_title, video_ids=video_ids, library_root=settings["dirs"]["library"], out_dir=settings["dirs"]["playlists"])


def settings_main():
    mode = select_option([("Set root directory", set_root_dir),
                          ("Exit", lambda: None)])
    mode[1]()


def help_main():
    print("Not yet implemented")


def set_settings_path(path):
    global SETTINGS_PATH
    SETTINGS_PATH = path


def check_api_key():
    with open(BEETS_CONFIG_PATH, 'r') as f:
        while f.readline().strip() != "acoustid:": continue
        key_line = f.readline().strip()
    
    if not key_line.split(':')[-1]:
        return False
    return True


def set_api_key():
    key = input("Go to https://acoustid.org/api-key and get an API key:\n-")
    with open(BEETS_CONFIG_PATH, 'r') as f:
        lines = f.readlines()

    for i, line in enumerate(lines):
        if line.strip() != "acoustid:": continue
        lines[i+1] = lines[i+1].replace('\n', f"{key}\n")
        break

    with open(BEETS_CONFIG_PATH, 'w') as f:
        f.writelines(lines)
        

if __name__ == "__main__":
    if not os.path.exists(SETTINGS_PATH):
        set_root_dir()
    create_main_tree()

    if not check_api_key():
        print("No AcoustID API key")
        set_api_key()

    while True:
        print("\033[H\033[J") # Clear terminal
        mode = select_option([("Download songs", download_main),
                              ("Settings", settings_main),
                              ("Help", help_main),
                              ("Exit", exit_program)])
        mode[1]()
