"""Read public song metadata only. No account or audio requests."""
import json,sys,re
from ytmusicapi import YTMusic

def search(query):
    client=YTMusic(location="VN")
    rows=[]
    for item in client.search(query,filter="songs",limit=5)[:5]:
        video=item.get("videoId","")
        artist=", ".join(a["name"] for a in item.get("artists") or [] if a.get("name"))
        if item.get("title") and artist and re.fullmatch(r"[\w-]{11}",video or "",re.ASCII):
            rows.append(dict(title=item["title"][:180],artist=artist[:140],videoId=video))
    return rows

if __name__=="__main__":
    print(json.dumps(search(json.load(sys.stdin)["query"][:180])))
