// The engine, wind and tires, made in the browser.
export class Sound {
  start() {
    if (this.c) return this.c.resume();
    const c = (this.c = new (window.AudioContext || window.webkitAudioContext)()), out = (this.out = c.createGain()); out.gain.value = .5; out.connect(c.destination);
    const wave = c.createPeriodicWave(new Float32Array([0, .5, 1, .35, .7, .2, .32, .12, .2, .08, .1]), new Float32Array(11)), low = (this.low = c.createBiquadFilter()); low.type = 'lowpass'; low.Q.value = 1.4;
    this.eng = c.createGain(); this.eng.gain.value = 0; low.connect(this.eng).connect(out);
    this.osc = [1, 1.006, .5].map((k) => { const o = c.createOscillator(); o.setPeriodicWave(wave); const g = c.createGain(); g.gain.value = k === .5 ? .5 : .32; o.connect(g).connect(low); o.start(); return [o, k]; });
    const b = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const noise = (type, f, q) => { const s = c.createBufferSource(), t = c.createBiquadFilter(), g = c.createGain(); s.buffer = b; s.loop = true; t.type = type; t.frequency.value = f; t.Q.value = q; g.gain.value = 0; s.connect(t).connect(g).connect(out); s.start(); return { g, t }; };
    this.wind = noise('lowpass', 500, .4); this.roll = noise('bandpass', 180, .7); this.skid = noise('bandpass', 950, 5); this.grit = noise('highpass', 1400, .5);
  }

  update(car, muted) {
    if (!this.c) return; const t = this.c.currentTime, set = (p, v) => p.setTargetAtTime(v, t, .05), s = car.kmh;
    for (const [o, k] of this.osc) set(o.frequency, car.rpm / 30 * k); set(this.low.frequency, 260 + car.rpm * .28 + car.throttle * 900); set(this.eng.gain, muted ? 0 : .10 + car.throttle * .13);
    set(this.wind.g.gain, muted ? 0 : Math.min(.22, (s / 150) ** 2 * .4)); set(this.roll.g.gain, muted ? 0 : Math.min(.24, s / 420)); set(this.skid.g.gain, muted || car.surface !== 'road' ? 0 : Math.max(0, Math.min(.16, (car.slip - .13) * 1.1))); set(this.grit.g.gain, muted || car.surface === 'road' ? 0 : Math.min(.16, s / 260));
  }

  hit(v) { if (!this.c) return; const c = this.c, o = c.createOscillator(), g = c.createGain(); o.type = 'square'; o.frequency.setValueAtTime(130, c.currentTime); o.frequency.exponentialRampToValueAtTime(38, c.currentTime + .16); g.gain.setValueAtTime(Math.min(.4, v / 26), c.currentTime); g.gain.exponentialRampToValueAtTime(.001, c.currentTime + .22); o.connect(g).connect(this.out); o.start(); o.stop(c.currentTime + .25); }
}
