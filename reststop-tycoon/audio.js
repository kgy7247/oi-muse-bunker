/* =====================================================================
   시골 휴게소 힐링 타이쿤 — 11차 사운드 엔진 (audio.js)
   ─────────────────────────────────────────────────────────────────────
   · 외부 음원 파일 없이 Web Audio API 합성만 씁니다.
     - BGM: 4바 Cmaj7–Am7–Fmaj7–G7 루프. 패드(사인 2겹) + 베이스 + 펜타토닉
       아르페지오(삼각파 플럭) + 소프트 킥·햇. 컨볼루션 리버브(생성 IR)로 로파이 공간.
     - 시간대별 무드(아침/낮/노을/밤)로 템포·로우패스 컷오프·아르페지오 밀도·타격음을 바꿉니다.
     - 버스 러시 중에는 템포·컷오프·셰이커가 올라가 피버 분위기를 냅니다.
   · 모바일 자동재생 정책: 첫 터치/클릭에서 unlock() → AudioContext.resume() 후 BGM 시작.
   · 음소거는 localStorage(rst_muted)에 유지되고, 음소거 동안은 스케줄러를 멈춥니다.
   · 모든 진입점은 try/catch — 오디오를 못 쓰는 환경에서도 게임은 그대로 돕니다.
   ===================================================================== */
(() => {
  'use strict';

  const S = {
    ctx: null, master: null, musicBus: null, musicTone: null, verb: null, verbSend: null, sfxBus: null,
    noiseBuf: null,
    cfg: { bpm: 74, bgm: 0.30, sfx: 0.55 },
    muted: false, unlocked: false, playing: false,
    mood: 'day', rush: false,
    timer: 0, nextT: 0, step: 0,
    sfxCount: 0, lastSfx: '', lastSfxT: 0,
    notes: 0, error: null,
  };

  // ── 음악 소재 ────────────────────────────────────────────────
  // 4마디: Cmaj7 → Am7 → Fmaj7 → G7 (루트는 3옥타브 근처, 아르페지오는 +1옥타브)
  const BARS = [
    { root: 130.81, chord: [0, 4, 7, 11], arp: [0, 7, 4, 11, 14, 11, 7, 4] },  // Cmaj7
    { root: 110.00, chord: [0, 3, 7, 10], arp: [0, 7, 3, 10, 12, 10, 7, 3] },  // Am7
    { root: 87.31, chord: [0, 4, 7, 11], arp: [0, 7, 4, 12, 11, 7, 4, 0] },    // Fmaj7
    { root: 98.00, chord: [0, 4, 7, 10], arp: [0, 4, 7, 12, 10, 7, 4, 7] },    // G7
  ];
  const MOODS = {
    morning: { bpm: 70, cut: 2300, pad: 1.00, arp: [1, 0, 0, 1, 0, 1, 0, 0], drum: 0.45 },
    day: { bpm: 78, cut: 3000, pad: 0.95, arp: [1, 0, 1, 0, 1, 0, 1, 0], drum: 1.00 },
    sunset: { bpm: 73, cut: 2000, pad: 1.05, arp: [1, 0, 0, 1, 1, 0, 1, 0], drum: 0.80 },
    night: { bpm: 64, cut: 1350, pad: 1.10, arp: [1, 0, 0, 0, 0, 0, 1, 0], drum: 0.30 },
  };
  const mtof = (root, semi) => root * Math.pow(2, semi / 12);
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v;

  // ── 컨텍스트 ────────────────────────────────────────────────
  function build() {
    if (S.ctx) return true;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { S.error = 'no AudioContext'; return false; }
    const ctx = new AC();
    S.ctx = ctx;

    const master = ctx.createGain();
    master.gain.value = S.muted ? 0 : 0.9;
    master.connect(ctx.destination);
    S.master = master;

    // 음악 버스: 톤(로우패스) → master, 리버브 샌드 병렬
    const tone = ctx.createBiquadFilter();
    tone.type = 'lowpass';
    tone.frequency.value = MOODS[S.mood].cut;
    tone.Q.value = 0.4;
    const music = ctx.createGain();
    music.gain.value = S.cfg.bgm;
    music.connect(tone);
    tone.connect(master);
    S.musicBus = music; S.musicTone = tone;

    const verb = ctx.createConvolver();
    verb.buffer = makeIR(ctx, 1.5, 2.6);
    const send = ctx.createGain();
    send.gain.value = 0.30;
    send.connect(verb);
    verb.connect(master);
    S.verb = verb; S.verbSend = send;

    const sfx = ctx.createGain();
    sfx.gain.value = S.cfg.sfx;
    sfx.connect(master);
    S.sfxBus = sfx;

    S.noiseBuf = makeNoise(ctx, 1.0);
    return true;
  }

  function makeIR(ctx, sec, decay) {
    const n = Math.max(1, Math.round(ctx.sampleRate * sec));
    const buf = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = buf.getChannelData(ch);
      for (let i = 0; i < n; i++) {
        const t = i / n;
        d[i] = (Math.random() * 2 - 1) * Math.pow(1 - t, decay) * (i < ctx.sampleRate * 0.01 ? 0.2 : 1);
      }
    }
    return buf;
  }
  function makeNoise(ctx, sec) {
    const n = Math.max(1, Math.round(ctx.sampleRate * sec));
    const buf = ctx.createBuffer(1, n, ctx.sampleRate);
    const d = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < n; i++) {
      const w = Math.random() * 2 - 1;
      last = 0.86 * last + 0.14 * w;      // 살짝 어두운(핑크빛) 노이즈
      d[i] = last * 2.2;
    }
    return buf;
  }

  // 목소리 하나 그리기 — 오실레이터 + 엔벨로프
  function voice(dest, { freq = 440, type = 'sine', t = 0, dur = 0.3, gain = 0.1, attack = 0.008,
    decay = 0.18, detune = 0, slide = 0, verbSend = 0, filter = 0 } = {}) {
    const ctx = S.ctx;
    const g = ctx.createGain();
    const o = ctx.createOscillator();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq * slide), t + dur);
    if (detune) o.detune.setValueAtTime(detune, t);
    let out = o;
    if (filter > 0) {
      const f = ctx.createBiquadFilter();
      f.type = 'lowpass'; f.frequency.setValueAtTime(filter, t);
      out.connect(f); out = f;
    }
    out.connect(g);
    g.connect(dest);
    if (verbSend > 0 && S.verbSend) {
      const s = ctx.createGain(); s.gain.value = verbSend;
      g.connect(s); s.connect(S.verbSend);
    }
    const a = Math.min(attack, dur * 0.5);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(gain, t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + Math.max(a + 0.02, dur));
    o.start(t);
    o.stop(t + dur + 0.05);
    return o;
  }

  function noiseHit(dest, { t = 0, dur = 0.12, gain = 0.05, hp = 4000, lp = 12000, verbSend = 0 } = {}) {
    const ctx = S.ctx;
    if (!S.noiseBuf) return;
    const src = ctx.createBufferSource();
    src.buffer = S.noiseBuf;
    src.loop = true;
    const hpF = ctx.createBiquadFilter(); hpF.type = 'highpass'; hpF.frequency.value = hp;
    const lpF = ctx.createBiquadFilter(); lpF.type = 'lowpass'; lpF.frequency.value = lp;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(gain, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(hpF); hpF.connect(lpF); lpF.connect(g); g.connect(dest);
    if (verbSend > 0 && S.verbSend) { const s = ctx.createGain(); s.gain.value = verbSend; g.connect(s); s.connect(S.verbSend); }
    src.start(t); src.stop(t + dur + 0.02);
  }

  // ── 악기 ────────────────────────────────────────────────────
  function padChord(bar, t, dur, m) {
    const bus = S.musicBus;
    for (const semi of [bar.chord[0], bar.chord[2], bar.chord[3] + 12]) {
      const f = mtof(bar.root, semi + 12);
      voice(bus, { freq: f, type: 'sine', t, dur: dur * 1.05, gain: 0.030 * m.pad, attack: 0.55, decay: dur, detune: 4, verbSend: 0.55 });
      voice(bus, { freq: f * 1.003, type: 'triangle', t, dur: dur, gain: 0.010 * m.pad, attack: 0.7, decay: dur, verbSend: 0.5 });
    }
  }
  function bassNote(root, t, dur, m) {
    voice(S.musicBus, { freq: root * 0.5, type: 'sine', t, dur, gain: 0.085, attack: 0.02, decay: dur, filter: 400, verbSend: 0.12 });
  }
  function arpNote(bar, s8, t, eighth, m) {
    const semi = bar.arp[s8 % 8];
    const f = mtof(bar.root, semi + 12);
    voice(S.musicBus, { freq: f, type: 'triangle', t, dur: eighth * 0.85, gain: 0.042, attack: 0.006, decay: eighth, verbSend: 0.35 });
  }
  function bell(t) {
    const bar = BARS[Math.floor(S.step / 8) % 4];
    const f = mtof(bar.root, bar.arp[3] + 24);
    voice(S.musicBus, { freq: f, type: 'sine', t, dur: 1.4, gain: 0.026, attack: 0.01, decay: 1.4, verbSend: 0.7 });
  }
  function kick(t, amt) {
    voice(S.musicBus, { freq: 110, type: 'sine', t, dur: 0.20, gain: 0.11 * amt, attack: 0.004, decay: 0.2, slide: 0.38, filter: 260 });
  }
  function hat(t, amt) {
    noiseHit(S.musicBus, { t, dur: 0.045, gain: 0.018 * amt, hp: 6200, lp: 13000, verbSend: 0.12 });
  }
  function shaker(t) {
    noiseHit(S.musicBus, { t, dur: 0.07, gain: 0.016, hp: 4200, lp: 9000, verbSend: 0.1 });
  }

  // ── 스케줄러 ─────────────────────────────────────────────────
  function schedule() {
    if (!S.ctx || !S.playing) return;
    try {
      const m = MOODS[S.mood] || MOODS.day;
      const bpm = m.bpm * (S.rush ? 1.14 : 1);
      const eighth = 60 / bpm / 2;
      let guard = 0;
      while (S.nextT < S.ctx.currentTime + 0.7 && guard++ < 64) {
        const step = S.step % 32;
        const barI = Math.floor(step / 8) % 4;
        const s8 = step % 8;
        const t = S.nextT + (s8 % 2 ? eighth * 0.10 : 0);   // 살짝 스윙
        syncTone(m);
        if (s8 === 0) padChord(BARS[barI], t, eighth * 8 * 0.96, m);
        if (s8 === 0 || s8 === 4) bassNote(BARS[barI].root, t, eighth * 1.7, m);
        if (m.arp[s8] || (S.rush && s8 === 6)) arpNote(BARS[barI], s8, t, eighth, m);
        if (s8 === 0 || s8 === 4) kick(t, m.drum * (S.rush ? 1.12 : 1));
        if (s8 % 2 === 1) hat(t, m.drum * (S.rush ? 1.5 : 1));
        if (S.rush) shaker(t + eighth * 0.5);
        if (S.mood === 'night' && s8 === 0 && barI % 2 === 0) bell(t);
        S.nextT += eighth;
        S.step++;
        S.notes++;
      }
    } catch (e) { S.error = String(e); }
  }
  let toneAt = 0;
  function syncTone(m) {
    if (!S.musicTone || !S.ctx) return;
    const now = S.ctx.currentTime;
    if (now - toneAt < 0.4) return;
    toneAt = now;
    const cut = m.cut * (S.rush ? 1.55 : 1);
    S.musicTone.frequency.setTargetAtTime(cut, now, 0.35);
  }

  function startMusic() {
    if (!S.ctx || S.playing || S.muted) return;
    S.playing = true;
    S.nextT = S.ctx.currentTime + 0.12;
    S.timer = setInterval(schedule, 120);
    schedule();
  }
  function stopMusic() {
    if (S.timer) clearInterval(S.timer);
    S.timer = 0;
    S.playing = false;
  }

  // ── 효과음 ──────────────────────────────────────────────────
  const SFX = {
    tap(t, bus) {
      voice(bus, { freq: 720, type: 'sine', t, dur: 0.07, gain: 0.09, attack: 0.004, decay: 0.07, slide: 1.25 });
    },
    coin(t, bus) {
      voice(bus, { freq: 1320, type: 'sine', t, dur: 0.09, gain: 0.09, attack: 0.003, decay: 0.1, verbSend: 0.2 });
      voice(bus, { freq: 1980, type: 'sine', t: t + 0.055, dur: 0.14, gain: 0.06, attack: 0.003, decay: 0.16, verbSend: 0.25 });
    },
    build(t, bus) {
      noiseHit(bus, { t, dur: 0.16, gain: 0.10, hp: 500, lp: 2600, verbSend: 0.3 });
      [0, 4, 7].forEach((semi, i) => voice(bus, { freq: mtof(261.63, semi), type: 'triangle', t: t + 0.02 + i * 0.04, dur: 0.22, gain: 0.07, attack: 0.005, decay: 0.24 }));
    },
    upgrade(t, bus) {
      [0, 4, 7, 12, 16].forEach((semi, i) => voice(bus, { freq: mtof(261.63, semi + 12), type: 'triangle', t: t + i * 0.055, dur: 0.28, gain: 0.065, attack: 0.004, decay: 0.3, verbSend: 0.35 }));
      noiseHit(bus, { t: t + 0.1, dur: 0.28, gain: 0.05, hp: 3000, lp: 12000, verbSend: 0.3 });
    },
    bus(t, bus) {
      voice(bus, { freq: 196, type: 'sawtooth', t, dur: 0.5, gain: 0.075, attack: 0.02, decay: 0.5, filter: 900, verbSend: 0.25 });
      voice(bus, { freq: 246, type: 'sawtooth', t: t + 0.02, dur: 0.45, gain: 0.05, attack: 0.02, decay: 0.45, filter: 900 });
      noiseHit(bus, { t: t + 0.04, dur: 0.4, gain: 0.03, hp: 300, lp: 1800, verbSend: 0.2 });
    },
    rush(t, bus) {
      voice(bus, { freq: 220, type: 'sawtooth', t, dur: 0.55, gain: 0.085, attack: 0.01, decay: 0.55, slide: 4.2, filter: 2400, verbSend: 0.3 });
      noiseHit(bus, { t, dur: 0.55, gain: 0.09, hp: 700, lp: 9000, verbSend: 0.4 });
      [0, 7, 12, 19].forEach((semi, i) => voice(bus, { freq: mtof(196, semi), type: 'triangle', t: t + 0.2 + i * 0.06, dur: 0.3, gain: 0.06, attack: 0.004, decay: 0.32, verbSend: 0.4 }));
    },
    goal(t, bus) {
      [0, 7, 12, 16, 19].forEach((semi, i) => voice(bus, { freq: mtof(392, semi), type: 'sine', t: t + i * 0.07, dur: 0.5, gain: 0.055, attack: 0.004, decay: 0.55, verbSend: 0.55 }));
    },
    clean(t, bus) {
      noiseHit(bus, { t, dur: 0.5, gain: 0.05, hp: 900, lp: 5200, verbSend: 0.3 });
      voice(bus, { freq: 880, type: 'sine', t: t + 0.05, dur: 0.3, gain: 0.04, attack: 0.02, decay: 0.32, slide: 1.6 });
    },
    error(t, bus) {
      voice(bus, { freq: 190, type: 'square', t, dur: 0.16, gain: 0.05, attack: 0.004, decay: 0.16, slide: 0.7, filter: 700 });
    },
    level(t, bus) {
      [0, 5, 9, 12, 17].forEach((semi, i) => voice(bus, { freq: mtof(293.66, semi + 12), type: 'triangle', t: t + i * 0.05, dur: 0.3, gain: 0.06, attack: 0.004, decay: 0.32, verbSend: 0.4 }));
    },
  };

  // ── 공개 API ────────────────────────────────────────────────
  const API = {
    /** 첫 사용자 제스처에서 호출 — 컨텍스트를 열고 BGM 을 시작합니다. */
    unlock() {
      try {
        if (!build()) return false;
        if (S.unlocked) { if (S.ctx.state !== 'running') S.ctx.resume(); return true; }
        S.unlocked = true;
        if (S.ctx.state !== 'running') S.ctx.resume();
        if (!S.muted) startMusic();
        return true;
      } catch (e) { S.error = String(e); return false; }
    },
    /** 음소거 토글 — 상태는 localStorage 에 남습니다. */
    setMuted(v) {
      S.muted = !!v;
      try { localStorage.setItem('rst_muted', S.muted ? '1' : '0'); } catch (e) { }
      try {
        if (S.master && S.ctx) S.master.gain.setTargetAtTime(S.muted ? 0 : 0.9, S.ctx.currentTime, 0.05);
      } catch (e) { }
      if (S.muted) stopMusic();
      else if (S.unlocked) startMusic();
      return S.muted;
    },
    toggleMute() { return API.setMuted(!S.muted); },
    isMuted() { return S.muted; },
    /** 시간대 무드 전환 (morning/day/sunset/night) */
    setMood(p) {
      if (MOODS[p]) S.mood = p;
      if (S.ctx && S.musicTone) {
        try { S.musicTone.frequency.setTargetAtTime(MOODS[S.mood].cut, S.ctx.currentTime, 0.6); } catch (e) { }
      }
    },
    setRush(on) {
      S.rush = !!on;
      if (S.ctx && S.musicBus) {
        try { S.musicBus.gain.setTargetAtTime(S.cfg.bgm * (S.rush ? 1.22 : 1), S.ctx.currentTime, 0.25); } catch (e) { }
      }
    },
    /** 효과음 — 이름과 최소 간격(기본 60ms)으로 도배를 막습니다. */
    sfx(name, minGap) {
      try {
        if (S.muted || !S.unlocked || !S.ctx) return false;
        const fn = SFX[name];
        if (!fn) return false;
        const now = S.ctx.currentTime;
        const gap = minGap == null ? 0.06 : minGap;
        if (S.lastSfx === name && now - S.lastSfxT < gap) return false;
        S.lastSfx = name; S.lastSfxT = now;
        fn(now + 0.005, S.sfxBus);
        S.sfxCount++;
        return true;
      } catch (e) { S.error = String(e); return false; }
    },
    config(cfg) {
      if (!cfg) return S.cfg;
      if (typeof cfg.bgm_bpm === 'number') S.cfg.bpm = cfg.bgm_bpm;
      if (typeof cfg.bgm_volume === 'number') { S.cfg.bgm = clamp(cfg.bgm_volume, 0, 1); if (S.musicBus) S.musicBus.gain.value = S.cfg.bgm; }
      if (typeof cfg.sfx_volume === 'number') { S.cfg.sfx = clamp(cfg.sfx_volume, 0, 1); if (S.sfxBus) S.sfxBus.gain.value = S.cfg.sfx; }
      return S.cfg;
    },
    /** 검증용 상태 */
    state() {
      return {
        unlocked: S.unlocked, muted: S.muted, playing: S.playing,
        ctxState: S.ctx ? S.ctx.state : 'none', mood: S.mood, rush: S.rush,
        sfxCount: S.sfxCount, lastSfx: S.lastSfx, error: S.error,
        notes: S.notes, step: S.step,
        volumes: { ...S.cfg },
      };
    },
  };

  // 저장된 음소거 상태
  try { S.muted = localStorage.getItem('rst_muted') === '1'; } catch (e) { }

  window.RSTAudio = API;
})();
