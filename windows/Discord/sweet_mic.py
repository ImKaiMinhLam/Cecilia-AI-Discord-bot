"""Mic-only VieNeu profile. No network requests during conversations."""
import os
from pathlib import Path
import numpy as np
from preferences import prefs

REFERENCE = Path(__file__).resolve().parents[1] / 'Cecilia-Sweet.wav'

def load():
    os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_XET='1')
    from vieneu import Vieneu
    model = Vieneu(mode='v3turbo', backend='onnx', precision='int8')
    model.add_voice('Cecilia Sweet', str(REFERENCE), denoise=False)
    return model

def render(model, text):
    speed = max(.8,min(1.25,float(prefs().get('speed',1))))
    wave = np.asarray(model.infer(text,voice='Cecilia Sweet'),dtype=np.float32).reshape(-1)
    if not wave.size or not np.isfinite(wave).all() or np.max(np.abs(wave)) < .001:
        raise ValueError('Empty speech')
    if speed != 1.0:
        import soxr
        wave = soxr.resample(wave,48000*speed,48000)
    pcm = (np.clip(wave,-1,1)*32767).astype('<i2')
    return np.repeat(pcm,2).tobytes()

