+ BUGS
    - [x] export can't find relative paths since library is not a subpath of playlist directory
    - [x] download worker stops if it fails one download
    - [x] settings can't be set for the first time
    - [x] skipping new artist or new title name doesn't work 
    - [x] ffmpeg not included
    - [x] lap library might raise errors when installing

+ TASKS
    - [ ] Add more comments
    - [ ] Remove file extensions from titles
    - [ ] Remove test code
    - [ ] Allow cookies for yt-dlp
    - [ ] Implement rebuild_archive in main
    - [x] Reorganize repo
    - [x] Add exporting to main
    - [x] Make inputs for root paths
    - [x] Make settings.txt for saving paths (library, incoming...)
    - [x] Remove up hardcoded paths
    - [x] Separate author and title prompt in manual review mode
    - [x] Automate beets setup
    - [x] Automate setting acoustid API

+ EXTRAS
    - [ ] Switch prints to logging
    - [ ] Make thumbnails and embedding optional (space saving mode)
    - [ ] Try to improve beets acoust id success rate
    - [ ] Parallelize beets_finalize
    - [ ] Add youtube playlists option
    - [ ] Add GUI
