// Movimiento de boca (lip-sync) con las 5 vocales del VRM: aa, ih, ou, ee, oh.
// Dos fuentes: texto (sin audio, sílabas a ritmo de habla) o audio real (volumen + timbre).

const VOWEL = { a: 'aa', á: 'aa', e: 'ee', é: 'ee', i: 'ih', í: 'ih', y: 'ih', o: 'oh', ó: 'oh', u: 'ou', ú: 'ou', ü: 'ou' };
const KEYS = ['aa', 'ih', 'ou', 'ee', 'oh'];

export class LipSync {
  constructor() {
    this.w = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };
    this.queue = []; this.t = 0; this.audio = null; this.talking = false;
  }

  /** Hace "hablar" a Fia con el texto (sin sonido). Devuelve una promesa que termina al acabar. */
  say(text, { rate = 1.0 } = {}) {
    this.stopAudio();
    const q = []; let t = 0; const cps = 13.5 * rate; // caracteres por segundo
    for (const ch of text.toLowerCase()) {
      const d = 1 / cps;
      if (VOWEL[ch]) q.push({ t0: t, t1: t + d * 1.6, k: VOWEL[ch], a: 0.75 + Math.random() * 0.25 });
      else if (/[.,;:!?¿¡…]/.test(ch)) t += d * (/[.!?…]/.test(ch) ? 5 : 2.5);
      else if (ch === ' ') t += d * 0.4;
      else if (/[mbp]/.test(ch)) q.push({ t0: t, t1: t + d, k: null, a: 0 }); // labiales: boca cerrada
      t += d;
    }
    this.queue = q; this.t = 0; this.end = t + 0.15; this.talking = q.length > 0; this.start = 0;
    return new Promise((res) => (this._done = res));
  }

  /**
   * Habla con tiempos exactos por letra (p. ej. la respuesta "with-timestamps" de ElevenLabs:
   * {characters, character_start_times_seconds, character_end_times_seconds}). delay: segundos hasta que empieza el audio.
   */
  sayAligned(al, { delay = 0 } = {}) {
    this.stopAudio(); this.stopText();
    const ch = al.characters, t0 = al.character_start_times_seconds, t1 = al.character_end_times_seconds;
    const q = [];
    for (let i = 0; i < ch.length; i++) {
      const c = ch[i].toLowerCase(), a = delay + t0[i], b = delay + Math.max(t1[i], t0[i] + 0.04);
      if (VOWEL[c]) q.push({ t0: a, t1: b, k: VOWEL[c], a: 0.78 + 0.22 * ((i * 7919) % 13) / 12 });
      else if (/[mbp]/.test(c)) q.push({ t0: a, t1: b, k: null, a: 0 });
    }
    this.queue = q; this.t = 0; this.end = delay + (t1[t1.length - 1] || 0) + 0.15; this.talking = false; this.start = delay;
    return new Promise((res) => (this._done = res));
  }

  /** Lip-sync con audio real (p. ej. la voz de ElevenLabs): <audio>, MediaStream o AudioBuffer en reproducción. */
  attachAudio(el) {
    this.stopText();
    const ctx = (this.ctx = this.ctx || new (window.AudioContext || window.webkitAudioContext)());
    const src = el instanceof MediaStream ? ctx.createMediaStreamSource(el) : ctx.createMediaElementSource(el);
    const an = ctx.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = 0.5;
    src.connect(an); if (!(el instanceof MediaStream)) an.connect(ctx.destination);
    this.audio = { an, buf: new Float32Array(an.fftSize), spec: new Uint8Array(an.frequencyBinCount) };
    this.talking = true;
    return this;
  }

  stopAudio() { this.audio = null; }
  stopText() { this.queue = []; if (this._done) { this._done(); this._done = null; } }

  update(dt) {
    const target = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };
    if (this.audio) {
      const { an, buf, spec } = this.audio; an.getFloatTimeDomainData(buf); an.getByteFrequencyData(spec);
      let s = 0; for (const v of buf) s += v * v; const rms = Math.sqrt(s / buf.length);
      const vol = Math.min(1, Math.max(0, (rms - 0.015) * 9));
      // timbre: más agudos -> i/e, más graves -> o/u, medio -> a
      let lo = 0, hi = 0; const n = spec.length;
      for (let i = 2; i < n * 0.08; i++) lo += spec[i];
      for (let i = Math.floor(n * 0.12); i < n * 0.35; i++) hi += spec[i];
      const r = hi / (lo + hi + 1e-3);
      if (r > 0.42) { target.ee = vol * 0.6; target.ih = vol * 0.4; }
      else if (r < 0.22) { target.oh = vol * 0.6; target.ou = vol * 0.35; }
      else target.aa = vol;
      this.talking = vol > 0.05;
    } else if (this.queue.length) {
      this.t += dt;
      this.talking = this.t >= (this.start || 0) - 0.05;
      for (const s of this.queue) {
        if (this.t < s.t0 - 0.06 || this.t > s.t1 + 0.06 || !s.k) continue;
        const u = Math.min(1, (this.t - s.t0 + 0.06) / 0.08) * Math.min(1, (s.t1 + 0.06 - this.t) / 0.1);
        target[s.k] = Math.max(target[s.k], u * s.a);
      }
      if (this.t > this.end) { this.queue = []; this.talking = false; if (this._done) { this._done(); this._done = null; } }
    }
    const k = 1 - Math.exp(-dt * 22);
    for (const key of KEYS) this.w[key] += (target[key] - this.w[key]) * k;
    return this.w;
  }
}
