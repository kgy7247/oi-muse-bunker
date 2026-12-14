/* =====================================================================
   시골 휴게소 힐링 타이쿤 — 12차 QA 핫픽스: 플레이어블 웹 프로토타입
   ─────────────────────────────────────────────────────────────────────
   · 12차(건엽님 실기기 피드백 2026-12-14): "플레이해보고문제점좀찾아봐 차도 막
     옆으로가고 ㅋㅋㅋ"
     - 차량이 도로를 따라 '앞을 보고' 달립니다: 차체가 바라보는 월드 축별 스프라이트
       (car_*_e 도로 +X / car_*_d 좌회전 / car_*_n 주차칸 -Z)를 새로 구워 진행 방향과
       차체 방향을 일치. 도로 진입 → 감속 → 90° 아크 회전 → 칸 안쪽 전진 주차 →
       후진 출차 → 아크 합류 → 퇴장까지 실제 궤적을 따라갑니다.
     - 도로 주행 레인이 중앙선(7.6 m) 위에서 오른쪽 차로(8.2 m)로, 스폰은 화면 밖
       (x=-26)에서 — 갑자기 화면 왼쪽에서 튀어나오던 문제 수정
     - 주차칸 예약: 들어오는 중인 차의 칸도 빈 칸에서 제외(두 차가 한 칸에 겹치던 문제)
     - 손님 동선: 차 옆문에서 내려 칸 사이 통로로 빠져나온 뒤 시설로 (차 위·차 몸통 관통 방지)
     - 레벨 배지가 스프라이트 투명 여백만큼 떠 보이던 문제 — 실제 그림 상단에 붙임
     - localStorage 자동 저장/복원(자금·평판·일차·시설·레벨·일일 목표·시간대)
     - 1일차 힌트 문구 가독성(배경 판), 오늘의 목표 패널 폭·닫기 버튼 글리프
   ─────────────────────────────────────────────────────────────────────
   · 11차 배치(지평선 안개·그림자·사운드·5레벨·버스 러시·일일 목표)는 그대로입니다.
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
const SPRITE_NAMES = ['reststop_main', 'reststop_main_lv2', 'snack_stall',
  // 12차: 차량은 진행 방향별 스프라이트만 씁니다 (e=+X 주행, d=좌회전, n=주차칸 -Z)
  'car_sedan_e', 'car_sedan_d', 'car_sedan_n',
  'car_suv_e', 'car_suv_d', 'car_suv_n',
  'car_bus_e', 'car_bus_d', 'car_bus_n',
  'props_streetlamp', 'props_bench', 'restroom', 'storage', 'gazebo',
  'signpost', 'sign_parking', 'sign_sunset', 'tree_pine', 'tree_autumn',
  'npc_traveler', 'npc_driver', 'npc_hiker', 'npc_office'];
const DECAL_SPRITES = [];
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
const mixHex = (a, b, t) => {
  const A2 = hexRgb(a), B2 = hexRgb(b);
  const c = A2.map((v, i) => Math.round(lerp(v, B2[i], clamp(t, 0, 1))));
  return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('');
};
// 결정적 난수 — 배경 실루엣이 프레임마다 흔들리지 않게
function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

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
  // 11차
  rush: { active: false, t: 0, cd: 0, used: 0 },
  goals: [], dayStats: { served: 0, earned: 0, rush: 0 },
  horizon: {}, horizonBand: null,
  feverParts: [], levelFx: [],
};

// ──────────────────────────────────────────────────────────── 레이아웃 (m 단위)
const L = {
  plot: { x0: -8.6, x1: 8.5, z0: -6.4, z1: 9.2 },
  // 12차: lane = 도로 오른쪽 차로(중앙선 7.6 에서 +0.6 m). spawnX/exitX 는 화면 밖.
  road: { z0: 6.0, z1: 9.2, mid: 7.6, lane: 8.2, spawnX: -26, exitX: 18.5, turnR: 3.3 },
  // aisleZ: 칸 앞 여유 공간(차가 회전하는 자리), gapZ: 칸 뒤 통로(손님이 시설로 빠지는 길)
  bay: { z0: -0.2, z1: 4.8, cz: 2.3, aisleZ: 5.05, gapZ: -0.75, xs: [-3.2, -1.2, 0.8, 2.8, 4.8], fee: 1000 },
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
    out[name] = { day, night: null, k, meta, w, h, inkTop: inkTopRow(day) };
  }
  return out;
}

// 12차: 스프라이트 위쪽 투명 여백을 빼고 '실제 그림'이 시작하는 행.
// 레벨 배지가 건물 지붕에서 40 px 떠 보이던 문제를 이 값으로 고칩니다.
function inkTopRow(canvas) {
  const w = canvas.width, h = canvas.height;
  if (!w || !h) return 0;
  const data = canvas.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, w, h).data;
  for (let y = 0; y < h; y++) {
    const row = y * w * 4;
    for (let x = 0; x < w; x++) if (data[row + x * 4 + 3] > 10) return y;
  }
  return 0;
}
// 엔티티 스프라이트의 그림 상단 화면 y
function inkTopY(e) {
  const s = G.sprites[e.name];
  if (!s) return null;
  const sc = G.ppm / s.meta.px_per_m * s.k;
  const p = proj(e.x, e.z);
  const ay = s.meta.ground_anchor_px[1] * s.k * sc;
  return p.y - ay + (s.inkTop || 0) * sc;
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
  // 11차: 지평선 안개 블렌딩 띠(페이즈별) — 지면·하늘이 맞닿는 직선을 감춥니다
  buildHorizons();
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

// ── 11차: 지평선 블렌딩 ─────────────────────────────────────────
// 원경(하늘에 구운 산) → 근경 언덕 → 나무 실루엣 → 울타리 → 안개 띠 순으로 겹쳐
// 하늘·잔디가 일직선으로 뚝 끊기는 경계를 없앱니다. 페이즈별로 한 번만 구워 캐시.
function buildHorizons() {
  if (!G.W || !G.data) return;
  G.horizon = {};
  G.horizonBand = { top: Math.round(G.horizonY - 110), h: 260 };
  for (const p of PHASES) G.horizon[p] = buildHorizonBand(p);
}
function buildHorizonBand(p) {
  const W = Math.max(1, G.W), dpr = Math.min(G.dpr, 2);
  const top = G.horizonY - 110, h = 260;
  const c = document.createElement('canvas');
  c.width = Math.round(W * dpr); c.height = Math.round(h * dpr);
  const g = c.getContext('2d');
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.translate(0, -top);
  const t = (G.data.time_of_day && G.data.time_of_day[p]) || {};
  const haze = t.haze_color || '#cfe2e4';
  const fog = t.fog_color || haze;
  const night = p === 'night';
  const H = G.horizonY;
  const rnd = mulberry32(0x51f3 + PHASES.indexOf(p) * 977);

  // 1) 원경 언덕 — 지평선 바로 위/아래를 넘나들며 산자락을 잇습니다
  drawHillRow(g, H, -22, 22, mixHex(haze, night ? '#2b3550' : '#71888f', 0.38), 0.55, rnd, 5);
  // 2) 근경 언덕 — 지평선을 살짝 덮어 잔디와 맞물리게
  drawHillRow(g, H, 4, 15, mixHex(haze, night ? '#22303f' : '#4f6d58', 0.52), 0.8, rnd, 7);
  // 3) 나무 실루엣 줄
  drawTreeRow(g, H + 24, mixHex(haze, night ? '#1b2a34' : '#34503a', 0.42), 0.92, rnd);
  // 4) 부지 뒤편 울타리 (월드 z 고정 — 아이소 시선을 따라간다)
  drawFenceRow(g, haze, night);
  // 5) 안개 띠 — 지평선에서 가장 진하고 위아래로 사라짐
  const y0 = H - 100, y1 = H + 120, span = y1 - y0;
  const gr = g.createLinearGradient(0, y0, 0, y1);
  gr.addColorStop(0, rgba(haze, 0));
  gr.addColorStop((H - 10 - y0) / span, rgba(haze, 0.26));
  gr.addColorStop((H + 6 - y0) / span, rgba(haze, 0.42));
  gr.addColorStop((H + 42 - y0) / span, rgba(fog, 0.14));
  gr.addColorStop(1, rgba(fog, 0));
  g.fillStyle = gr;
  g.fillRect(0, y0, W, span);
  return c;
}
function drawHillRow(g, baseY, dy, amp, color, alpha, rnd, bumps) {
  const W = G.W + 60;
  g.save();
  g.globalAlpha = alpha; g.fillStyle = color;
  const pts = [];
  const n = bumps;
  for (let i = 0; i <= n; i++) pts.push({ x: (W / n) * i - 30, y: baseY + dy - rnd() * amp });
  g.beginPath();
  g.moveTo(pts[0].x, pts[0].y);
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i], p1 = pts[i + 1];
    g.quadraticCurveTo(p0.x, p0.y, (p0.x + p1.x) / 2, (p0.y + p1.y) / 2);
  }
  g.lineTo(W + 40, baseY + 80); g.lineTo(-40, baseY + 80); g.closePath(); g.fill();
  g.restore();
}
function drawTreeRow(g, baseY, color, alpha, rnd) {
  g.save();
  g.globalAlpha = alpha; g.fillStyle = color;
  for (let x = -12; x < G.W + 12; x += 12 + rnd() * 24) {
    const hh = 8 + rnd() * 16, w = 4 + rnd() * 5;
    if (rnd() < 0.34) {
      g.beginPath(); g.arc(x, baseY - hh * 0.55, w * 0.95, 0, Math.PI * 2); g.fill();
      g.fillRect(x - 0.8, baseY - hh * 0.55, 1.6, hh * 0.55);
    } else {
      g.beginPath(); g.moveTo(x, baseY - hh); g.lineTo(x + w, baseY); g.lineTo(x - w, baseY); g.closePath(); g.fill();
    }
  }
  g.restore();
}
function drawFenceRow(g, haze, night) {
  // 화면 공간 울타리 — 지평선 바로 아래를 따라가며 양끝은 안개에 사라집니다.
  const col = mixHex(haze, night ? '#0f1620' : '#4a3a2c', night ? 0.6 : 0.62);
  const y0 = G.horizonY + 30;
  const W = G.W;
  g.save();
  const grad = g.createLinearGradient(0, 0, W, 0);
  grad.addColorStop(0, rgba(col, 0));
  grad.addColorStop(0.14, rgba(col, night ? 0.42 : 0.52));
  grad.addColorStop(0.86, rgba(col, night ? 0.42 : 0.52));
  grad.addColorStop(1, rgba(col, 0));
  g.strokeStyle = grad; g.fillStyle = grad;
  const posts = [];
  for (let x = -10; x <= W + 10; x += 14) {
    const y = y0 + Math.sin(x * 0.021) * 2.6;
    posts.push({ x, y });
    g.fillRect(x - 0.9, y - 13, 1.8, 13);
  }
  g.lineWidth = 1.1;
  for (const k of [0.34, 0.82]) {
    g.beginPath();
    posts.forEach((p, i) => {
      const y = p.y - 13 * k;
      i ? g.lineTo(p.x, y) : g.moveTo(p.x, y);
    });
    g.stroke();
  }
  g.restore();
}
function drawHorizon() {
  if (!G.horizonBand) return;
  const top = G.horizonBand.top, h = G.horizonBand.h;
  const a = G.horizon[G.from], b = G.horizon[G.to];
  if (!b || G.mix >= 0.999 || G.from === G.to) {
    const img = b || a;
    if (img) ctx.drawImage(img, 0, top, G.W, h);
    return;
  }
  if (a) ctx.drawImage(a, 0, top, G.W, h);
  ctx.globalAlpha = smooth(clamp(G.mix, 0, 1));
  ctx.drawImage(b, 0, top, G.W, h);
  ctx.globalAlpha = 1;
}

// 주차 베이 표시 (지면 위, 엔티티 아래)
// 12차: 스프라이트 데칼(768² 원근 베이크)은 월드 2×4 m 와 축척이 맞지 않아
//       칸이 따로 떨어진 돗자리처럼 보이고 차가 칸을 넘었습니다. 월드 좌표로
//       직접 선을 그리면 2 m 피치·4 m 깊이와 픽셀 단위로 일치합니다.
function drawDecals() {
  const xs = L.bay.xs, pitch = xs[1] - xs[0];
  const zA = L.bay.z0, zB = L.bay.z1;
  const x0 = xs[0] - pitch / 2, x1 = xs[xs.length - 1] + pitch / 2;
  for (let x = x0; x <= x1 + 0.001; x += pitch) {
    polyWorld(ctx, [[x, zA], [x, zB]], null, 'rgba(255,255,255,.40)', 1.5);
  }
  polyWorld(ctx, [[x0, zA], [x1, zA]], null, 'rgba(255,255,255,.40)', 1.5);
  // 정지턱 — 차 머리가 닿는 안쪽(-Z) 커브
  polyWorld(ctx, [[x0, zA - 0.44], [x1, zA - 0.44], [x1, zA - 0.16], [x0, zA - 0.16]], 'rgba(255,204,46,.82)');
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

// 접지 그림자 — 2.5D 스프라이트가 땅에 촥 붙어 보이게 (11차)
// AO(발밑 진한 타원) + 태양 반대쪽으로 번지는 소프트 드롭 섀도우 2겹.
function shadowTex() {
  if (G.shadowTex) return G.shadowTex;
  const N = 128;
  const c = document.createElement('canvas'); c.width = N; c.height = N;
  const g = c.getContext('2d');
  const gr = g.createRadialGradient(N / 2, N / 2, 0, N / 2, N / 2, N / 2);
  gr.addColorStop(0, 'rgba(16,9,22,.95)');
  gr.addColorStop(0.42, 'rgba(16,9,22,.62)');
  gr.addColorStop(0.72, 'rgba(16,9,22,.20)');
  gr.addColorStop(1, 'rgba(16,9,22,0)');
  g.fillStyle = gr; g.fillRect(0, 0, N, N);
  G.shadowTex = c;
  return c;
}
function shadowStrength() { return lerp(1, 0.40, clamp(G.nightAmt || 0, 0, 1)); }
function drawShadows(ents) {
  const tex = shadowTex();
  const sunA = shadowStrength();
  ctx.save();
  for (const e of ents) {
    const s = G.sprites[e.name];
    let r = 0.8;
    if (s && s.meta && s.meta.bbox_m) r = Math.max(0.55, s.meta.bbox_m[0] * 0.5);
    let amp = 1;
    let dx = 0.22, dy = 0.09;
    if (e.kind === 'guest') { r = 0.34; amp = 0.9; }
    else if (e.kind === 'vehicle') { r = Math.max(0.95, r); amp = 1.05; }
    else if (e.kind === 'lamp') { r = 0.45; }
    else if (e.kind === 'decor') { amp = 1.0; dx = 0.06; dy = 0.03; }   // 나무·소품은 발밑에 붙게
    const p = proj(e.x, e.z);
    const rx = r * G.ppm, ry = rx * 0.62;
    // 1) 소프트 드롭 섀도우 — 해 반대쪽으로 살짝 밀림
    ctx.globalAlpha = 0.26 * sunA * amp;
    ctx.drawImage(tex, p.x - rx * 1.32 + G.ppm * dx, p.y - ry * 1.32 + G.ppm * dy, rx * 2.64, ry * 2.64);
    // 2) 접지 AO — 스프라이트 발밑에 진하게
    ctx.globalAlpha = (e.kind === 'decor' ? 0.6 : 0.52) * sunA * amp;
    ctx.drawImage(tex, p.x - rx * 0.76, p.y - ry * 0.76, rx * 1.52, ry * 1.52);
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

// 11차: 시설 레벨 배지 (Lv.2 이상) + 선택 시설 별 5개
function drawLevelBadges() {
  const fonts = '800 9px -apple-system,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif';
  for (const e of collectEntities()) {
    if (!e.id) continue;
    if (e.kind !== 'facility' && e.kind !== 'built' && e.kind !== 'lamp') continue;
    const type = e.id === '__hall' ? 'main_hall' : e.id === '__stall' ? 'snack_stall' : e.type;
    const lv = e.id === '__hall' ? G.mainLevel : (G.placed[e.id] ? (G.placed[e.id].level || 1) : 1);
    if (!lv || lv < 2) continue;
    const box = screenBox(e);
    if (!box) continue;
    if (box.y1 - box.y0 < 34) continue;            // 멀리 작게 보이는 건 배지 생략
    const topY = inkTopY(e);
    const cx = box.px, cy = (topY == null ? box.y0 : topY) - 4;   // 그림 상단에 붙임
    const max = Math.min(5, maxLevelOf(type));
    const gold = lv >= max;
    const txt = gold ? 'MAX' : 'Lv.' + lv;
    ctx.font = fonts; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const tw = ctx.measureText(txt).width;
    const w = tw + 12, h = 13.5;
    roundRect(ctx, cx - w / 2, cy - h, w, h, 6.5);
    ctx.fillStyle = gold ? 'rgba(74,50,12,.92)' : 'rgba(28,20,36,.82)';
    ctx.fill();
    ctx.strokeStyle = gold ? 'rgba(255,214,120,.95)' : 'rgba(255,214,170,.38)';
    ctx.lineWidth = 1; ctx.stroke();
    ctx.fillStyle = gold ? '#ffe9a8' : '#ffe3c2';
    ctx.fillText(txt, cx, cy - h / 2 + 0.5);
  }
  // 선택한 시설 위엔 큰 별 5개
  const sel = G.selected;
  if (sel && (sel.kind === 'facility' || sel.kind === 'built')) {
    const type = sel.id === '__hall' ? 'main_hall' : sel.id === '__stall' ? 'snack_stall' : sel.type;
    const lv = sel.id === '__hall' ? G.mainLevel : (G.placed[sel.id] ? (G.placed[sel.id].level || 1) : 1);
    const box = screenBox(sel);
    if (box) {
      const max = Math.min(5, maxLevelOf(type));
      const topY = inkTopY(sel);
      const cx = box.px, cy = (topY == null ? box.y0 : topY) - 24;
      ctx.font = '900 13px -apple-system,system-ui,sans-serif';
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      const gap = 13, x0 = cx - ((max - 1) * gap) / 2;
      for (let i = 0; i < max; i++) {
        ctx.fillStyle = i < lv ? '#ffcf6a' : 'rgba(255,255,255,.22)';
        ctx.shadowColor = i < lv ? 'rgba(255,180,80,.8)' : 'transparent';
        ctx.shadowBlur = i < lv ? 7 : 0;
        ctx.fillText('★', x0 + i * gap, cy);
      }
      ctx.shadowBlur = 0; ctx.shadowColor = 'transparent';
    }
  }
}

// 레벨업 시설 위로 떠오르는 "Lv.n" 효과
function drawLevelFx(dt) {
  if (!G.levelFx.length) return;
  ctx.save();
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (const f of G.levelFx) {
    f.t += dt;
    const p = proj(f.x, f.z);
    const a = clamp(Math.min(f.t * 4, (f.ttl - f.t) * 2), 0, 1);
    ctx.globalAlpha = a;
    ctx.font = '900 15px -apple-system,system-ui,sans-serif';
    ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(50,26,8,.75)';
    const y = p.y - 34 - f.t * 24;
    ctx.strokeText(f.text, p.x, y);
    ctx.fillStyle = '#ffd98a';
    ctx.fillText(f.text, p.x, y);
  }
  ctx.globalAlpha = 1;
  ctx.restore();
  G.levelFx = G.levelFx.filter((f) => f.t < f.ttl);
}

// 11차: 버스 러시 피버 연출 — 따뜻한 비네트 + 속도선 + 불티
function drawFever(now) {
  if (!G.rush.active) return;
  const cfg = G.data.economy.bus_rush || {};
  const col = cfg.fever_tint || '#ff8a3c';
  const pulse = 0.5 + 0.5 * Math.sin(now / 130);
  ctx.save();
  const gr = ctx.createRadialGradient(G.W / 2, G.H * 0.6, G.H * 0.16, G.W / 2, G.H * 0.6, G.H * 0.95);
  gr.addColorStop(0, rgba(col, 0));
  gr.addColorStop(0.55, rgba(col, 0.06 + 0.05 * pulse));
  gr.addColorStop(1, rgba(col, 0.20 + 0.14 * pulse));
  ctx.fillStyle = gr; ctx.fillRect(0, 0, G.W, G.H);
  // 바닥에서 올라오는 열기
  const gb = ctx.createLinearGradient(0, G.H * 0.72, 0, G.H);
  gb.addColorStop(0, rgba(col, 0));
  gb.addColorStop(1, rgba(col, 0.10 + 0.06 * pulse));
  ctx.fillStyle = gb; ctx.fillRect(0, G.H * 0.72, G.W, G.H * 0.28);
  ctx.strokeStyle = `rgba(255,226,180,${0.13 + 0.10 * pulse})`;
  ctx.lineWidth = 2;
  for (let i = 0; i < 9; i++) {
    const t = (now / 420 + i * 0.11) % 1;
    const x = t * (G.W + 200) - 100;
    const y = G.H * (0.22 + 0.62 * ((i * 0.137) % 1));
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 46, y + 14); ctx.stroke();
  }
  ctx.restore();
  // 불티
  if (Math.random() < 0.5) G.feverParts.push({ x: rand(-20, G.W + 20), y: G.H * 0.95, vy: rand(-190, -80), vx: rand(-26, 26), t: 0, ttl: rand(0.8, 1.7), r: rand(1.2, 3.2) });
  for (const p of G.feverParts) { p.t += 1 / 60; p.x += p.vx / 60; p.y += p.vy / 60; }
  G.feverParts = G.feverParts.filter((p) => p.t < p.ttl);
  for (const p of G.feverParts) {
    const a = (1 - p.t / p.ttl) * 0.85;
    ctx.globalAlpha = a;
    ctx.fillStyle = p.r > 2.4 ? '#ffcf6a' : '#ff9a52';
    ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
  }
  ctx.globalAlpha = 1;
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
  if (G.ready) { G.skyCanvas = {}; buildGround(); syncSheetHeight(); }
}

// ──────────────────────────────────────────────────────────── 12차: 자동 저장/복원
// 새로고침해도 자금·평판·일차·시설·레벨·일일 목표가 이어지게 localStorage 에 남깁니다.
const SAVE_KEY = 'rst_save_v1';
function saveGame(force) {
  if (!G.ready || !G.data) return;
  const now = performance.now();
  if (!force && now - (G.lastSave || 0) < 3000) return;
  G.lastSave = now;
  try {
    const placed = {};
    for (const id in G.placed) placed[id] = { type: G.placed[id].type, level: G.placed[id].level || 1 };
    localStorage.setItem(SAVE_KEY, JSON.stringify({
      v: 1, t: Date.now(),
      cash: Math.round(G.cash), rep: +G.rep.toFixed(2), day: G.day, dayT: +G.dayT.toFixed(1),
      clean: +G.clean.toFixed(1), stallStock: G.stallStock, mainLevel: G.mainLevel,
      happyCount: G.happyCount, phase: G.to, placed,
      dayStats: { ...G.dayStats },
      goals: (G.goals || []).map((g) => ({ id: g.id, prog: Math.round(g.prog || 0), done: !!g.done })),
    }));
  } catch (e) { /* 사파리 프라이빗 모드 등 저장 불가 환경 */ }
}
function loadSave() {
  try {
    const s = JSON.parse(localStorage.getItem(SAVE_KEY) || 'null');
    return s && s.v === 1 ? s : null;
  } catch (e) { return null; }
}
function clearSave() { try { localStorage.removeItem(SAVE_KEY); } catch (e) {} }
function applySave(s) {
  if (typeof s.cash === 'number') G.cash = s.cash;
  if (typeof s.rep === 'number') G.rep = clamp(s.rep, 0, 100);
  if (typeof s.day === 'number' && s.day >= 1) G.day = Math.round(s.day);
  if (typeof s.dayT === 'number') G.dayT = clamp(s.dayT, 0, 1e6);
  if (typeof s.clean === 'number') G.clean = clamp(s.clean, 0, 100);
  if (typeof s.mainLevel === 'number') G.mainLevel = clamp(Math.round(s.mainLevel), 1, 3);
  if (typeof s.happyCount === 'number') G.happyCount = s.happyCount;
  if (s.placed && typeof s.placed === 'object') {
    const valid = new Set(['__hall', '__stall', ...SLOTS.map((x) => x.id)]);
    for (const id in s.placed) {
      if (!valid.has(id)) continue;
      const b = s.placed[id];
      if (!b || typeof b.type !== 'string') continue;
      G.placed[id] = { type: b.type, level: clamp(Math.round(b.level || 1), 1, 5) };
    }
  }
  if (typeof s.stallStock === 'number') G.stallStock = clamp(s.stallStock, 0, 999);
}

// ──────────────────────────────────────────────────────────── 게임 초기화
function initGame(fresh) {
  G.cash = G.data.economy.starting_cash;
  G.rep = G.data.economy.starting_reputation;
  G.slots = SLOTS.map((s) => ({ ...s }));
  G.placed = { __hall: { type: 'reststop_main', level: 1 }, __stall: { type: 'snack_stall', level: 1 } };
  G.stallStock = stallDailyStock();
  G.mainLevel = 1;
  G.vehicles = []; G.guests = []; G.coins = []; G.bubbles = [];
  G.day = 1; G.dayT = 0; G.clean = 100; G.cleaning = 0; G.rep = 0;
  G.spawnT = 3.5; G.runT = 0; G.happyCount = 0;
  G.rush = { active: false, t: 0, cd: 0, used: 0 };
  G.feverParts = []; G.levelFx = [];
  G.stats = { arrived: 0, byType: {}, served: 0, paid: 0, paidBy: {}, walkout: 0, groupPax: 0, maxParked: 0 };
  // 12차: 저장된 판이 있으면 이어서 (리셋 버튼은 fresh=true)
  const saved = fresh ? null : loadSave();
  if (saved) applySave(saved);
  setupGoals();
  if (saved && Array.isArray(saved.goals)) {
    for (const sg of saved.goals) {
      const goal = (G.goals || []).find((x) => x.id === sg.id);
      if (!goal) continue;
      goal.prog = Math.min(goal.target, Math.max(0, sg.prog || 0));
      goal.done = !!sg.done || goal.prog >= goal.target;
    }
    if (saved.dayStats && typeof saved.dayStats === 'object') {
      G.dayStats = { served: 0, earned: 0, rush: 0, ...saved.dayStats };
      for (const goal of G.goals) goal.prog = Math.min(goal.target, G.dayStats[goal.metric] || goal.prog || 0);
    }
    renderGoals();
    updateGoalChip();
  }
  if (window.RSTAudio) { RSTAudio.setRush(false); RSTAudio.setMood(G.data.time_of_day.default || 'day'); }
  const ph = saved && PHASES.includes(saved.phase) ? saved.phase : (G.data.time_of_day.default || 'day');
  setPhase(ph, true);
  updateRushUI(true);
}

// ──────────────────────────────────────────────────────────── 11차: 일일 목표
function goalTarget(g) {
  const base = g.base_target || 0;
  const grow = g.per_day_growth || 0;
  const cap = g.max_target == null ? Infinity : g.max_target;
  return Math.max(1, Math.min(cap, Math.round(base + (G.day - 1) * grow)));
}
function setupGoals() {
  const gd = (G.data.daily_goals && G.data.daily_goals.goals) || [];
  G.goals = gd.map((g) => {
    const target = goalTarget(g);
    return {
      ...g, target, prog: 0, done: false,
      label: String(g.label || '').replace('{target}', g.metric === 'earned' ? won(target) : target),
    };
  });
  G.dayStats = { served: 0, earned: 0, rush: 0 };
  renderGoals();
  updateGoalChip();
}
function syncGoals() {
  let doneNow = [];
  for (const goal of G.goals) {
    if (goal.done) continue;
    const v = G.dayStats[goal.metric] || 0;
    goal.prog = v;
    if (v >= goal.target) {
      goal.done = true;
      goal.prog = goal.target;
      G.cash += goal.reward || 0;
      doneNow.push(goal);
    }
  }
  if (doneNow.length) {
    for (const g2 of doneNow) {
      toast(`🎯 목표 달성! ${g2.label} · 보너스 +${won(g2.reward)}원`);
      G.coins.push({ x: L.hall.x, z: L.hall.z + 2, amount: g2.reward, t: 0, ttl: 1.8, tip: true });
    }
    sfx('goal', 0.5);
    renderGoals();
  }
  updateGoalChip();
  return doneNow.length;
}
function renderGoals() {
  const list = $('#goals-list');
  if (!list) return;
  if (!G.goals.length) { list.innerHTML = '<div class="gp-foot">목표 데이터를 불러오는 중…</div>'; return; }
  list.innerHTML = G.goals.map((g) => {
    const pct = g.done ? 100 : clamp(Math.round((g.prog / g.target) * 100), 0, 100);
    const val = g.metric === 'earned'
      ? `${won(Math.min(g.prog, g.target))} / ${won(g.target)}원`
      : `${Math.min(Math.round(g.prog), g.target)} / ${g.target}${g.metric === 'served' ? '명' : g.metric === 'rush' ? '회' : ''}`;
    return `<div class="gp-row${g.done ? ' done' : ''}">
      <div class="gp-top"><span class="em">${g.icon || '🎯'}</span><span>${g.label}</span><span class="rw">${g.done ? '달성 +' + won(g.reward) : '+' + won(g.reward)}</span></div>
      <div class="gp-bar"><s style="width:${pct}%"></s></div>
      <div class="gp-top" style="opacity:.72;font-size:10px"><span>${val}</span></div>
    </div>`;
  }).join('');
  const d = $('#gp-day'); if (d) d.textContent = G.day + '일차';
}
function updateGoalChip() {
  const total = G.goals.length || 3;
  const done = G.goals.filter((g) => g.done).length;
  const el = $('#goals-count'); if (el) el.textContent = `${done}/${total}`;
  const chip = $('#goals-chip');
  if (chip) chip.classList.toggle('done', G.goals.length > 0 && done === G.goals.length);
  const avg = G.goals.length ? G.goals.reduce((a, g) => a + Math.min(1, g.prog / g.target), 0) / G.goals.length : 0;
  const bar = $('#goals-mini s'); if (bar) bar.style.width = Math.round(avg * 100) + '%';
}

// ──────────────────────────────────────────────────────────── 11차: 버스 러시
function startRush() {
  const cfg = G.data.economy.bus_rush || { cooldown_sec: 60, duration_sec: 15, bus_spawn: 2 };
  if (G.rush.active) { sfx('error'); toast('이미 러시 중이에요!'); return false; }
  if (G.rush.cd > 0) { sfx('error'); toast(`러시 충전 중 — ${Math.ceil(G.rush.cd)}초 남았어요`); return false; }
  G.rush.active = true;
  G.rush.t = cfg.duration_sec || 15;
  G.rush.cd = cfg.cooldown_sec || 60;
  G.rush.used++;
  G.dayStats.rush += 1;
  for (let i = 0; i < (cfg.bus_spawn || 2); i++) spawnVehicle('bus');
  G.spawnT = Math.min(G.spawnT, 0.6);
  syncGoals();
  if (window.RSTAudio) RSTAudio.setRush(true);
  sfx('rush', 1);
  toast(`🚌 버스 러시! ${G.rush.t | 0}초 동안 손님이 몰려옵니다`);
  updateRushUI(true);
  return true;
}
let rushUIKey = '';
function updateRushUI(force) {
  const btn = $('#btn-rush');
  if (!btn) return;
  const cfg = G.data.economy.bus_rush || { cooldown_sec: 60, duration_sec: 15 };
  const dur = cfg.duration_sec || 15;
  const pct = G.rush.active ? Math.round((G.rush.t / dur) * 100)
    : (G.rush.cd > 0 ? Math.round((1 - G.rush.cd / (cfg.cooldown_sec || 60)) * 100) : 100);
  const label = G.rush.active ? '러시 중' : (G.rush.cd > 0 ? '충전 중' : '버스 러시');
  const cool = G.rush.active ? `${G.rush.t.toFixed(1)}s` : (G.rush.cd > 0 ? `${Math.ceil(G.rush.cd)}s` : '준비!');
  const cls = G.rush.active ? 'active' : (G.rush.cd > 0 ? 'cooling' : 'ready');
  const key = `${pct}|${label}|${cool}|${cls}`;
  if (!force && key === rushUIKey) return;
  rushUIKey = key;
  btn.style.setProperty('--p', pct);
  btn.classList.remove('active', 'cooling', 'ready');
  btn.classList.add(cls);
  $('#rush-label').textContent = label;
  $('#rush-cool').textContent = cool;
  const fv = $('#fever');
  if (G.rush.active) {
    fv.classList.remove('hide');
    $('#fever-t').textContent = G.rush.t.toFixed(1) + 's';
  } else {
    fv.classList.add('hide');
  }
}

// 효과음 도우미 — 오디오를 못 쓰는 환경에서도 게임은 그대로
function sfx(name, gap) {
  try { if (window.RSTAudio) return RSTAudio.sfx(name, gap); } catch (e) { }
  return false;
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
  if (window.RSTAudio) RSTAudio.setMood(G.to);
}
function updateTimeUI() {
  const d = G.data.time_of_day[G.to];
  $('#clock').textContent = clockText();
  $('#phase').textContent = PHASE_KO[G.to];
  $('#mood').textContent = d.mood_text;
  document.querySelectorAll('#tod button').forEach((b) => b.classList.toggle('on', b.dataset.t === G.to));
}

// 12차: 시계가 시간대마다 6시간씩 튀던(06:10→12:40→18:20→22:10) 것을,
// 하루를 4구간으로 나눈 진행도에 맞춰 분 단위로 이어서 흐르게 합니다.
function clockText() {
  const dl = G.data.economy.day_length_sec || 300;
  const seg = dl / 4;
  const i = clamp(Math.floor(G.dayT / seg), 0, 3);
  const t = clamp((G.dayT - i * seg) / seg, 0, 1);
  const toMin = (s) => { const p2 = String(s || '00:00').split(':'); return (Number(p2[0]) || 0) * 60 + (Number(p2[1]) || 0); };
  const a = toMin((G.data.time_of_day[PHASES[i]] || {}).clock);
  let b = toMin((G.data.time_of_day[PHASES[(i + 1) % 4]] || {}).clock);
  if (b <= a) b += 24 * 60;
  const m = Math.round(lerp(a, b, t)) % (24 * 60);
  return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
}

// ──────────────────────────────────────────────────────────── 시설 헬퍼
// 11차: 시설 레벨은 game_data.json 의 facilities.<key>.levels[0..4] 한 곳에서 읽습니다.
//       (level_1/level_2/upgrades 는 Godot·렌더 파이프라인 호환용 미러)
function facLevels(type) {
  const f = G.data.facilities, sg = G.data.decor && G.data.decor.signage;
  if (type === 'reststop_main' || type === 'main_hall') return f.main_hall.levels;
  if (sg && sg[type] && sg[type].levels) return sg[type].levels;
  const e = f[type];
  return e && e.levels ? e.levels : null;
}
function facLevel(type, lv) {
  const L = facLevels(type);
  if (!L || !L.length) return null;
  return L[clamp(Math.round(lv || 1), 1, L.length) - 1];
}
function maxLevelOf(type) { const L = facLevels(type); return L ? L.length : 5; }
function placedLevel(id) { const b = G.placed[id]; return b ? (b.level || 1) : 1; }
function levelOfType(type) {
  for (const id in G.placed) { const b = G.placed[id]; if (b.type === type) return b.level || 1; }
  return 1;
}
function facilityLevel(type) {
  if (type === 'reststop_main' || type === 'main_hall') return G.mainLevel;
  return levelOfType(type);
}
function hasFacility(type) {
  return Object.values(G.placed).some((x) => x.type === type);
}
// fromLv → fromLv+1 로 올리는 비용
function upgradeCost(type, fromLv) {
  const L = facLevels(type);
  if (!L) return 0;
  const nx = L[clamp(fromLv, 1, L.length - 1)];
  return nx ? (nx.cost || 0) : 0;
}
function levelUpkeep(type, lv) { const e = facLevel(type, lv); return (e && e.upkeep_per_day) || 0; }
function upkeepPerDay() {
  let u = levelUpkeep('main_hall', G.mainLevel) + levelUpkeep('snack_stall', placedLevel('__stall'));
  for (const id in G.placed) {
    if (id === '__hall' || id === '__stall') continue;
    const b = G.placed[id];
    u += levelUpkeep(b.type, b.level || 1);
  }
  return u;
}
// 벤치·정자·안내판의 기분/만족 보너스 합 — 팁·평판에 반영
function moodBonusTotal() {
  let m = 0;
  for (const id in G.placed) {
    const b = G.placed[id];
    const e = facLevel(b.type, b.level || 1);
    if (!e) continue;
    if (typeof e.mood_bonus === 'number') m += e.mood_bonus;
    if (typeof e.satisfaction_bonus === 'number') m += e.satisfaction_bonus * 0.6;
  }
  return m;
}
function restroomStat(key, def) {
  const e = hasFacility('restroom') ? facLevel('restroom', levelOfType('restroom')) : null;
  return e && e[key] != null ? e[key] : def;
}
function lampBonus() {
  let b = 0;
  for (const l of L.lamps) b += 0.05;
  for (const id in G.placed) {
    const b2 = G.placed[id];
    if (b2.type !== 'streetlamp') continue;
    const e = facLevel('streetlamp', b2.level || 1);
    b += (e && e.evening_traffic_bonus) || 0.05;
  }
  return b;
}
function serveSec(facility) {
  if (facility === 'reststop_main') {
    const e = facLevel('main_hall', G.mainLevel);
    return e ? e.serve_sec_per_customer : 6;
  }
  if (facility === 'snack_stall') {
    const e = facLevel('snack_stall', placedLevel('__stall'));
    let s = e ? e.serve_sec_per_customer : 3;
    if (hasFacility('storage')) {
      const st = facLevel('storage', levelOfType('storage'));
      const rb = (st && st.restock_speed_bonus_pct) || 30;
      s *= 1 - Math.min(0.35, (rb / 100) * 0.35);      // 창고 보충 속도 → 가판대 응대 단축
    }
    return s;
  }
  if (facility === 'gazebo') return 2.2;
  return 2.0;
}
// 1인 객단가 — 시설 레벨의 메뉴 단가 × price_mul
function perGuestPrice(facility) {
  if (facility === 'reststop_main') {
    const e = facLevel('main_hall', G.mainLevel) || facLevel('main_hall', 1);
    return rand(e.menu_price_min, e.menu_price_max) * (e.price_mul || 1);
  }
  if (facility === 'snack_stall') {
    const e = facLevel('snack_stall', placedLevel('__stall')) || facLevel('snack_stall', 1);
    return rand(e.menu_price_min, e.menu_price_max) * (e.price_mul || 1);
  }
  const gz = hasFacility('gazebo') ? facLevel('gazebo', levelOfType('gazebo')) : null;
  return (gz && gz.per_guest_price) || 1800;
}
// 하루 가판대 재고 = 가판대 레벨 재고 + 창고 레벨 보너스
function stallDailyStock() {
  const st = facLevel('snack_stall', placedLevel('__stall'));
  let s = st ? st.stock_per_day : 40;
  if (hasFacility('storage')) {
    const w = facLevel('storage', levelOfType('storage'));
    s += (w && w.stall_stock_bonus) || 0;
  }
  return s;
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

// ──────────────────────────────────────────────────────────── 12차: 차량 주행 상수
// 스프라이트는 차체가 바라보는 축별로 구워 두고(_e/_d/_n), 진행 방향에 맞춰 고릅니다.
const VEH = {
  cruise: 6.0,     // 도로 주행 (m/s, 약 22 km/h)
  brake: 3.2,      // 회전 직전 감속
  turn: 2.7,       // 아크 회전
  bay: 2.1,        // 주차칸 안쪽 전진
  reverse: 1.7,    // 출차 후진
  exit: 6.6,       // 퇴장
  gap: 2.9,        // 앞차와 유지할 거리 (m)
};

// ──────────────────────────────────────────────────────────── 차량·손님
function spawnVehicle(forceType) {
  const vd = G.data.vehicles;
  // 10차: 첫 버스는 조금 뒤에 — 초반 루프가 단체 매출로 건너뛰지 않게
  const waitBus = G.runT < (G.data.economy.first_bus_delay_sec || 0);
  const pool = Object.fromEntries(Object.entries(vd).map(([k, v]) => [k,
    forceType ? (k === forceType ? 1 : 0) : (k === 'bus' && waitBus ? 0 : v.stop_weight)]));
  const type = wpick(pool);
  const v = vd[type];
  // 12차: '주차 중'뿐 아니라 '진입 중(incoming)' 차의 칸도 예약으로 보고 빼야
  //       두 차가 같은 칸에 겹치지 않습니다.
  const taken = G.vehicles.filter((o) => !o.dead && o.bayX != null &&
    (o.state === 'turn_in' || o.state === 'pull_in' || o.state === 'parked'));
  const free = L.bay.xs.filter((bx) => !taken.some((o) => o.bayX === bx));
  const bayX = free.length && Math.random() < 0.92 ? pick(free) : null;
  const baseSprite = type === 'sedan' ? 'car_sedan' : type === 'suv' ? 'car_suv' : 'car_bus';
  // 10차: 단체 인원은 그대로 두고, 화면에 내리는 스프라이트만 최대 4명으로 압축.
  //       결제는 스프라이트 몫을 나눠 받아 합계가 단체 인원분 총액이 되게 합니다.
  const pax = randi(v.passengers_min, v.passengers_max);
  const cap = v.max_group_sprites || G.data.economy.max_group_sprites || 4;
  const spriteCount = Math.min(pax, cap);
  const veh = {
    type, baseSprite, sprite: baseSprite + '_e', vd: v,
    x: L.road.spawnX, z: L.road.lane,          // 12차: 화면 밖에서 진입
    bayX, state: 'drive', t: 0, turn: 0,
    pax, spriteCount, group: pax > cap, spawned: 0,
    stay: rand(v.stay_sec_min, v.stay_sec_max),
    flip: false,
  };
  G.vehicles.push(veh);
  if (G.stats) { G.stats.arrived++; G.stats.byType[type] = (G.stats.byType[type] || 0) + 1; if (veh.group) G.stats.groupPax += pax; }
  return veh;
}

// 앞차와의 간격 — 같은 차로에서 바로 앞 차가 있으면 따라가고, 너무 가까우면 멈춤
function laneGap(v) {
  let gap = VEH.cruise;
  for (const o of G.vehicles) {
    if (o === v || o.dead) continue;
    if (o.state !== 'drive' && o.state !== 'turn_in') continue;
    if (Math.abs(o.z - v.z) > 0.9) continue;
    const d = o.x - v.x;
    if (d <= 0 || d > 9) continue;
    gap = Math.min(gap, clamp((d - VEH.gap) * 1.8, 0, VEH.cruise));
  }
  return gap;
}
// 출차 후 합류 지점에 지나가는 차가 있는지
function laneClearFor(v) {
  return !G.vehicles.some((o) => o !== v && !o.dead && o.state === 'drive' &&
    Math.abs(o.z - L.road.lane) < 1.0 && o.x > v.bayX - 6 && o.x < v.bayX + L.road.turnR + 4);
}


function spawnInterval() {
  const e = G.data.economy;
  const base = e.spawn_interval_sec || { min: 6.5, max: 11.5 };
  const quiet = e.spawn_interval_when_quiet_sec;
  const parked = G.vehicles.filter((v) => v.state === 'parked').length;
  const qBays = e.quiet_bays == null ? 2 : e.quiet_bays;
  let iv = (quiet && parked < qBays) ? rand(quiet.min, quiet.max) : rand(base.min, base.max);
  // 11차: 노을·밤엔 가로등 레벨만큼 정차가 늘고, 러시 중엔 간격 ×spawn_mul
  if (G.to === 'sunset' || G.to === 'night') iv *= 1 - clamp(lampBonus(), 0, 0.45);
  if (G.rush.active) iv *= ((e.bus_rush && e.bus_rush.spawn_mul) || 0.4);
  return iv;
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

  const door = doorPts[fac];
  // 12차: 차 지붕 위가 아니라 '문 옆'에서 내려, 칸 경계 통로로 빠져나온 뒤 시설로.
  const half = ((v.vd && v.vd.footprint_m && v.vd.footprint_m[0]) || 1.7) / 2;
  const side = door.x >= v.x ? 1 : -1;
  const bayX = v.bayX != null ? v.bayX : v.x;
  const exitPt = { x: v.x + side * (half + 0.32), z: v.z + 0.15 };
  const gapX = bayX + side * (L.bay.xs[1] - L.bay.xs[0]) / 2;   // 칸 경계선 = 통로
  const g = {
    npc: npcKey, npcData: npc, sprite: 'npc_' + npcKey,
    x: exitPt.x, z: exitPt.z,
    tx: door.x, tz: door.z,
    path: [{ x: gapX, z: exitPt.z }, { x: gapX, z: door.z }, { x: door.x, z: door.z }],
    exitPt, gapX,
    facility: fac, state: 'walk_in', t: 0, wait: 0,
    speed: npc.walk_speed_mps * 2.0,
    bubbleT: 0, bob: 0, flip: false,
    pay: 0, done: false, restroom: false,
    vehicle: v,
    // 복귀 동선 — 왔던 길(경계 통로 → 차 문 옆)을 그대로 되짚어 차로 돌아갑니다.
    returnPath() {
      const e = this.exitPt;
      this.tx = e.x; this.tz = e.z;
      return [{ x: this.gapX, z: this.z }, { x: this.gapX, z: e.z }, { x: e.x, z: e.z }];
    },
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

// 경유지(path) 를 순서대로 따라가고, 다 돌면 tx/tz 로. 도착하면 true.
function walkStep(g, dt) {
  const p = (g.path && g.path.length) ? g.path[0] : { x: g.tx, z: g.tz };
  if (!moveTo(g, p.x, p.z, dt)) return false;
  if (g.path && g.path.length) {
    g.path.shift();
    return g.path.length === 0;
  }
  return true;
}

// ──────────────────────────────────────────────────────────── 업데이트
function update(dt, now) {
  // 11차: 버스 러시 타이머 (쿨타임·지속·피버 종료)
  if (G.rush.active) {
    G.rush.t = Math.max(0, G.rush.t - dt);
    if (G.rush.t <= 0) {
      G.rush.active = false;
      if (window.RSTAudio) RSTAudio.setRush(false);
      updateRushUI(true);
      toast('버스 러시 종료 — 다음 손님을 기다려요');
    }
  }
  if (G.rush.cd > 0) G.rush.cd = Math.max(0, G.rush.cd - dt);
  updateRushUI();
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
    G.stallStock = stallDailyStock();
    setupGoals();
    toast(paidUp >= up ? `${G.day}일차 — 유지비 ${won(up)}원 · 새 일일 목표` : `${G.day}일차 — 현금이 모자라 유지비 ${won(paidUp)}원만 냈어요`);
    G.clean = Math.min(100, G.clean + 6);
  }
  if (G.autoTime && G.mix >= 1) {
    const idx = Math.min(3, Math.floor(G.dayT / (dayLen / 4) + 0.0001) % 4);
    const want = PHASES[idx];
    if (want !== G.to) setPhase(want, false);
  }
  // 청결도 (11차: 화장실 레벨별 청결 감소·청소 시간·불만 기준)
  if (hasFacility('restroom')) {
    const decay = restroomStat('cleanliness_decay_per_hour', 6);
    G.clean = Math.max(0, G.clean - decay * (dt / (dayLen / 24)));
    if (G.cleaning > 0) {
      G.cleaning -= dt;
      if (G.cleaning <= 0) { G.clean = 100; toast('화장실 청소 완료! 🚻'); sfx('clean'); }
    }
  }
  // 스폰 (10차: 간격·상한을 game_data 에서, 앞쪽이 비면 조금 더 자주)
  G.spawnT -= dt;
  if (G.spawnT <= 0) {
    const e = G.data.economy;
    if (G.vehicles.length < (e.max_vehicles || 7)) spawnVehicle();
    G.spawnT = spawnInterval();
  }
  // 차량 (12차: 도로 진입 → 좌회전 아크 → 칸 안쪽 전진 주차 → 후진 출차 → 아크 합류 → 퇴장)
  for (const v of G.vehicles) {
    v.t += dt;
    const R = L.road.turnR;
    if (v.state === 'drive') {
      let sp = VEH.cruise;
      if (v.bayX != null) {
        const left = (v.bayX - R) - v.x;                 // 회전 시작점까지 남은 거리
        if (left < 8) sp = Math.max(VEH.brake, VEH.cruise * clamp(left / 8, 0.5, 1));
      }
      sp = Math.min(sp, laneGap(v));
      v.x += sp * dt;
      v.sprite = v.baseSprite + '_e';
      if (v.bayX != null && v.x >= v.bayX - R) {
        v.x = v.bayX - R; v.z = L.road.lane;
        v.state = 'turn_in'; v.turn = 0;
      } else if (v.x > L.road.exitX) {
        v.dead = true;                                   // 화면 밖에서 사라짐
      }
    } else if (v.state === 'turn_in') {
      // 중심 (bayX-R, lane-R) 의 사분원 — 시작: 도로 +X, 끝: 칸 안쪽 -Z
      const cx = v.bayX - R, cz = L.road.lane - R;
      v.turn = Math.min(Math.PI / 2, v.turn + (VEH.turn / R) * dt);
      v.x = cx + R * Math.sin(v.turn);
      v.z = cz + R * Math.cos(v.turn);
      v.sprite = v.baseSprite + (v.turn < 0.42 ? '_e' : v.turn < 1.18 ? '_d' : '_n');
      if (v.turn >= Math.PI / 2) {
        v.x = v.bayX; v.z = cz; v.state = 'pull_in'; v.t = 0;
      }
    } else if (v.state === 'pull_in') {
      v.z -= VEH.bay * dt;
      v.sprite = v.baseSprite + '_n';
      if (v.z <= L.bay.cz) {
        v.z = L.bay.cz; v.state = 'parked'; v.t = 0;
        if (G.stats) { const pk = G.vehicles.filter((o) => o.state === 'parked').length + 1; G.stats.maxParked = Math.max(G.stats.maxParked || 0, pk); }
        // 주차비 (러시 중 코인 1.5배)
        const pFee = Math.round(L.bay.fee * (G.rush.active ? (G.data.economy.bus_rush.coin_mul || 1) : 1));
        G.cash += pFee;
        G.coins.push({ x: v.x, z: v.z, amount: pFee, t: 0, ttl: 1.4, tip: G.rush.active });
        G.dayStats.earned += pFee;
        syncGoals();
        // 10차: 버스는 도착할 때만 '단체' 말풍선 (스프라이트는 4명 압축)
        if (v.group) { groupArrival(v); sfx('bus', 0.8); }
      }
    } else if (v.state === 'parked') {
      // 손님 내리기
      const st = G.guests.filter((g) => g.vehicle === v).length;
      if (v.spawned < v.spriteCount && v.t > 0.7 + v.spawned * 0.75 && st < 3) spawnGuest(v);
      const left = G.guests.some((g) => g.vehicle === v);
      if ((v.spawned >= v.spriteCount && !left && v.t > 3) || v.t > v.stay + 12) {
        v.state = 'back_out'; v.t = 0;
      }
    } else if (v.state === 'back_out') {
      // 후진으로 칸에서 빠져나와 합류 지점까지 (차 앞은 칸 안쪽 — 스프라이트 _n 유지)
      v.z += VEH.reverse * dt;
      v.sprite = v.baseSprite + '_n';
      if (v.z >= L.road.lane - R) {
        v.z = L.road.lane - R;
        if (laneClearFor(v)) { v.state = 'turn_out'; v.turn = 0; }
      }
    } else if (v.state === 'turn_out') {
      // 중심 (bayX+R, lane-R) — 시작: 칸 쪽 -Z, 끝: 도로 +X
      const cx = v.bayX + R, cz = L.road.lane - R;
      v.turn = Math.min(Math.PI / 2, v.turn + (VEH.turn / R) * dt);
      v.x = cx - R * Math.cos(v.turn);
      v.z = cz + R * Math.sin(v.turn);
      v.sprite = v.baseSprite + (v.turn < 0.42 ? '_n' : v.turn < 1.18 ? '_d' : '_e');
      if (v.turn >= Math.PI / 2) { v.state = 'exit'; v.z = L.road.lane; v.x = v.bayX + R; }
    } else if (v.state === 'exit') {
      v.x += VEH.exit * dt;
      v.sprite = v.baseSprite + '_e';
      if (v.x > L.road.exitX) v.dead = true;
    }
  }
  G.vehicles = G.vehicles.filter((v) => !v.dead);

  // 손님
  for (const g of G.guests) {
    g.t += dt;
    if (g.state === 'walk_in') {
      // 목적지 근처 도착 시 시설 앞에 줄 서기
      if (walkStep(g, dt)) {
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
        const gzE = hasFacility('gazebo') ? facLevel('gazebo', levelOfType('gazebo')) : null;
        const tip = pay * (G.data.economy.tip_rate_base + G.rep * G.data.economy.tip_rate_per_reputation
          + (g.npcData.tip_bonus || 0) + (gzE ? gzE.tip_bonus : 0) + moodBonusTotal() * 0.5);
        const coinMul = G.rush.active ? (G.data.economy.bus_rush.coin_mul || 1.5) : 1;
        pay = Math.round((pay + tip) * coinMul);
        G.cash += pay;
        G.dayStats.earned += pay;
        G.dayStats.served += 1;
        syncGoals();
        sfx('coin', 0.22);
        if (G.stats) { G.stats.served++; G.stats.paid += pay; G.stats.paidBy[g.vehicle.type] = (G.stats.paidBy[g.vehicle.type] || 0) + pay; }
        G.coins.push({ x: g.x, z: g.z, amount: pay, t: 0, ttl: 1.6, tip: tip > pay * 0.08 });
        pushBubble(g, pick(g.npcData.lines.happy) || pick(G.data.bubbles.happy), 'ok', 2.2);
        // 평판
        G.happyCount++;
        if (G.happyCount % 3 === 0) G.rep = Math.min(G.data.economy.reputation_max, G.rep + G.data.economy.happy_review_reputation);
        // 화장실 들르기
        if (hasFacility('restroom') && Math.random() < 0.35) {
          g.state = 'to_rest'; g.path = null; g.tx = 6.6 + rand(-0.6, 0.6); g.tz = 3.4 + 1.6;
        } else {
          g.state = 'walk_out'; g.path = g.returnPath();
        }
        g.done = true;
      }
    } else if (g.state === 'to_rest') {
      if (moveTo(g, g.tx, g.tz, dt)) {
        g.state = 'rest'; g.t = 0;
        const thr = restroomStat('complaint_threshold', 40);
        const sat = restroomStat('satisfaction_bonus', 0.1);
        g.restOk = G.clean >= thr;
        if (g.restOk) {
          G.clean = Math.max(0, G.clean - 2.5);
          pushBubble(g, '깨끗하네요 👍', 'ok', 1.8);
          if (Math.random() < sat * 2) G.rep = Math.min(G.data.economy.reputation_max, G.rep + 0.5);
        } else {
          pushBubble(g, '으윽… 화장실이…', 'bad', 2.2);
          G.rep = Math.max(0, G.rep + G.data.economy.unhappy_walkout_reputation);
        }
      }
    } else if (g.state === 'rest') {
      if (g.t > 1.6) { g.state = 'walk_out'; g.path = g.returnPath(); }
    } else if (g.state === 'walk_out') {
      if (walkStep(g, dt) || g.t > 24) { g.dead = true; }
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
  // 12차: 시계를 이어서 흐르게 (0.5초마다)
  G.clockAcc = (G.clockAcc || 0) + dt;
  if (G.clockAcc > 0.5) { G.clockAcc = 0; const ct = clockText(); if ($('#clock').textContent !== ct) $('#clock').textContent = ct; }
  // 12차: 자동 저장 (3초 스로틀)
  saveGame(false);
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
    drawHorizon();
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
    drawLevelBadges();
    drawLevelFx(dt);
    drawBubbles();
    drawCoins();
    drawFever(now);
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
  // 시설 선택 (id 가 있는 것만 — 시작 시 깔린 장식 가로등은 제외)
  const ents = collectEntities().filter((e) => (e.kind === 'facility' || e.kind === 'built' || e.kind === 'lamp') && e.id);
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
      sfx('tap');
      if (left === 0) { toast(`${b.name}은(는) 이미 다 지었어요`); return; }
      if (G.cash < cost) { sfx('error'); toast(`돈이 부족해요 (${won(cost)}원 필요)`); return; }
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
  sfx('build', 0.2);
  toast(`${b.name} 완공! (${won(cost)}원)`);
  G.coins.push({ x: slot.x, z: slot.z, amount: -cost, t: 0, ttl: 1.4 });
  if (slot.type === 'restroom') G.clean = 100;
  cancelBuild();
  buildChips();
  refreshChips();
  // 건설 디테일: 슬롯 근처 먼지
}

// ──────────────────────────────────────────────────────────── UI: 정보 카드 (11차: Lv.1~5 업그레이드)
const TYPE_KEY = (e) => e.id === '__hall' ? 'main_hall' : e.id === '__stall' ? 'snack_stall' : e.type;
function typeName(type) {
  if (type === 'main_hall') return '휴게소 본관';
  if (type === 'snack_stall') return '간식 가판대';
  const f = G.data.facilities[type], d = G.data.decor.signage[type];
  return (f && f.display_name) || (d && d.display_name) || type;
}
function levelOfEntity(e) {
  if (e.id === '__hall') return G.mainLevel;
  if (e.id && G.placed[e.id]) return G.placed[e.id].level || 1;
  return levelOfType(e.type);
}
function starsHtml(lv, max) {
  let h = '';
  for (let i = 0; i < max; i++) h += `<i class="${i < lv ? 'on' : ''}">★</i>`;
  return `<span class="lv-stars">${h}</span>`;
}
function statRows(type, L) {
  const rows = [];
  const p = (k, v) => rows.push(`<div class="info-line"><span>${k}</span><b>${v}</b></div>`);
  if (type === 'main_hall') {
    p('좌석', `${L.seats}석`);
    p('응대 시간', `${L.serve_sec_per_customer}초`);
    p('메뉴 단가', `${won(L.menu_price_min * L.price_mul)}~${won(L.menu_price_max * L.price_mul)}원`);
    p('일 유지비', `${won(L.upkeep_per_day)}원`);
  } else if (type === 'snack_stall') {
    p('남은 재고', `${G.stallStock} / ${stallDailyStock()}`);
    p('응대 시간', `${L.serve_sec_per_customer}초`);
    p('메뉴 단가', `${won(L.menu_price_min * L.price_mul)}~${won(L.menu_price_max * L.price_mul)}원`);
    p('일 유지비', `${won(L.upkeep_per_day)}원`);
  } else if (type === 'restroom') {
    p('청결도', `${Math.round(G.clean)}%`);
    p('청결 감소', `시간당 ${L.cleanliness_decay_per_hour}`);
    p('청소 시간', `${L.cleaning_time_min}분`);
    p('불만 기준', `${L.complaint_threshold}%`);
    p('만족 보너스', `+${Math.round(L.satisfaction_bonus * 100)}%`);
  } else if (type === 'storage') {
    p('보관량', `${L.storage_capacity}`);
    p('재고 손실 감소', `${L.spoilage_reduction_pct}%`);
    p('보충 속도', `+${L.restock_speed_bonus_pct}%`);
    p('가판대 재고', `+${L.stall_stock_bonus}`);
  } else if (type === 'gazebo') {
    p('기분 보너스', `+${Math.round(L.mood_bonus * 100)}%`);
    p('체류 시간', `+${L.stay_sec_bonus}초`);
    p('팁 보너스', `+${Math.round(L.tip_bonus * 100)}%`);
    p('이용 단가', `${won(L.per_guest_price)}원`);
  } else if (type === 'streetlamp') {
    p('저녁 정차 확률', `+${Math.round(L.evening_traffic_bonus * 100)}%`);
    p('불빛 반경', `${L.light_radius_m} m`);
  } else if (type === 'bench') {
    p('기분 보너스', `+${Math.round(L.mood_bonus * 100)}%`);
  } else {
    p('만족 보너스', `+${Math.round((L.satisfaction_bonus || 0) * 100)}%`);
  }
  return rows.join('');
}

function selectEntity(e) {
  G.selected = e;
  $('#pane-build').classList.add('hide');
  $('#pane-info').classList.remove('hide');
  requestAnimationFrame(syncSheetHeight);
  const type = TYPE_KEY(e);
  const max = Math.min(5, maxLevelOf(type));
  const lv = clamp(levelOfEntity(e), 1, max);
  const cur = facLevel(type, lv) || facLevel(type, 1);
  if (!cur) {   // 레벨 데이터가 없는 장식물 — 간단 카드만
    $('#info-title').textContent = typeName(type);
    $('#info-body').innerHTML = '<div class="info-desc">장식물입니다.</div>';
    $('#info-actions').innerHTML = '';
    return;
  }
  const next = lv < max ? facLevel(type, lv + 1) : null;
  const name = typeName(type);

  $('#info-title').textContent = `${name} Lv.${lv}${lv >= max ? ' · MAX' : ''}`;
  let body = `<div class="lv-head"><span class="lv-name">${(cur && cur.effect) || ''}</span>${starsHtml(lv, max)}</div>`;
  body += statRows(type, cur);
  if (type === 'main_hall' && lv === 1) body += `<div class="info-desc">Lv.2 에서 외관이 2층으로 바뀝니다.</div>`;
  if (type === 'restroom') body += `<div class="info-desc">청소는 게임 시간 ${cur.cleaning_time_min}분(= ${((cur.cleaning_time_min / 60) * (G.data.economy.day_length_sec / 24)).toFixed(1)}초)</div>`;
  if (type === 'snack_stall' && G.stallStock <= 0) body += `<div class="info-desc">재고가 떨어졌어요 — 다음 날 보충됩니다.</div>`;
  if (next) body += `<div class="info-next">다음 <b>Lv.${lv + 1}</b> · ${won(next.cost)}원 — ${next.effect || ''}</div>`;
  $('#info-body').innerHTML = body;

  let actions = '';
  if (next) {
    const afford = G.cash >= next.cost;
    actions += `<button class="primary-btn" id="btn-up"${afford ? '' : ' disabled'}>Lv.${lv + 1} 업그레이드 · ${won(next.cost)}원</button>`;
  } else {
    actions += `<button class="primary-btn max" disabled>최고 레벨 Lv.${lv}</button>`;
  }
  if (type === 'restroom') actions += `<button class="ghost-btn" id="btn-clean">${G.cleaning > 0 ? '청소 중…' : '청소'}</button>`;
  $('#info-actions').innerHTML = actions;

  const up = $('#btn-up');
  if (up && next) up.addEventListener('click', () => doUpgrade(e));
  const cl = $('#btn-clean');
  if (cl) cl.addEventListener('click', () => {
    if (G.cleaning > 0) return;
    const sec = (cur.cleaning_time_min / 60) * (G.data.economy.day_length_sec / 24);
    G.cleaning = sec;
    sfx('clean');
    toast('청소 시작! 🧹');
    selectEntity(G.selected);
  });
}

function doUpgrade(e) {
  if (!e) return false;
  const type = TYPE_KEY(e);
  const max = Math.min(5, maxLevelOf(type));
  const lv = clamp(levelOfEntity(e), 1, max);
  if (lv >= max) { sfx('error'); toast('이미 최고 레벨이에요'); return false; }
  if (!(e.id === '__hall') && !G.placed[e.id]) return false;
  const cost = upgradeCost(type, lv);
  if (G.cash < cost) { sfx('error'); toast(`돈이 부족해요 (${won(cost)}원 필요)`); return false; }
  G.cash -= cost;
  if (e.id === '__hall') G.mainLevel = lv + 1;
  else G.placed[e.id].level = lv + 1;
  const nx = facLevel(type, lv + 1);
  G.levelFx.push({ x: e.x, z: e.z, t: 0, ttl: 1.5, text: `Lv.${lv + 1}` });
  G.coins.push({ x: e.x, z: e.z, amount: -cost, t: 0, ttl: 1.3 });
  sfx('level', 0.3);
  toast(`${typeName(type)} Lv.${lv + 1} 달성! ${(nx && nx.effect) || ''}`);
  if (type === 'main_hall' && lv + 1 === 2) setTimeout(() => toast('외관이 2층으로 바뀌었어요 🏠'), 1300);
  if (type === 'snack_stall') G.stallStock = Math.min(G.stallStock, stallDailyStock());
  if (type === 'restroom') G.clean = Math.min(100, G.clean + 5);
  buildChips();
  selectEntity(G.selected || e);
  return true;
}

function selectNone() {
  G.selected = null;
  $('#pane-info').classList.add('hide');
  $('#pane-build').classList.remove('hide');
  requestAnimationFrame(syncSheetHeight);
  refreshChips();
}

// 하단 시트 높이를 CSS 변수로 — 토스트·러시 버튼이 시트를 침범하지 않게
function syncSheetHeight() {
  const pane = document.querySelector('#sheet > .pane:not(.hide)');
  if (!pane) return;
  const r = pane.getBoundingClientRect();
  const h = Math.max(0, Math.round(window.innerHeight - r.top));
  if (h > 0) document.documentElement.style.setProperty('--sheet-h', h + 'px');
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
    if (window.RSTAudio) {
      RSTAudio.config(G.data.audio || {});
      RSTAudio.setMuted(RSTAudio.isMuted());
      paintSoundBtn();
    }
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
    vehicles: () => G.vehicles.map((v) => ({ type: v.type, state: v.state, pax: v.pax, sprites: v.spriteCount, group: !!v.group,
      x: +v.x.toFixed(2), z: +v.z.toFixed(2), bayX: v.bayX, sprite: v.sprite })),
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
    rush: () => startRush(),
    rushState: () => ({ ...G.rush, cfg: G.data.economy.bus_rush }),
    goals: () => G.goals.map((g) => ({ id: g.id, label: g.label, metric: g.metric, target: g.target, prog: Math.round(Math.min(g.prog, g.target)), done: g.done, reward: g.reward })),
    dayStats: () => ({ ...G.dayStats }),
    levelData: () => Object.fromEntries(Object.entries(G.placed).map(([id, b]) => [id, {
      type: b.type, level: id === '__hall' ? G.mainLevel : (b.level || 1),
    }])),
    upgradeFacility: (id) => {
      const e = collectEntities().find((x) => x.id === id);
      if (!e) return false;
      doUpgrade(e);
      return G.placed[id] ? (G.placed[id].level || 1) : G.mainLevel;
    },
    placeAll: () => {
      G.cash += 5e6;
      for (const sl of G.slots) if (!G.placed[sl.id]) placeAt(sl);
      return Object.keys(G.placed).length;
    },
    select: (id) => {
      const e = collectEntities().find((x) => x.id === id);
      if (!e) return false;
      selectEntity(e);
      return { id, type: e.type, level: levelOfEntity(e) };
    },
    audio: () => (window.RSTAudio ? RSTAudio.state() : null),
    // 12차: 저장/복원 확인용
    saveNow: () => { saveGame(true); return !!loadSave(); },
    saved: () => loadSave(),
    wipeSave: () => clearSave(),
    guests: () => G.guests.map((g) => ({ npc: g.npc, state: g.state, x: +g.x.toFixed(2), z: +g.z.toFixed(2), path: (g.path || []).length })),
    layout: () => ({ road: { ...L.road }, bay: { ...L.bay } }),
    setMute: (v) => {
      if (!window.RSTAudio) return null;
      RSTAudio.setMuted(v);
      paintSoundBtn();
      return RSTAudio.isMuted();
    },
    unlockAudio: () => (window.RSTAudio ? RSTAudio.unlock() : false),
    horizon: () => ({ y: Math.round(G.horizonY), band: G.horizonBand, phases: Object.keys(G.horizon) }),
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
  clearSave();
  initGame(true); buildChips(); selectNone(); $('#settings').classList.remove('show'); $('#settings').classList.add('hide'); toast('처음부터 다시 시작!');
});
$('#btn-replay-intro').addEventListener('click', () => { $('#settings').classList.remove('show'); $('#settings').classList.add('hide'); showIntro(); });
window.addEventListener('resize', () => { if (G.ready) { resize(); } });
// 12차: 탭을 벗어나거나 앱을 내릴 때 즉시 저장
window.addEventListener('pagehide', () => saveGame(true));
document.addEventListener('visibilitychange', () => { if (document.hidden) saveGame(true); });
window.addEventListener('orientationchange', () => setTimeout(() => { if (G.ready) resize(); }, 250));

// ──────────────────────────────────────────────────────────── 11차: 사운드 UI
function paintSoundBtn() {
  const b = $('#btn-sound');
  const m = window.RSTAudio ? RSTAudio.isMuted() : true;
  if (b) {
    b.textContent = m ? '🔇' : '🔊';
    b.classList.toggle('off', m);
    b.setAttribute('aria-label', m ? '소리 켜기' : '소리 끄기');
  }
  const cb = $('#opt-mute');
  if (cb) cb.checked = m;
}
// 모바일 자동재생 정책: 첫 터치/클릭/키에서 AudioContext unlock + BGM 시작
['pointerdown', 'touchstart', 'keydown'].forEach((ev) => {
  window.addEventListener(ev, () => { if (window.RSTAudio) RSTAudio.unlock(); }, { passive: true });
});
if ($('#btn-sound')) $('#btn-sound').addEventListener('click', () => {
  if (!window.RSTAudio) return;
  const m = RSTAudio.toggleMute();
  paintSoundBtn();
  if (!m) { RSTAudio.unlock(); RSTAudio.sfx('tap'); toast('소리 켜짐 🔊'); }
  else toast('소리 꺼짐 🔇');
});
if ($('#opt-mute')) $('#opt-mute').addEventListener('change', (e) => {
  if (!window.RSTAudio) return;
  RSTAudio.setMuted(e.target.checked);
  paintSoundBtn();
  if (!e.target.checked) RSTAudio.unlock();
});

// ──────────────────────────────────────────────────────────── 11차: 일일 목표 패널
if ($('#goals-chip')) $('#goals-chip').addEventListener('click', () => {
  sfx('tap');
  const p = $('#goals-panel');
  const open = p.classList.contains('hide');
  p.classList.toggle('hide', !open);
  if (open) { renderGoals(); updateGoalChip(); }
});
if ($('#goals-close')) $('#goals-close').addEventListener('click', () => { sfx('tap'); $('#goals-panel').classList.add('hide'); });

// ──────────────────────────────────────────────────────────── 11차: 버스 러시
if ($('#btn-rush')) $('#btn-rush').addEventListener('click', () => { startRush(); });

// 시작
resize();
requestAnimationFrame((t) => { lastT = t; requestAnimationFrame(frame); });
boot();
})();
