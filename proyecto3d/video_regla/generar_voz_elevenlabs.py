import json, subprocess, base64
W = json.load(open("/tmp/claude-0/s/947719347072/scratchpad/vid2/words.json"))
fix = {19: "qué", 49: "ganas", 67: "duermes.", 114: "En", 154: "truco:", 159: "mano.", 160: "automatiza"}
merge_next = {53, 95, 130, 143, 160, 179}
words = []; i = 0
while i < len(W):
    s, e, w = W[i]; w = fix.get(i, w)
    if i in merge_next:
        nxt = W[i+1][2]; w = (w + nxt) if nxt == "%" else w
        if i == 179: w = "posees"
        e = W[i+1][1]; i += 1
    words.append([s, e, w]); i += 1
for w in words:
    if w[2] == "transporte": w[2] = "transporte,"
    if w[2] == "automatiza": w[2] = "Automatiza"
text = " ".join(w[2] for w in words)
body = {"text": text, "model_id": "eleven_multilingual_v2", "language_code": "es",
        "voice_settings": {"stability": 0.6, "similarity_boost": 0.8, "style": 0.1, "use_speaker_boost": True}}
json.dump(body, open("body.json", "w"), ensure_ascii=False)
r = subprocess.run(["curl","-s","--max-time","300","-X","POST","-H","Content-Type: application/json","--data-binary","@body.json",
    "https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"], capture_output=True, text=True)
d = json.loads(r.stdout)
if "audio_base64" not in d: print(d); raise SystemExit
open("chris_full.mp3", "wb").write(base64.b64decode(d["audio_base64"]))
al = d["alignment"]; ch = al["characters"]; st = al["character_start_times_seconds"]; en = al["character_end_times_seconds"]
# palabras nuevas desde caracteres
nw = []; cur = ""; cs = None; ce = None
for c, a, b in zip(ch, st, en):
    if c == " ":
        if cur: nw.append([cs, ce, cur]); cur = ""
        continue
    if not cur: cs = a
    cur += c; ce = b
if cur: nw.append([cs, ce, cur])
print("palabras viejas", len(words), "nuevas", len(nw), "duracion", nw[-1][1])
json.dump({"old": words, "new": nw}, open("align.json", "w"), ensure_ascii=False)
