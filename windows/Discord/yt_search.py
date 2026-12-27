"""Read public song metadata only. No account or audio requests."""
import json,sys,re
from ytmusicapi import YTMusic

def music_search(query):
    client=YTMusic(location="VN")
    rows=[]
    for item in client.search(query,filter="songs",limit=5)[:5]:
        video=item.get("videoId","")
        artist=", ".join(a["name"] for a in item.get("artists") or [] if a.get("name"))
        if item.get("title") and artist and re.fullmatch(r"[\w-]{11}",video or "",re.ASCII):
            rows.append(dict(title=item["title"][:180],artist=artist[:140],videoId=video))
    return rows

def search(query):
    try:
        rows = music_search(query)
    except Exception:
        rows = []
    if rows or not query.strip():
        return rows
    # Search results only. Never resolve a video or expose stream URLs.
    from yt_dlp import YoutubeDL
    options = dict(extract_flat=True, skip_download=True, quiet=True,
                   no_warnings=True, socket_timeout=4, retries=0, cachedir=False)
    with YoutubeDL(options) as client:
        result = client.extract_info("ytsearch5:" + query, download=False)
        for item in (result or {}).get("entries", []):
            if not item:
                continue
            title = item.get("title")
            artist = item.get("channel") or item.get("uploader")
            video = item.get("id")
            if title and artist and re.fullmatch(r"[a-zA-Z0-9_-]{11}", video or ""):
                rows.append(dict(title=title[:180],artist=artist[:140],videoId=video,source="YouTube"))
    return rows

if __name__=="__main__":
    print(json.dumps(search(json.load(sys.stdin)["query"][:180])))
