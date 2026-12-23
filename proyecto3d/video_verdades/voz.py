"""Narración por bloques: python voz.py carpeta [bloque...]. Guarda voz_<bloque>.mp3 y tiempos por palabra."""
import json, subprocess, base64, sys, os
d = sys.argv[1]; B = {}; cur = None
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guion.txt")):
    l = l.strip()
    if l.startswith("# "): cur = l[2:]; B[cur] = []
    elif l: B[cur].append(l)
N = list(B)
for i, b in enumerate(N):
    if len(sys.argv) > 2 and b not in sys.argv[2:]: continue
    body = {"text": "\n\n".join(B[b]), "model_id": "eleven_turbo_v2_5", "language_code": "es", "voice_settings": {"stability": .55, "similarity_boost": .8, "style": .1, "use_speaker_boost": True, "speed": .95}}
    if i: body["previous_text"] = " ".join(B[N[i-1]][-2:])
    if i+1 < len(N): body["next_text"] = B[N[i+1]][0]
    json.dump(body, open(f"{d}/b_{b}.json", "w"))
    r = subprocess.run(["curl", "-s", "--max-time", "200", "-H", "Content-Type: application/json", "--data-binary", f"@{d}/b_{b}.json", "https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"], capture_output=True, text=True)
    j = json.loads(r.stdout)
    if "audio_base64" not in j: print(b, str(j)[:400]); raise SystemExit(1)
    open(f"{d}/voz_{b}.mp3", "wb").write(base64.b64decode(j["audio_base64"])); json.dump(j["alignment"], open(f"{d}/al_{b}.json", "w")); print(b, len(body["text"]), "letras", round(j["alignment"]["character_end_times_seconds"][-1], 1), "s", flush=True)
