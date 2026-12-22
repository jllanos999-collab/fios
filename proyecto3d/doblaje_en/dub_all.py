import json,base64,subprocess,sys,numpy as np,soundfile as sf
R="/tmp/claude-0/s/947719347072/scratchpad/"
V={}
V["v2"]=(81.9,[(0.0,"Payday hits,"),(1.46,"and three days later you have no idea where it went."),(3.87,"It's not bad luck."),(5.39,"You just don't have a routine."),(7.39,"Here's mine, every payday, in this order."),
(11.14,"One: split needs from wants."),(14.59,"Check six months of bank activity."),(17.40,"Rent, utilities, insurance."),(20.05,"Ideally, no more than half your income."),
(23.22,"Two: emergency fund."),(25.90,"Put 20% in a savings account that pays interest, at another bank, out of sight."),(32.12,"Goal: three to six months of basic expenses."),
(35.75,"Three: kill expensive debt."),(38.44,"High-interest cards and loans."),(40.81,"Use the avalanche method: highest rate first."),(45.02,"That saves you thousands in interest."),
(47.42,"Four: debt-free? Invest."),(50.44,"Your old debt payments now go into an index fund, like the S&P 500."),(56.05,"Automate it monthly, and use tax-advantaged accounts if your country has them."),
(61.77,"Five: the risky stuff, carefully."),(64.87,"Up to 10% to start your own business, and at most 5% in established crypto, like Bitcoin."),(72.82,"Only what you can afford to lose."),
(75.06,"System first, spending second."),(78.15,"Or small expenses will eat your freedom.")])
V["v3"]=(107.4,[(0.0,"Your friend's got a new car, designer clothes, fancy dinners,"),(3.70,"and you're still on the bus."),(5.28,"Relax: you might be the one winning."),(7.83,"Seven mistakes to avoid while you're young that change your bank account."),
(12.43,"One: working only for money."),(15.14,"That boring job with good starting pay stalls fast."),(18.97,"Build high-income skills: sales, programming, video editing."),(24.98,"And once you add real value, earn a share of the business."),
(28.96,"Two: buying luxury too early."),(32.01,"Many people flexing online are drowning in debt."),(36.13,"Buy assets first, like stocks or real estate, and let them pay for your luxuries later."),
(42.51,"Three: doing it all alone."),(45.68,"Nobody beats a talented team."),(48.22,"Partner up, delegate, and use digital skills to modernize local businesses."),
(54.88,"Four: listening to everyone."),(57.87,"Too many opinions paralyze you."),(60.29,"Only listen to people who've done what you want, and apply it before seeking more."),
(65.40,"Five: your ego."),(67.33,"What you know is just the tip of the iceberg."),(70.49,"Stay humble, and respect the small daily steps."),
(74.82,"Six: blaming others."),(77.48,"Put down the magnifying glass you point at the government, your boss, or luck."),(82.49,"Pick up the mirror: your habits and actions are yours to control."),
(88.03,"Seven: staying in your comfort zone."),(91.46,"Total safety is an invisible prison."),(95.10,"Take calculated risks: learn a trade, start a side project."),(100.90,"Your circle grows when you dare."),(103.30,"Save this, and start with the mistake that stings the most.")])
V["v4"]=(85.6,[(0.0,"You're starting from zero: no connections, no capital, no rich uncle."),(5.26,"Good."),(6.17,"Here are five honest principles to build wealth anyway."),
(10.37,"One: sharpen your axe."),(12.62,"Before starting a business, master a skill or two the market pays well for: video editing, sales, programming, copywriting."),(22.47,"Those skills open doors, and doors bring connections."),
(26.88,"Two: don't touch your investments."),(29.89,"Money is like a stack of cookies: the more you move it, the more it crumbles."),(35.31,"Buy assets, think long term, and act like that money isn't yours."),(40.50,"That keeps you hungry to produce."),
(42.83,"Three: take risks now."),(45.82,"At twenty, your biggest edge is time."),(48.82,"Fear of judgment freezes you, but failing at this age isn't losing: it's experimenting."),
(55.47,"Four: be a lifelong student."),(58.29,"Careful thinking you know it all. It has a name: the Dunning-Kruger effect."),(64.44,"Books, videos, mentors."),(67.59,"The day you stop learning, you become obsolete."),
(70.89,"Five: upgrade your circle."),(73.45,"If your friends save and invest, you're far more likely to do it too."),(78.48,"Surround yourself with people who want to grow."),(80.84,"Save this, and share it with the friend you need in your circle.")])
SR=48000
def run(c): subprocess.run(c,shell=True,check=True)
names={"v2":"video2_EN_chris","v3":"video3_EN_chris","v4":"video4_EN_chris"}
for v,(DUR,S) in V.items():
    text=" ".join(t for _,t in S); print(v,len(text),"caracteres")
    import os
    if not (os.path.exists(v+"_al.json") and v!="v4"):
        json.dump({"text":text,"model_id":"eleven_multilingual_v2","voice_settings":{"stability":0.6,"similarity_boost":0.8,"style":0.1,"use_speaker_boost":True}},open("body.json","w"))
        r=subprocess.run(["curl","-s","--max-time","300","-H","Content-Type: application/json","--data-binary","@body.json","https://api.elevenlabs.io/v1/text-to-speech/iP95p4xoKVk53GoZ742B/with-timestamps?output_format=mp3_44100_128"],capture_output=True,text=True)
        d=json.loads(r.stdout)
        if "audio_base64" not in d: print(d); sys.exit(1)
        open(v+".mp3","wb").write(base64.b64decode(d["audio_base64"]))
        json.dump(d["alignment"],open(v+"_al.json","w"))
    al=json.load(open(v+"_al.json"))
    st,en=al["character_start_times_seconds"],al["character_end_times_seconds"]
    run(f"ffmpeg -y -loglevel error -i {v}.mp3 -ar 48000 -ac 1 full.wav"); full,_=sf.read("full.wav")
    out=np.zeros(int(DUR*SR)+SR); pos=0; mx=0
    for i,(t0,t) in enumerate(S):
        a=pos;b=pos+len(t)-1;pos=b+2
        seg=full[int(max(0,st[a]-.04)*SR):int((en[b]+.12)*SR)]
        slot=(S[i+1][0] if i+1<len(S) else DUR)-t0-.06
        rate=max(1.0,len(seg)/SR/slot); mx=max(mx,rate)
        if rate>1.001:
            sf.write("seg.wav",seg,SR); run(f"ffmpeg -y -loglevel error -i seg.wav -af atempo={rate:.4f} segt.wav"); seg,_=sf.read("segt.wav")
        if rate>1.2: print("  rapido",t0,round(rate,2),t)
        seg=seg.copy();k=int(.008*SR);seg[:k]*=np.linspace(0,1,k);seg[-k:]*=np.linspace(1,0,k)
        j=int(t0*SR);out[j:j+len(seg)]+=seg[:len(out)-j]
    print("  vel max",round(mx,2))
    sf.write("voz.wav",out[:int(DUR*SR)],SR)
    run('ffmpeg -y -loglevel error -i voz.wav -af "acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5:LRA=7" -ar 48000 v.wav')
    run(f'ffmpeg -y -loglevel error -i v.wav -i {R}{v}/fx.wav -filter_complex "[0]apad[a];[1]volume=0.9[b];[a][b]amix=inputs=2:normalize=0:duration=longest,volume=1.1dB,alimiter=limit=0.89" -t {DUR} -c:a aac -b:a 192k {names[v]}.m4a')
    r=subprocess.run(f"ffmpeg -nostats -i {names[v]}.m4a -af loudnorm=print_format=summary -f null -",shell=True,capture_output=True,text=True).stderr
    print(" ",[l for l in r.splitlines() if "Input Integrated" in l])
    run(f"ffmpeg -y -loglevel error -i {names[v]}.m4a -ac 1 -ar 16000 -f s16le chk.raw")
    with open(v+"_chk.txt","w") as f: subprocess.run([R+"tts/bin/python",R+"en/v1/stt_en.py","chk.raw",v+"_chk.json"],stdout=f,stderr=subprocess.DEVNULL,check=True)
