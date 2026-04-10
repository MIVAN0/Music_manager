import requests
import json

def scrape_musi(playlist_url):
    playlist_id = playlist_url.split("/")[-1]   # Vađenje koda iz url-a
    api_url = f"https://feelthemusi.com/api/v4/playlists/fetch/{playlist_id}"
    
    # Odgovor Musi api-ja
    response = requests.get(api_url) 
    response.raise_for_status()
    payload = response.json()
    
    if payload.get("error"):
        raise Exception(payload.get("error"))

    # Izvlačenje podataka iz odgovora
    inner_json = payload["success"]["data"]
    playlist = json.loads(inner_json)
    video_ids = [track["video_id"] for track in playlist["data"]] # Filtriranje podataka za video ID-eve
    playlist_title = playlist["title"]

    return playlist_title, video_ids


if __name__ == "__main__":
    playlist_url = input("Playlist url or id:\n- ")
    playlist_title, video_ids = scrape_musi(playlist_url)
    
    print(playlist_title)
    for url in video_ids:
        print(url)
