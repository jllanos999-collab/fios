import json, os, numpy as np
A = json.load(open("align.json")); old = A["old"]; new = A["new"]
os_ = np.array([w[0] for w in old]); ns = np.array([w[0] for w in new])
NEW_END = new[-1][1] + 0.6; OLD_END = 66.3
CUTS = [1.45, 4.95, 8.6, 15.5, 17.6, 27, 32.2, 39.1, 44.2, 50.2, 53.5, 54.5, 62.1]
EVENTS = [0.35, 11.62, 13.1, 13.9, 14.4, 15.1, 15.55, 19.4, 21.5, 28.6, 31.6, 32.45, 33.9, 41.9, 44.5, 45.96, 50.6, 51.86, 53.9, 57.2, 59.0]
anc = {0.0: 0.0}
for t in CUTS + EVENTS:
    if t in CUTS:   # el corte cae justo antes de la siguiente palabra
        i = int(np.searchsorted(os_, t - 0.05)); i = min(i, len(os_) - 1)
        prev_end_new = new[i-1][1] if i > 0 else 0
        anc[t] = max(prev_end_new + 0.02, ns[i] - min(0.15, os_[i] - t if os_[i] > t else 0.05))
    else:
        i = int(np.argmin(abs(os_ - t))); anc[t] = ns[i] + (t - os_[i])
anc[OLD_END] = NEW_END
ks = sorted(anc); ov = np.array(ks); nv = np.array([anc[k] for k in ks])
nv = np.maximum.accumulate(nv)   # monotono
json.dump({"old": ov.tolist(), "new": nv.tolist()}, open("map.json", "w"))
for o, n in zip(ov, nv): print(f"{o:6.2f} -> {n:6.2f}")
SRC = "/tmp/claude-0/s/947719347072/scratchpad/v3d/frames"; DST = "/tmp/claude-0/s/947719347072/scratchpad/el/rf"
os.makedirs(DST, exist_ok=True)
for f in os.listdir(DST): os.remove(os.path.join(DST, f))
n = int(NEW_END * 12) + 1
for k in range(n):
    to = float(np.interp(k / 12, nv, ov)); f = min(797, int(np.floor(to * 12 + 1e-6)) + 1)
    os.symlink(f"{SRC}/f_{f:04d}.png", f"{DST}/f_{k+1:04d}.png")
print("frames", n, "dur", NEW_END)
