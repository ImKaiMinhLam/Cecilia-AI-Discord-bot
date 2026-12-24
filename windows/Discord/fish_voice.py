"""Fish Audio voice selected by the user. Keep secrets out of preferences."""
import os, json, io, urllib.request

VOICE_ID = '1df12c4bb692423283fde2bdc7f84093'

def vault():
    from keyring.backends.Windows import WinVaultKeyring
    return WinVaultKeyring()

def key():
    return os.getenv('FISH_API_KEY') or vault().get_password('CeciliaFishAudio','api')

def store(value):
    vault().set_password('CeciliaFishAudio','api',value.strip())

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def request(text,speed):
    token=key()
    if not token:
        raise ValueError('Missing Fish Audio key')
    body=dict(text=text,reference_id=VOICE_ID,format='mp3',prosody=dict(speed=speed))
    req=urllib.request.Request('https://api.fish.audio/v1/tts',json.dumps(body).encode(),
        {'Authorization':'Bearer '+token,'Content-Type':'application/json','model':'s3-pro'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=20) as response:
        data=response.read(8_388_609)
        if not data or len(data)>8_388_608:
            raise ValueError('Invalid audio size')
        return io.BytesIO(data)
