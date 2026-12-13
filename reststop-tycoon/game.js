/* =====================================================================
   시골 휴게소 힐링 타이쿤 — 10차 배치: 플레이어블 웹 프로토타입
   ─────────────────────────────────────────────────────────────────────
   · 10차(뮤즈 확정, 작업방 186): 버스 단체 말풍선·인원 배지 / 4시간대 배경
     지연 로딩(+다음 시간대 프리페치) / 초반 2~3분 밸런스 튜닝
   ─────────────────────────────────────────────────────────────────────
   · 8차 검증 결과를 그대로 씁니다.
     - manifest.json 의 px_per_m + ground_anchor_px 로 1타일 = 2.0 m 등각 캔버스 배치
     - 앵커 Y-sort (이 카메라에서 안쪽 깊이 ∝ 화면 y 내림차순) — far → near
     - 바닥은 road_tile_seamless.png / grass_tile_seamless.png 를 repeat
       (원근 구이 잔차 28.6 cm 회피, 재굽기 없음)
     - 밤 톤 = #5c94f5 multiply(α 1.0) + 같은 스프라이트 overlay(α .20)
       + 로드 시 1회 휘도 0.78↑ 발광 마스크를 런타임 생성해 밤에 덧그리기
       + 가로등 #ffb26b α.22 / R 3.2 m · 본관 처마 #ffb98a α.20 / R 3.0 m
         (세로 .62 압축, lighter 가산)
   · 수치는 assets/data/game_data.json 만 읽습니다 (밸런스는 그 파일 수정으로).
   ===================================================================== */
(() => {
'use strict';

// ──────────────────────────────────────────────────────────── 상수
const TILE_M = 2.0;
const YAW = -35, PITCH = -40;
const COS_Y = Math.cos(YAW * Math.PI / 180);        // 0.8192
const SIN_Y = Math.sin(-YAW * Math.PI / 180);       // 0.5736
const SIN_P = Math.sin(-PITCH * Math.PI / 180);     // 0.6428
const A = COS_Y, B = SIN_Y, C = -SIN_P * SIN_Y, D = SIN_P * COS_Y;
const DET = A * D - B * C;
const NIGHT_TINT = '#5c94f5';
const LAMP_COLOR = '#ffb26b', EAVE_COLOR = '#ffb98a';
const TEX_PPM = 256;            // seamless 512 px = 2.0 m
const PHASES = ['morning', 'day', 'sunset', 'night'];
const PHASE_KO = { morning: '아침', day: '낮', sunset: '노을', night: '밤' };
const NIGHT_MIX = { morning: 0, day: 0, sunset: 0, night: 1 };
const SPRITE_NAMES = ['reststop_main', 'reststop_main_lv2', 'snack_stall', 'car_sedan', 'car_suv',
  'car_bus', 'parking_tile', 'props_streetlamp', 'props_bench', 'restroom', 'storage', 'gazebo',
  'signpost', 'sign_parking', 'sign_sunset', 'tree_pine', 'tree_autumn',
  'npc_traveler', 'npc_driver', 'npc_hiker', 'npc_office'];
const DECAL_SPRITES = ['parking_tile'];
const MAX_SPRITE_PX = 512;      // 768 → 512 로 줄여 메모리/필레이트 절약 (표시 ≈ 250 CSS px @dpr2)

// ──────────────────────────────────────────────────────────── 유틸
const $ = (s) => document.querySelector(s);
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const lerp = (a, b, t) => a + (b - a) * t;
const rand = (a, b) => a + Math.random() * (b - a);
const randi = (a, b) => Math.floor(rand(a, b + 1));
const pick = (arr) => arr[(Math.random() * arr.length) | 0];
const smooth = (t) => t * t * (3 - 2 * t);
const won = (n) => Math.round(n).toLocaleString('ko-KR');
const hexRgb = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const rgba = (h, a) => { const [r, g, b] = hexRgb(h); return `rgba(${r},${g},${b},${a})`; };

// 가중 랜덤
function wpick(obj) {
  let sum = 0; for (const k in obj) sum += obj[k];
  let r = Math.random() * sum;
  for (const k in obj) { r -= obj[k]; if (r <= 0) return k; }
  return Object.keys(obj)[0];
}

// ──────────────────────────────────────────────────────────── 전역 상태
const G = {
  ready: false,
  t0: performance.now(),
  loadMs: 0,
  bytes: 0, bytesDecoded: 0, bytesFirst: 0, prefetched: new Set(), prefetching: null, prefetchMs: {},
  dpr: 1, W: 0, H: 0,
  ppm: 18, cx: 0, cy: 0, horizonY: 380,
  manifest: null, data: null,
  sprites: {},          // name -> {day:canvas, night:canvas, k, meta}
  bg: {},               // sky_*, mountains_*, road_* -> Image
  groundDay: null, groundNight: null, skyCanvas: {},
  // 게임 상태
  cash: 150000, rep: 0, day: 1, dayT: 0, clean: 100, cleaning: 0,
  phase: 'day', from: 'day', to: 'day', mix: 1, mixDur: 1.8,
  autoTime: true,
  placed: {},           // slotId -> {type, level, builtAt}
  slots: [],            // {id,type,x,z,w,d}
  vehicles: [], guests: [], coins: [], bubbles: [],
  mainLevel: 1,
  stallStock: 40,
  mode: 'play',         // 'play' | 'build'
  buildType: null,
  selected: null,
  spawnT: 4, runT: 0,
  happyCount: 0,
  fps: { last: 0, acc: 0, n: 0, avg: 0, cur: 0 },
  showGrid: false, badge: false,
  stats: null,          // 계측: 도착 대수·결제·단체 인원 (10차 밸런스 근거)
  introSeen: false, introCut: 0,
  lastTap: 0,
};

// ──────────────────────────────────────────────────────────── 레이아웃 (m 단위)
const L = {
  plot: { x0: -8.6, x1: 8.5, z0: -6.4, z1: 9.2 },
  road: { z0: 6.0, z1: 9.2, mid: 7.6 },
  bay: { z0: -0.2, z1: 4.8, cz: 2.3, xs: [-3.2, -1.2, 0.8, 2.8, 4.8], fee: 1000 },
  hall: { x: -2.6, z: -3.1 },
  stall: { x: -6.4, z: 2.2 },
  lamps: [{ x: -5.2, z: 0.1 }, { x: 4.0, z: -0.2 }],
  trees: [
    // 뒤편 숲 (지평선 아래 빈 잔디 채우기)
    { name: 'tree_pine', x: -8.4, z: -7.8 }, { name: 'tree_autumn', x: -5.0, z: -7.4 },
    { name: 'tree_pine', x: -1.6, z: -7.9 }, { name: 'tree_autumn', x: 2.2, z: -7.5 },
    { name: 'tree_pine', x: 5.6, z: -7.8 }, { name: 'tree_autumn', x: 8.6, z: -7.3 },
    // 좌우
    { name: 'tree_pine', x: -8.8, z: -4.2 }, { name: 'tree_pine', x: -8.7, z: 0.9 },
    { name: 'tree_autumn', x: 8.9, z: 3.4 }, { name: 'tree_pine', x: 8.8, z: 6.9 },
    // 앞쪽 잔디
    { name: 'tree_autumn', x: -6.0, z: 10.6 }, { name: 'tree_pine', x: 2.4, z: 11.2 },
    { name: 'tree_pine', x: 7.6, z: 10.4 }, { name: 'tree_autumn', x: -2.0, z: 11.0 },
  ],
};

// 건설 슬롯 — 빈 자리를 탭해 배치
const SLOTS = [
  { id: 'gazebo', type: 'gazebo', x: 6.4, z: -4.0, w: 4, d: 4 },
  { id: 'storage', type: 'storage', x: 6.4, z: -1.0, w: 4, d: 2 },
  { id: 'restroom', type: 'restroom', x: 6.9, z: 1.7, w: 2, d: 2 },
  { id: 'signpost', type: 'signpost', x: -7.6, z: -2.6, w: 2, d: 2 },
  { id: 'sign_parking', type: 'sign_parking', x: -7.4, z: 5.2, w: 2, d: 2 },
  { id: 'bench_b', type: 'bench', x: -5.4, z: 5.2, w: 2, d: 2 },
  { id: 'lamp_a', type: 'streetlamp', x: -2.0, z: 5.2, w: 2, d: 2 },
  { id: 'sign_sunset', type: 'sign_sunset', x: 2.0, z: 5.2, w: 4, d: 2 },
  { id: 'bench_a', type: 'bench', x: 5.2, z: 5.2, w: 2, d: 2 },
  { id: 'lamp_b', type: 'streetlamp', x: 7.3, z: 5.2, w: 2, d: 2 },
];

const BUILD = [
  { type: 'restroom', emoji: '🚻', name: '화장실', key: 'restroom' },
  { type: 'storage', emoji: '📦', name: '창고', key: 'storage' },
  { type: 'gazebo', emoji: '⛱️', name: '정자', key: 'gazebo' },
  { type: 'signpost', emoji: '🪧', name: '이정표', key: 'signpost', decor: true },
  { type: 'sign_parking', emoji: '🅿️', name: '주차표지', key: 'sign_parking', decor: true },
  { type: 'sign_sunset', emoji: '🌇', name: '노을안내판', key: 'sign_sunset', decor: true },
  { type: 'bench', emoji: '🪑', name: '벤치', key: 'bench' },
  { type: 'streetlamp', emoji: '💡', name: '가로등', key: 'streetlamp' },
];

// 밤 정도 (0 = 노을 그대로, 1 = 밤 톤)
function nightAmount() {
  const a = NIGHT_MIX[G.from] || 0, b = NIGHT_MIX[G.to] || 0;
  return lerp(a, b, smooth(clamp(G.mix, 0, 1)));
}

// ──────────────────────────────────────────────────────────── 프로젝션
function proj(x, z) {
  return { x: G.cx + G.ppm * (A * x + B * z), y: G.cy + G.ppm * (C * x + D * z) };
}
function depthOf(x, z) { return B * x - A * z; }           // 클수록 멀다
function unproj(sx, sy) {
  const u = (sx - G.cx) / G.ppm, v = (sy - G.cy) / G.ppm;
  return { x: (D * u - B * v) / DET, z: (-C * u + A * v) / DET };
}
function polyWorld(ctx, pts, fill, stroke, lw) {
  ctx.beginPath();
  pts.forEach((p, i) => { const s = proj(p[0], p[1]); i ? ctx.lineTo(s.x, s.y) : ctx.moveTo(s.x, s.y); });
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw || 1; ctx.stroke(); }
}

// ──────────────────────────────────────────────────────────── 캔버스
const cv = $('#scene');
const ctx = cv.getContext('2d', { alpha: false, desynchronized: true });

// ──────────────────────────────────────────────────────────── 로더
function loadImage(src) {
  return new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error('img ' + src));
    im.src = src;
  });
}
async function loadJSON(url) {
  const r = await fetch(url, { cache: 'force-cache' });
  if (!r.ok) throw new Error(url + ' ' + r.status);
  return r.json();
}

// ── 10차: 4시간대 배경 지연 로딩 ────────────────────────────────
// 시작 시간대 1세트만 첫 로딩에 받고, 끝난 뒤 '다음 시간대' 1세트를 유휴에 프리페치.
// 전환 때 미리 받아둔 세트로 바꾸므로 로딩 순간이 화면에 드러나지 않습니다.
const bgJobs = (p) => {
  const t = G.data && G.data.time_of_day && G.data.time_of_day[p];
  return t ? [['__bg_sky_' + p, t.sky], ['__bg_mountains_' + p, t.mountains], ['__bg_road_' + p, t.road]] : [];
};
const phaseLoaded = (p) => { const j = bgJobs(p); return j.length > 0 && j.every(([k]) => !!G.bg[k]); };
const nextPhaseOf = (p) => PHASES[(PHASES.indexOf(p) + 1) % PHASES.length];
const phaseLoads = {};
function ensurePhase(p) {
  if (!bgJobs(p).length) return Promise.resolve(false);
  if (phaseLoaded(p)) return Promise.resolve(true);
  if (phaseLoads[p]) return phaseLoads[p];
  phaseLoads[p] = (async () => {
    for (const [key, src] of bgJobs(p)) {
      if (G.bg[key]) continue;
      try { G.bg[key] = await loadImage(src); }
      catch (e) { console.warn('bg skip', src); }
    }
    return phaseLoaded(p);
  })();
  return phaseLoads[p];
}
function prefetchNext(p) {
  const n = nextPhaseOf(p || G.to);
  if (phaseLoaded(n)) { G.prefetched.add(n); return; }
  if (G.prefetching) return;
  G.prefetching = new Promise((resolve) => setTimeout(async () => {
    const t0 = performance.now();
    const ok = await ensurePhase(n);
    if (ok) {
      G.prefetched.add(n);
      G.prefetchMs[n] = Math.round(performance.now() - t0);
      if (G.ready && G.W > 0) G.skyCanvas[n] = composeSky(n);
    }
    G.prefetching = null;
    resolve();
  }, 600));
}

// ──────────────────────────────────────────────────────────── 밤 톤 (8차 레시피 런타임 베이크)
function tintCanvas(srcCanvas, { mask = false, clipY = 0 } = {}) {
  const w = srcCanvas.width, h = srcCanvas.height;
  const cv2 = document.createElement('canvas');
  cv2.width = w; cv2.height = h;
  const g = cv2.getContext('2d', { willReadFrequently: true });
  g.drawImage(srcCanvas, 0, 0);
  g.save();
  if (clipY > 0) { g.beginPath(); g.rect(0, clipY, w, h - clipY); g.clip(); }
  // 1) multiply #5c94f5
  g.globalCompositeOperation = 'multiply';
  g.fillStyle = NIGHT_TINT;
  g.fillRect(0, clipY, w, h - clipY);
  // 2) 같은 그림 overlay α .20 — 밝은 픽셀(창문·전구)만 비선형 복원
  g.globalCompositeOperation = 'overlay';
  g.globalAlpha = 0.20;
  g.drawImage(srcCanvas, 0, 0);
  g.globalAlpha = 1;
  g.restore();
  if (mask) {
    // 3) 휘도 0.78↑ 발광 마스크 — 로드 시 1회만 생성
    const sd = g.getImageData(0, 0, w, h);
    const m = g.getImageData(0, 0, w, h);
    const s = sd.data, d = m.data;
    for (let i = 0; i < s.length; i += 4) {
      if (s[i + 3] < 8) { d[i + 3] = 0; continue; }
      const lum = (0.2126 * s[i] + 0.7152 * s[i + 1] + 0.0722 * s[i + 2]) / 255;
      const k = clamp((lum - 0.70) / (0.86 - 0.70), 0, 1);
      d[i] = s[i]; d[i + 1] = s[i + 1]; d[i + 2] = s[i + 2];
      d[i + 3] = Math.round(255 * k * k);
    }
    const mc = document.createElement('canvas');
    mc.width = w; mc.height = h;
    mc.getContext('2d').putImageData(m, 0, 0);
    g.globalCompositeOperation = 'lighter';
    g.globalAlpha = 0.78;
    g.drawImage(mc, 0, 0);
    g.globalAlpha = 1;
    g.globalCompositeOperation = 'source-over';
  }
  // 원본 알파로 자르기 — 투명 여백에 틴트가 남지 않게
  g.globalCompositeOperation = 'destination-in';
  g.drawImage(srcCanvas, 0, 0);
  g.globalCompositeOperation = 'source-over';
  return cv2;
}

// ──────────────────────────────────────────────────────────── 스프라이트 준비
function prepSprites(manifest) {
  const out = {};
  for (const name of SPRITE_NAMES) {
    const meta = manifest.sprites[name];
    if (!meta) continue;
    const img = G.bg['__spr_' + name];
    if (!img) continue;
    const k = Math.min(1, MAX_SPRITE_PX / img.width);
    const w = Math.round(img.width * k), h = Math.round(img.height * k);
    const day = document.createElement('canvas');
    day.width = w; day.height = h;
    const g = day.getContext('2d');
    g.imageSmoothingQuality = 'high';
    g.drawImage(img, 0, 0, w, h);
    out[name] = { day, night: null, k, meta, w, h };
  }
  return out;
}
function bakeNightSprites() {
  for (const name in G.sprites) {
    const s = G.sprites[name];
    if (!s.night) s.night = tintCanvas(s.day, { mask: true });
  }
}

// ──────────────────────────────────────────────────────────── 지면
function buildGround() {
  const w = cv.width, h = cv.height;   // device px
  const gd = document.createElement('canvas'); gd.width = w; gd.height = h;
  const g = gd.getContext('2d');
  g.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);

  const groundTop = G.horizonY;
  // 풀 — seamless repeat (텍스처 공간을 등각 변환해 채움)
  const grass = G.bg['__tile_grass_tile'];
  if (grass) {
    g.save();
    g.beginPath(); g.rect(0, groundTop, G.W, G.H - groundTop); g.clip();
    const pat = g.createPattern(grass, 'repeat');
    const m = { a: G.ppm * A / TEX_PPM, b: G.ppm * C / TEX_PPM, c: G.ppm * B / TEX_PPM, d: G.ppm * D / TEX_PPM, e: G.cx, f: G.cy };
    g.setTransform(G.dpr * m.a, G.dpr * m.b, G.dpr * m.c, G.dpr * m.d, G.dpr * m.e, G.dpr * m.f);
    g.fillStyle = pat;
    g.fillRect(-70 * TEX_PPM, -30 * TEX_PPM, 140 * TEX_PPM, 70 * TEX_PPM);
    g.restore();
  }
  g.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);

  // 도로 — seamless repeat, z 밴드
  const road = G.bg['__tile_road_tile'];
  if (road) {
    g.save();
    g.beginPath(); g.rect(0, groundTop, G.W, G.H - groundTop); g.clip();
    const pat = g.createPattern(road, 'repeat');
    const m = { a: G.ppm * A / TEX_PPM, b: G.ppm * C / TEX_PPM, c: G.ppm * B / TEX_PPM, d: G.ppm * D / TEX_PPM, e: G.cx, f: G.cy };
    g.setTransform(G.dpr * m.a, G.dpr * m.b, G.dpr * m.c, G.dpr * m.d, G.dpr * m.e, G.dpr * m.f);
    g.fillStyle = pat;
    g.fillRect(-70 * TEX_PPM, L.road.z0 * TEX_PPM, 140 * TEX_PPM, (L.road.z1 - L.road.z0) * TEX_PPM);
    g.restore();
  }
  g.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);

  // 주차장 아스팔트 (베이 패드 데칼과 같은 톤)
  g.save();
  g.beginPath(); g.rect(0, groundTop, G.W, G.H - groundTop); g.clip();
  const bx0 = L.bay.xs[0] - 1.0, bx1 = L.bay.xs[L.bay.xs.length - 1] + 1.0;
  polyWorld(g, [[bx0, L.bay.z0 - 0.4], [bx1, L.bay.z0 - 0.4], [bx1, L.bay.z1 + 0.4], [bx0, L.bay.z1 + 0.4]], 'rgba(71,66,80,.95)');
  // 진입로 (도로 → 주차장)
  polyWorld(g, [[0.2, L.bay.z1 + 0.4], [3.0, L.bay.z1 + 0.4], [3.0, L.road.z0], [0.2, L.road.z0]], 'rgba(71,66,80,.95)');
  // 건물 앞 마당 (흙)
  polyWorld(g, [[-6.7, -0.4], [1.6, -0.4], [1.6, L.bay.z0 - 0.4], [-6.7, L.bay.z0 - 0.4]], 'rgba(150,126,96,.5)');
  // 주차장 → 본관·가판대 흙길
  polyWorld(g, [[-4.2, -0.2], [-1.0, -0.2], [-1.0, 0.6], [-4.2, 0.6]], 'rgba(150,126,96,.42)');
  g.restore();

  // 밤 지면
  G.groundDay = gd;
  G.groundNight = tintCanvas(gd, { clipY: Math.round(groundTop * G.dpr) });
  // 페이즈별 하늘 합성 캐시
  G.skyCanvas = {};
  for (const p of PHASES) if (phaseLoaded(p)) G.skyCanvas[p] = composeSky(p);
  // 비네트 캐시
  {
    const vc = document.createElement('canvas');
    vc.width = Math.round(G.W * G.dpr); vc.height = Math.round(G.H * G.dpr);
    const vg2 = vc.getContext('2d');
    vg2.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);
    const gr = vg2.createRadialGradient(G.W / 2, G.H * 0.55, G.H * 0.36, G.W / 2, G.H * 0.55, G.H * 0.8);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(10,6,16,.34)');
    vg2.fillStyle = gr; vg2.fillRect(0, 0, G.W, G.H);
    G.vignette = vc;
  }
  gd._top = groundTop;
}

// ──────────────────────────────────────────────────────────── 스프라이트 그리기
function drawSprite(name, x, z, opt = {}) {
  const s = G.sprites[name];
  if (!s) return;
  const sc = G.ppm / s.meta.px_per_m * s.k;
  const p = proj(x, z);
  const ax = s.meta.ground_anchor_px[0] * s.k * sc;
  const ay = s.meta.ground_anchor_px[1] * s.k * sc;
  const w = s.w * sc, h = s.h * sc;
  const px = p.x + (opt.dx || 0), py = p.y + (opt.dy || 0);
  const nm = G.nightAmt;   // 0 = 낮/노을, 1 = 밤
  const alpha = opt.alpha == null ? 1 : opt.alpha;
  const draw = (img, a) => {
    if (!img || a <= 0.004) return;
    ctx.globalAlpha = a * alpha;
    if (opt.flip) {
      ctx.save(); ctx.translate(px, py); ctx.scale(-1, 1);
      ctx.drawImage(img, -ax, -ay, w, h); ctx.restore();
    } else {
      ctx.drawImage(img, px - ax, py - ay, w, h);
    }
  };
  if (nm <= 0.004) draw(s.day, 1);
  else if (nm >= 0.996) draw(s.night, 1);
  else { draw(s.day, 1); draw(s.night, nm); }
  ctx.globalAlpha = 1;
  return { px, py, w, h, ax, ay };
}

// 가로등·처마 가산 풀 (8차 권장값)
function poolSprite(color, alpha) {
  const key = color + alpha;
  if (!G.poolCache) G.poolCache = {};
  if (G.poolCache[key]) return G.poolCache[key];
  const N = 128;
  const c = document.createElement('canvas'); c.width = N; c.height = N;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(N / 2, N / 2, 0, N / 2, N / 2, N / 2);
  gr.addColorStop(0, rgba(color, alpha));
  gr.addColorStop(0.42, rgba(color, alpha * 0.62));
  gr.addColorStop(0.75, rgba(color, alpha * 0.2));
  gr.addColorStop(1, rgba(color, 0));
  g.fillStyle = gr; g.fillRect(0, 0, N, N);
  G.poolCache[key] = c;
  return c;
}
function drawPool(x, z, rM, color, alpha, vertical) {
  const p = proj(x, z);
  const r = rM * G.ppm;
  const spr = poolSprite(color, alpha);
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.translate(p.x, p.y);
  ctx.scale(1, vertical || 0.62);
  ctx.drawImage(spr, -r, -r, r * 2, r * 2);
  ctx.restore();
}

// ──────────────────────────────────────────────────────────── 엔티티 수집
function collectEntities() {
  const list = [];
  // 본관 (레벨 1 / 2·3)
  if (G.placed.__hall) {
    list.push({ kind: 'facility', id: '__hall', type: 'reststop_main', name: G.mainLevel >= 2 ? 'reststop_main_lv2' : 'reststop_main', x: L.hall.x, z: L.hall.z });
  }
  // 가판대
  if (G.placed.__stall) list.push({ kind: 'facility', id: '__stall', type: 'snack_stall', name: 'snack_stall', x: L.stall.x, z: L.stall.z });
  // 나무
  for (const t of L.trees) list.push({ kind: 'decor', name: t.name, x: t.x, z: t.z });
  // 초기 가로등
  for (const l of L.lamps) list.push({ kind: 'lamp', name: 'props_streetlamp', x: l.x, z: l.z });
  // 건설된 슬롯
  for (const sl of G.slots) {
    const b = G.placed[sl.id];
    if (!b) continue;
    const n = b.type === 'bench' ? 'props_bench' : b.type === 'streetlamp' ? 'props_streetlamp' : b.type;
    list.push({ kind: b.type === 'streetlamp' ? 'lamp' : 'built', id: sl.id, type: b.type, name: n, x: sl.x, z: sl.z, slot: sl });
  }
  // 차량
  for (const v of G.vehicles) list.push({ kind: 'vehicle', name: v.sprite, x: v.x, z: v.z, flip: v.flip, v });
  // 손님
  for (const p of G.guests) list.push({ kind: 'guest', name: p.sprite, x: p.x, z: p.z, flip: p.flip, dy: p.bob, guest: p });
  list.sort((a, b) => depthOf(b.x, b.z) - depthOf(a.x, a.z));   // far → near
  return list;
}

// ──────────────────────────────────────────────────────────── 그리기
function composeSky(p) {
  const c = document.createElement('canvas');
  c.width = Math.round(G.W * G.dpr); c.height = Math.round(G.H * G.dpr);
  const g = c.getContext('2d');
  g.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);
  for (const kind of ['sky', 'mountains', 'road']) {
    const img = G.bg['__bg_' + kind + '_' + p];
    if (img) g.drawImage(img, G.skyX, G.skyY, G.skyW, G.skyH);
  }
  return c;
}
function drawSky() {
  const base = PHASES.includes(G.to) ? G.to : 'day';
  const a = G.skyCanvas[G.from] || G.skyCanvas.day || null;
  const b2 = G.skyCanvas[base] || null;
  if (!b2 || G.mix >= 0.999 || base === G.from) {
    const img = b2 || a;
    if (img) ctx.drawImage(img, 0, 0, G.W, G.H);
    return;
  }
  if (a) ctx.drawImage(a, 0, 0, G.W, G.H);
  ctx.globalAlpha = smooth(clamp(G.mix, 0, 1));
  ctx.drawImage(b2, 0, 0, G.W, G.H);
  ctx.globalAlpha = 1;
}

function drawGround() {
  const nm = G.nightAmt;
  if (nm <= 0.004 || !G.groundNight) {
    ctx.drawImage(G.groundDay, 0, 0, G.W, G.H);
  } else if (nm >= 0.996) {
    ctx.drawImage(G.groundNight, 0, 0, G.W, G.H);
  } else {
    ctx.drawImage(G.groundDay, 0, 0, G.W, G.H);
    ctx.globalAlpha = nm;
    ctx.drawImage(G.groundNight, 0, 0, G.W, G.H);
    ctx.globalAlpha = 1;
  }
}

// 주차 베이 데칼 (지면 위, 엔티티 아래)
function drawDecals() {
  for (const bx of L.bay.xs) drawSprite('parking_tile', bx, L.bay.cz, {});
}

function drawPools() {
  const nightAmt = G.nightAmt;
  if (nightAmt <= 0.02) return;
  ctx.globalAlpha = nightAmt;
  for (const l of L.lamps) drawPool(l.x, l.z, 3.2, LAMP_COLOR, 0.22, 0.62);
  for (const sl of G.slots) {
    if (G.placed[sl.id] && G.placed[sl.id].type === 'streetlamp') drawPool(sl.x, sl.z, 3.2, LAMP_COLOR, 0.22, 0.62);
  }
  if (G.placed.__hall) drawPool(L.hall.x, L.hall.z + 2.6, 3.0, EAVE_COLOR, 0.20, 0.62);
  ctx.globalAlpha = 1;
}

// 빈 슬롯 표시
function drawSlots(now) {
  if (G.mode !== 'build') return;
  const pulse = 0.5 + 0.5 * Math.sin(now / 260);
  for (const sl of G.slots) {
    if (G.placed[sl.id]) continue;
    const active = G.mode === 'build' && sl.type === G.buildType;
    const hw = sl.w / 2, hd = sl.d / 2;
    const pts = [[sl.x - hw, sl.z - hd], [sl.x + hw, sl.z - hd], [sl.x + hw, sl.z + hd], [sl.x - hw, sl.z + hd]];
    const a = active ? 0.30 + 0.22 * pulse : 0.03;
    polyWorld(ctx, pts, `rgba(255,214,150,${a * 0.55})`);
    // 점선 테두리
    ctx.save();
    ctx.setLineDash(active ? [6, 5] : [4, 6]);
    ctx.lineDashOffset = active ? -now / 60 : 0;
    polyWorld(ctx, pts, null, active ? `rgba(255,226,170,${0.65 + 0.3 * pulse})` : 'rgba(255,226,180,.26)', active ? 2 : 1);
    ctx.restore();
    if (active) {
      const c = proj(sl.x, sl.z);
      ctx.save();
      ctx.font = '800 18px -apple-system,system-ui,sans-serif';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillStyle = `rgba(255,236,200,${0.6 + 0.4 * pulse})`;
      ctx.fillText('+', c.x, c.y - 6);
      ctx.restore();
    }
  }
}

function roundRect(c, x, y, w, h, r) {
  c.beginPath();
  c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r);
  c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath();
}

// 접지 그림자 — 2.5D 스프라이트가 지면에 붙어 보이게
function drawShadows(ents) {
  ctx.save();
  for (const e of ents) {
    if (e.kind === 'guest' || e.kind === 'vehicle') continue;
    const s = G.sprites[e.name];
    if (!s) continue;
    const w = Math.max(1.4, s.meta.bbox_m[0]) * 0.55 * G.ppm;
    const d = Math.max(1.4, s.meta.bbox_m[2]) * 0.55 * G.ppm;
    const p = proj(e.x + 0.25, e.z + 0.15);
    ctx.globalAlpha = 0.22;
    ctx.fillStyle = '#1b1220';
    ctx.beginPath(); ctx.ellipse(p.x, p.y, w, d * 0.5 + 2, 0, 0, Math.PI * 2); ctx.fill();
  }
  ctx.globalAlpha = 1;
  ctx.restore();
}

function drawBubbles() {
  const f = '700 10px -apple-system,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
  const fBig = '800 11.5px -apple-system,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const placed = [];
  const sorted = G.bubbles.slice().sort((a, b) => (b.ttl - b.t) - (a.ttl - a.t));
  for (const b of sorted) {
    const p = proj(b.x, b.z);
    const y = p.y - b.up - (b.t * 6);
    const a = clamp(Math.min(b.t * 5, (b.ttl - b.t) * 4), 0, 1);
    if (a <= 0.01) continue;
    ctx.font = b.big ? fBig : f;
    const tw = ctx.measureText(b.text).width;
    const w = tw + (b.big ? 18 : 14), h = b.big ? 24 : 20;
    let x = p.x - w / 2, yy = y - h;
    // 겹치면 위로 밀어 올림
    for (let k = 0; k < 4; k++) {
      const hit = placed.some((r) => Math.abs((r.x + r.w / 2) - (x + w / 2)) < (r.w + w) / 2 && Math.abs(r.y - yy) < h + 3);
      if (!hit) break;
      yy -= h + 4;
    }
    placed.push({ x, y: yy, w });
    ctx.globalAlpha = a;
    const grp = b.mood === 'group';
    roundRect(ctx, x, yy, w, h, grp ? 12 : 8);
    ctx.fillStyle = grp ? 'rgba(74,47,14,.94)' : b.mood === 'bad' ? 'rgba(70,34,40,.92)' : 'rgba(26,20,32,.9)';
    ctx.fill();
    ctx.strokeStyle = grp ? 'rgba(255,198,94,.92)' : b.mood === 'bad' ? 'rgba(255,140,140,.5)' : 'rgba(255,214,170,.35)';
    ctx.lineWidth = grp ? 1.6 : 1; ctx.stroke();
    // 꼬리
    ctx.beginPath(); ctx.moveTo(p.x - 4, yy + h - 1); ctx.lineTo(p.x, yy + h + 5); ctx.lineTo(p.x + 4, yy + h - 1); ctx.closePath();
    ctx.fillStyle = grp ? 'rgba(74,47,14,.94)' : b.mood === 'bad' ? 'rgba(70,34,40,.92)' : 'rgba(26,20,32,.9)'; ctx.fill();
    ctx.fillStyle = grp ? '#ffe6b4' : b.mood === 'bad' ? '#ffc7c7' : '#ffeedb';
    ctx.fillText(b.text, p.x, yy + h / 2 + 0.5);
    ctx.globalAlpha = 1;
  }
}

// 10차: 주차한 버스 위 '단체 ×N' 배지 — 스프라이트는 4명이어도 인원은 그대로 보이게
function drawGroupBadges() {
  for (const v of G.vehicles) {
    if (!v.group || v.state !== 'parked') continue;
    const p = proj(v.x, v.z);
    const txt = `단체 ×${v.pax}`;
    ctx.font = '800 10.5px -apple-system,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
    const w = ctx.measureText(txt).width + 16, h = 19;
    const x = p.x - w / 2, y = p.y - 58;
    ctx.globalAlpha = 0.94;
    roundRect(ctx, x, y, w, h, 9.5);
    ctx.fillStyle = 'rgba(38,27,14,.9)'; ctx.fill();
    ctx.strokeStyle = 'rgba(255,198,94,.8)'; ctx.lineWidth = 1.2; ctx.stroke();
    ctx.fillStyle = '#ffd88f';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(txt, p.x, y + h / 2 + 0.5);
    ctx.globalAlpha = 1;
  }
}

function drawCoins() {
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (const c of G.coins) {
    const p = proj(c.x, c.z);
    const a = clamp(Math.min(c.t * 6, (c.ttl - c.t) * 2.5), 0, 1);
    if (a <= 0.01) continue;
    const y = p.y - 22 - c.t * 26;
    ctx.globalAlpha = a;
    ctx.font = '900 13px -apple-system,"Apple SD Gothic Neo",system-ui,sans-serif';
    ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(40,24,10,.7)';
    ctx.strokeText('+' + won(c.amount), p.x, y);
    ctx.fillStyle = c.tip ? '#ffe9a8' : '#ffd166';
    ctx.fillText('+' + won(c.amount), p.x, y);
    ctx.globalAlpha = 1;
  }
}

// 격자·앵커 디버그
function drawGrid() {
  ctx.save();
  ctx.strokeStyle = 'rgba(255,255,255,.18)';
  ctx.lineWidth = 1;
  for (let x = L.plot.x0; x <= L.plot.x1; x += TILE_M) {
    const a = proj(x, L.plot.z0), b = proj(x, L.plot.z1);
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
  }
  for (let z = L.plot.z0; z <= L.plot.z1; z += TILE_M) {
    const a = proj(L.plot.x0, z), b = proj(L.plot.x1, z);
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
  }
  ctx.fillStyle = '#ff5a5a';
  for (const e of collectEntities()) {
    const p = proj(e.x, e.z);
    ctx.fillRect(p.x - 2, p.y - 2, 4, 4);
  }
  ctx.restore();
}

// ──────────────────────────────────────────────────────────── 리사이즈·카메라
function layoutCamera() {
  const W = G.W, H = G.H;
  // 콘텐츠 바운딩 박스 (건물·도로·슬롯)
  let x0 = L.plot.x0, x1 = L.plot.x1, z0 = L.plot.z0, z1 = L.plot.z1;
  const pw = A * (x1 - x0) + B * (z1 - z0);   // 화면 폭(m)
  // 폭에 맞추되, 높이 여유도 고려
  const groundTop = H * 0.455;
  G.horizonY = groundTop;
  let ppm = (W * 1.02) / pw;
  // 세로: 지평선 ~ 하단 시트 위까지 다이아몬드가 들어오게
  const ph = -C * (x1 - x0) + D * (z1 - z0);  // 화면 높이(m) (C<0 이므로)
  const availH = (H * 0.90) - groundTop;
  ppm = Math.min(ppm, availH / ph * 1.06);
  G.ppm = clamp(ppm, 13, 26);
  // 중심: 콘텐츠 중심이 화면 중앙에 오게
  const cxm = (x0 + x1) / 2, czm = (z0 + z1) / 2;
  const sxc = G.ppm * (A * cxm + B * czm);
  G.cx = W / 2 - sxc;
  // 다이아몬드의 가장 위 모서리(x1,z0)를 지평선 + 6px 에 붙임
  const topOff = G.ppm * (C * x1 + D * z0);
  G.cy = groundTop + 6 - topOff;
  // 하늘 레이어: 폭 맞춤, 지평선을 groundTop 에
  const img = G.bg['__bg_sky_' + G.to] || PHASES.map((p) => G.bg['__bg_sky_' + p]).find(Boolean);
  if (img) {
    const sc = W / img.width;
    G.skyW = W; G.skyH = img.height * sc;
    G.skyX = 0;
    G.skyY = groundTop - (1150 / 1920) * G.skyH;
  }
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
  G.dpr = dpr;
  G.W = window.innerWidth; G.H = window.innerHeight;
  cv.width = Math.round(G.W * dpr);
  cv.height = Math.round(G.H * dpr);
  cv.style.width = G.W + 'px';
  cv.style.height = G.H + 'px';
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  layoutCamera();
  if (G.ready) { G.skyCanvas = {}; buildGround(); }
}

// ──────────────────────────────────────────────────────────── 게임 초기화
function initGame() {
  G.cash = G.data.economy.starting_cash;
  G.rep = G.data.economy.starting_reputation;
  G.stallStock = G.data.facilities.snack_stall.level_1.stock_per_day;
  G.slots = SLOTS.map((s) => ({ ...s }));
  G.placed = { __hall: { type: 'reststop_main', level: 1 }, __stall: { type: 'snack_stall', level: 1 } };
  G.mainLevel = 1;
  G.vehicles = []; G.guests = []; G.coins = []; G.bubbles = [];
  G.day = 1; G.dayT = 0; G.clean = 100; G.cleaning = 0; G.rep = 0;
  G.spawnT = 3.5; G.runT = 0; G.happyCount = 0;
  G.stats = { arrived: 0, byType: {}, served: 0, paid: 0, paidBy: {}, walkout: 0, groupPax: 0, maxParked: 0 };
  setPhase(G.data.time_of_day.default || 'day', true);
}

// ──────────────────────────────────────────────────────────── 시간대
function setPhase(p, instant, seek) {
  if (!G.data.time_of_day[p]) p = 'day';
  if (!phaseLoaded(p) && p !== G.from) {
    // 아직 안 받은 시간대 배경 — 받아서 준비되면 자동 전환 (끊김 없음)
    ensurePhase(p).then((ok) => {
      if (!ok) return;
      if (G.ready && G.W > 0 && !G.skyCanvas[p]) G.skyCanvas[p] = composeSky(p);
      applyPhase(p, instant, seek);
      prefetchNext(p);
    });
    return;
  }
  applyPhase(p, instant, seek);
}
function applyPhase(p, instant, seek) {
  if (seek !== false) {
    // 선택한 시간대의 구간으로 게임 시계를 옮겨 자동 흐름이 곧바로 되돌리지 않게
    const idx = PHASES.indexOf(p);
    if (idx >= 0) G.dayT = idx * (G.data.economy.day_length_sec / 4) + 0.5;
  }
  if (instant) {
    G.from = p; G.to = p; G.phase = p; G.mix = 1;
  } else if (p !== G.to) {
    G.from = G.to; G.to = p; G.phase = p; G.mix = 0; G.mixDur = 1.7;
  }
  updateTimeUI();
}
function updateTimeUI() {
  const d = G.data.time_of_day[G.to];
  $('#clock').textContent = d.clock;
  $('#phase').textContent = PHASE_KO[G.to];
  $('#mood').textContent = d.mood_text;
  document.querySelectorAll('#tod button').forEach((b) => b.classList.toggle('on', b.dataset.t === G.to));
}

// ──────────────────────────────────────────────────────────── 시설 헬퍼
function facilityLevel(type) {
  if (type === 'reststop_main') return G.mainLevel;
  const b = Object.values(G.placed).find((x) => x.type === type);
  return b ? b.level : 1;
}
function hasFacility(type) {
  return Object.values(G.placed).some((x) => x.type === type);
}
function upkeepPerDay() {
  let u = 0;
  const f = G.data.facilities;
  if (G.placed.__hall) u += f.main_hall.level_1.upkeep_per_day;
  if (G.placed.__stall) u += f.snack_stall.level_1.upkeep_per_day;
  if (hasFacility('gazebo')) u += f.gazebo.level_1.upkeep_per_day;
  if (hasFacility('restroom')) u += f.restroom.maintenance_cost_per_day;
  if (hasFacility('storage')) u += f.storage.maintenance_cost_per_day;
  return u;
}
function serveSec(facility) {
  const f = G.data.facilities;
  if (facility === 'reststop_main') {
    const lv = G.mainLevel;
    return lv >= 2 ? f.main_hall.level_2.serve_sec_per_customer : f.main_hall.level_1.serve_sec_per_customer;
  }
  if (facility === 'snack_stall') return f.snack_stall.level_1.serve_sec_per_customer;
  if (facility === 'gazebo') return 2.2;
  return 2.0;
}
// 1인 객단가 — 시설 메뉴 단가(본관·가판대), 정자는 per_guest_price
function perGuestPrice(facility) {
  const f = G.data.facilities;
  if (facility === 'reststop_main') {
    const l = f.main_hall.level_1;
    let p = rand(l.menu_price_min, l.menu_price_max);
    if (G.mainLevel >= 3) p *= 1.15;
    return p;
  }
  if (facility === 'snack_stall') {
    const l = f.snack_stall.level_1;
    return rand(l.menu_price_min, l.menu_price_max);
  }
  return (f.gazebo.level_1 && f.gazebo.level_1.per_guest_price) || 1800;
}

function buildCost(type) {
  const f = G.data.facilities, d = G.data.decor.signage;
  if (type === 'bench') return f.bench.level_1.build_cost;
  if (type === 'streetlamp') return f.streetlamp.level_1.build_cost;
  if (f[type] && f[type].build_cost) return f[type].build_cost;
  if (f[type] && f[type].level_1 && f[type].level_1.build_cost) return f[type].level_1.build_cost;
  if (d[type]) return d[type].build_cost;
  return 0;
}

// ──────────────────────────────────────────────────────────── 차량·손님
function spawnVehicle() {
  const vd = G.data.vehicles;
  // 10차: 첫 버스는 조금 뒤에 — 초반 루프가 단체 매출로 건너뛰지 않게
  const waitBus = G.runT < (G.data.economy.first_bus_delay_sec || 0);
  const pool = Object.fromEntries(Object.entries(vd).map(([k, v]) => [k, k === 'bus' && waitBus ? 0 : v.stop_weight]));
  const type = wpick(pool);
  const v = vd[type];
  const free = L.bay.xs.filter((bx) => !G.vehicles.some((o) => o.state === 'parked' && o.bayX === bx));
  const bayX = free.length && Math.random() < 0.92 ? pick(free) : null;
  const sprite = type === 'sedan' ? 'car_sedan' : type === 'suv' ? 'car_suv' : 'car_bus';
  // 10차: 단체 인원은 그대로 두고, 화면에 내리는 스프라이트만 최대 4명으로 압축.
  //       결제는 스프라이트 몫을 나눠 받아 합계가 단체 인원분 총액이 되게 합니다.
  const pax = randi(v.passengers_min, v.passengers_max);
  const cap = v.max_group_sprites || G.data.economy.max_group_sprites || 4;
  const spriteCount = Math.min(pax, cap);
  const veh = {
    type, sprite, vd: v,
    x: -14, z: L.road.mid,
    bayX, state: 'drive', t: 0,
    pax, spriteCount, group: pax > cap, spawned: 0,
    stay: rand(v.stay_sec_min, v.stay_sec_max),
    flip: false,
  };
  G.vehicles.push(veh);
  if (G.stats) { G.stats.arrived++; G.stats.byType[type] = (G.stats.byType[type] || 0) + 1; if (veh.group) G.stats.groupPax += pax; }
  return veh;
}

function spawnInterval() {
  const e = G.data.economy;
  const base = e.spawn_interval_sec || { min: 6.5, max: 11.5 };
  const quiet = e.spawn_interval_when_quiet_sec;
  const parked = G.vehicles.filter((v) => v.state === 'parked').length;
  const qBays = e.quiet_bays == null ? 2 : e.quiet_bays;
  if (quiet && parked < qBays) return rand(quiet.min, quiet.max);
  return rand(base.min, base.max);
}

function vehicleExit(v) {
  v.state = 'exit'; v.tx = 16; v.tz = L.road.mid;
}

function spawnGuest(v) {
  const npcPool = {};
  for (const [k, n] of Object.entries(G.data.npcs)) {
    if (!n || typeof n !== 'object' || !n.vehicle_affinity) continue;
    npcPool[k] = n.vehicle_affinity[v.type] || 0.01;
  }
  const npcKey = wpick(npcPool);
  const npc = G.data.npcs[npcKey];
  // 시설 선택 (지어진 것만)
  const weights = {};
  let any = false;
  for (const k in npc.facility_weights) {
    const built = k === 'reststop_main' ? G.placed.__hall : k === 'snack_stall' ? G.placed.__stall : hasFacility('gazebo');
    const w = built ? npc.facility_weights[k] : 0;
    if (w > 0) any = true;
    weights[k] = w;
  }
  if (!any) { weights.reststop_main = 1; }
  if (G.placed.__stall && G.stallStock <= 0) weights.snack_stall = 0;
  const fac = wpick(weights);
  const doorPts = {
    reststop_main: { x: L.hall.x + rand(-1.2, 1.2), z: L.hall.z + 3.2 },
    snack_stall: { x: L.stall.x + rand(-0.8, 0.8), z: L.stall.z + 2.3 },
    gazebo: { x: 5.6 + rand(-1, 1), z: -3.2 + 2.6 },
  };

  const g = {
    npc: npcKey, npcData: npc, sprite: 'npc_' + npcKey,
    x: v.x + rand(-0.4, 0.4), z: v.z + rand(0.2, 0.6),
    tx: doorPts[fac].x, tz: doorPts[fac].z,
    facility: fac, state: 'walk_in', t: 0, wait: 0,
    speed: npc.walk_speed_mps * 2.0,
    bubbleT: 0, bob: 0, flip: false,
    pay: 0, done: false, restroom: false,
    vehicle: v,
  };
  // 가판대 품절이면 불만
  if (fac === 'snack_stall' && G.placed.__stall && G.stallStock <= 0) {
    g.state = 'walk_out'; g.mood = 'bad';
  }
  G.guests.push(g);
  pushBubble(g, pick(npc.lines.enter), 'meh', 2.2);
  v.spawned++;
}

function groupArrival(v) {
  const pool = (G.data.bubbles && G.data.bubbles.group) || ['🚌 단체 {n}명 하차!'];
  const text = pick(pool).replace('{n}', v.pax);
  pushBubble(v, text, 'group', 3.6, { up: 56, big: true, keep: true });
}
function trimBubbles() {
  while (G.bubbles.length > 4) {
    const i = G.bubbles.findIndex((b) => !b.keep);
    if (i < 0) break;
    G.bubbles.splice(i, 1);
  }
}
function pushBubble(owner, text, mood, ttl, opt = {}) {
  if (!text) return;
  const big = !!opt.big;
  if (!big && text.length > 12) text = text.slice(0, 11) + '…';
  // 같은 주인 말풍선이 아직 떠 있으면 새로 띄우지 않음 (화면 정리)
  const own = G.bubbles.find((b) => b.owner === owner);
  if (own && own.text === text) return;
  if (own) G.bubbles.splice(G.bubbles.indexOf(own), 1);
  G.bubbles.push({ x: owner.x, z: owner.z, text, mood, t: 0, ttl: ttl || 1.7, up: opt.up || 34, owner, big, keep: !!opt.keep });
  trimBubbles();
}

function moveTo(g, tx, tz, dt) {
  const dx = tx - g.x, dz = tz - g.z;
  const dist = Math.hypot(dx, dz);
  if (dist < 0.05) return true;
  const step = Math.min(dist, g.speed * dt);
  g.x += (dx / dist) * step;
  g.z += (dz / dist) * step;
  if (Math.abs(dx) > 0.02) g.flip = (A * dx + B * dz) < 0;   // 화면 x 방향
  g.bob = Math.sin(performance.now() / 110 + g.x * 3) * 1.6;
  return dist - step < 0.05;
}

// ──────────────────────────────────────────────────────────── 업데이트
function update(dt, now) {
  // 시간대 크로스페이드
  if (G.mix < 1) {
    G.mix = Math.min(1, G.mix + dt / G.mixDur);
    if (G.mix >= 1) {
      G.from = G.to;
      const img = G.bg['__bg_sky_' + G.to];
      if (img) G.skyY = G.horizonY - (1150 / 1920) * G.skyH;
      prefetchNext(G.to);
    }
  }
  // 하루
  const dayLen = G.data.economy.day_length_sec;
  G.runT += dt;
  G.dayT += dt;
  if (G.dayT >= dayLen) {
    G.dayT -= dayLen;
    const up = upkeepPerDay();
    const paidUp = Math.min(up, Math.max(0, G.cash));
    G.cash -= paidUp;
    G.day++;
    G.stallStock = G.data.facilities.snack_stall.level_1.stock_per_day;
    toast(paidUp >= up ? `${G.day}일차 — 유지비 ${won(up)}원` : `${G.day}일차 — 현금이 모자라 유지비 ${won(paidUp)}원만 냈어요`);
    G.clean = Math.min(100, G.clean + 6);
  }
  if (G.autoTime && G.mix >= 1) {
    const idx = Math.min(3, Math.floor(G.dayT / (dayLen / 4) + 0.0001) % 4);
    const want = PHASES[idx];
    if (want !== G.to) setPhase(want, false);
  }
  // 청결도
  if (hasFacility('restroom')) {
    const f = G.data.facilities.restroom;
    G.clean = Math.max(0, G.clean - f.cleanliness_decay_per_hour * (dt / (dayLen / 24)));
    if (G.cleaning > 0) {
      G.cleaning -= dt;
      if (G.cleaning <= 0) { G.clean = 100; toast('화장실 청소 완료! 🚻'); }
    }
  }
  // 스폰 (10차: 간격·상한을 game_data 에서, 앞쪽이 비면 조금 더 자주)
  G.spawnT -= dt;
  if (G.spawnT <= 0) {
    const e = G.data.economy;
    if (G.vehicles.length < (e.max_vehicles || 7)) spawnVehicle();
    G.spawnT = spawnInterval();
  }
  // 차량
  for (const v of G.vehicles) {
    v.t += dt;
    if (v.state === 'drive') {
      if (v.bayX == null) {
        v.x += 3.2 * dt * 2;
        v.flip = false;
        if (v.x > 16) v.dead = true;
      } else {
        // 도로로 베이 x 까지 → 베이로 진입
        if (Math.abs(v.x - v.bayX) > 0.12 && v.z === L.road.mid) {
          v.x += Math.sign(v.bayX - v.x) * Math.min(3.4 * 2 * dt, Math.abs(v.bayX - v.x));
          v.flip = false;
        } else if (v.z > L.bay.cz) {
          v.z -= 2.2 * dt * 2;
        } else {
          v.z = L.bay.cz; v.state = 'parked'; v.t = 0;
          if (G.stats) { const pk = G.vehicles.filter((o) => o.state === 'parked').length + 1; G.stats.maxParked = Math.max(G.stats.maxParked || 0, pk); }
          // 주차비
          G.cash += L.bay.fee;
          G.coins.push({ x: v.x, z: v.z, amount: L.bay.fee, t: 0, ttl: 1.4 });
          // 10차: 버스는 도착할 때만 '단체' 말풍선 (스프라이트는 4명 압축)
          if (v.group) groupArrival(v);
        }
      }
    } else if (v.state === 'parked') {
      // 손님 내리기
      const st = G.guests.filter((g) => g.vehicle === v).length;
      if (v.spawned < v.spriteCount && v.t > 0.7 + v.spawned * 0.75 && st < 3) spawnGuest(v);
      const left = G.guests.some((g) => g.vehicle === v);
      if ((v.spawned >= v.spriteCount && !left && v.t > 3) || v.t > v.stay + 12) {
        v.state = 'pull_out'; v.t = 0;
      }
    } else if (v.state === 'pull_out') {
      if (v.z < L.road.mid) v.z = Math.min(L.road.mid, v.z + 2.2 * dt * 2);
      else { v.state = 'exit'; }
    } else if (v.state === 'exit') {
      v.x += 3.6 * 2 * dt;
      v.flip = false;
      if (v.x > 16) v.dead = true;
    }
  }
  G.vehicles = G.vehicles.filter((v) => !v.dead);

  // 손님
  for (const g of G.guests) {
    g.t += dt;
    if (g.state === 'walk_in') {
      // 목적지 근처 도착 시 시설 앞에 줄 서기
      if (moveTo(g, g.tx, g.tz, dt)) {
        g.state = 'serving';
        g.t = 0;
        const q = G.guests.filter((o) => o.facility === g.facility && o.state === 'serving').length;
        g.wait = serveSec(g.facility) + q * 0.9;
        if (g.facility === 'reststop_main' && G.mainLevel >= 2) g.wait -= 0.5;
        pushBubble(g, pick(g.npcData.lines.order) || pick(G.data.bubbles.order), 'ok', 2.0);
        if (g.facility === 'snack_stall') { /* 재고는 결제 시 소모 */ }
      }
    } else if (g.state === 'serving') {
      if (g.t > g.wait) {
        // 결제 (10차): 1인 객단가(시설 메뉴 단가) × 손님 배수 × 이 스프라이트가 대표하는 인원(heads).
        // 버스는 4명만 내려도 heads(인원/4)가 붙어 합계가 '단체 인원분' 그대로가 됩니다.
        const heads = Math.max(1, g.vehicle.pax) / Math.max(1, g.vehicle.spriteCount);
        if (g.facility === 'snack_stall') {
          if (G.stallStock <= 0) { g.state = 'walk_out'; g.mood = 'bad'; pushBubble(g, '품절이래요…', 'bad', 2.2); continue; }
          G.stallStock = Math.max(0, G.stallStock - 1);
        }
        let pay = perGuestPrice(g.facility) * g.npcData.spend_multiplier * heads;
        const tip = pay * (G.data.economy.tip_rate_base + G.rep * G.data.economy.tip_rate_per_reputation
          + (g.npcData.tip_bonus || 0) + (hasFacility('gazebo') ? G.data.facilities.gazebo.level_1.tip_bonus : 0));
        pay = Math.round(pay + tip);
        G.cash += pay;
        if (G.stats) { G.stats.served++; G.stats.paid += pay; G.stats.paidBy[g.vehicle.type] = (G.stats.paidBy[g.vehicle.type] || 0) + pay; }
        G.coins.push({ x: g.x, z: g.z, amount: pay, t: 0, ttl: 1.6, tip: tip > pay * 0.08 });
        pushBubble(g, pick(g.npcData.lines.happy) || pick(G.data.bubbles.happy), 'ok', 2.2);
        // 평판
        G.happyCount++;
        if (G.happyCount % 3 === 0) G.rep = Math.min(G.data.economy.reputation_max, G.rep + G.data.economy.happy_review_reputation);
        // 화장실 들르기
        if (hasFacility('restroom') && Math.random() < 0.35) {
          g.state = 'to_rest'; g.tx = 6.6 + rand(-0.6, 0.6); g.tz = 3.4 + 1.6;
        } else {
          g.state = 'walk_out'; g.tx = g.vehicle.x; g.tz = g.vehicle.z + 0.4;
        }
        g.done = true;
      }
    } else if (g.state === 'to_rest') {
      if (moveTo(g, g.tx, g.tz, dt)) {
        g.state = 'rest'; g.t = 0;
        const f = G.data.facilities.restroom;
        g.restOk = G.clean >= f.complaint_threshold;
        if (g.restOk) { G.clean = Math.max(0, G.clean - 2.5); pushBubble(g, '깨끗하네요 👍', 'ok', 1.8); }
        else {
          pushBubble(g, '으윽… 화장실이…', 'bad', 2.2);
          G.rep = Math.max(0, G.rep + G.data.economy.unhappy_walkout_reputation);
        }
      }
    } else if (g.state === 'rest') {
      if (g.t > 1.6) { g.state = 'walk_out'; g.tx = g.vehicle.x; g.tz = g.vehicle.z + 0.4; }
    } else if (g.state === 'walk_out') {
      if (moveTo(g, g.tx, g.tz, dt) || g.t > 22) { g.dead = true; }
      if (g.mood === 'bad' && !g.penal) {
        g.penal = true;
        if (G.stats) G.stats.walkout++;
        G.rep = Math.max(0, G.rep + G.data.economy.unhappy_walkout_reputation);
        pushBubble(g, pick(G.data.bubbles.walkout), 'bad', 2.2);
      }
    }
  }
  G.guests = G.guests.filter((g) => !g.dead);

  // 말풍선·코인 수명
  for (const b of G.bubbles) { b.t += dt; if (b.owner && !b.owner.dead) { b.x = b.owner.x; b.z = b.owner.z; } }
  G.bubbles = G.bubbles.filter((b) => b.t < b.ttl);
  for (const c of G.coins) { c.t += dt; }
  G.coins = G.coins.filter((c) => c.t < c.ttl);

  // HUD
  $('#cash').textContent = won(G.cash);
  $('#rep').textContent = Math.round(G.rep) + '%';
  if (hasFacility('restroom')) {
    $('#clean-chip').classList.remove('hide');
    $('#cleanv').textContent = G.cleaning > 0 ? '청소중' : Math.round(G.clean);
    const bar = $('#cleanbar s');
    bar.style.width = Math.round(G.clean) + '%';
    bar.style.background = G.clean > 60 ? '#7ee0a8' : G.clean > 35 ? '#ffd166' : '#ff8a7a';
  } else {
    $('#clean-chip').classList.add('hide');
  }
  $('#daynum').textContent = G.day + '일차';
}

// ──────────────────────────────────────────────────────────── 렌더 루프
let lastT = 0, fpsAcc = 0, fpsN = 0, fpsT = 0;
function frame(now) {
  const dt = Math.min(0.05, (now - lastT) / 1000 || 0.016);
  lastT = now;
  if (G.ready) {
    try {
    update(dt, now);
    G.nightAmt = nightAmount();
    // FPS
    fpsAcc += dt; fpsN++;
    if (fpsAcc > 0.5) { G.fps.cur = fpsN / fpsAcc; G.fps.avg = G.fps.avg ? lerp(G.fps.avg, G.fps.cur, 0.3) : G.fps.cur; fpsAcc = 0; fpsN = 0; updateBadge(); }

    // ── 그리기
    drawSky();
    drawGround();
    drawDecals();
    drawPools();
    drawSlots(now);
    if (G.mode === 'build' && G.buildType) {
      // 배치 미리보기 하이라이트는 drawSlots 에서
    }
    const ents = collectEntities();
    drawShadows(ents);
    for (const e of ents) {
      if (e.kind === 'guest') drawSprite(e.name, e.x, e.z, { flip: e.flip, dy: -e.guest.bob });
      else if (e.kind === 'vehicle') drawSprite(e.name, e.x, e.z, { flip: e.flip });
      else drawSprite(e.name, e.x, e.z, {});
    }
    if (G.showGrid) drawGrid();
    drawGroupBadges();
    drawBubbles();
    drawCoins();
    // 비네트 (1회 구운 캔버스)
    if (G.vignette) ctx.drawImage(G.vignette, 0, 0, G.W, G.H);
    } catch (err) {
      if (!G.errOnce) { G.errOnce = true; console.error('[frame]', err); }
    }
  }
  requestAnimationFrame(frame);
}

function updateBadge() {
  const el = $('#perf-badge');
  if (!G.badge) { el.classList.add('hide'); return; }
  el.classList.remove('hide');
  el.textContent = `${Math.round(G.fps.cur)} fps  ${G.dpr.toFixed(1)}x\n` +
    `load ${G.loadMs | 0}ms ${((G.bytesFirst || G.bytes) / 1024).toFixed(0)}KB\n` +
    `ppm ${G.ppm.toFixed(1)}  ${G.W}×${G.H}`;
}

// ──────────────────────────────────────────────────────────── 입력
function canvasPoint(ev) {
  const r = cv.getBoundingClientRect();
  const t = ev.changedTouches ? ev.changedTouches[0] : ev;
  return { x: t.clientX - r.left, y: t.clientY - r.top };
}

let downPt = null;
cv.addEventListener('pointerdown', (e) => { downPt = canvasPoint(e); }, { passive: true });
cv.addEventListener('pointerup', (e) => {
  if (!downPt) return;
  const p = canvasPoint(e);
  const moved = Math.hypot(p.x - downPt.x, p.y - downPt.y);
  downPt = null;
  if (moved > 12) return;
  onTap(p.x, p.y);
}, { passive: true });

function screenBox(e) {
  const s = G.sprites[e.name];
  if (!s) return null;
  const sc = G.ppm / s.meta.px_per_m * s.k;
  const p = proj(e.x, e.z);
  const ax = s.meta.ground_anchor_px[0] * s.k * sc, ay = s.meta.ground_anchor_px[1] * s.k * sc;
  return { x0: p.x - ax, y0: p.y - ay, x1: p.x - ax + s.w * sc, y1: p.y - ay + s.h * sc, px: p.x, py: p.y };
}

function onTap(sx, sy) {
  if (G.mode === 'build' && G.buildType) {
    // 슬롯 히트
    let best = null, bd = 1e9;
    for (const sl of G.slots) {
      if (G.placed[sl.id] || sl.type !== G.buildType) continue;
      const c = proj(sl.x, sl.z);
      const d = Math.hypot(c.x - sx, c.y - sy);
      if (d < bd) { bd = d; best = sl; }
    }
    if (best && bd < 90) { placeAt(best); return; }
    cancelBuild(); toast('빈 자리를 다시 탭해주세요');
    return;
  }
  // 시설 선택
  const ents = collectEntities().filter((e) => e.kind === 'facility' || e.kind === 'built' || e.kind === 'lamp');
  let hit = null;
  for (const e of ents) {
    const b = screenBox(e);
    if (!b) continue;
    if (sx >= b.x0 && sx <= b.x1 && sy >= b.y0 && sy <= b.y1) {
      if (!hit || depthOf(e.x, e.z) < depthOf(hit.x, hit.z)) hit = e;
    }
  }
  if (hit) selectEntity(hit);
  else selectNone();
}

// ──────────────────────────────────────────────────────────── UI: 건설
function buildChips() {
  const box = $('#chips');
  box.innerHTML = '';
  for (const b of BUILD) {
    const cost = buildCost(b.type);
    const left = G.slots.filter((s) => s.type === b.type && !G.placed[s.id]).length;
    const el = document.createElement('button');
    el.className = 'chip-card' + (left === 0 ? ' owned' : (G.cash < cost ? ' dim' : ''));
    el.dataset.type = b.type;
    el.innerHTML = `<span class="em">${b.emoji}</span><span class="nm">${b.name}</span><span class="ct">${left === 0 ? '완공' : won(cost)}</span>`;
    el.addEventListener('click', () => {
      if (left === 0) { toast(`${b.name}은(는) 이미 다 지었어요`); return; }
      if (G.cash < cost) { toast(`돈이 부족해요 (${won(cost)}원 필요)`); return; }
      startBuild(b.type);
    });
    box.appendChild(el);
  }
}
function refreshChips() {
  document.querySelectorAll('.chip-card').forEach((el) => {
    const t = el.dataset.type;
    const cost = buildCost(t);
    const left = G.slots.filter((s) => s.type === t && !G.placed[s.id]).length;
    el.classList.toggle('owned', left === 0);
    el.classList.toggle('dim', left > 0 && G.cash < cost);
    el.classList.toggle('on', G.mode === 'build' && G.buildType === t);
    const ct = el.querySelector('.ct');
    if (ct) ct.textContent = left === 0 ? '완공' : won(cost);
  });
}
function startBuild(type) {
  G.mode = 'build'; G.buildType = type;
  const b = BUILD.find((x) => x.type === type);
  $('#build-hint').textContent = `${b.name} — 빛나는 빈 자리를 탭!`;
  $('#tap-hint').classList.remove('hide');
  refreshChips();
  selectNone();
}
function cancelBuild() {
  G.mode = 'play'; G.buildType = null;
  $('#build-hint').textContent = '빈 자리를 골라 시설을 지어보세요';
  $('#tap-hint').classList.add('hide');
  refreshChips();
}
function placeAt(slot) {
  const cost = buildCost(slot.type);
  if (G.cash < cost) { toast('돈이 부족해요'); cancelBuild(); return; }
  G.cash -= cost;
  G.placed[slot.id] = { type: slot.type, level: 1, builtAt: performance.now() };
  const b = BUILD.find((x) => x.type === slot.type);
  toast(`${b.name} 완공! (${won(cost)}원)`);
  G.coins.push({ x: slot.x, z: slot.z, amount: -cost, t: 0, ttl: 1.4 });
  if (slot.type === 'restroom') G.clean = 100;
  cancelBuild();
  buildChips();
  refreshChips();
  // 건설 디테일: 슬롯 근처 먼지
}

// ──────────────────────────────────────────────────────────── UI: 정보 카드
function selectEntity(e) {
  G.selected = e;
  const $b = $('#pane-build'), $i = $('#pane-info');
  $b.classList.add('hide'); $i.classList.remove('hide');
  const f = G.data.facilities, d = G.data.decor.signage;
  let title = '', body = '', actions = '';
  if (e.id === '__hall') {
    const lv = G.mainLevel;
    const l = lv >= 2 ? f.main_hall.level_2 : f.main_hall.level_1;
    title = lv >= 2 ? '휴게소 본관 Lv.2' : '휴게소 본관 Lv.1';
    body = `<div class="info-line"><span>좌석</span><b>${l.seats}석</b></div>
      <div class="info-line"><span>응대 시간</span><b>${l.serve_sec_per_customer}초</b></div>
      <div class="info-line"><span>메뉴 단가</span><b>${won(f.main_hall.level_1.menu_price_min)}~${won(f.main_hall.level_1.menu_price_max)}원</b></div>
      <div class="info-line"><span>일 유지비</span><b>${won(f.main_hall.level_1.upkeep_per_day)}원</b></div>`;
    if (lv < 3) {
      const up = f.main_hall.upgrades[lv - 1];
      actions = `<button class="primary-btn" id="btn-up">${up.level}레벨 업그레이드 · ${won(up.cost)}원</button>`;
    } else actions = `<button class="ghost-btn">최고 레벨</button>`;
  } else if (e.type === 'restroom') {
    title = '화장실';
    body = `<div class="info-line"><span>청결도</span><b>${Math.round(G.clean)}%</b></div>
      <div class="info-line"><span>불만 기준</span><b>${f.restroom.complaint_threshold}%</b></div>
      <div class="info-line"><span>만족 보너스</span><b>+${Math.round(f.restroom.satisfaction_bonus * 100)}%</b></div>
      <div class="info-desc">청소는 게임 시간 ${f.restroom.cleaning_time_min}분(= ${((f.restroom.cleaning_time_min / 60) * (G.data.economy.day_length_sec / 24)).toFixed(1)}초)</div>`;
    actions = `<button class="primary-btn" id="btn-clean">${G.cleaning > 0 ? '청소 중…' : '청소하기'}</button>`;
  } else if (e.type === 'snack_stall') {
    title = '간식 가판대';
    body = `<div class="info-line"><span>남은 재고</span><b>${G.stallStock} / ${f.snack_stall.level_1.stock_per_day}</b></div>
      <div class="info-line"><span>응대 시간</span><b>${f.snack_stall.level_1.serve_sec_per_customer}초</b></div>
      <div class="info-line"><span>메뉴 단가</span><b>${won(f.snack_stall.level_1.menu_price_min)}~${won(f.snack_stall.level_1.menu_price_max)}원</b></div>`;
  } else {
    const meta = f[e.type] || d[e.type] || {};
    title = meta.display_name || e.type;
    if (e.type === 'gazebo') {
      body = `<div class="info-line"><span>기분 보너스</span><b>+${Math.round(f.gazebo.level_1.mood_bonus * 100)}%</b></div>
        <div class="info-line"><span>체류 시간</span><b>+${f.gazebo.level_1.stay_sec_bonus}초</b></div>
        <div class="info-line"><span>팁 보너스</span><b>+${Math.round(f.gazebo.level_1.tip_bonus * 100)}%</b></div>`;
    } else if (e.type === 'storage') {
      body = `<div class="info-line"><span>보관량</span><b>${f.storage.storage_capacity}</b></div>
        <div class="info-line"><span>재고 손실 감소</span><b>${f.storage.spoilage_reduction_pct}%</b></div>
        <div class="info-line"><span>보충 속도</span><b>+${f.storage.restock_speed_bonus_pct}%</b></div>`;
    } else if (e.type === 'streetlamp') {
      body = `<div class="info-line"><span>저녁 정차 확률</span><b>+${Math.round(f.streetlamp.level_1.evening_traffic_bonus * 100)}%</b></div>
        <div class="info-desc">노을·밤에 가로등 아래 빛 웅덩이가 생깁니다.</div>`;
    } else if (e.type === 'bench') {
      body = `<div class="info-line"><span>기분 보너스</span><b>+${Math.round(f.bench.level_1.mood_bonus * 100)}%</b></div>`;
    } else {
      body = `<div class="info-desc">${meta.note || ''}</div>`;
    }
  }
  $('#info-title').textContent = title;
  $('#info-body').innerHTML = body;
  $('#info-actions').innerHTML = actions;
  const up = $('#btn-up');
  if (up) {
    const next = f.main_hall.upgrades[G.mainLevel - 1];
    up.addEventListener('click', () => {
      if (G.cash < next.cost) { toast(`돈이 부족해요 (${won(next.cost)}원)`); return; }
      G.cash -= next.cost;
      G.mainLevel = next.level;
      toast(`본관 ${next.level}레벨! ${G.mainLevel === 2 ? '외관이 2층으로 바뀌었어요' : '메뉴 단가 +15%'}`);
      selectEntity(G.selected);
    });
  }
  const cl = $('#btn-clean');
  if (cl) cl.addEventListener('click', () => {
    if (G.cleaning > 0) return;
    const sec = (f.restroom.cleaning_time_min / 60) * (G.data.economy.day_length_sec / 24);
    G.cleaning = sec;
    toast('청소 시작! 🧹');
    selectEntity(G.selected);
  });
}
function selectNone() {
  G.selected = null;
  $('#pane-info').classList.add('hide');
  $('#pane-build').classList.remove('hide');
  refreshChips();
}

// ──────────────────────────────────────────────────────────── 토스트
let toastTimer = 0;
function toast(msg) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 1900);
}

// ──────────────────────────────────────────────────────────── 인트로
function showIntro() {
  const intro = G.data.intro;
  G.introCut = 0;
  $('#intro').classList.remove('hide');
  $('#intro').classList.add('show');
  renderCut();
}
function renderCut() {
  const intro = G.data.intro;
  const cut = intro.cuts[G.introCut];
  $('#intro-cut-no').textContent = `${G.introCut + 1} / ${intro.cuts.length}`;
  $('#intro-title').textContent = cut.title;
  $('#intro-panel').textContent = cut.panel;
  const arts = ['🚚', '🚌', '🍲', '🌇'];
  const figs = ['🧑‍🍳', '🧑‍🍳', '🐈', '🧑‍🍳'];
  $('#intro-art').innerHTML =
    `<div class="sun"></div><div class="hill"></div>
     <div class="fig a">${figs[G.introCut]}</div><div class="fig b">${arts[G.introCut]}</div>`;
  $('#intro-lines').innerHTML = cut.lines.map((l) =>
    `<div class="intro-line"><span class="who">${l.speaker}</span><span class="txt">${l.text}</span></div>`).join('');
  $('#intro-next').textContent = G.introCut >= intro.cuts.length - 1 ? '장사 시작 🎉' : '다음 ▶';
}
function closeIntro() {
  $('#intro').classList.remove('show');
  $('#intro').classList.add('hide');
  G.introSeen = true;
  try { localStorage.setItem('rst_intro_seen', '1'); } catch (e) {}
  if (!G.tutorialDone) { G.tutorialDone = true; setTimeout(() => toast('빈 자리를 골라 시설을 지어보세요 👇'), 900); }
}

// ──────────────────────────────────────────────────────────── 실측 패널
function fillPerf() {
  const t = $('#perf-table');
  const nav = performance.getEntriesByType('navigation')[0];
  const res = performance.getEntriesByType('resource');
  let tx = 0, dec = 0, n = 0;
  for (const r of res) { tx += r.transferSize || 0; dec += r.decodedBodySize || 0; n++; }
  const now = tx + (nav ? nav.transferSize || 0 : 0);
  G.bytes = now;
  G.bytesDecoded = dec;
  if (!G.bytesFirst) G.bytesFirst = now;
  const bgN = PHASES.filter(phaseLoaded).length;
  const pre = [...G.prefetched].map((p) => PHASE_KO[p]).join('·') || '대기';
  const rows = [
    ['첫 로딩 전송량', `${(G.bytesFirst / 1024).toFixed(1)} KB`],
    ['현재 누적', `${(now / 1024).toFixed(1)} KB`],
    ['리소스 요청', `${n}건`],
    ['배경 시간대', `${bgN}/4 · 프리페치 ${pre}`],
    ['로드 완료', `${Math.round(G.loadMs)} ms`],
    ['FPS 현재/평균', `${Math.round(G.fps.cur)} / ${Math.round(G.fps.avg)}`],
    ['DPR', `${G.dpr}`],
    ['캔버스', `${cv.width}×${cv.height}`],
    ['스프라이트', `${Object.keys(G.sprites).length}종`],
    ['타일 스케일', `1타일 = ${TILE_M} m · ${G.ppm.toFixed(1)} px/m`],
    ['위치', `${G.W}×${G.H} CSS px`],
  ];
  t.innerHTML = rows.map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join('');
}

// ──────────────────────────────────────────────────────────── 부트
async function boot() {
  try {
    G.data = await loadJSON('assets/data/game_data.json');
    G.manifest = await loadJSON('assets/web_sprites/manifest.json');
  } catch (e) {
    $('#load-tip').textContent = '데이터 로드 실패: ' + e.message;
    return;
  }
  // 이미지 목록
  const jobs = [];
  const man = G.manifest;
  for (const name of SPRITE_NAMES) {
    const m = man.sprites[name];
    if (!m) continue;
    jobs.push(['__spr_' + name, m.file]);
  }
  for (const k of ['road_tile', 'grass_tile']) {
    if (man.seamless_tiles[k]) jobs.push(['__tile_' + k, man.seamless_tiles[k].file]);
  }
  // 10차: 시작 시간대 배경 1세트만 (나머지는 프리페치·요청 시 로드)
  const startPhase = G.data.time_of_day[G.data.time_of_day.default] ? G.data.time_of_day.default : 'day';
  for (const [key, src] of bgJobs(startPhase)) jobs.push([key, src]);
  let done = 0;
  const total = jobs.length;
  const queue = jobs.slice();
  const worker = async () => {
    while (queue.length) {
      const [key, src] = queue.shift();
      try {
        G.bg[key] = await loadImage(src);
      } catch (e) { console.warn('skip', src); }
      done++;
      const pct = Math.round((done / total) * 70);
      $('#load-bar').style.width = pct + '%';
      $('#load-pct').textContent = pct + '%';
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
  $('#load-pct').textContent = '75%'; $('#load-bar').style.width = '75%';

  // 스프라이트 캐시 + 밤 톤
  G.sprites = prepSprites(man);
  $('#load-bar').style.width = '82%';
  await new Promise((r) => setTimeout(r, 16));
  bakeNightSprites();
  $('#load-pct').textContent = '92%'; $('#load-bar').style.width = '92%';

  // 레이아웃·지면
  G.ready = false;
  resize();
  buildGround();
  initGame();
  buildChips();
  selectNone();
  fillPerf();
  G.loadMs = performance.now() - G.t0;
  G.bytes = (performance.getEntriesByType('resource') || []).reduce((a, r) => a + (r.transferSize || 0), 0);
  G.bytesFirst = G.bytes;      // 첫 로딩 전송량 스냅샷 (프리페치 전)
  $('#load-bar').style.width = '100%'; $('#load-pct').textContent = '100%';
  G.ready = true;
  // 첫 화면이 뜬 뒤 다음 시간대 1세트만 유휴에 미리 받기
  setTimeout(() => prefetchNext(G.to), 1400);

  // 인트로
  let seen = false;
  try { seen = localStorage.getItem('rst_intro_seen') === '1'; } catch (e) {}
  setTimeout(() => {
    $('#loading').classList.remove('show');
    if (seen) closeIntro(); else showIntro();
    fillPerf();
    if (new URLSearchParams(location.search).get('debug') === '1') { G.badge = true; $('#opt-badge').checked = true; updateBadge(); }
  }, 180);

  // 실측 API (검증용)
  window.__rst = {
    perf: () => ({
      loadMs: Math.round(G.loadMs), transferKB: +((G.bytesFirst || G.bytes) / 1024).toFixed(1),
      transferNowKB: +(G.bytes / 1024).toFixed(1),
      fps: +G.fps.cur.toFixed(1), fpsAvg: +G.fps.avg.toFixed(1),
      dpr: G.dpr, canvas: [cv.width, cv.height], css: [G.W, G.H],
      sprites: Object.keys(G.sprites).length, ppm: +G.ppm.toFixed(2),
      bgPhases: PHASES.filter(phaseLoaded).length,
      bgLoaded: PHASES.filter(phaseLoaded),
      prefetched: [...G.prefetched],
      prefetchMs: { ...G.prefetchMs },
      stats: G.stats ? { ...G.stats, byType: { ...G.stats.byType } } : null,
    }),
    phaseReady: (p) => phaseLoaded(p),
    bubbles: () => G.bubbles.map((b) => ({ text: b.text, mood: b.mood, big: !!b.big, keep: !!b.keep, up: b.up })),
    vehicles: () => G.vehicles.map((v) => ({ type: v.type, state: v.state, pax: v.pax, sprites: v.spriteCount, group: !!v.group })),
    loadPhase: (p) => ensurePhase(p).then((ok) => { if (ok && G.ready && !G.skyCanvas[p]) G.skyCanvas[p] = composeSky(p); return ok; }),
    sim: (sec) => { const n = Math.round(sec * 60); for (let i = 0; i < n; i++) update(1 / 60, performance.now()); return G.stats; },
    state: () => ({
      cash: G.cash, rep: G.rep, day: G.day, phase: G.to, mix: G.mix,
      placed: Object.keys(G.placed), vehicles: G.vehicles.length, guests: G.guests.length, nightAmt: +(G.nightAmt||0).toFixed(3), from: G.from, to: G.to,
      clean: G.clean, stalls: G.stallStock, mainLevel: G.mainLevel,
    }),
    setPhase: (p) => setPhase(p, false),
    setInstantPhase: (p) => setPhase(p, true),
    build: (type) => {
      const sl = G.slots.find((s) => s.type === type && !G.placed[s.id]);
      if (!sl || G.cash < buildCost(type)) return false;
      const before = Object.keys(G.placed).length;
      placeAt(sl);
      return Object.keys(G.placed).length > before;
    },
    upgrade: () => {
      if (G.mainLevel >= 3) return false;
      const up = G.data.facilities.main_hall.upgrades[G.mainLevel - 1];
      if (G.cash < up.cost) return false;
      G.cash -= up.cost; G.mainLevel = up.level; return true;
    },
    spawn: () => { spawnVehicle(); },
    spawnType: (t) => {
      const vd = G.data.vehicles, saved = {};
      for (const k in vd) { saved[k] = vd[k].stop_weight; vd[k].stop_weight = k === t ? 1 : 0; }
      const v = spawnVehicle();
      for (const k in vd) vd[k].stop_weight = saved[k];
      return v.type;
    },
    skipIntro: () => closeIntro(),
    screenOf: (x, z) => { const p = proj(x, z); return { x: Math.round(p.x), y: Math.round(p.y) }; },
    slots: () => G.slots.map((s) => ({ id: s.id, type: s.type, x: s.x, z: s.z, built: !!G.placed[s.id], ...proj(s.x, s.z) })),
    cash: (v) => { G.cash = v; },
    px: () => {
      const out = {};
      const read = (c, x, y) => { if (!c) return null; const g = c.getContext('2d', { willReadFrequently: true }); const d = g.getImageData(x, y, 1, 1).data; return [d[0], d[1], d[2], d[3]]; };
      out.groundDay = read(G.groundDay, Math.round(cv.width * 0.5), Math.round(cv.height * 0.75));
      out.groundNight = read(G.groundNight, Math.round(cv.width * 0.5), Math.round(cv.height * 0.75));
      const s1 = G.sprites.reststop_main;
      out.mainDay = read(s1.day, 256, 380);
      out.mainNight = read(s1.night, 256, 380);
      out.nightAmt = G.nightAmt;
      return out;
    },
    debug: () => collectEntities().map((e) => {
      const s = G.sprites[e.name];
      const p = proj(e.x, e.z);
      let opaque = 0;
      if (s) {
        const g = s.day.getContext('2d');
        const d = g.getImageData(0, 0, s.w, s.h).data;
        for (let i = 3; i < d.length; i += 4 * 97) if (d[i] > 8) opaque++;
      }
      return { kind: e.kind, name: e.name, x: +e.x.toFixed(2), z: +e.z.toFixed(2),
        sx: Math.round(p.x), sy: Math.round(p.y), hasSprite: !!s, opaque,
        nightHas: !!(s && s.night) };
    }),
  };
}

// ──────────────────────────────────────────────────────────── UI 이벤트
$('#tod').addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  setPhase(b.dataset.t, false);
});
$('#btn-settings').addEventListener('click', () => {
  fillPerf();
  $('#settings').classList.remove('hide');
  $('#settings').classList.add('show');
});
$('#set-close').addEventListener('click', () => { $('#settings').classList.remove('show'); $('#settings').classList.add('hide'); });
$('#info-close').addEventListener('click', () => selectNone());
$('#intro-next').addEventListener('click', () => {
  if (G.introCut >= G.data.intro.cuts.length - 1) closeIntro();
  else { G.introCut++; renderCut(); }
});
$('#intro-skip').addEventListener('click', closeIntro);
$('#opt-auto').addEventListener('change', (e) => { G.autoTime = e.target.checked; });
$('#opt-grid').addEventListener('change', (e) => { G.showGrid = e.target.checked; });
$('#opt-badge').addEventListener('change', (e) => { G.badge = e.target.checked; updateBadge(); });
$('#btn-reset').addEventListener('click', () => {
  initGame(); buildChips(); selectNone(); $('#settings').classList.remove('show'); $('#settings').classList.add('hide'); toast('처음부터 다시 시작!');
});
$('#btn-replay-intro').addEventListener('click', () => { $('#settings').classList.remove('show'); $('#settings').classList.add('hide'); showIntro(); });
window.addEventListener('resize', () => { if (G.ready) { resize(); } });
window.addEventListener('orientationchange', () => setTimeout(() => { if (G.ready) resize(); }, 250));

// 시작
resize();
requestAnimationFrame((t) => { lastT = t; requestAnimationFrame(frame); });
boot();
})();
