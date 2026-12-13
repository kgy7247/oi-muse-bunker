/* 오이·뮤즈 네온 벙커 — Web Audio chip-tune engine (BGM sequencer + SFX).
   No audio files, no voice: everything is synthesised. */
window.AudioKit = (function () {
  'use strict';

  var ac = null, master = null, musicBus = null, sfxBus = null, delaySend = null;
  var muted = false, started = false, timer = null;
  var step = 0, nextTime = 0;
  var BPM = 140, SPB = 60 / BPM / 4; /* one 16th step */
  var noiseBuf = null;

  /* Am - F - C - G : the neon loop */
  var ROOT = [57, 53, 60, 55];
  var TRIAD = [[0, 3, 7], [0, 4, 7], [0, 4, 7], [0, 4, 7]];
  var BASS_STEPS = [0, 3, 6, 8, 11, 14];
  var ARP = [0, 7, 3, 12, 7, 3, 15, 7, 0, 7, 3, 12, 10, 7, 3, 7];
  var HOOK = [
    [0, null, null, 7, null, null, 10, null, 12, null, 10, 7, null, null, 5, null],
    [null, null, 3, null, 7, null, null, 10, null, 12, null, null, 15, null, 12, null],
    [0, null, null, 7, null, null, 12, null, 15, null, 12, 7, null, null, 3, null],
    [null, null, 10, null, 7, null, 12, null, 10, null, 7, null, 3, null, 5, null]
  ];

  function now() { return ac ? ac.currentTime : 0; }
  function mid(m) { return 440 * Math.pow(2, (m - 69) / 12); }

  function noise(sec) {
    if (!noiseBuf) {
      var len = Math.floor(ac.sampleRate * 1.2);
      noiseBuf = ac.createBuffer(1, len, ac.sampleRate);
      var d = noiseBuf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    }
    var src = ac.createBufferSource();
    src.buffer = noiseBuf;
    src.loop = true;
    src.playbackRate.value = 1;
    return src;
  }

  function tone(o) {
    if (!ac) return;
    var t = o.t || now();
    var dur = o.dur || 0.12;
    var osc = ac.createOscillator();
    osc.type = o.type || 'square';
    osc.frequency.setValueAtTime(o.f, t);
    if (o.f2) osc.frequency.exponentialRampToValueAtTime(Math.max(20, o.f2), t + dur);
    var node = osc;
    if (o.filter) {
      var f = ac.createBiquadFilter();
      f.type = o.filterType || 'lowpass';
      f.frequency.value = o.filter;
      f.Q.value = o.q || 0.8;
      node.connect(f);
      node = f;
    }
    var g = ac.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(o.g || 0.08, t + (o.attack || 0.006));
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    node.connect(g);
    g.connect(o.dest || sfxBus);
    osc.start(t);
    osc.stop(t + dur + 0.03);
  }

  function hit(o) {
    if (!ac) return;
    var t = o.t || now();
    var dur = o.dur || 0.12;
    var src = noise();
    var f = ac.createBiquadFilter();
    f.type = o.filterType || 'bandpass';
    f.frequency.setValueAtTime(o.f || 1400, t);
    if (o.f2) f.frequency.exponentialRampToValueAtTime(Math.max(60, o.f2), t + dur);
    f.Q.value = o.q || 1.2;
    var g = ac.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(o.g || 0.1, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f); f.connect(g); g.connect(o.dest || sfxBus);
    src.start(t); src.stop(t + dur + 0.02);
  }

  /* ------------------------------------------------------------ sequencer */
  function scheduleStep(s, t) {
    var bar = Math.floor(s / 16) % 4;
    var k = s % 16;
    var root = ROOT[bar];
    var tri = TRIAD[bar];

    /* kick */
    if (k === 0 || k === 8 || k === 11) {
      tone({ t: t, type: 'sine', f: 150, f2: 44, dur: 0.16, g: 0.5, dest: musicBus });
    }
    /* snare */
    if (k === 4 || k === 12) {
      hit({ t: t, f: 2400, f2: 900, dur: 0.13, g: 0.16, dest: musicBus });
      tone({ t: t, type: 'triangle', f: 220, f2: 150, dur: 0.08, g: 0.1, dest: musicBus });
    }
    /* hats */
    if (k % 2 === 0) {
      hit({ t: t, f: 7000, f2: 5000, dur: 0.04, g: k % 4 === 0 ? 0.05 : 0.028, dest: musicBus });
    }
    /* offbeat open hat */
    if (k === 6 || k === 14) {
      hit({ t: t, f: 5200, dur: 0.09, g: 0.03, dest: musicBus });
    }

    /* bass */
    if (BASS_STEPS.indexOf(k) >= 0) {
      var bn = root - 12 + (k === 11 ? 12 : 0);
      tone({ t: t, type: 'square', f: mid(bn), dur: SPB * 1.5, g: 0.11, filter: 700, dest: musicBus });
    }

    /* arpeggio */
    var an = root + 12 + ARP[k];
    tone({
      t: t, type: 'square', f: mid(an), dur: SPB * 0.9,
      g: k % 4 === 0 ? 0.045 : 0.03, filter: 3800, dest: musicBus
    });

    /* pad at the top of every 2 bars */
    if (k === 0 && (Math.floor(s / 16) % 2 === 0)) {
      for (var i = 0; i < tri.length; i++) {
        tone({
          t: t, type: 'triangle', f: mid(root + tri[i]), dur: SPB * 14,
          g: 0.028, attack: 0.12, filter: 2200, dest: musicBus
        });
      }
    }

    /* hook lead, bars 2 and 4 */
    if (bar === 1 || bar === 3) {
      var h = HOOK[bar][k];
      if (h !== null && h !== undefined) {
        tone({
          t: t, type: 'square', f: mid(root + 12 + h), dur: SPB * 1.6,
          g: 0.055, filter: 5200, dest: musicBus
        });
      }
    }

    /* sparkle every 4 bars */
    if (s % 64 === 60) {
      tone({ t: t, type: 'triangle', f: mid(root + 24), f2: mid(root + 31), dur: 0.3, g: 0.04, dest: musicBus });
    }
  }

  function tick() {
    if (!ac) return;
    var look = 0.14;
    while (nextTime < ac.currentTime + look) {
      scheduleStep(step, nextTime);
      nextTime += SPB;
      step++;
    }
  }

  /* ---------------------------------------------------------------- init */
  function init() {
    if (ac) return true;
    var Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return false;
    try { ac = new Ctx(); } catch (e) { return false; }

    master = ac.createGain();
    master.gain.value = muted ? 0 : 0.85;
    var comp = ac.createDynamicsCompressor();
    comp.threshold.value = -14;
    comp.knee.value = 18;
    comp.ratio.value = 3.2;
    comp.attack.value = 0.004;
    comp.release.value = 0.2;
    master.connect(comp);
    comp.connect(ac.destination);

    musicBus = ac.createGain();
    musicBus.gain.value = 0.5;
    musicBus.connect(master);

    /* a soft ping-pong-ish delay shared by the music bus */
    var dl = ac.createDelay(0.4);
    dl.delayTime.value = SPB * 3;
    var fb = ac.createGain();
    fb.gain.value = 0.22;
    var wet = ac.createGain();
    wet.gain.value = 0.3;
    musicBus.connect(dl); dl.connect(fb); fb.connect(dl); dl.connect(wet); wet.connect(master);

    sfxBus = ac.createGain();
    sfxBus.gain.value = 0.75;
    sfxBus.connect(master);

    return true;
  }

  function start() {
    if (!init()) return;
    if (ac.state === 'suspended') ac.resume();
    if (started) return;
    started = true;
    step = 0;
    nextTime = ac.currentTime + 0.08;
    timer = setInterval(tick, 25);
    tick();
  }

  function setMuted(m) {
    muted = !!m;
    if (master && ac) {
      master.gain.cancelScheduledValues(ac.currentTime);
      master.gain.setTargetAtTime(muted ? 0 : 0.85, ac.currentTime, 0.02);
    }
  }

  /* --------------------------------------------------------------- sfx */
  var SFX = {
    click: function () { tone({ type: 'square', f: 760, dur: 0.04, g: 0.05 }); },
    slash: function () {
      hit({ f: 2600, f2: 700, dur: 0.09, g: 0.14, q: 0.9 });
      tone({ type: 'square', f: 320, f2: 120, dur: 0.07, g: 0.06 });
    },
    shoot: function () {
      tone({ type: 'triangle', f: 900, f2: 1700, dur: 0.06, g: 0.045, filter: 5200 });
    },
    hitSmall: function () {
      hit({ f: 1800, f2: 900, dur: 0.05, g: 0.07 });
    },
    die: function () {
      hit({ f: 900, f2: 160, dur: 0.18, g: 0.12, q: 0.7 });
      tone({ type: 'square', f: 260, f2: 70, dur: 0.16, g: 0.05 });
    },
    coin: function () {
      tone({ type: 'square', f: 1320, dur: 0.05, g: 0.045 });
      setTimeout(function () { tone({ type: 'square', f: 1980, dur: 0.07, g: 0.04 }); }, 45);
    },
    upgrade: function () {
      var f = [660, 880, 1320];
      for (var i = 0; i < f.length; i++) {
        (function (i) {
          setTimeout(function () {
            tone({ type: 'square', f: f[i], dur: 0.09, g: 0.055, filter: 6000 });
          }, i * 55);
        })(i);
      }
    },
    deny: function () {
      tone({ type: 'square', f: 190, f2: 120, dur: 0.12, g: 0.05 });
    },
    bomb: function () {
      hit({ f: 1200, f2: 120, dur: 0.42, g: 0.2, q: 0.6 });
      tone({ type: 'sine', f: 120, f2: 38, dur: 0.45, g: 0.2 });
      tone({ type: 'square', f: 440, f2: 130, dur: 0.2, g: 0.06 });
    },
    beam: function () {
      tone({ type: 'sawtooth', f: 180, f2: 2600, dur: 0.28, g: 0.09, filter: 7000 });
      hit({ f: 3000, f2: 1400, dur: 0.3, g: 0.1, q: 0.8 });
      tone({ type: 'square', f: 1200, f2: 2400, dur: 0.18, g: 0.05 });
    },
    buff: function () {
      var f = [523, 659, 784, 1046];
      for (var i = 0; i < f.length; i++) {
        (function (i) {
          setTimeout(function () {
            tone({ type: 'square', f: f[i], dur: 0.3, g: 0.05, filter: 6000 });
          }, i * 70);
        })(i);
      }
    },
    boss: function () {
      tone({ type: 'sawtooth', f: 70, f2: 46, dur: 1.1, g: 0.16, filter: 420 });
      tone({ type: 'square', f: 110, dur: 0.9, g: 0.07, filter: 900 });
      hit({ f: 400, f2: 80, dur: 0.9, g: 0.1 });
    },
    fail: function () {
      tone({ type: 'square', f: 420, f2: 90, dur: 0.7, g: 0.1, filter: 1600 });
    },
    wave: function () {
      tone({ type: 'triangle', f: 660, dur: 0.1, g: 0.05 });
      setTimeout(function () { tone({ type: 'triangle', f: 990, dur: 0.14, g: 0.05 }); }, 90);
    }
  };

  return {
    start: start,
    setMuted: setMuted,
    isMuted: function () { return muted; },
    sfx: function (name) {
      if (!ac || muted) return;
      if (ac.state === 'suspended') ac.resume();
      var f = SFX[name];
      if (f) { try { f(); } catch (e) {} }
    },
    get ctx() { return ac; }
  };
})();
