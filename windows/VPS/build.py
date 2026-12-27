"""Pack only the files needed for the Linux command service."""
import tarfile
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
app=base.parent/'Discord'
files='bot.js calls.js catalog.js myday.js open_music.js playlist.js resolve_music.js slash.js songs.js sync-commands.js uploads.js youtube_metadata.js package.json package-lock.json open-music.json media.py music.py'.split()
files+=['MyDay/'+s+'.py' for s in ['batch','bridge','commands','core','preferences','storage']]
with tarfile.open(sys.argv[1],'w:gz') as archive:
    for name in files:
        archive.add(app/name,'cecilia/Discord/'+name,recursive=False)
    for name in ['setup.py','cecilia.service','README.md']:
        archive.add(base/name,'cecilia/'+name,recursive=False)
