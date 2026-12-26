// All sound is synthesised here: effects plus four original adaptive tracks, one per arena.
const A = (() => {
  let c, master, mus, fx, rev, musF, noise, lv = 0, tr = 0, playing = false, step = 0, next = 0, slowed = false, muted = false, vm = .6, vs = .8;
  try { const s = JSON.parse(localStorage.getItem('vp_aud')); if (s) [vm, vs, muted] = s; } catch {}
  const save = () => { try { localStorage.setItem('vp_aud', JSON.stringify([vm, vs, muted])); } catch {} };
  const hz = n => 440 * 2 ** ((n - 69) / 12), R = (a, b) => a + Math.random() * (b - a);
  function init() {
    if (c) { if (c.state == 'suspended') c.resume(); return; }
    try { c = new (window.AudioContext || window.webkitAudioContext)(); } catch { return; }
    master = c.createGain(); master.gain.value = muted ? 0 : 1; const lim = c.createDynamicsCompressor(); lim.threshold.value = -12; lim.ratio.value = 8; lim.attack.value = .002; lim.release.value = .16; master.connect(lim); lim.connect(c.destination);
    fx = c.createGain(); fx.gain.value = vs; fx.connect(master); musF = c.createBiquadFilter(); musF.type = 'lowpass'; musF.frequency.value = 16000; mus = c.createGain(); mus.gain.value = vm * 1.0; mus.connect(musF); musF.connect(master);
    noise = c.createBuffer(1, c.sampleRate * 2, c.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const n = c.sampleRate * 3.2 | 0, ir = c.createBuffer(2, n, c.sampleRate); for (let k = 0; k < 2; k++) { const q = ir.getChannelData(k); let lp = 0; for (let i = 0; i < n; i++) { const t = i / n; lp += (Math.random() * 2 - 1 - lp) * (.65 - .5 * t); q[i] = lp * (1 - t) ** 3.2; } }
    rev = c.createConvolver(); rev.buffer = ir; const rg = c.createGain(); rg.gain.value = .9; rev.connect(rg); rg.connect(musF);
    playing = true; next = c.currentTime + .1; setInterval(sched, 60); loadTracks();
  }
  const env = (g, t, a, p, d) => { g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(p, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); };
  function osc(o, t, type, f0, f1, a, p, d, dest = fx) { const s = c.createOscillator(), g = c.createGain(); s.type = type; s.frequency.setValueAtTime(f0, t); if (f1 != f0) s.frequency.exponentialRampToValueAtTime(Math.max(f1, 1), t + a + d); env(g, t, a, p, d); s.connect(g); g.connect(dest); s.start(t); s.stop(t + a + d + .02); return g; }
  function nz(t, type, f0, f1, Q, a, p, d, dest = fx) { const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = noise; f.type = type; f.Q.value = Q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(Math.max(f1, 20), t + a + d); env(g, t, a, p, d); s.connect(f); f.connect(g); g.connect(dest); s.start(t, Math.random()); s.stop(t + a + d + .02); return g; }
  let lastS = {};
  function sfx(id, p = 1, b = 0) {
    if (!c || muted) return; const t = c.currentTime + .001; if (t - (lastS[id] || 0) < .028) return; lastS[id] = t; const O = (...a) => osc(0, t, ...a), N = (...a) => nz(t, ...a);
    switch (id) {
      case 0: N('bandpass', 500 * p, 2100 * p, 1.4, .04, .34, .13); break;
      case 1: O('sine', 190 * p, 60, .001, .75, .11); N('bandpass', 1900 * p, 700, .8, .001, .6, .06); N('lowpass', 500, 150, .5, .001, .7, .08); break;
      case 2: O('sine', 150 * p, 36, .001, 1.1, .26); O('triangle', 320 * p, 70, .001, .4, .10); N('bandpass', 2600, 500, .7, .001, .8, .12); N('lowpass', 420, 90, .5, .001, .9, .2); break;
      case 3: O('sine', 110 / p, 30, .001, .8, .4); N('highpass', 2600, 5200, .7, .001, .42, .38); for (let i = 0; i < 9; i++) osc(0, t + R(0, .22), 'triangle', R(1700, 5200), R(1500, 4000), .001, R(.04, .10), R(.05, .22)); break;
      case 4: N('bandpass', 2400, 380, 1.1, .02, .42, .22); O('sine', 420, 120, .01, .12, .18); break;
      case 5: N('bandpass', 420 * p, 1200 * p, 1, .01, .22, .12); O('sine', 150 * p, 290 * p, .01, .13, .1); break;
      case 6: O('sine', 95, 42, .001, .6 * p, .12); N('lowpass', 600, 120, .5, .001, .5 * p, .1); break;
      case 7: O('sine', 105 * p, 24, .001, 1.4, .75); O('triangle', 62 * p, 28, .001, .7, .5); N('lowpass', 1600, 60, .6, .001, 1.1, .6); N('highpass', 3000, 1500, .5, .001, .22, .3); break;
      case 8: O('sawtooth', 420, 48, .01, .13, .9); O('sine', 700, 70, .01, .32, .9); N('bandpass', 3800, 160, 1.5, .02, .30, .8); break;
      case 9: O('sine', 80, 620, .22, .28, .2); N('bandpass', 200, 3600, 1.5, .26, .26, .15); break;
      case 10: O('triangle', 1250 * p, 1240 * p, .002, .11, .16); O('triangle', 1880 * p, 1870 * p, .002, .07, .2); break;
      case 11: O('sawtooth', 980, 130, .001, .2, .22); N('bandpass', 2800, 500, 1.5, .001, .4, .2); break;
      case 12: O('sine', 130, 34, .001, 1.1, .3); O('square', 95, 46, .001, .16, .14); N('lowpass', 1400, 160, .6, .001, .9, .18); break;
      case 13: { const g = b || 1; for (const f of [1, 1.51, 2.27, 3.18]) O('triangle', 820 * p * f, 812 * p * f, .001, .13 * g / f, .28); N('highpass', 4200, 3000, .7, .001, .34 * g, .05); } break;
      case 14: for (const [i, n] of [74, 81, 86].entries()) osc(0, t + i * .045, 'triangle', hz(n), hz(n), .002, .17, .5); N('bandpass', 700, 4200, 1.4, .08, .22, .3); break;
      case 15: N('lowpass', 420 * p, 130, .6, .001, .10 + .1 * b, .06); O('sine', 85 * p, 50, .001, .09 + .08 * b, .05); break;
      case 16: O('sine', 900 * p, 80 * p, .01, .15, .6); N('bandpass', 5000, 300, 2, .05, .13, .6); break;
      case 17: O('sawtooth', 55, 110, .1, .3, .9); O('sawtooth', 82.5, 165, .1, .22, .9); O('sine', 50, 28, .001, 1.2, .9); N('lowpass', 200, 3000, .7, .3, .5, .6); break;
      case 18: for (const [i, n] of [69, 74, 77, 81].entries()) osc(0, t + i * .05, 'sine', hz(n) * p, hz(n) * p, .003, .14, .35); break;
      case 19: for (let i = 0; i < 5; i++) nz(t + i * .032, 'bandpass', R(1800, 5200), R(800, 2400), 3, .001, .4, .045); O('sawtooth', 1900, 90, .001, .16, .16); break;
      case 23: O('square', 210 * p, 48, .001, .42, .07); O('sine', 130 * p, 42, .001, .8, .13); N('highpass', 2600, 900, .6, .001, .55, .05); N('lowpass', 1500, 160, .6, .001, .75, .14); nz(t + .02, 'bandpass', 900, 260, .8, .01, .16 + .1 * b, .38, rev); if (!b) { const q = t + R(.42, .62), n = R(3900, 5200); osc(0, q, 'triangle', n, n * .98, .001, .022, .09); osc(0, q + R(.07, .12), 'triangle', n * 1.1, n * 1.08, .001, .012, .06); } break;
      case 24: N('bandpass', 2600 * p, 6800 * p, 2.2, .03, .34, .12); O('triangle', 2300 * p, 3300 * p, .02, .05, .16); break;
      case 21: N('bandpass', 700, 1700, 1.6, .05, .36, .30); N('lowpass', 300, 120, .6, .01, .5, .22); break;
      case 22: { const big = b || 0; N('lowpass', 1500 * p, 160, .6, .001, .7 + .4 * big, .16 + .5 * big); N('highpass', 2600, 1600, .7, .001, .30, .07); for (let i = 0; i < 5 + 10 * big; i++) nz(t + R(.01, .12 + .6 * big), 'bandpass', R(300, 1500), R(150, 500), 2.4, .001, R(.12, .35), R(.03, .09)); if (big) O('sine', 74, 26, .002, 1, .7); } break;
      case 20: { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(260, t); f.frequency.linearRampToValueAtTime(1500, t + .3); f.frequency.linearRampToValueAtTime(180, t + 1.4); f.connect(fx); for (const q of [46, 49, 69, 92.5]) osc(0, t, 'sawtooth', q * p * 1.3, q * p * .8, .12, .28, 1.3, f); nz(t, 'bandpass', 700, 200, .8, .1, .5, 1.2, f); } break;
    }
  }
  // ---- the place itself: wind that follows the gusts, fire and lava by distance, chains, thunder, ravens ----
  let amb, wind, low, lava, snap = 0, creak = 9;
  function ambience() {
    amb = c.createGain(); amb.gain.value = 0; amb.connect(fx); const loop = (type, f, Q, rate) => { const s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(); s.buffer = noise; s.loop = true; s.playbackRate.value = rate; b.type = type; b.frequency.value = f; b.Q.value = Q; g.gain.value = 0; s.connect(b); b.connect(g); g.connect(amb); s.start(0, Math.random()); return { b, g }; };
    wind = [loop('bandpass', 420, 1.1, .7), loop('bandpass', 880, 9, .53)]; low = loop('lowpass', 150, .6, .4); lava = loop('lowpass', 95, 1.2, .23);
  }
  function air(gust, fire, pit, on) {
    if (!c || c.state != 'running') return; if (!amb) ambience(); const t = c.currentTime, k = 1.2, set = (p, v) => p.setTargetAtTime(v, t, k); set(amb.gain, on && !hush ? 1 : 0); if (!on || muted || hush) return;
    set(wind[0].g.gain, .035 + .17 * gust * gust); set(wind[0].b.frequency, 300 + 420 * gust); set(wind[1].g.gain, .10 * Math.max(0, gust - .45)); set(wind[1].b.frequency, 640 + 520 * gust); set(low.g.gain, .10 + .22 * gust);
    set(lava.g.gain, .9 * Math.max(0, 1 - pit / 22) ** 2); const near = Math.max(0, 1 - fire / 13);
    if (near > 0 && t > snap) { snap = t + R(.03, .26) / (.3 + near); nz(t + .01, 'bandpass', R(900, 3600), R(500, 1500), 4, .001, R(.02, .13) * near, R(.008, .03), amb); }
    if (t > creak) { creak = t + R(7, 19) / (.5 + gust); const f = R(170, 330); osc(0, t, 'sawtooth', f, f * R(.8, 1.3), .12, .010 + .014 * gust, R(.4, .9), rev); nz(t, 'bandpass', f * 6, f * 5, 14, .1, .06 * gust, .6, rev); }
  }
  function thunder(far) { if (!c || muted) return; const t = c.currentTime + .4 + far * .9, v = .75 / (1 + far * .55); nz(t, 'lowpass', 900 / far, 60, .4, .05, .5 * v, 1.1); for (let i = 0; i < 6; i++) nz(t + .15 + i * R(.18, .42), 'lowpass', R(120, 320), 45, .6, .12, R(.4, 1) * v, R(.8, 1.9)); osc(0, t + .1, 'sine', 48, 24, .1, .5 * v, 2.6); }
  function caw(v) { if (!c || muted) return; const n = 1 + (Math.random() * 3 | 0), f0 = R(480, 620); for (let i = 0; i < n; i++) { const t = c.currentTime + .02 + i * R(.26, .34), b = c.createBiquadFilter(), g = c.createGain(); b.type = 'bandpass'; b.frequency.value = R(1250, 1600); b.Q.value = 2.2; g.gain.value = v; b.connect(g); g.connect(fx); const e = c.createGain(); e.gain.value = .5; g.connect(e); e.connect(rev); for (const m of [1, 1.013, .5]) osc(0, t, 'sawtooth', f0 * m * 1.12, f0 * m * .84, .025, .16, .17, b); nz(t, 'bandpass', 1900, 1300, 1.5, .02, .20, .15, b); } }
  function gong() { if (!c || muted) return; const t = c.currentTime; for (const [f, g] of [[1, .4], [2.02, .2], [2.74, .16], [3.9, .08], [5.3, .05]]) osc(0, t, 'sine', 73.4 * f, 72.6 * f, .006, g, 2.8 / Math.sqrt(f)); nz(t, 'lowpass', 900, 100, .5, .002, .4, .3); }
  // ---- score, original. One dark cyber track per arena; every layer answers to the fight ----
  // level: 0 title  1-3 waves  4 boss.  danger 0..1 rises as health runs out.  last = one Warden left
  const TK = [
    { bpm: 112, root: 38, ch: [0, 0, 1, 0, -4, -4, -2, 1], arp: [0, 12, 7, 0, 13, 12, 7, 3, 0, 12, 8, 7, 3, 12, 7, 1], bass: [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 1], kick: [0, 6, 10], lead: [[0, 24], [6, 25], [12, 19]] },
    { bpm: 120, root: 36, ch: [0, 0, 3, 3, -2, -2, 1, 1], arp: [0, 7, 12, 15, 12, 7, 0, 10, 0, 7, 12, 14, 12, 7, 3, 2], bass: [1, 0, 1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0], kick: [0, 4, 8, 12], lead: [[2, 27], [8, 26], [11, 22]] },
    { bpm: 104, root: 41, ch: [0, -2, -4, -5, 0, -2, 1, 0], arp: [0, 3, 7, 10, 12, 10, 7, 3, 0, 3, 8, 12, 15, 12, 8, 3], bass: [1, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0], kick: [0, 3, 8, 11], lead: [[0, 19], [4, 22], [10, 24]] },
    { bpm: 126, root: 35, ch: [0, 0, 0, 1, 0, 0, 6, 1], arp: [0, 0, 12, 0, 0, 13, 0, 12, 0, 0, 18, 0, 13, 0, 12, 6], bass: [1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1], kick: [0, 4, 8, 12, 14], lead: [[0, 25], [3, 24], [6, 18]] }];
  let S16 = 60 / 112 / 4, drv, drums, crowdG, crowdF, hb = 0, danger = 0, cheer = 0, last = false, tk = 0;
  const bus = () => { if (drums) return; const curve = k => { const a = new Float32Array(1025); for (let i = 0; i < 1025; i++) { const x = i / 512 - 1; a[i] = Math.tanh(x * k) / Math.tanh(k); } return a; }; const sh = c.createWaveShaper(); sh.curve = curve(3.2); drums = c.createGain(); drums.gain.value = .95; const g = c.createGain(); g.gain.value = .60; drums.connect(sh); sh.connect(g); g.connect(mus); const room = c.createGain(); room.gain.value = .10; sh.connect(room); room.connect(rev); const sb = c.createWaveShaper(); sb.curve = curve(6); drv = c.createGain(); const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2200; const bg = c.createGain(); bg.gain.value = .24; drv.connect(sb); sb.connect(lp); lp.connect(bg); bg.connect(mus);
    // the crowd: two noise voices shaped like open mouths, swelling with the fight
    crowdG = c.createGain(); crowdG.gain.value = 0; crowdG.connect(master); const cr = c.createGain(); cr.gain.value = .5; crowdG.connect(cr); cr.connect(rev); crowdF = []; for (const [f, q, v] of [[420, 1.6, .9], [980, 2.4, .5], [2300, 2, .14]]) { const n = c.createBufferSource(), b = c.createBiquadFilter(), k = c.createGain(); n.buffer = noise; n.loop = true; n.playbackRate.value = .8 + Math.random() * .3; b.type = 'bandpass'; b.frequency.value = f; b.Q.value = q; k.gain.value = v; n.connect(b); b.connect(k); k.connect(crowdG); n.start(); crowdF.push([b, f]); } };
  function acid(t, n, d, v, cut) { const f = c.createBiquadFilter(), g = c.createGain(); f.type = 'lowpass'; f.Q.value = 11; f.frequency.setValueAtTime(cut, t); f.frequency.exponentialRampToValueAtTime(Math.max(cut * .22, 90), t + d); osc(0, t, 'sawtooth', hz(n), hz(n), .003, v, d, f); osc(0, t, 'square', hz(n - 12), hz(n - 12), .003, v * .5, d, f); f.connect(g); g.connect(mus); const e = c.createGain(); e.gain.value = .28; g.connect(e); e.connect(rev); }
  function taiko(t, v, f = 92) { osc(0, t, 'sine', f, f * .46, .001, .95 * v, .42, drums); osc(0, t, 'triangle', f * 2.1, f, .001, .30 * v, .10, drums); nz(t, 'lowpass', 900, 120, .6, .001, .50 * v, .13, drums); }
  function chant(t, n, d, v) { for (const [m, a] of [[1, 1], [1.004, .8], [.5, .9], [1.5, .35]]) { const o = c.createOscillator(), b1 = c.createBiquadFilter(), g = c.createGain(); o.type = 'sawtooth'; o.frequency.value = hz(n) * m; b1.type = 'bandpass'; b1.frequency.value = 560; b1.Q.value = 3; g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v * a, t + .05); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(b1); b1.connect(g); g.connect(mus); g.connect(rev); o.start(t); o.stop(t + d + .05); } }
  function piano(t, n, v) { const g = c.createGain(); g.connect(mus); const s = c.createGain(); s.gain.value = .75; g.connect(s); s.connect(rev); const f = hz(n); for (const [m, a, d] of [[1, 1, 1.9], [2.003, .55, 1.1], [3.01, .34, .7], [4.03, .2, .45], [6.07, .12, .22]]) osc(0, t, 'sine', f * m, f * m, .002, v * a, d, g); nz(t, 'bandpass', 3200, 1500, 1, .001, v * .25, .03, g); }
  function growl(t, n, d, v) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 9; f.frequency.setValueAtTime(140, t); f.frequency.exponentialRampToValueAtTime(900, t + d * .35); f.frequency.exponentialRampToValueAtTime(160, t + d); f.connect(drv); for (const k of [-9, 8]) osc(0, t, 'sawtooth', hz(n) * 2 ** (k / 1200), hz(n) * 2 ** (k / 1200), .006, v, d, f); osc(0, t, 'sine', hz(n), hz(n), .006, .34, d, mus); }
  function stab(t, n, v, d, br) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 1.4; f.frequency.setValueAtTime(br, t); f.frequency.exponentialRampToValueAtTime(br * .3, t + d); f.connect(mus); const s = c.createGain(); s.gain.value = .35; f.connect(s); s.connect(rev); for (const k of [-11, 0, 12]) osc(0, t, 'sawtooth', hz(n) * 2 ** (k / 1200), hz(n) * 2 ** (k / 1200), .007, v, d, f); nz(t, 'bandpass', 2600, 1800, 2, .001, v * .8, .03, f); }
  function pad(t, ns, dur, v, br) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(br * .4, t); f.frequency.linearRampToValueAtTime(br, t + dur); const g = c.createGain(); g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + dur * .6); g.gain.linearRampToValueAtTime(.0001, t + dur + .25); f.connect(g); g.connect(mus); const s = c.createGain(); s.gain.value = .5; g.connect(s); s.connect(rev); for (const n of ns) for (const d of [-13, 12]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(n); o.detune.value = d; o.connect(f); o.start(t); o.stop(t + dur + .3); } }
  const kick = (t, v) => { osc(0, t, 'sine', 170, 44, .001, .95 * v, .19, drums); osc(0, t, 'triangle', 320, 60, .001, .4 * v, .05, drums); nz(t, 'highpass', 2500, 1500, .5, .001, .22 * v, .012, drums); };
  const snare = (t, v) => { nz(t, 'bandpass', 2300, 1300, .5, .001, .85 * v, .15, drums); nz(t, 'highpass', 5000, 4000, .5, .001, .35 * v, .09, drums); osc(0, t, 'triangle', 250, 160, .001, .5 * v, .10, drums); };
  function heart() { // two dull thumps that quicken as you near death
    if (!c || danger < .08 || c.currentTime < hb) return; const t = c.currentTime + .02, v = .35 + .65 * danger; osc(0, t, 'sine', 66, 34, .002, v, .16, master); osc(0, t + .17, 'sine', 58, 30, .002, v * .7, .18, master); hb = c.currentTime + 60 / (74 + 62 * danger);
  }
  function sched() {
    if (!playing || c.state != 'running') return; bus(); heart(); if (live) return; if (next < c.currentTime - .3) next = c.currentTime + .05;
    while (next < c.currentTime + .22) {
      const K = TK[tk], s = step % 16, bar = Math.floor(step / 16) % 8, L = lv, d = danger; S16 = 60 / (K.bpm * (1 + .05 * d)) / 4; const t = next, rt = K.root + K.ch[bar], fill = bar % 4 == 3, sparse = last && L > 0 && L < 4, ph = (step % 128) / 128;
      if (s == 0) { pad(t, L ? [rt + 12, rt + 19, rt + 24] : [rt, rt + 12, rt + 19, rt + 25], S16 * 16, L ? .014 : .024, L ? 900 + 900 * ph : 700); if (bar == 0) { osc(0, t, 'sine', 64, 24, .001, .85, 1.8, mus); nz(t, 'lowpass', 1400, 90, .5, .001, .35, 1.3, rev); } }
      if (bar == 7 && s == 8 && L) nz(t, 'bandpass', 400, 7000, 1.2, S16 * 7.5, .15, .06, mus);
      if (L == 0) { if (s % 8 == 0) taiko(t, s ? .35 : .6, 70); if ([0, 3, 6, 10].includes(s) && bar % 2) acid(t, rt + 24 + K.arp[s], .16, .05, 700); if (s == 4 && bar % 4 == 1) for (const [q, n] of K.lead) piano(t + q * S16, rt + n + 12, .07); }
      else {
        const hot = L >= 3 || d > .55;
        if (sparse) { if (s % 4 == 0) taiko(t, s ? .55 : 1, 78); if (s % 2 == 0) nz(t, 'highpass', 7000, 8500, 1, .001, .08, .03, drums); }
        else {
          if (K.kick.includes(s)) kick(t, 1); if (s == 4 || s == 12) snare(t, .95); if (L > 1 && (s == 7 || s == 15) && bar % 2) snare(t, .22); if (fill && s >= 12) taiko(t, .5 + (s - 12) * .14, 96 + (s - 12) * 9);
          if (L >= 2 && [0, 3, 6, 11, 14].includes(s) && bar % 2 == 0) taiko(t, .55, 84); if (s % 2 == 0 || hot) nz(t, 'highpass', 8200, 9800, .8, .001, s % 4 == 2 ? .17 : s % 2 ? .06 : .10, s == 14 ? .11 : .03, drums);
          if (K.bass[s]) growl(t, rt - (rt > 38 ? 12 : 0) + (s == 15 ? 1 : 0), S16 * 1.35, .36);
        }
        const every = hot ? 1 : 2; if (s % every == 0) acid(t, rt + 12 + K.arp[s] + (hot && bar % 2 ? 12 : 0), S16 * 1.5, sparse ? .05 : .068, 500 + 2600 * (.5 - .5 * Math.cos(ph * 6.283)) * (.5 + L * .17) + 900 * d);
        if (L >= 2 && !sparse && [0, 3, 6, 8, 11, 14].includes(s)) stab(t, rt + 24 + [0, 0, 1, 7, 7, 8][[0, 3, 6, 8, 11, 14].indexOf(s)], .030 + .010 * (s == 0), .12, 2600);
        if (bar % 4 == 2) for (const [q, n] of K.lead) if (q == s) piano(t, rt + n + 12, .085);
        if (L == 4) { if ([0, 6, 8, 14].includes(s)) taiko(t, .85, 74); if (s == 0) chant(t, rt + 12, S16 * 7, .30); if (s == 8 && bar % 2) chant(t, rt + 13, S16 * 6, .26); if (s == 0 || s == 6) for (const n of [rt, rt + 7, rt + 12]) osc(0, t, 'sawtooth', hz(n), hz(n), .03, .08, s ? .5 : .75, musLow()); }
      }
      next += S16; step++;
    }
  }
  // ---- licensed tracks. Set TRACKS once a track with a game license is in web/music; empty means the score above plays ----
  // { main: { url: 'music/main.mp3', bpm: 100, first: .02, bars: 32, gain: 1 }, boss: { ... }, credit: 'Title by Artist' }
  // first = seconds to the first downbeat; the loop runs for `bars` bars of 4/4 from there
  const TRACKS = globalThis.VP_TRACKS || {}, deck = {}; let live = false;
  async function loadTracks() {
    for (const k of ['main', 'boss']) { const T = TRACKS[k]; if (!T) continue;
      try {
        const r = await fetch(T.url); if (!r.ok) throw Error(r.status); const b = await c.decodeAudioData(await r.arrayBuffer());
        const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = b; s.loop = true; s.loopStart = T.first || 0; s.loopEnd = Math.min(b.duration, s.loopStart + T.bars * 240 / T.bpm);
        f.type = 'lowpass'; f.frequency.value = 500; g.gain.value = 0; s.connect(f); f.connect(g); g.connect(mus); s.start(c.currentTime + .05, s.loopStart); deck[k] = { s, f, g, v: T.gain ?? 1 }; if (k == 'main') live = true; mixTracks();
      } catch (e) { console.warn('Music track not loaded:', k, e.message); }
    }
  }
  function mixTracks() { // title quiet and muffled, waves open up, boss at full weight
    if (!live) return; const t = c.currentTime, boss = lv == 4 && deck.boss;
    for (const k in deck) { const d = deck[k], on = k == 'boss' ? boss : !boss; d.g.gain.setTargetAtTime(on ? d.v * [.45, .75, .85, .92, 1][lv] : 0, t, .35); d.f.frequency.setTargetAtTime([700, 9000, 14000, 18000, 20000][lv], t, .4); }
  }
  let hush = false, rad = false; const radioOn = () => rad; let ml; const musLow = () => { if (!ml) { ml = c.createBiquadFilter(); ml.type = 'lowpass'; ml.frequency.value = 900; ml.connect(mus); } return ml; };
  return {
    init, sfx, gong, air, thunder, caw, get muted() { return muted; }, get vm() { return vm; }, get vs() { return vs; }, get lv() { return lv; }, get ctx() { return c; }, get out() { return master; },
get track() { return live; }, get credit() { return TRACKS.credit || ''; }, level(n) { lv = n; mixTracks(); }, key(a) { tk = a & 3; step = 0; },
    mood(d, ch, l) { danger = d; last = l; if (!c || !crowdG) return; const t = c.currentTime, on = lv > 0 && !hush; crowdG.gain.setTargetAtTime(on ? vs * (.035 + .05 * d + .42 * ch) : 0, t, ch > cheer ? .08 : .5); for (const [b, f] of crowdF) b.frequency.setTargetAtTime(f * (1 + .35 * ch), t, .2); cheer = ch; if (!slowed) musF.frequency.setTargetAtTime(16000 - 9000 * d, t, .3); },
    radio(on) { rad = on; live = on || !!deck.main; if (c) mus.gain.setTargetAtTime(on ? 0 : vm, c.currentTime, .2); },
    hush(v) { hush = v; if (c && crowdG && v) crowdG.gain.setTargetAtTime(0, c.currentTime, .1); },
    slow(v) { if (!c || v == slowed) return; slowed = v; musF.frequency.cancelScheduledValues(c.currentTime); musF.frequency.setTargetAtTime(v ? 420 : 16000, c.currentTime, v ? .12 : .2); },
    duck(v) { this.hush(v); if (c && !radioOn()) mus.gain.setTargetAtTime(vm * (v ? .5 : 1.0), c.currentTime, .15); },
    vol(m, s) { vm = m; vs = s; if (c) { if (!radioOn()) mus.gain.setTargetAtTime(m * 1.0, c.currentTime, .03); fx.gain.setTargetAtTime(s, c.currentTime, .03); } save(); },
    mute(v) { muted = v; if (c) master.gain.setTargetAtTime(v ? 0 : 1, c.currentTime, .03); save(); },
  };
})();
