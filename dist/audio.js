// All sound is synthesised here: effects plus an original adaptive score (C minor, 110 bpm).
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
      case 20: { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(260, t); f.frequency.linearRampToValueAtTime(1500, t + .3); f.frequency.linearRampToValueAtTime(180, t + 1.4); f.connect(fx); for (const q of [46, 49, 69, 92.5]) osc(0, t, 'sawtooth', q * p * 1.3, q * p * .8, .12, .28, 1.3, f); nz(t, 'bandpass', 700, 200, .8, .1, .5, 1.2, f); } break;
    }
  }
  function gong() { if (!c || muted) return; const t = c.currentTime; for (const [f, g] of [[1, .4], [2.02, .2], [2.74, .16], [3.9, .08], [5.3, .05]]) osc(0, t, 'sine', 73.4 * f, 72.6 * f, .006, g, 2.8 / Math.sqrt(f)); nz(t, 'lowpass', 900, 100, .5, .002, .4, .3); }
  // ---- score, original: C minor, 110 bpm, gritty breakbeat. The beat is there from wave 1 ----
  // 0 title: drone, ticking pulse, cold piano   1 full break, growl bass   2 + staccato strings   3 + double-time hats, high strings   4 boss: war drums, brass
  const CH = [[48, 55, 60, 63], [48, 55, 60, 63], [49, 56, 61, 65], [48, 54, 60, 63], [44, 56, 60, 63], [41, 53, 60, 65], [49, 53, 61, 68], [43, 55, 59, 65]];
  const PN = [[[0, 84], [3, 75]], [[6, 79], [8, 78]], [[0, 85], [10, 80]], [[4, 78], [6, 75], [12, 72]], [[0, 87], [3, 84]], [[8, 80], [11, 77]], [[0, 85], [2, 84], [8, 77]], [[0, 83], [6, 79], [12, 74]]];
  const BASS = [[0, 0], [3, 0], [6, 12], [8, 0], [10, -1], [11, 0], [14, 3]], BASS2 = [[0, 0], [2, 0], [5, 0], [7, 12], [10, 0], [13, 6], [14, 5]];
  const KICK = [[0, 3, 10], [0, 7, 10, 11], [0, 3, 6, 10], [0, 2, 7, 10, 13]], GHOST = [[7, 9], [6, 15], [9, 14], [7, 15]], OST = [0, 0, 3, 0, 2, 0, 3, 1];
  const S16 = 60 / 110 / 4; let drv, drums;
  const bus = () => { if (drums) return; const curve = k => { const a = new Float32Array(1025); for (let i = 0; i < 1025; i++) { const x = i / 512 - 1; a[i] = Math.tanh(x * k) / Math.tanh(k); } return a; }; const sh = c.createWaveShaper(); sh.curve = curve(3.2); drums = c.createGain(); drums.gain.value = .95; const g = c.createGain(); g.gain.value = .62; drums.connect(sh); sh.connect(g); g.connect(mus); const room = c.createGain(); room.gain.value = .07; sh.connect(room); room.connect(rev); const sb = c.createWaveShaper(); sb.curve = curve(6); drv = c.createGain(); drv.gain.value = 1; const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2400; const bg = c.createGain(); bg.gain.value = .26; drv.connect(sb); sb.connect(lp); lp.connect(bg); bg.connect(mus); };
  function piano(t, n, v) { const g = c.createGain(); g.connect(mus); const s = c.createGain(); s.gain.value = .75; g.connect(s); s.connect(rev); const f = hz(n); for (const [m, a, d] of [[1, 1, 1.9], [2.003, .55, 1.1], [3.01, .34, .7], [4.03, .2, .45], [6.07, .12, .22]]) osc(0, t, 'sine', f * m, f * m, .002, v * a, d, g); nz(t, 'bandpass', 3200, 1500, 1, .001, v * .25, .03, g); }
  function growl(t, n, d, v) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 9; f.frequency.setValueAtTime(140, t); f.frequency.exponentialRampToValueAtTime(900, t + d * .35); f.frequency.exponentialRampToValueAtTime(160, t + d); f.connect(drv); for (const k of [-9, 8]) osc(0, t, 'sawtooth', hz(n) * 2 ** (k / 1200), hz(n) * 2 ** (k / 1200), .006, v, d, f); osc(0, t, 'sine', hz(n), hz(n), .006, .34, d, mus); }
  function stab(t, n, v, d, br) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = 1.4; f.frequency.setValueAtTime(br, t); f.frequency.exponentialRampToValueAtTime(br * .3, t + d); f.connect(mus); const s = c.createGain(); s.gain.value = .35; f.connect(s); s.connect(rev); for (const k of [-11, 0, 12]) osc(0, t, 'sawtooth', hz(n) * 2 ** (k / 1200), hz(n) * 2 ** (k / 1200), .007, v, d, f); nz(t, 'bandpass', 2600, 1800, 2, .001, v * .8, .03, f); }
  function pad(t, ns, dur, v, br) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(br * .4, t); f.frequency.linearRampToValueAtTime(br, t + dur); const g = c.createGain(); g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + dur * .6); g.gain.linearRampToValueAtTime(.0001, t + dur + .25); f.connect(g); g.connect(mus); const s = c.createGain(); s.gain.value = .5; g.connect(s); s.connect(rev); for (const n of ns) for (const d of [-13, 12]) { const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = hz(n); o.detune.value = d; o.connect(f); o.start(t); o.stop(t + dur + .3); } }
  const kick = (t, v) => { osc(0, t, 'sine', 170, 44, .001, .95 * v, .19, drums); osc(0, t, 'triangle', 320, 60, .001, .4 * v, .05, drums); nz(t, 'highpass', 2500, 1500, .5, .001, .22 * v, .012, drums); };
  const snare = (t, v) => { nz(t, 'bandpass', 2300, 1300, .5, .001, .85 * v, .15, drums); nz(t, 'highpass', 5000, 4000, .5, .001, .35 * v, .09, drums); osc(0, t, 'triangle', 250, 160, .001, .5 * v, .10, drums); };
  function sched() {
    if (!playing || live || c.state != 'running') return; bus(); if (next < c.currentTime - .3) next = c.currentTime + .05;
    while (next < c.currentTime + .22) {
      const s = step % 16, bar = Math.floor(step / 16) % 8, big = Math.floor(step / 128), L = lv, t = next + (s % 2 ? S16 * .10 : 0), ch = CH[bar].map(n => n + tr), root = ch[0] - 12, last = bar % 4 == 3;
      if (s == 0) { pad(t, L ? [ch[1], ch[2], ch[3]] : [ch[0] - 12, ch[0], ch[1], ch[3]], S16 * 16, L ? .013 : .022, L ? 1500 : 800); if (bar == 0) { osc(0, t, 'sine', 70, 26, .001, .8, 1.6, mus); nz(t, 'lowpass', 1400, 90, .5, .001, .4, 1.3, rev); } }
      if (bar == 7 && s == 8) nz(t, 'bandpass', 500, 6500, 1.2, S16 * 7.5, .16, .06, mus);
      if (L < 3 || bar % 2 == 0 || L == 4) for (const [q, n] of PN[big % 2 ? (bar + 4) % 8 : bar]) if (q == s) { piano(t, n + tr, L ? .085 : .10); if (s == 0) piano(t, n + tr - 24, .11); }
      if (L == 0) { if (s % 4 == 0) nz(t, 'highpass', 6500, 5000, 2, .001, s ? .05 : .09, .03, mus); if (s == 0 || s == 3) { osc(0, t, 'sine', 72, 38, .001, s ? .35 : .6, .26, mus); } if (s == 8 && bar % 2) stab(t, ch[0], .03, .3, 900); }
      else {
        if (KICK[bar % 4].includes(s)) kick(t, 1); if (s == 4 || s == 12) snare(t, 1); if (GHOST[bar % 4].includes(s)) snare(t, .26); if (last && s >= 13) snare(t, .35 + (s - 13) * .22);
        if (s % 2 == 0 || L >= 3 || Math.random() < .3) nz(t, 'highpass', 8200, 9500, .8, .001, s % 4 == 2 ? .20 : s % 2 ? .07 : .13, s == 14 || s == 6 ? .11 : .03, drums);
        if (bar % 4 == 0 && s == 0) nz(t, 'highpass', 4800, 6500, .4, .001, .16, 1.1, mus);
        for (const [q, o] of bar % 2 ? BASS2 : BASS) if (q == s) growl(t, root + o, S16 * (q == 0 ? 2.6 : 1.5), .42);
        if (L >= 2 && (s % 2 == 0 || L >= 3)) { const k = OST[(L >= 3 ? s : s >> 1) % 8], n = [ch[1], ch[2] + 1, ch[3], ch[2]][k]; stab(t, n, s % 4 == 0 ? .050 : .032, .11, 3000); if (L >= 3 && s % 4 == 0) stab(t, n + 12, .026, .09, 4200); } else if (L == 1 && [0, 3, 6, 11].includes(s)) stab(t, ch[s % 4 ? 2 : 3], .040, .12, 2200);
        if (L == 4) { if ([0, 3, 6, 8, 11, 14].includes(s)) { osc(0, t, 'sine', 100, 46, .001, .5, .26, drums); nz(t, 'lowpass', 700, 100, .6, .001, .35, .12, drums); } if (s == 0 || s == 6) for (const n of [ch[0], ch[1], ch[0] + 12]) osc(0, t, 'sawtooth', hz(n), hz(n), .03, .085, s ? .5 : .75, musLow()); }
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
  let ml; const musLow = () => { if (!ml) { ml = c.createBiquadFilter(); ml.type = 'lowpass'; ml.frequency.value = 900; ml.connect(mus); } return ml; };
  return {
    init, sfx, gong, get muted() { return muted; }, get vm() { return vm; }, get vs() { return vs; }, get lv() { return lv; }, get ctx() { return c; }, get out() { return master; },
    get track() { return live; }, get credit() { return TRACKS.credit || ''; }, level(n) { lv = n; mixTracks(); }, key(a) { tr = [0, -2, 3, -4][a] || 0; },
    slow(v) { if (!c || v == slowed) return; slowed = v; musF.frequency.cancelScheduledValues(c.currentTime); musF.frequency.setTargetAtTime(v ? 420 : 16000, c.currentTime, v ? .12 : .2); },
    duck(v) { if (c) mus.gain.setTargetAtTime(vm * (v ? .5 : 1.0), c.currentTime, .15); },
    vol(m, s) { vm = m; vs = s; if (c) { mus.gain.setTargetAtTime(m * 1.0, c.currentTime, .03); fx.gain.setTargetAtTime(s, c.currentTime, .03); } save(); },
    mute(v) { muted = v; if (c) master.gain.setTargetAtTime(v ? 0 : 1, c.currentTime, .03); save(); },
  };
})();
