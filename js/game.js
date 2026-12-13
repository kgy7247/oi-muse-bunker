/* =========================================================================
   「오이·뮤즈 네온 벙커」 — 한 손 방치형 2인 콤비 디펜스
   Vanilla JS + canvas pixel renderer. No external deps.
   ========================================================================= */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var clamp = function (v, a, b) { return v < a ? a : (v > b ? b : v); };
  var rnd = function (a, b) { return a + Math.random() * (b - a); };
  var irnd = function (a, b) { return Math.floor(a + Math.random() * (b - a + 1)); };
  var pickOne = function (a) { return a[Math.floor(Math.random() * a.length)]; };
  var fmt = function (n) { return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ','); };

  /* ------------------------------------------------------------ layout */
  var ART_W = 260;
  var cv = $('cv');
  var ctx = cv.getContext('2d');
  var stage = $('stage');
  var artH = 260, cssW = 390, cssH = 400, dpr = 1;
  var groundY = 220;
  var KX = 2, KY = 2;

  var BUNKER_X = 6;
  var OI_X = 140;
  var MUSE_X = 104;
  var SPAWN_X = 274;
  var HIT_FRONT = 158;         /* enemy's left edge stops here while Oi stands */
  var BUNKER_FRONT = 64;

  /* ----------------------------------------------------------- sprites */
  var SPR = {};
  function makeSpr(def) {
    var w = def.w, h = def.h;
    var img = document.createElement('canvas'); img.width = w; img.height = h;
    var ic = img.getContext('2d');
    var wht = document.createElement('canvas'); wht.width = w; wht.height = h;
    var wc = wht.getContext('2d');
    for (var y = 0; y < h; y++) {
      var row = def.rows[y];
      for (var x = 0; x < w; x++) {
        var col = window.SPRITE_PAL[row.charAt(x)];
        if (!col) continue;
        ic.fillStyle = col; ic.fillRect(x, y, 1, 1);
        wc.fillStyle = '#ffffff'; wc.fillRect(x, y, 1, 1);
      }
    }
    function flipped(src) {
      var c = document.createElement('canvas'); c.width = w; c.height = h;
      var cx2 = c.getContext('2d');
      cx2.translate(w, 0); cx2.scale(-1, 1);
      cx2.drawImage(src, 0, 0);
      return c;
    }
    return {
      w: w, h: h,
      img: img, white: wht,
      fimg: flipped(img), fwhite: flipped(wht)
    };
  }
  (function () {
    var D = window.SPRITE_DATA || {};
    for (var k in D) if (D.hasOwnProperty(k)) SPR[k] = makeSpr(D[k]);
  })();

  /* ------------------------------------------------------------- stats */
  var EDEF = {
    bug:   { name: '버그짱구', hp: 10, spd: 13, dmg: 4, coins: 1,  mul: 1, w: 18, h: 20, y: 0,  desc: '느리지만 떼로 몰려온다' },
    spam:  { name: '스팸봇',   hp: 7,  spd: 26, dmg: 3, coins: 1,  mul: 1, w: 16, h: 20, y: -2, desc: '빠르고 약하다 — 순식간에 달려든다' },
    shark: { name: '피싱상어', hp: 16, spd: 17, dmg: 5, coins: 1,  mul: 2, w: 34, h: 24, y: 2,  desc: '벙커 내구도를 2배로 갉아먹는다' },
    lag:   { name: '렉괴물',   hp: 34, spd: 7,  dmg: 8, coins: 1,  mul: 1, w: 30, h: 28, y: 1,  desc: '느리고 단단하다 — 절임 둔화가 잘 듣는다' },
    king:  { name: '먹통대왕', hp: 80, spd: 5,  dmg: 5, coins: 30, mul: 2, w: 46, h: 48, y: 0,  desc: '보스 — 벙커를 2배로 부순다', boss: true }
  };
  var UNLOCK = { bug: 1, spam: 4, shark: 6, lag: 8, king: 10 };

  var SKILL_DEF = [
    { name: '오이 절임 폭탄', cd: 12, who: 'oi',
      say: ['절여버린다!', '새콤하게 가라앉아라!'] },
    { name: '뮤즈 프롬프트 빔', cd: 9, who: 'muse',
      say: ['프롬프트 주입 완료.', '이건 내 지시가 아니야 — 반사!'] },
    { name: '건엽 방장 명령', cd: 30, who: 'center',
      say: ['방장 명령이다. 전원 집중!'] }
  ];

  var UPG_KEYS = ['oiAtk', 'oiHp', 'museAtk', 'museSpd', 'bunkerHp', 'bunkerFix', 'coinGain'];
  var LADDER = [10, 25, 60, 140];
  function priceFor(lv) {
    if (lv < LADDER.length) return LADDER[lv];
    return Math.round(LADDER[LADDER.length - 1] * Math.pow(2.4, lv - LADDER.length + 1));
  }

  /* -------------------------------------------------------------- state */
  var paused = false;
  var G = {
    coins: 0,
    wave: 1,
    best: 1,
    phase: 'battle',      /* battle | clear | fail */
    phaseT: 0,
    bunker: { hp: 100, max: 100 },
    oi: { hp: 80, max: 80, t: 0, down: 0, hurtT: 0, atkAnim: 0 },
    muse: { t: 0, castAnim: 0 },
    lv: { oiAtk: 0, oiHp: 0, museAtk: 0, museSpd: 0, bunkerHp: 0, coinGain: 0 },
    repairs: 0,
    speed: 1,
    muted: false,
    autoBuy: false,
    autoSkill: true,
    spawnQueue: [],
    spawnT: 0,
    spawnGap: 1,
    boss: null,
    hitstop: 0,
    shake: 0,
    t: 0,
    buffT: 0,
    seen: {},
    skills: [ { cd: 0 }, { cd: 0 }, { cd: 0 } ],
    lastSave: 0,
    waveT: 0
  };

  var enemies = [], bullets = [], parts = [], texts = [], fx = [], coins = [];

  /* derived stats */
  function oiDmg() { return 5 * Math.pow(1.2, G.lv.oiAtk) * (G.buffT > 0 ? 2 : 1); }
  function oiAspd() { return 1.6 * (G.buffT > 0 ? 2 : 1); }
  function oiMaxHp() { return 80 + 20 * G.lv.oiHp; }
  function museDmg() { return 2.5 * Math.pow(1.2, G.lv.museAtk) * (G.buffT > 0 ? 2 : 1); }
  function museAspd() { return 2.4 * Math.pow(1.06, G.lv.museSpd) * (G.buffT > 0 ? 2 : 1); }
  function bunkerMax() { return 100 + 20 * G.lv.bunkerHp; }
  function coinMul() { return 1 + 0.1 * G.lv.coinGain; }
  function repairCost() { return priceFor(G.repairs); }

  /* ------------------------------------------------------------- layout */
  function layout() {
    cssW = stage.clientWidth || 390;
    cssH = stage.clientHeight || 400;
    dpr = Math.min(window.devicePixelRatio || 1, 2.5);
    cv.width = Math.max(2, Math.round(cssW * dpr));
    cv.height = Math.max(2, Math.round(cssH * dpr));
    KX = cv.width / ART_W;
    artH = Math.max(120, Math.round(ART_W * cssH / cssW));
    KY = cv.height / artH;
    groundY = Math.round(artH * 0.645);
    ctx.imageSmoothingEnabled = false;
    bakeBackground();
  }

  /* --------------------------------------------------------- background */
  var bgCanvas = document.createElement('canvas');
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function bakeBackground() {
    bgCanvas.width = ART_W;
    bgCanvas.height = artH;
    var c = bgCanvas.getContext('2d');
    c.imageSmoothingEnabled = false;
    var R = mulberry32(20261213);

    /* sky */
    var sky = c.createLinearGradient(0, 0, 0, groundY);
    sky.addColorStop(0, '#0a0722');
    sky.addColorStop(0.42, '#1a1038');
    sky.addColorStop(0.72, '#3a1550');
    sky.addColorStop(1, '#5c1a54');
    c.fillStyle = sky;
    c.fillRect(0, 0, ART_W, groundY);

    /* stars */
    for (var i = 0; i < 70; i++) {
      var sx = Math.floor(R() * ART_W), sy = Math.floor(R() * groundY * 0.7);
      c.fillStyle = R() > 0.82 ? '#9ffcf2' : (R() > 0.6 ? '#ffd9f4' : '#6f6aa8');
      c.fillRect(sx, sy, 1, 1);
    }

    /* ringed neon planet */
    var px = 196, py = 52, pr = 21;
    var glow = c.createRadialGradient(px, py, 4, px, py, pr * 3.2);
    glow.addColorStop(0, 'rgba(255,72,200,.30)');
    glow.addColorStop(0.5, 'rgba(255,72,200,.09)');
    glow.addColorStop(1, 'rgba(255,72,200,0)');
    c.fillStyle = glow;
    c.fillRect(px - pr * 3, py - pr * 3, pr * 6, pr * 6);
    c.fillStyle = '#2a1246';
    c.beginPath(); c.arc(px, py, pr, 0, 6.283); c.fill();
    c.fillStyle = '#ff5ec9';
    c.beginPath(); c.arc(px - 3, py - 4, pr * 0.72, 0, 6.283); c.fill();
    c.fillStyle = '#ffb3e8';
    c.beginPath(); c.arc(px - 6, py - 8, pr * 0.42, 0, 6.283); c.fill();
    c.save();
    c.translate(px, py); c.rotate(-0.42);
    c.strokeStyle = 'rgba(255,158,230,.65)'; c.lineWidth = 1.6;
    c.beginPath(); c.ellipse(0, 0, pr * 1.7, pr * 0.42, 0, 0, 6.283); c.stroke();
    c.strokeStyle = 'rgba(53,240,224,.45)'; c.lineWidth = 1;
    c.beginPath(); c.ellipse(0, 0, pr * 2.0, pr * 0.5, 0, 0, 6.283); c.stroke();
    c.restore();

    /* far skyline */
    function skyline(baseY, color, hMin, hMax, wMin, wMax, winColor, winChance) {
      var x = -8;
      while (x < ART_W + 10) {
        var bw = Math.floor(wMin + R() * (wMax - wMin));
        var bh = Math.floor(hMin + R() * (hMax - hMin));
        var by = baseY - bh;
        c.fillStyle = color;
        c.fillRect(x, by, bw, bh);
        /* antenna */
        if (R() > 0.72) {
          c.fillRect(x + Math.floor(bw / 2), by - Math.floor(4 + R() * 9), 1, 10);
          c.fillStyle = R() > 0.5 ? '#ff48c8' : '#35f0e0';
          c.fillRect(x + Math.floor(bw / 2), by - Math.floor(5 + R() * 9), 1, 1);
        }
        /* windows */
        for (var wy = by + 3; wy < baseY - 2; wy += 3) {
          for (var wx = x + 2; wx < x + bw - 1; wx += 3) {
            if (R() < winChance) {
              c.fillStyle = R() > 0.5 ? winColor : (R() > 0.5 ? '#ffcf4a' : '#35f0e0');
              c.fillRect(wx, wy, 1, 1);
            }
          }
        }
        x += bw + Math.floor(1 + R() * 4);
      }
    }
    skyline(groundY - 8, '#150f30', 26, 62, 12, 26, '#8f63ff', 0.16);
    skyline(groundY - 4, '#0f0b24', 12, 34, 10, 20, '#ff48c8', 0.2);

    /* horizon haze */
    var haze = c.createLinearGradient(0, groundY - 42, 0, groundY);
    haze.addColorStop(0, 'rgba(255,72,200,0)');
    haze.addColorStop(0.65, 'rgba(255,72,200,.13)');
    haze.addColorStop(1, 'rgba(53,240,224,.16)');
    c.fillStyle = haze;
    c.fillRect(0, groundY - 42, ART_W, 42);

    /* floor */
    var fl = c.createLinearGradient(0, groundY, 0, artH);
    fl.addColorStop(0, '#1a1438');
    fl.addColorStop(0.28, '#0e0a24');
    fl.addColorStop(1, '#050410');
    c.fillStyle = fl;
    c.fillRect(0, groundY, ART_W, artH - groundY);

    /* wet asphalt walkway the fight happens on */
    c.fillStyle = 'rgba(10,8,26,.72)';
    c.fillRect(0, groundY, ART_W, 14);
    c.fillStyle = 'rgba(255,72,200,.10)';
    c.fillRect(0, groundY + 13, ART_W, 1);

    /* neon ground line */
    c.fillStyle = '#35f0e0';
    c.fillRect(0, groundY, ART_W, 1);
    c.fillStyle = 'rgba(53,240,224,.22)';
    c.fillRect(0, groundY + 1, ART_W, 1);

    /* perspective grid on the floor below the walkway */
    var fy = groundY + 14;
    var vpx = ART_W / 2;
    for (var gx = -ART_W * 2; gx <= ART_W * 3; gx += 34) {
      c.strokeStyle = 'rgba(143,99,255,.20)';
      c.beginPath();
      c.moveTo(gx, artH);
      c.lineTo(vpx + (gx - vpx) * 0.07, fy);
      c.stroke();
    }
    var yy = fy, gstep = 3.2;
    while (yy < artH) {
      var t2 = (yy - fy) / Math.max(1, artH - fy);
      c.strokeStyle = 'rgba(53,240,224,' + (0.02 + 0.15 * t2) + ')';
      c.beginPath(); c.moveTo(0, yy); c.lineTo(ART_W, yy); c.stroke();
      gstep *= 1.3; yy += gstep;
    }
    /* vertical neon bleed from the skyline into the wet floor */
    c.globalAlpha = 0.10;
    for (var nb = 0; nb < 10; nb++) {
      var bx2 = Math.floor(R() * ART_W);
      var wid = 1 + Math.floor(R() * 2);
      c.fillStyle = R() > 0.5 ? '#35f0e0' : '#ff48c8';
      c.fillRect(bx2, fy, wid, 6 + Math.floor(R() * 10));
    }
    c.globalAlpha = 1;

    /* neon reflections on the wet floor */
    c.globalAlpha = 0.16;
    for (var r = 0; r < 16; r++) {
      var rx = Math.floor(R() * ART_W), rw = 2 + Math.floor(R() * 7);
      c.fillStyle = R() > 0.5 ? '#35f0e0' : '#ff48c8';
      c.fillRect(rx, fy + 2 + Math.floor(R() * 14), rw, 1);
    }
    c.globalAlpha = 1;

    /* near guard rail silhouette along the bottom edge */
    c.fillStyle = '#06040f';
    c.fillRect(0, artH - 9, ART_W, 9);
    for (var px2 = 6; px2 < ART_W; px2 += 26) {
      c.fillStyle = '#0b0820';
      c.fillRect(px2, artH - 13, 3, 13);
      c.fillStyle = 'rgba(53,240,224,.16)';
      c.fillRect(px2, artH - 13, 1, 1);
    }
    c.fillStyle = 'rgba(53,240,224,.22)';
    c.fillRect(0, artH - 10, ART_W, 1);

    /* foreground props: crate stack and a beacon post, near-black silhouettes */
    c.fillStyle = '#080516';
    c.fillRect(12, artH - 26, 24, 17);
    c.fillRect(10, artH - 20, 3, 11);
    c.fillStyle = '#100b26';
    c.fillRect(14, artH - 24, 10, 6);
    c.fillRect(25, artH - 22, 9, 5);
    c.fillRect(15, artH - 16, 18, 6);
    c.fillStyle = 'rgba(53,240,224,.45)';
    c.fillRect(16, artH - 18, 6, 1);
    c.fillStyle = 'rgba(255,72,200,.35)';
    c.fillRect(27, artH - 15, 5, 1);
    c.fillStyle = '#080516';
    c.fillRect(230, artH - 38, 4, 29);
    c.fillStyle = '#ff48c8';
    c.fillRect(229, artH - 42, 6, 4);
    c.fillStyle = 'rgba(255,72,200,.18)';
    c.fillRect(226, artH - 44, 12, 8);
  }

  /* --------------------------------------------------------------- fx */
  function burst(x, y, n, color, power, size) {
    for (var i = 0; i < n; i++) {
      parts.push({
        x: x, y: y,
        vx: rnd(-power, power), vy: rnd(-power * 1.15, -power * 0.15),
        g: 120, life: rnd(0.25, 0.62), max: 0.62,
        size: size || 2, color: color
      });
    }
  }
  function floatText(x, y, str, color, size) {
    texts.push({ x: x, y: y, t: 0, life: 0.85, str: str, color: color || '#fff', size: size || 7, vy: -22 });
  }
  function ring(x, y, color, maxR, dur) {
    fx.push({ kind: 'ring', x: x, y: y, t: 0, dur: dur || 0.45, r: maxR, color: color });
  }

  /* ---------------------------------------------------------- bubbles */
  var bubbleLayer = $('bubbles');
  var bubbleCount = {};
  function say(who, text, ms) {
    var ax = who === 'muse' ? MUSE_X : (who === 'center' ? 132 : OI_X);
    var ay;
    if (who === 'muse') ay = groundY - 44;
    else if (who === 'center') ay = artH * 0.26;
    else ay = groundY - 40;

    var key = who;
    bubbleCount[key] = (bubbleCount[key] || 0) + 1;
    var extra = (bubbleCount[key] - 1) * 24;

    var el = document.createElement('div');
    el.className = 'bubble' + (who === 'muse' ? ' muse' : (who === 'center' ? ' boss' : ''));
    el.textContent = text;
    if (who === 'center') el.style.fontSize = '11.5px';
    el.style.left = (cssW * (ax / ART_W)) + 'px';
    el.style.top = (cssH * (ay / artH) - extra) + 'px';
    bubbleLayer.appendChild(el);

    setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
      bubbleCount[key] = Math.max(0, (bubbleCount[key] || 1) - 1);
    }, ms || 1900);
  }

  /* ------------------------------------------------------------ toasts */
  var toastLayer = $('toasts');
  function toast(msg, warn) {
    var el = document.createElement('div');
    el.className = 'toast' + (warn ? ' warn' : '');
    el.textContent = msg;
    toastLayer.appendChild(el);
    while (toastLayer.children.length > 3) toastLayer.removeChild(toastLayer.firstChild);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 3400);
  }

  /* ------------------------------------------------------------ banner */
  var bannerEl = $('banner');
  var bannerTimer = null;
  function banner(text, sub, warn, ms) {
    bannerEl.innerHTML = text + (sub ? '<small>' + sub + '</small>' : '');
    bannerEl.className = 'show' + (warn ? ' warn' : '');
    if (bannerTimer) clearTimeout(bannerTimer);
    bannerTimer = setTimeout(function () { bannerEl.className = ''; }, ms || 1500);
  }

  /* -------------------------------------------------------------- waves */
  function waveHpScale(w) { return Math.pow(1.18, w - 1); }

  function spawnList(w) {
    var out = [];
    var count = Math.min(30, 6 + w * 2);
    var pool = ['bug'];
    if (w >= UNLOCK.spam) pool.push('spam');
    if (w >= UNLOCK.shark) pool.push('shark');
    if (w >= UNLOCK.lag) pool.push('lag');

    if (w % 10 === 0) {
      out.push('king');
      count = Math.max(6, Math.round(count * 0.6));
    }
    var weights = { bug: 42, spam: 24, shark: 22, lag: 12 };
    for (var i = 0; i < count; i++) {
      var avail = pool.reduce(function (s, k) { return s + weights[k]; }, 0);
      var r = Math.random() * avail, acc = 0, chosen = pool[0];
      for (var j = 0; j < pool.length; j++) {
        acc += weights[pool[j]];
        if (r <= acc) { chosen = pool[j]; break; }
      }
      out.push(chosen);
    }
    /* shuffle so the types mix instead of arriving in blocks */
    for (var k = out.length - 1; k > 1; k--) {
      var m = irnd(1, k);
      var tmp = out[k]; out[k] = out[m]; out[m] = tmp;
    }
    return out;
  }

  function startWave(w) {
    G.wave = w;
    G.phase = 'battle';
    G.phaseT = 0;
    G.waveT = 0;
    G.spawnQueue = spawnList(w);
    G.spawnT = 0.7;
    G.spawnGap = Math.max(0.32, 0.95 - w * 0.03);
    G.boss = null;

    /* first sighting of a new enemy type */
    for (var k in UNLOCK) {
      if (G.wave >= UNLOCK[k] && !G.seen[k]) {
        G.seen[k] = 1;
        toast('새 적 — ' + EDEF[k].name + ': ' + EDEF[k].desc, k === 'king');
        if (k === 'king') {
          AudioKit.sfx('boss');
          G.shake = 9;
        }
      }
    }
    /* the boss announcement owns the banner */
    if (w % 10 === 0) {
      banner('먹통대왕 강림', '웨이브 ' + w + ' · 벙커를 지켜라', true, 2000);
      AudioKit.sfx('boss');
      G.shake = 9;
    } else {
      banner('웨이브 ' + w, null, false, 1100);
      AudioKit.sfx('wave');
    }
  }

  function spawnEnemy(type) {
    var d = EDEF[type];
    var yOff = d.y + (Math.random() < 0.4 ? irnd(-3, 3) : 0);
    var e = {
      type: type, def: d,
      x: SPAWN_X + rnd(0, 18),
      yOff: yOff,
      hp: Math.round(d.hp * waveHpScale(G.wave)),
      maxHp: Math.round(d.hp * waveHpScale(G.wave)),
      speed: d.spd,
      slowT: 0,
      atkCd: rnd(0, 0.6),
      flash: 0,
      hurt: 0,
      bob: rnd(0, 6.28),
      dead: false,
      lunge: 0
    };
    if (d.boss) {
      e.x = SPAWN_X + 34;
      G.boss = e;
      G.shake = Math.max(G.shake, 6);
    }
    enemies.push(e);
  }

  function damageEnemy(e, dmg, color, crit) {
    if (e.dead) return;
    e.hp -= dmg;
    e.flash = 0.12;
    if (Math.random() < 0.7) burst(e.x + 4, groundY - e.def.h * 0.55 + e.yOff, 2, '#ffd9f4', 26, 2);
    floatText(e.x + rnd(-4, 4), groundY - e.def.h - 4 + e.yOff, Math.round(dmg), color || '#eafcff', crit ? 8 : 6);
    if (e.hp <= 0) killEnemy(e);
  }

  function killEnemy(e) {
    if (e.dead) return;
    e.dead = true;
    var gain = e.def.coins * coinMul();
    G.coins += gain;
    burst(e.x, groundY - 8 + e.yOff, e.def.boss ? 26 : 8, e.type === 'lag' ? '#00ff9c' : '#ff8a3d', e.def.boss ? 60 : 34, e.def.boss ? 3 : 2);
    if (e.def.boss) {
      G.shake = 12;
      G.boss = null;
      toast('먹통대왕 격파! +' + Math.round(gain) + ' 코인', false);
      AudioKit.sfx('die');
    }
    coins.push({ x: e.x, y: groundY - 12 + e.yOff, t: 0, v: gain });
    if (!e.def.boss) AudioKit.sfx('die');
    if (G.hitstop < 0.03) G.hitstop = 0.03;
  }

  /* -------------------------------------------------------------- combat */
  function frontEnemy(maxX) {
    var best = null, bx = -1e9;
    for (var i = 0; i < enemies.length; i++) {
      var e = enemies[i];
      if (e.dead) continue;
      if (e.x > bx && e.x <= maxX) { bx = e.x; best = e; }
    }
    return best;
  }

  function updateOi(dt) {
    var oi = G.oi;
    if (oi.hp <= 0) {
      oi.down -= dt;
      if (oi.down <= 0) {
        oi.hp = Math.ceil(oiMaxHp() * 0.6);
        oi.max = oiMaxHp();
        toast('오이 복귀!', false);
        burst(OI_X, groundY - 18, 12, '#8ce85a', 40, 2);
      }
      return;
    }
    oi.max = oiMaxHp();
    oi.hurtT = Math.max(0, oi.hurtT - dt);
    if (oi.hurtT <= 0 && oi.hp < oi.max) oi.hp = Math.min(oi.max, oi.hp + 2.5 * dt);

    oi.t -= dt;
    if (oi.t <= 0) {
      var target = frontEnemy(OI_X + 44);
      if (target) {
        oi.t = 1 / oiAspd();
        oi.atkAnim = 0.22;
        var dmg = oiDmg();
        damageEnemy(target, dmg, '#eafcff', false);
        /* cleave the pair behind the front one */
        var hits = 1;
        for (var i = 0; i < enemies.length && hits < 2; i++) {
          var e = enemies[i];
          if (e.dead || e === target) continue;
          if (Math.abs(e.x - target.x) < 22) {
            damageEnemy(e, dmg * 0.75, '#b8ff5c', false);
            hits++;
          }
        }
        AudioKit.sfx('slash');
        fx.push({ kind: 'slash', x: OI_X + 16, y: groundY - 22, t: 0, dur: 0.22 });
      } else if (oi.t < -0.5) {
        oi.t = 0;
      }
    }
    oi.atkAnim = Math.max(0, oi.atkAnim - dt);
  }

  function updateMuse(dt) {
    G.muse.t -= dt;
    if (G.muse.t <= 0) {
      var target = null, bx = -1e9;
      for (var i = 0; i < enemies.length; i++) {
        var e = enemies[i];
        if (!e.dead && e.x > bx) { bx = e.x; target = e; }
      }
      if (target) {
        G.muse.t = 1 / museAspd();
        G.muse.castAnim = 0.18;
        bullets.push({
          x: MUSE_X + 11, y: groundY - 26,
          tx: target, dmg: museDmg(), t: 0, life: 2.2,
          vx: 210, ty: groundY - (target.def.h * 0.55) + target.yOff
        });
        AudioKit.sfx('shoot');
      }
    }
    G.muse.castAnim = Math.max(0, G.muse.castAnim - dt);
  }

  function hitOi(dmg) {
    var oi = G.oi;
    if (oi.hp <= 0) return;
    /* the shield eats most of it: Oi is the tank, not a speed bump */
    oi.hp -= dmg * 0.5;
    oi.hurtT = 3.2;
    burst(OI_X + 8, groundY - 18, 4, '#ff3b5c', 22, 2);
    if (oi.hp <= 0) {
      oi.hp = 0;
      oi.down = 6;
      say('oi', '으윽… 잠깐만!', 1500);
      G.shake = Math.max(G.shake, 5);
      AudioKit.sfx('fail');
    }
  }

  function hitBunker(dmg) {
    G.bunker.hp -= dmg;
    G.shake = Math.max(G.shake, Math.min(6, 2 + dmg * 0.2));
    burst(60, groundY - 20, 3, '#ffcf4a', 24, 2);
    floatText(66, groundY - 46, '-' + Math.round(dmg), '#ff9aa8', 7);
    if (G.bunker.hp <= 0) {
      G.bunker.hp = 0;
      G.phase = 'fail';
      G.phaseT = 0;
      G.shake = 12;
      AudioKit.sfx('fail');
      banner('벙커 붕괴!', '웨이브 ' + G.wave + ' 재도전', true, 2200);
    }
  }

  function updateEnemies(dt) {
    var oiUp = G.oi.hp > 0;
    var i, e;

    /* 1) march in, then hold the line */
    for (i = 0; i < enemies.length; i++) {
      e = enemies[i];
      if (e.dead) continue;
      e.flash = Math.max(0, e.flash - dt);
      e.lunge = Math.max(0, e.lunge - dt * 4);
      if (e.slowT > 0) e.slowT -= dt;

      /* an enemy that already slipped past the front line keeps going for the bunker */
      var passed = e.x < HIT_FRONT - 2;
      var stopFront = (passed || !oiUp) ? BUNKER_FRONT : HIT_FRONT;
      /* queue behind the front three instead of stacking on one pixel */
      var q = Math.min(e.slotQ || 0, 8) * 5;
      e.stopX = stopFront + e.def.w / 2 + q;
      var spd = e.speed * (e.slowT > 0 ? 0.45 : 1);
      if (e.x > e.stopX) {
        e.x -= spd * dt;
        if (e.x < e.stopX) e.x = e.stopX;
        e.atk = false;
      } else {
        e.atk = true;
      }
    }

    /* 2) only the three closest hold the melee line — the rest queue behind */
    var line = [];
    for (i = 0; i < enemies.length; i++) {
      if (!enemies[i].dead && enemies[i].atk) line.push(enemies[i]);
    }
    line.sort(function (a, b) { return a.x - b.x; });
    for (i = 0; i < line.length; i++) { line[i].slot = i; line[i].slotQ = i; }
    for (i = 0; i < enemies.length; i++) if (!enemies[i].atk) enemies[i].slotQ = 0;

    /* 3) strike */
    for (i = 0; i < enemies.length; i++) {
      e = enemies[i];
      if (e.dead || !e.atk || e.slot > 2) continue;
      e.atkCd -= dt;
      if (e.atkCd <= 0) {
        e.atkCd = 1.0;
        e.lunge = 1;
        if (oiUp && !(e.x < HIT_FRONT - 2)) {
          hitOi(e.def.dmg);
        } else {
          hitBunker(e.def.dmg * e.def.mul);
        }
        burst(e.x - 6, groundY - 14 + e.yOff, 2, '#ff3b5c', 18, 2);
      }
    }
    enemies = enemies.filter(function (e) { return !e.dead; });
  }

  function updateBullets(dt) {
    for (var i = bullets.length - 1; i >= 0; i--) {
      var b = bullets[i];
      b.t += dt;
      if (b.tx && !b.tx.dead) { b.ty = groundY - (b.tx.def.h * 0.55) + b.tx.yOff; b.tx2 = b.tx.x; }
      var tx = (b.tx && !b.tx.dead) ? b.tx.x - 6 : (b.tx2 || ART_W);
      var dx = tx - b.x, dy = b.ty - b.y;
      var d = Math.sqrt(dx * dx + dy * dy) || 1;
      var step = b.vx * dt;
      b.x += dx / d * step;
      b.y += dy / d * step;
      if (b.tx && !b.tx.dead && d < 8) {
        damageEnemy(b.tx, b.dmg, '#9ffcf2', false);
        burst(b.x, b.y, 3, '#35f0e0', 24, 2);
        bullets.splice(i, 1);
        continue;
      }
      if (b.t > b.life || b.x > ART_W + 20) bullets.splice(i, 1);
    }
  }

  /* ------------------------------------------------------------- skills */
  function useSkill(i, manual) {
    var s = G.skills[i];
    if (s.cd > 0) { if (manual) AudioKit.sfx('deny'); return false; }
    var def = SKILL_DEF[i];
    s.cd = def.cd;

    if (i === 0) {
      /* 오이 절임 폭탄 */
      var bx = 176, by = groundY - 14, R = 46;
      var dmg = 24 + oiDmg() * 3.5;
      for (var k = 0; k < enemies.length; k++) {
        var e = enemies[k];
        if (e.dead) continue;
        if (Math.abs(e.x - bx) < R + e.def.w * 0.4) {
          damageEnemy(e, dmg, '#b8ff5c', true);
          if (!e.dead) e.slowT = 3.5;
        }
      }
      fx.push({ kind: 'bomb', x: bx, y: by, t: 0, dur: 0.6, r: R });
      burst(bx, by, 22, '#8ce85a', 70, 3);
      burst(bx, by, 10, '#e8ff9c', 50, 2);
      G.shake = Math.max(G.shake, 5);
      G.hitstop = 0.05;
      AudioKit.sfx('bomb');
    } else if (i === 1) {
      /* 뮤즈 프롬프트 빔 */
      var bdmg = 18 + museDmg() * 5;
      for (var j = 0; j < enemies.length; j++) {
        if (!enemies[j].dead) damageEnemy(enemies[j], bdmg, '#9ffcf2', true);
      }
      fx.push({ kind: 'beam', t: 0, dur: 0.55 });
      G.shake = Math.max(G.shake, 4);
      G.hitstop = 0.04;
      AudioKit.sfx('beam');
    } else {
      /* 건엽 방장 명령 */
      G.buffT = 5;
      fx.push({ kind: 'buff', x: OI_X, y: groundY, t: 0, dur: 1.0 });
      fx.push({ kind: 'buff', x: MUSE_X, y: groundY, t: 0, dur: 1.0 });
      AudioKit.sfx('buff');
      G.shake = Math.max(G.shake, 3);
      setTimeout(function () {
        if (G.oi.hp > 0) say('oi', '넵!!', 1400);
        say('muse', '넵!!', 1400);
      }, 320);
    }

    say(def.who, pickOne(def.say), 2000);
    var btn = document.querySelector('.skill[data-skill="' + i + '"]');
    if (btn) {
      btn.classList.remove('flash');
      void btn.offsetWidth;
      btn.classList.add('flash');
    }
    return true;
  }

  function updateSkills(dt) {
    for (var i = 0; i < G.skills.length; i++) {
      if (G.skills[i].cd > 0) G.skills[i].cd = Math.max(0, G.skills[i].cd - dt);
    }
    G.buffT = Math.max(0, G.buffT - dt);

    if (G.autoSkill && G.phase === 'battle') {
      var live = 0, front = 0;
      for (var j = 0; j < enemies.length; j++) {
        if (enemies[j].dead) continue;
        live++;
        if (enemies[j].x < 210) front++;
      }
      if (G.skills[1].cd <= 0 && live >= 2) useSkill(1, false);
      else if (G.skills[0].cd <= 0 && front >= 3) useSkill(0, false);
      else if (G.skills[2].cd <= 0 && (G.boss || live >= 5)) useSkill(2, false);
    }
  }

  /* ----------------------------------------------------------- upgrades */
  var UPG_LABEL = {
    oiAtk: '오이 공격', oiHp: '오이 체력', museAtk: '뮤즈 공격', museSpd: '뮤즈 공속',
    bunkerHp: '벙커 장갑', bunkerFix: '벙커 수리', coinGain: '코인 획득'
  };

  function costOf(key) {
    return key === 'bunkerFix' ? repairCost() : priceFor(G.lv[key]);
  }

  function canBuy(key) {
    if (key === 'bunkerFix') return G.bunker.hp < bunkerMax() - 0.5 && G.coins >= repairCost();
    return G.coins >= priceFor(G.lv[key]);
  }

  function buy(key) {
    if (key === 'bunkerFix') {
      var c = repairCost();
      if (G.bunker.hp >= bunkerMax() - 0.5) { AudioKit.sfx('deny'); return false; }
      if (G.coins < c) { deny(key); return false; }
      G.coins -= c;
      G.bunker.hp = Math.min(bunkerMax(), G.bunker.hp + bunkerMax() * 0.3);
      G.repairs++;
      AudioKit.sfx('upgrade');
      floatText(50, groundY - 56, '+수리', '#35f0e0', 7);
      burst(50, groundY - 30, 8, '#35f0e0', 30, 2);
      refreshUpgrades();
      return true;
    }
    var p = priceFor(G.lv[key]);
    if (G.coins < p) { deny(key); return false; }
    G.coins -= p;
    G.lv[key]++;
    if (key === 'oiHp') {
      G.oi.max = oiMaxHp();
      G.oi.hp = Math.min(oiMaxHp(), G.oi.hp + 20);
    }
    if (key === 'bunkerHp') {
      G.bunker.max = bunkerMax();
      G.bunker.hp = Math.min(bunkerMax(), G.bunker.hp + 20);
    }
    AudioKit.sfx('upgrade');
    var btn = document.querySelector('.up[data-up="' + key + '"]');
    if (btn) {
      btn.classList.add('pressed');
      setTimeout(function () { btn.classList.remove('pressed'); }, 90);
    }
    floatText(OI_X, groundY - 52, '강화!', '#ffcf4a', 7);
    refreshUpgrades();
    return true;
  }

  function deny(key) {
    AudioKit.sfx('deny');
    var btn = document.querySelector('.up[data-up="' + key + '"]');
    if (btn) {
      btn.classList.remove('deny');
      void btn.offsetWidth;
      btn.classList.add('deny');
    }
  }

  var lastAutoBuy = 0;
  function updateAutoBuy(dt) {
    if (!G.autoBuy) return;
    lastAutoBuy -= dt;
    if (lastAutoBuy > 0) return;
    lastAutoBuy = 0.45;
    var best = null, bestCost = 1e18;
    for (var i = 0; i < UPG_KEYS.length; i++) {
      var k = UPG_KEYS[i];
      var c = costOf(k);
      if (k === 'bunkerFix' && G.bunker.hp > bunkerMax() * 0.5) continue;
      if (c <= G.coins && c < bestCost) { bestCost = c; best = k; }
    }
    if (best) buy(best);
  }

  /* --------------------------------------------------------------- HUD */
  var elWave = $('waveNum'), elCoins = $('coins'), elBest = $('bestInfo');
  var elBunkerFill = $('bunkerFill'), elBunkerTxt = $('bunkerTxt');
  var elOiFill = $('oiFill'), elOiTxt = $('oiTxt');
  var elBossBar = $('bossbar'), elBossFill = $('bossFill');
  var elSound = $('btnSound'), elSpeed = $('btnSpeed');
  var uiAcc = 0, lastHud = '';

  function updateHUD(force) {
    var sig = [G.wave, Math.round(G.coins), G.best, Math.round(G.bunker.hp), Math.round(bunkerMax()),
      Math.round(G.oi.hp), Math.round(oiMaxHp()), G.boss ? Math.round(G.boss.hp) : -1, G.speed, G.muted].join('|');
    if (!force && sig === lastHud) return;
    lastHud = sig;

    elWave.textContent = G.wave;
    elCoins.textContent = fmt(G.coins);
    elBest.textContent = '최고 ' + G.best;
    var br = clamp(G.bunker.hp / bunkerMax(), 0, 1);
    elBunkerFill.style.transform = 'scaleX(' + br + ')';
    elBunkerTxt.textContent = '벙커 ' + Math.max(0, Math.round(G.bunker.hp)) + ' / ' + Math.round(bunkerMax());
    document.querySelector('.bar.bunker').classList.toggle('low', br < 0.34);
    var orr = clamp(G.oi.hp / oiMaxHp(), 0, 1);
    elOiFill.style.transform = 'scaleX(' + orr + ')';
    elOiTxt.textContent = G.oi.hp > 0
      ? '오이 ' + Math.max(0, Math.round(G.oi.hp)) + ' / ' + Math.round(oiMaxHp())
      : '오이 다운 — ' + Math.ceil(G.oi.down) + '초';

    if (G.boss) {
      elBossBar.classList.remove('hidden');
      elBossFill.style.transform = 'scaleX(' + clamp(G.boss.hp / G.boss.maxHp, 0, 1) + ')';
      elBossBar.querySelector('.boss-name').textContent = '먹통대왕 · ' + Math.max(0, Math.ceil(G.boss.hp));
    } else {
      elBossBar.classList.add('hidden');
    }
    elSound.classList.toggle('off', G.muted);
    elSound.textContent = G.muted ? '🔇' : '🔊';
    elSpeed.textContent = '×' + G.speed;
    elSpeed.classList.toggle('on', G.speed > 1);
    refreshUpgrades();
  }

  function refreshUpgrades() {
    var list = document.querySelectorAll('.up');
    for (var i = 0; i < list.length; i++) {
      var btn = list[i];
      var key = btn.getAttribute('data-up');
      var lvEl = btn.querySelector('.up-lv');
      var costEl = btn.querySelector('.up-cost');
      if (key === 'autoBuy' || key === 'autoSkill') {
        var on = key === 'autoBuy' ? G.autoBuy : G.autoSkill;
        btn.classList.toggle('on', on);
        lvEl.textContent = on ? '켜짐' : '꺼짐';
        continue;
      }
      if (key === 'bunkerFix') {
        lvEl.textContent = '30% 회복';
        costEl.textContent = '🪙 ' + fmt(repairCost());
        btn.classList.toggle('can', canBuy('bunkerFix'));
        continue;
      }
      lvEl.textContent = 'Lv.' + G.lv[key];
      costEl.textContent = '🪙 ' + fmt(priceFor(G.lv[key]));
      btn.classList.toggle('can', canBuy(key));
    }
  }

  function updateSkillButtons() {
    for (var i = 0; i < 3; i++) {
      var btn = document.querySelector('.skill[data-skill="' + i + '"]');
      if (!btn) continue;
      var s = G.skills[i];
      var layer = btn.querySelector('.sk-cd');
      if (s.cd > 0.05) {
        btn.classList.add('cooling');
        btn.classList.remove('ready');
        layer.style.setProperty('--p', String(1 - s.cd / SKILL_DEF[i].cd));
        layer.textContent = Math.ceil(s.cd);
      } else {
        btn.classList.remove('cooling');
        btn.classList.add('ready');
      }
    }
  }

  /* -------------------------------------------------------------- update */
  function update(dt) {
    G.t += dt;
    G.phaseT += dt;
    G.shake = Math.max(0, G.shake - dt * 26);

    if (G.phase === 'battle') {
      G.waveT += dt;
      if (G.spawnQueue.length) {
        G.spawnT -= dt;
        if (G.spawnT <= 0) {
          G.spawnT = G.spawnGap;
          spawnEnemy(G.spawnQueue.shift());
        }
      }
      updateOi(dt);
      updateMuse(dt);
      updateEnemies(dt);
      updateBullets(dt);
      updateSkills(dt);
      updateAutoBuy(dt);

      if (!G.spawnQueue.length && enemies.length === 0 && G.phase === 'battle') {
        G.phase = 'clear';
        G.phaseT = 0;
        if (G.wave >= G.best) G.best = G.wave;
        G.oi.hp = Math.min(oiMaxHp(), G.oi.hp + oiMaxHp() * 0.25);
        banner('웨이브 ' + G.wave + ' 돌파!', '다음 웨이브 준비', false, 1400);
        AudioKit.sfx('wave');
        save();
      }
    } else if (G.phase === 'clear') {
      updateOi(dt);
      updateBullets(dt);
      updateSkills(dt);
      if (G.phaseT > 1.7) startWave(G.wave + 1);
    } else if (G.phase === 'fail') {
      updateBullets(dt);
      if (G.phaseT > 2.6) {
        enemies.length = 0;
        bullets.length = 0;
        G.boss = null;
        G.bunker.hp = bunkerMax();
        G.oi.hp = oiMaxHp();
        G.oi.down = 0;
        startWave(G.wave);
      }
    }

    /* effects */
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i];
      p.life -= dt;
      if (p.life <= 0) { parts.splice(i, 1); continue; }
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy += p.g * dt;
    }
    for (var j = texts.length - 1; j >= 0; j--) {
      var tx = texts[j];
      tx.t += dt;
      if (tx.t >= tx.life) { texts.splice(j, 1); continue; }
      tx.y += tx.vy * dt;
      tx.vy *= 0.94;
    }
    for (var k = fx.length - 1; k >= 0; k--) {
      var f = fx[k];
      f.t += dt;
      if (f.t >= f.dur) fx.splice(k, 1);
    }
    for (var m = coins.length - 1; m >= 0; m--) {
      var c = coins[m];
      c.t += dt;
      if (c.t > 0.7) coins.splice(m, 1);
    }

    /* bunker damage smoke */
    if (G.bunker.hp / bunkerMax() < 0.45 && Math.random() < 0.25) {
      parts.push({
        x: rnd(20, 48), y: groundY - 26, vx: rnd(-4, 4), vy: rnd(-26, -12), g: -6,
        life: rnd(0.6, 1.2), max: 1.2, size: 2,
        color: G.bunker.hp / bunkerMax() < 0.2 ? '#ff8a3d' : '#61708f'
      });
    }

    uiAcc += dt;
    if (uiAcc > 0.08) { uiAcc = 0; updateSkillButtons(); updateHUD(false); }
  }

  /* -------------------------------------------------------------- render */
  function px(x, y, w, h, col) {
    ctx.fillStyle = col;
    ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
  }

  function drawSpr(name, cx, bottom, opt) {
    opt = opt || {};
    var s = SPR[name];
    if (!s) return;
    var x = Math.round(cx - s.w / 2), y = Math.round(bottom - s.h);
    ctx.globalAlpha = opt.alpha === undefined ? 1 : opt.alpha;
    ctx.drawImage(opt.flip ? s.fimg : s.img, x, y);
    if (opt.flash && opt.flash > 0) {
      ctx.globalAlpha = clamp(opt.flash, 0, 1) * 0.9;
      ctx.drawImage(opt.flip ? s.fwhite : s.white, x, y);
    }
    ctx.globalAlpha = 1;
  }

  function reflection(spr, cx, bottom, alpha) {
    var s = SPR[spr];
    if (!s) return;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(Math.round(cx - s.w / 2), bottom);
    ctx.scale(1, -1);
    ctx.drawImage(s.img, 0, -s.h);
    ctx.restore();
  }

  function shadow(cx, bottom, w) {
    ctx.globalAlpha = 0.34;
    px(cx - w * 0.5, bottom - 1, w, 2, '#02010a');
    ctx.globalAlpha = 0.18;
    px(cx - w * 0.28, bottom - 2, w * 0.56, 1, '#02010a');
    ctx.globalAlpha = 1;
  }

  function drawTextArt(str, ax, ay, sizeArt, color, weight, outline) {
    var x = ax * KX, y = ay * KY;
    var fs = Math.max(8, sizeArt * KX);
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.font = (weight || 900) + ' ' + Math.round(fs) + 'px "Pretendard","Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    if (outline !== false) {
      ctx.lineWidth = Math.max(2, fs * 0.24);
      ctx.strokeStyle = 'rgba(4,3,12,.85)';
      ctx.strokeText(str, x, y);
    }
    ctx.fillStyle = color;
    ctx.fillText(str, x, y);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    ctx.restore();
    return x;
  }

  function render(dt) {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, cv.width, cv.height);

    var shx = 0, shy = 0;
    if (G.shake > 0.15) {
      shx = (Math.random() * 2 - 1) * G.shake * 0.5;
      shy = (Math.random() * 2 - 1) * G.shake * 0.35;
    }
    ctx.setTransform(KX, 0, 0, KY, shx * KX, shy * KY);
    ctx.imageSmoothingEnabled = false;

    /* backdrop */
    ctx.drawImage(bgCanvas, 0, 0);
    /* drifting airship with a neon sign */
    var ax2 = ((G.t * 3.2) % (ART_W + 90)) - 45;
    var ay2 = Math.round(artH * 0.13 + Math.sin(G.t * 0.6) * 2);
    px(ax2, ay2, 18, 7, '#241a45');
    px(ax2 + 2, ay2 - 2, 14, 2, '#3a2a63');
    px(ax2 + 5, ay2 + 7, 8, 2, '#1d1840');
    px(ax2 + 18, ay2 + 2, 3, 3, '#35f0e0');
    px(ax2 + 4, ay2 + 2, 2, 2, 'rgba(53,240,224,.55)');
    if (Math.sin(G.t * 4) > 0) px(ax2 + 20, ay2 + 3, 1, 1, '#ff48c8');

    /* slow neon scan across the skyline */
    var scan = (G.t * 9) % (ART_W + 80) - 40;
    ctx.globalAlpha = 0.10;
    var g2 = ctx.createLinearGradient(scan, 0, scan + 40, 0);
    g2.addColorStop(0, 'rgba(53,240,224,0)');
    g2.addColorStop(0.5, 'rgba(53,240,224,.5)');
    g2.addColorStop(1, 'rgba(53,240,224,0)');
    ctx.fillStyle = g2;
    ctx.fillRect(scan, 0, 40, groundY);
    ctx.globalAlpha = 1;

    /* ---- bunker */
    var bhp = G.bunker.hp / bunkerMax();
    shadow(BUNKER_X + 32, groundY + 4, 62);
    reflection('bunker', BUNKER_X + 32, groundY + 2, 0.10);
    drawSpr('bunker', BUNKER_X + 32, groundY + 2);
    /* door glow pulse */
    ctx.globalAlpha = 0.10 + 0.08 * (0.5 + 0.5 * Math.sin(G.t * 3));
    px(BUNKER_X + 8, groundY - 36, 26, 20, '#ff48c8');
    ctx.globalAlpha = 1;
    /* turret muzzle light */
    px(BUNKER_X + 40, groundY - 62, 3, 2, '#35f0e0');

    /* ---- entities */
    var drawList = [];
    for (var i = 0; i < enemies.length; i++) drawList.push({ kind: 'e', e: enemies[i] });
    drawList.sort(function (a, b) { return (a.e ? a.e.yOff : 0) - (b.e ? b.e.yOff : 0); });

    /* muse + oi behind the closest enemies */
    drawMuse();
    drawOi();

    for (var d2 = 0; d2 < drawList.length; d2++) drawEnemy(drawList[d2].e);

    /* bullets */
    for (var b = 0; b < bullets.length; b++) {
      var bl = bullets[b];
      ctx.globalAlpha = 0.35;
      px(bl.x - 6, bl.y - 1, 6, 3, '#12b6c9');
      ctx.globalAlpha = 1;
      px(bl.x - 2, bl.y - 2, 4, 4, '#9ffcf2');
      px(bl.x - 1, bl.y - 1, 2, 2, '#ffffff');
    }

    /* fx */
    for (var fi = 0; fi < fx.length; fi++) drawFx(fx[fi]);

    /* particles */
    for (var p = 0; p < parts.length; p++) {
      var pt = parts[p];
      ctx.globalAlpha = clamp(pt.life / pt.max, 0, 1);
      px(pt.x, pt.y, pt.size, pt.size, pt.color);
    }
    ctx.globalAlpha = 1;

    /* coin pops */
    for (var c = 0; c < coins.length; c++) {
      var co = coins[c];
      var pr = co.t / 0.7;
      var cx2 = co.x + (18 - co.x) * pr * 0.55;
      var cy2 = co.y - Math.sin(pr * Math.PI) * 18 - pr * 26;
      ctx.globalAlpha = 1 - pr;
      px(cx2 - 2, cy2 - 2, 5, 5, '#ffcf4a');
      px(cx2 - 1, cy2 - 1, 3, 3, '#fff3b0');
      ctx.globalAlpha = 1;
    }

    /* floating numbers */
    for (var t2 = 0; t2 < texts.length; t2++) {
      var tx = texts[t2];
      var a = 1 - tx.t / tx.life;
      ctx.globalAlpha = clamp(a * 1.6, 0, 1);
      drawTextArt(tx.str, tx.x, tx.y, tx.size, tx.color, 900, true);
      ctx.globalAlpha = 1;
    }

    /* vinyl overlay: buff tint */
    if (G.buffT > 0) {
      ctx.globalAlpha = 0.06 + 0.03 * Math.sin(G.t * 14);
      px(0, 0, ART_W, artH, '#ffd447');
      ctx.globalAlpha = 1;
    }

    /* low bunker vignette */
    if (bhp < 0.3) {
      ctx.globalAlpha = (0.3 - bhp) * 0.5;
      px(0, 0, ART_W, 3, '#ff3b5c');
      px(0, artH - 3, ART_W, 3, '#ff3b5c');
      ctx.globalAlpha = 1;
    }
  }

  function drawMuse() {
    var bob = Math.round(Math.sin(G.t * 2.1) * 2);
    var y = groundY - 4;
    /* aura */
    ctx.globalAlpha = 0.16 + 0.06 * Math.sin(G.t * 3);
    px(MUSE_X - 10, y - 2, 20, 2, '#ff48c8');
    ctx.globalAlpha = 1;
    /* orb in hand */
    if (G.muse.castAnim > 0) {
      var s = 2 + Math.round(G.muse.castAnim * 30);
      px(MUSE_X + 10 - s, groundY - 24 - s, s * 2, s * 2, '#ff9ee6');
      px(MUSE_X + 10 - Math.round(s * 0.5), groundY - 24 - Math.round(s * 0.5), s, s, '#ffffff');
    } else {
      px(MUSE_X + 9, groundY - 25, 2, 2, '#ff9ee6');
    }
    drawSpr('muse', MUSE_X, y + bob, { alpha: 1 });
  }

  function drawOi() {
    var oi = G.oi;
    var alive = oi.hp > 0;
    var bob = alive ? Math.round(Math.sin(G.t * 3.1) * 0.8) : 0;
    var lunge = oi.atkAnim > 0 ? Math.round(Math.sin((0.22 - oi.atkAnim) / 0.22 * Math.PI) * 3) : 0;
    var cx = OI_X + lunge;
    shadow(cx, groundY, 22);
    if (!alive) {
      ctx.globalAlpha = 0.35;
      drawSpr('oi', cx, groundY, { alpha: 0.4 });
      ctx.globalAlpha = 1;
      drawTextArt(Math.ceil(oi.down) + '초', cx, groundY - 46, 7, '#ff9aa8', 900, true);
      return;
    }
    reflection('oi', cx, groundY + bob, 0.12);
    drawSpr('oi', cx, groundY + bob, { flash: oi.hurtT > 2.9 ? 0.55 : 0 });

    /* blade at the fist */
    var ang = oi.atkAnim > 0 ? (-0.9 + (1 - oi.atkAnim / 0.22) * 1.5) : -0.55;
    var hx = cx + 14, hy = groundY - 22;
    for (var i = 0; i < 9; i++) {
      var lx = hx + Math.cos(ang) * i * 1.5;
      var ly = hy + Math.sin(ang) * i * 1.5;
      px(lx, ly, 2, 2, i < 2 ? '#61708f' : (i < 6 ? '#35f0e0' : '#eafcff'));
    }
    /* buff aura */
    if (G.buffT > 0) {
      var r = 12 + Math.sin(G.t * 8) * 2;
      ctx.globalAlpha = 0.5;
      for (var a = 0; a < Math.PI * 2; a += 0.4) {
        px(cx + Math.cos(a) * r, groundY - 16 + Math.sin(a) * r * 1.3, 1, 1, '#ffd447');
      }
      ctx.globalAlpha = 1;
    }
  }

  function drawEnemy(e) {
    var bottom = groundY + e.yOff + (e.lunge > 0 ? -Math.round(e.lunge * 2) : 0);
    var bob = Math.round(Math.sin(G.t * (e.type === 'spam' ? 12 : 5) + e.bob) * (e.type === 'spam' ? 1.5 : 0.8));
    shadow(e.x, groundY + e.yOff + 1, e.def.w * 0.8);

    var flash = e.flash > 0 ? 0.65 : 0;
    drawSpr(e.type, e.x, bottom + bob, { flash: flash, alpha: 1 });

    /* slow frost */
    if (e.slowT > 0) {
      ctx.globalAlpha = 0.35;
      px(e.x - e.def.w * 0.4, bottom - e.def.h * 0.6, e.def.w * 0.8, 2, '#8ce85a');
      ctx.globalAlpha = 1;
    }
    /* hp pip for tough enemies */
    if (!e.def.boss && e.maxHp > 20) {
      var w = Math.min(24, e.def.w);
      var r = clamp(e.hp / e.maxHp, 0, 1);
      px(e.x - w / 2, bottom - e.def.h - 5, w, 2, '#2a1020');
      px(e.x - w / 2, bottom - e.def.h - 5, w * r, 2, '#ff5a7a');
    }
  }

  function drawFx(f) {
    var p = f.t / f.dur;
    if (f.kind === 'slash') {
      var a0 = -1.15, a1 = 0.62;
      var a = a0 + (a1 - a0) * p;
      for (var r = 20; r <= 30; r += 1.5) {
        for (var i = 0; i < 3; i++) {
          var ang = a - i * 0.11;
          var x = f.x + Math.cos(ang) * r;
          var y = f.y + Math.sin(ang) * r;
          ctx.globalAlpha = 1 - p;
          px(x, y, 2, 2, i === 0 ? '#ffffff' : (i === 1 ? '#35f0e0' : '#12b6c9'));
        }
      }
      ctx.globalAlpha = 1;
    } else if (f.kind === 'bomb') {
      var rr = f.r * p;
      ctx.globalAlpha = 1 - p;
      for (var a2 = 0; a2 < Math.PI * 2; a2 += 0.14) {
        px(f.x + Math.cos(a2) * rr, f.y + Math.sin(a2) * rr * 0.62, 2, 2, p < 0.4 ? '#e8ff9c' : '#8ce85a');
      }
      if (p < 0.5) {
        for (var a3 = 0; a3 < Math.PI * 2; a3 += 0.3) {
          px(f.x + Math.cos(a3) * rr * 0.55, f.y + Math.sin(a3) * rr * 0.4, 3, 3, '#8ce85a');
        }
      }
      ctx.globalAlpha = 1;
    } else if (f.kind === 'beam') {
      var y0 = groundY - 26;
      var alpha = p > 0.75 ? (1 - p) / 0.25 : 1;
      var thick = p < 0.12 ? 5 : (p < 0.3 ? 9 : 4);
      /* soft outer glow, then the hot core */
      ctx.globalAlpha = alpha * 0.22;
      px(MUSE_X + 8, y0 - thick, ART_W - MUSE_X, thick * 2, '#ff48c8');
      ctx.globalAlpha = alpha * 0.45;
      px(MUSE_X + 8, y0 - 3, ART_W - MUSE_X, 6, '#35f0e0');
      ctx.globalAlpha = alpha;
      px(MUSE_X + 8, y0 - 1, ART_W - MUSE_X, 2, '#eafcff');
      ctx.globalAlpha = alpha * 0.8;
      px(MUSE_X + 8, y0 - 4, ART_W - MUSE_X, 1, '#9ffcf2');
      px(MUSE_X + 8, y0 + 3, ART_W - MUSE_X, 1, '#9ffcf2');
      /* muzzle bloom */
      px(MUSE_X + 6, y0 - 4, 6, 8, '#eafcff');
      ctx.globalAlpha = 1;
    } else if (f.kind === 'buff') {
      ctx.globalAlpha = (1 - p) * 0.9;
      var r2 = 10 + p * 26;
      for (var a4 = 0; a4 < Math.PI * 2; a4 += 0.3) {
        px(f.x + Math.cos(a4) * r2, f.y - 18 + Math.sin(a4) * r2 * 1.1, 2, 2, '#ffd447');
      }
      ctx.globalAlpha = 1;
    }
  }

  /* ----------------------------------------------------------- save/load */
  var SAVE_KEY = 'oimb_save_v1';
  var offlineGain = 0;
  var skipSave = false;

  function serialize() {
    return {
      v: 1,
      coins: Math.round(G.coins),
      wave: G.wave,
      best: G.best,
      lv: G.lv,
      repairs: G.repairs,
      muted: G.muted,
      speed: G.speed,
      autoBuy: G.autoBuy,
      autoSkill: G.autoSkill,
      seen: G.seen,
      t: Date.now()
    };
  }

  function save() {
    if (skipSave) return;
    try {
      localStorage.setItem(SAVE_KEY, JSON.stringify(serialize()));
      G.lastSave = Date.now();
    } catch (e) { /* storage may be blocked */ }
  }

  function load() {
    var raw = null;
    try { raw = localStorage.getItem(SAVE_KEY); } catch (e) { raw = null; }
    if (!raw) return false;
    var d;
    try { d = JSON.parse(raw); } catch (e) { return false; }
    if (!d || d.v !== 1) return false;

    G.coins = d.coins || 0;
    G.wave = Math.max(1, d.wave || 1);
    G.best = Math.max(G.wave, d.best || 1);
    if (d.lv) for (var k in G.lv) if (typeof d.lv[k] === 'number') G.lv[k] = d.lv[k];
    G.repairs = d.repairs || 0;
    G.muted = !!d.muted;
    G.speed = d.speed === 2 ? 2 : 1;
    G.autoBuy = !!d.autoBuy;
    G.autoSkill = d.autoSkill === undefined ? true : !!d.autoSkill;
    G.seen = d.seen || {};
    G.bunker.max = bunkerMax();
    G.bunker.hp = bunkerMax();
    G.oi.max = oiMaxHp();
    G.oi.hp = oiMaxHp();

    /* offline reward: 최고 웨이브 × 2 코인/시간, 최대 8시간 */
    var elapsed = (Date.now() - (d.t || Date.now())) / 1000;
    if (elapsed > 120) {
      var hours = Math.min(elapsed / 3600, 8);
      var gain = Math.floor(hours * G.best * 2);
      if (gain >= 1) offlineGain = gain;
    }
    return true;
  }

  function showOfflineModal() {
    if (offlineGain <= 0) return false;
    paused = true;
    $('modalTitle').textContent = '자리를 비운 동안';
    $('modalBody').textContent = '오이가 벙커를 지키며 코인을 모았어요. (최고 웨이브 ' + G.best + ' 기준)';
    $('modalReward').textContent = '+' + fmt(offlineGain) + ' 🪙';
    $('modal').classList.remove('hidden');
    return true;
  }

  function closeModal() {
    $('modal').classList.add('hidden');
    paused = false;
    if (offlineGain > 0) {
      G.coins += offlineGain;
      coins.push({ x: 130, y: groundY - 60, t: 0, v: offlineGain });
      AudioKit.sfx('coin');
      offlineGain = 0;
      refreshUpgrades();
      updateHUD(true);
      save();
    }
  }

  /* -------------------------------------------------------------- input */
  function bindInput() {
    AudioKit.setMuted(G.muted);

    document.addEventListener('pointerdown', function () {
      AudioKit.start();
    }, { passive: true });

    elSound.addEventListener('click', function () {
      G.muted = !G.muted;
      AudioKit.setMuted(G.muted);
      AudioKit.sfx('click');
      updateHUD(true);
      save();
    });

    elSpeed.addEventListener('click', function () {
      G.speed = G.speed === 1 ? 2 : 1;
      AudioKit.sfx('click');
      updateHUD(true);
      save();
    });

    var sk = document.querySelectorAll('.skill');
    for (var i = 0; i < sk.length; i++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var idx = parseInt(btn.getAttribute('data-skill'), 10);
          if (!AudioKit.ctx) AudioKit.start();
          useSkill(idx, true);
        });
      })(sk[i]);
    }

    var ups = document.querySelectorAll('.up');
    for (var j = 0; j < ups.length; j++) {
      (function (btn) {
        var key = btn.getAttribute('data-up');
        var holdTimer = null, repeat = null;
        function tap() {
          if (key === 'autoBuy') {
            G.autoBuy = !G.autoBuy;
            AudioKit.sfx('click');
            updateHUD(true); save(); return;
          }
          if (key === 'autoSkill') {
            G.autoSkill = !G.autoSkill;
            AudioKit.sfx('click');
            updateHUD(true); save(); return;
          }
          buy(key);
          updateHUD(true);
        }
        btn.addEventListener('pointerdown', function (ev) {
          ev.preventDefault();
          if (!AudioKit.ctx) AudioKit.start();
          tap();
          btn.setPointerCapture && btn.setPointerCapture(ev.pointerId);
          holdTimer = setTimeout(function () {
            repeat = setInterval(function () {
              if (key === 'autoBuy' || key === 'autoSkill') { clearInterval(repeat); return; }
              tap();
            }, 95);
          }, 300);
        });
        function stopHold() {
          if (holdTimer) { clearTimeout(holdTimer); holdTimer = null; }
          if (repeat) { clearInterval(repeat); repeat = null; }
        }
        btn.addEventListener('pointerup', stopHold);
        btn.addEventListener('pointercancel', stopHold);
        btn.addEventListener('pointerleave', stopHold);
        btn.addEventListener('contextmenu', function (e) { e.preventDefault(); });
      })(ups[j]);
    }

    $('modalOk').addEventListener('click', function () {
      AudioKit.sfx('upgrade');
      closeModal();
    });

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) save();
    });
    window.addEventListener('pagehide', save);
    window.addEventListener('resize', function () { layout(); save(); });
    document.addEventListener('touchmove', function (e) { e.preventDefault(); }, { passive: false });
  }

  /* ---------------------------------------------------------------- boot */
  function boot() {
    layout();
    var hadSave = load();
    G.bunker.max = bunkerMax();
    if (G.bunker.hp > bunkerMax()) G.bunker.hp = bunkerMax();
    G.oi.max = oiMaxHp();
    if (G.oi.hp > oiMaxHp()) G.oi.hp = oiMaxHp();
    if (G.oi.hp <= 0) G.oi.hp = oiMaxHp();

    bindInput();
    updateHUD(true);
    refreshUpgrades();
    updateSkillButtons();
    if (!showOfflineModal()) {
      /* nothing to claim */
    }
    startWave(G.wave);
    if (!hadSave) {
      setTimeout(function () { toast('강화 버튼은 꾹 누르면 연속 강화', false); }, 1200);
      setTimeout(function () { toast('스킬은 자동으로도 나가고, 직접 눌러도 돼요', false); }, 4200);
    }

    var last = performance.now(), frames = 0, fpsT = 0;
    window.__fps = 60;
    function frame(ts) {
      requestAnimationFrame(frame);
      var dt = Math.min(0.05, Math.max(0, (ts - last) / 1000));
      last = ts;
      frames++; fpsT += dt;
      if (fpsT > 1) { window.__fps = Math.round(frames / fpsT); frames = 0; fpsT = 0; }

      var gdt = dt * G.speed;
      if (G.hitstop > 0) { G.hitstop -= dt; gdt = 0; }
      if (!paused) { update(gdt); }
      render(dt);

      if (Date.now() - G.lastSave > 4000) save();
    }
    requestAnimationFrame(frame);

    /* hooks for browser verification */
    window.__GAME = {
      state: function () {
        return {
          errs: window.__errs || [],
          coins: Math.round(G.coins),
          wave: G.wave,
          best: G.best,
          phase: G.phase,
          enemies: enemies.length,
          spawnLeft: G.spawnQueue.length,
          bunker: Math.round(G.bunker.hp),
          bunkerMax: Math.round(bunkerMax()),
          oi: Math.round(G.oi.hp),
          oiMax: Math.round(oiMaxHp()),
          lv: JSON.parse(JSON.stringify(G.lv)),
          skills: G.skills.map(function (s) { return Math.round(s.cd * 10) / 10; }),
          buff: Math.round(G.buffT * 10) / 10,
          fps: window.__fps,
          artH: artH, cssW: cssW, cssH: cssH,
          scrollW: document.documentElement.scrollWidth
        };
      },
      skill: function (i) { return useSkill(i, true); },
      buy: function (k) { return buy(k); },
      coins: function (n) { G.coins += n; updateHUD(true); },
      wave: function (n) { startWave(n); },
      killAll: function () { for (var i = 0; i < enemies.length; i++) killEnemy(enemies[i]); },
      save: save,
      /* QA: rewind the save clock and reload to exercise the offline reward */
      testOffline: function (hours) {
        skipSave = true;
        var d = serialize();
        d.t = Date.now() - (hours || 2) * 3600 * 1000;
        try { localStorage.setItem(SAVE_KEY, JSON.stringify(d)); } catch (e) {}
        location.reload();
      }
    };
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
