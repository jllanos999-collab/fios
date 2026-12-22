import json,base64,subprocess,numpy as np,soundfile as sf
# (inicio del original en s, texto en inglés)
S=[(0.0,"Got paid Friday, broke by Tuesday? Sound familiar?"),
(4.72,"It's not how much you earn. It's what you do the day it lands."),
(9.44,"Money people don't spend first. They split it first."),
(14.10,"It's called the 25, 15, 50, 10 rule."),
(18.48,"Say you make a thousand dollars."),
(21.00,"Twenty-five percent, that's 250,"),
(24.52,"goes to growth: things that pay you while you sleep."),
(28.86,"An index fund, or a skill that raises your salary."),
(32.80,"Start now. With compound interest, time beats the amount."),
(38.56,"Fifteen percent is stability: your emergency fund."),
(42.62,"Aim for six months of basic expenses,"),
(45.90,"in savings that pay interest. Never crypto or stocks."),
(50.48,"Fifty percent goes to needs: rent, food, transport."),
(55.80,"And ten percent for you, guilt-free."),
(59.14,"That's my coffee. The trick: don't do it by hand."),
(63.36,"Automate the transfers on payday."),
(65.98,"What you don't see, you don't spend."),
(68.16,"And remember: own nothing, and you work for someone who does.")]
text=" ".join(t for _,t in S); print(len(text),"caracteres")
body={"text":text,"model_id":"eleven_multilingual_v2","voice_settings":{"stability":0.6,"similarity_boost":0.8,"style":0.1,"use_speaker_boost":True}}
json.dump(body,open("body.json","w"))
r=subprocess.run(["curl","-s","--max-time","300","-H","Content-Type: application/json","--data-binary","@body.json","https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"],capture_output=True,text=True)
d=json.loads(r.stdout)
if "audio_base64" not in d: print(d); raise SystemExit(1)
open("en_full.mp3","wb").write(base64.b64decode(d["audio_base64"]))
al=d["alignment"]; json.dump({"al":al,"S":S},open("align.json","w"))
