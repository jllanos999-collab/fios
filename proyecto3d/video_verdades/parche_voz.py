"""Regraba líneas sueltas con la misma voz: python parche_voz.py carpeta toma linea... (toma: a, b, c). Guarda carpeta/p/<linea>_<toma>.mp3 y .json"""
import json, subprocess, base64, sys, os
from concurrent.futures import ThreadPoolExecutor
d, tk = sys.argv[1:3]; os.makedirs(f"{d}/p", exist_ok=True); L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tiempos.json")))["lineas"]; I = {l["id"]: i for i, l in enumerate(L)}
ESCRITO = {"Luo": "Lúo"}  # cómo se le escribe a la voz para que acentúe bien
def pide(id):
    i = I[id]; t = L[i]["txt"]
    for a, b in ESCRITO.items(): t = t.replace(a, b)
    body = {"text": t, "model_id": "eleven_turbo_v2_5", "language_code": "es", "seed": 100+ord(tk[0]), "voice_settings": {"stability": .62, "similarity_boost": .8, "style": 0, "use_speaker_boost": True, "speed": float(os.environ.get("VEL", .95))}}
    if i: body["previous_text"] = L[i-1]["txt"]
    if i+1 < len(L): body["next_text"] = L[i+1]["txt"]
    r = subprocess.run(["curl", "-s", "--max-time", "90", "-H", "Content-Type: application/json", "--data-binary", "@-", "https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"], input=json.dumps(body), capture_output=True, text=True); j = json.loads(r.stdout)
    if "audio_base64" not in j: return id, str(j)[:300]
    open(f"{d}/p/{id}_{tk}.mp3", "wb").write(base64.b64decode(j["audio_base64"])); json.dump(j["alignment"], open(f"{d}/p/{id}_{tk}.json", "w")); return id, len(t)
with ThreadPoolExecutor(2) as x: [print(*r) for r in x.map(pide, sys.argv[3:])]
