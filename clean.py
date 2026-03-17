import os
import shutil

def reset_beets():
    for f in ["~/.config/beets/library.db", "~/.config/beets/state.pickle", "/mnt/Share/Media/Music/Library/", "/mnt/Share/Media/Music/Incoming/"]:
        path = os.path.expanduser(f)
        if os.path.exists(path):
            if os.path.isfile(path):
                print("Removing file: ", path)
                os.remove(path)
            else:
                print("Removing dir:", path)
                shutil.rmtree(path)
    
    print("Copying")
    os.mkdir("/mnt/Share/Media/Music/Incoming/")
    shutil.copytree("/mnt/Share/Media/Glazba/Peak Redoslijed", "/mnt/Share/Media/Music/Incoming/Peak Redoslijed")

reset_beets()