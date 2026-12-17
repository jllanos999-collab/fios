import json, subprocess, base64
text=open("guion.txt").read().strip()
body={"text":text,"model_id":"eleven_multilingual_v2","language_code":"es",
 "voice_settings":{"stability":0.6,"similarity_boost":0.8,"style":0.1,"use_speaker_boost":True}}
json.dump(body,open("body.json","w"),ensure_ascii=False)
r=subprocess.run(["curl","-s","--max-time","300","-X","POST","-H","Content-Type: application/json","--data-binary","@body.json",
 "https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"],capture_output=True,text=True)
d=json.loads(r.stdout)
if "audio_base64" not in d: print(d); raise SystemExit(1)
open("voz.mp3","wb").write(base64.b64decode(d["audio_base64"]))
al=d["alignment"]; nw=[]; cur=""
for c,a,b in zip(al["characters"],al["character_start_times_seconds"],al["character_end_times_seconds"]):
    if c==" ":
        if cur: nw.append([cs,ce,cur]); cur=""
        continue
    if not cur: cs=a
    cur+=c; ce=b
if cur: nw.append([cs,ce,cur])
json.dump(nw,open("words.json","w"),ensure_ascii=False)
print(len(nw),"palabras", nw[-1][1],"s")
