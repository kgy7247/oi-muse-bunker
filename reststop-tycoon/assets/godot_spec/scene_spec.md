# 휴게소 타이쿤 — Godot 4 샘플 씬 규격 (뮤즈용)

「시골 휴게소 힐링 타이쿤」 샘플 씬에 바로 꽂아 쓰는 **로우폴리 복셀풍 3D 에셋 23종**(1~6차 배치)의 규격서입니다.
모든 수치는 실제 `.glb`를 세 가지 리더(자체 파서 / pygltflib / trimesh)로 다시 읽어 **실측**한 값입니다.
같은 에셋을 웹 2D에서 쓰기 위한 **투명 PNG 스프라이트 + 이음매 없는 바닥 타일**과 **게임 수치 JSON**도 함께 들어 있습니다.

---

## 1. 파일 목록과 실측 크기

| 파일 | 역할 | 실측 바운딩박스 (m) | 타일 | 삼각형 | 버텍스 | 용량 |
|---|---|---|---|---|---|---|
| `assets/models/reststop_main.glb` | 휴게소 본관 | 8.00 × 4.57 × 6.00 | 4 × 3 | 4,440 | 13,320 | 577 KB |
| `assets/models/snack_stall.glb` | 간식 가판대 | 4.00 × 2.89 × 4.00 | 2 × 2 | 1,816 | 5,448 | 239 KB |
| `assets/models/car_sedan.glb` | 소형 세단 | 1.60 × 1.40 × 3.40 | (0.8 × 1.7) | 880 | 2,640 | 119 KB |
| `assets/models/car_suv.glb` | SUV | 1.75 × 1.55 × 3.70 | (0.9 × 1.85) | 1,120 | 3,360 | 149 KB |
| `assets/models/car_bus.glb` | 관광버스 | 2.00 × 2.30 × 5.20 | (1 × 2.6) | 1,876 | 5,628 | 249 KB |
| `assets/models/parking_tile.glb` | 주차면 바닥 | 2.00 × 0.14 × 4.00 | 1 × 2 | 624 | 1,872 | 82 KB |
| `assets/models/road_tile.glb` | 아스팔트 도로 | 2.00 × 0.14 × 2.00 | 1 × 1 | 980 | 2,940 | 129 KB |
| `assets/models/grass_tile.glb` | 잔디 | 2.00 × 0.14 × 2.00 | 1 × 1 | 648 | 1,944 | 85 KB |
| `assets/models/tree_pine.glb` | 소나무 | 1.90 × 2.88 × 1.90 | 1 × 1 | 504 | 1,512 | 67 KB |
| `assets/models/tree_autumn.glb` | 단풍나무 | 1.90 × 3.14 × 1.90 | 1 × 1 | 1,116 | 3,348 | 146 KB |
| `assets/models/gazebo.glb` | 전망대 정자 | 4.00 × 4.61 × 4.00 | 2 × 2 | 2,044 | 6,132 | 268 KB |
| `assets/models/props_streetlamp.glb` | 가로등 소품 | 1.41 × 3.32 × 0.87 | — | 516 | 1,548 | 71 KB |
| `assets/models/props_bench.glb` | 나무 벤치 소품 | 1.75 × 0.94 × 0.59 | — | 364 | 1,092 | 50 KB |
| `assets/models/restroom.glb` | 화장실 (5차) | 2.00 × 2.94 × 2.00 | 1 × 1 | 2,036 | 6,108 | 267 KB |
| `assets/models/storage.glb` | 창고 (5차) | 4.00 × 2.85 × 2.00 | 2 × 1 | 2,632 | 7,896 | 344 KB |
| `assets/models/signpost.glb` | 이정표 (6차) | 2.00 × 2.54 × 2.00 | 1 × 1 | 648 | 1,944 | 87 KB |
| `assets/models/sign_parking.glb` | 주차 입구 표지 (6차) | 2.00 × 2.51 × 2.00 | 1 × 1 | 472 | 1,416 | 64 KB |
| `assets/models/sign_sunset.glb` | 노을 전망 안내판 (6차) | 4.00 × 2.61 × 2.00 | 2 × 1 | 2,292 | 6,876 | 300 KB |
| `assets/models/npc_traveler.glb` | 손님 · 배낭 여행객 | 0.66 × 1.24 × 0.60 | 1×1 안 | 932 | 2,796 | 124 KB |
| `assets/models/npc_driver.glb` | 손님 · 버스 기사님 | 0.73 × 1.27 × 0.46 | 1×1 안 | 840 | 2,520 | 111 KB |
| `assets/models/npc_hiker.glb` | 손님 · 등산객 | 0.72 × 1.23 × 0.54 | 1×1 안 | 780 | 2,340 | 103 KB |
| `assets/models/npc_office.glb` | 손님 · 출장 직장인 | 0.75 × 1.28 × 0.41 | 1×1 안 | 792 | 2,376 | 106 KB |

합계 **36,292 삼각형 / 108,876 버텍스** (23종).

손님 4종은 **약 2.6등신 치비** 비율이고 키가 1.23~1.28 m 입니다 — 세단 1.40 m, 벤치 좌판 0.45 m,
가판대 카운터 0.95 m 옆에 세워도 어색하지 않은 크기입니다. 정면 +Z, 피벗 규칙은 다른 모델과 동일합니다.

미리보기(PBR 없이 노을 라이팅만 적용한 오프스크린 렌더): `previews/*.png` — 모델별 1장 + `scene_grid_test.png`(확장 배치 검증).

---

## 2. 좌표 · 그리드 · 피벗 규칙 (반드시 이대로)

- **단위**: 미터(m), `+Y` 업, 오른손 좌표계 (glTF 표준)
- **1 타일 = 2.0 m × 2.0 m**
- **피벗(원점)**: 모든 모델의 **바닥 · 발자국 중앙**
  - 실측: `bbox_min.y == 0`, `(bbox_min.x + bbox_max.x) / 2 == 0`, `(bbox_min.z + bbox_max.z) / 2 == 0`
  - 즉 노드를 `(x, 0, z)`에 놓으면 바닥에 딱 붙고, 발자국 중앙이 그 점에 옵니다.
- **정면**: `+Z` (간판 · 출입구 · 카운터 · 차 앞범퍼가 보이는 쪽). 카메라 리그(yaw −35°)가 +Z 쪽에 서므로 정면이 화면을 향합니다.
- **타일 배치 공식**: 발자국이 `(i, j)` 셀에서 시작하고 타일 수가 `Nx × Nz`이면
  `pivot = (2.0 × (i + Nx / 2), 0, 2.0 × (j + Nz / 2))`
  - 예) 본관(4×3)을 `(0,0)` 셀에 놓으면 → `pivot = (4.0, 0, 3.0)`
  - 예) 주차면(1×2)을 `(0,0)` 셀에 두면 → `pivot = (1.0, 0, 2.0)`

### 바닥 타일 높이 (중요)

| 타일 | 두께 | 놓는 높이 | 표면 |
|---|---|---|---|
| `road_tile` | 0.14 | **y = −0.14** | y = 0 |
| `grass_tile` | 0.14 | **y = −0.14** | y ≈ 0 (잔디결 0.14까지) |
| `parking_tile` | 0.14 (패드 상면 ≈ 0.04) | **y = 0** | y ≈ 0.04 |

즉 도로·잔디는 0.14 m 만큼 **내려서** 깔면 차량·건물·소품을 모두 `y = 0`에 놓을 수 있습니다.
`road_tile`의 차선 파선은 **Z 방향**으로 달립니다(1 m 파선 + 1 m 공백, 주기 = 타일).
도로를 X 방향으로 깔 때는 노드를 `rotation.y = 90°`로 돌리세요 (검증 장면이 그렇게 되어 있습니다).

### 배치 예 (그대로 씬에 옮겨 검증한 값, `previews/scene_grid_test.png`)

```
본관        (0.0,  0, -3.0)     # 4x3, 정면 +Z
가판대      (-6.0, 0,  0.0)     # 2x2, 본관 옆 전면(카메라 쪽)
도로 9칸    (x=-7..9, y=-0.14, z=4.0), rotation.y = 90
주차면 5칸  (x=-7,-5,-3,-1,1, y=0, z=2.0)
세단        (-3.0, 0, 2.2)  · SUV (-5.0, 0, 2.2)  · 세단 (1.0, 0, 2.2)
버스        (3.5,  0, 4.0) rotation.y = 90   # 도로 위 주행
SUV         (-4.0, 0, 4.0) rotation.y = 90
소나무      (-8.6, 0, -0.4) · 단풍나무 (8.6, 0, 1.4)
정자        (6.5,  0, 7.5)  # 2x2
가로등      (3.0,  0, 1.1)  · 벤치 (-1.4, 0, 0.65)
손님 여행객 (-7.15, 0.06, 1.15) rotation.y = 178   # 가판대 데크 위(y=0.06), 카운터 쪽
손님 직장인 (-0.20, 0, 0.76)   rotation.y = 186   # 본관 출입구 계단 앞
손님 기사님 (0.55, 0, 4.30)    rotation.y = 104   # 버스 뒤 도로 위
손님 등산객 (4.05, 0, 6.35)    rotation.y = -28   # 잔디 → 정자 방향
화장실     (-5.5, 0, 0.4)     # 1x1, 본관 좌측 앞
창고       (5.4,  0, 0.7)     # 2x1, 본관 우측 앞
이정표     (-1.05, 0, 1.65)  # 1x1, 본관 입구 앞
주차 표지  (-7.0, 0, 0.10)    # 1x1, 주차장 입구 모서리
전망 안내판 (4.20, 0, 3.85)  # 2x1, 정자 가는 길목 (rotation.y -20)
```

손님은 `y = 0`(바닥) 또는 데크 위면 그 높이(y=0.06)에 놓고, `rotation.y`로 향하는 방향을 정하면 됩니다.
검증 장면 클로즈업: `previews/scene_npcs.png`.

---

## 3. 메시 · 머티리얼 규격

- **플랫 셰이딩**: 박스마다 면(面)별로 정점을 분리(24 verts/box), 면 노멀을 그대로 저장 → 블록감 유지. 스무딩 그룹 없음.
- **버텍스 컬러**: `COLOR_0` = **선형(linear) RGBA float32**. 색은 전부 버텍스 컬러에 들어 있고, 머티리얼 `baseColorFactor`는 흰색(1,1,1,1)입니다.
- **머티리얼(모델별로 필요한 것만 포함)**

| 이름 | metallic | roughness | 비고 |
|---|---|---|---|
| `M_Surface` | 0.00 | 0.82 | 기본(아스팔트·플라스터·바닥·차체) |
| `M_Wood` | 0.00 | 0.72 | 목재 |
| `M_Metal` | 0.75 | 0.38 | 휠허브·난간·루프캐리어·에어컨 |
| `M_Glass` | 0.15 | 0.12 | 차 유리·진열장 |
| `M_EmissiveWindow` | 0.00 | 0.55 | 창문 (emissive `#ffb45c`, strength **1.15**) |
| `M_EmissiveWarm` | 0.00 | 0.45 | 알전구·간판등·정자 등롱·가로등·버스 행선판 (emissive `#ffbf72`, strength **3.0**) |
| `M_EmissiveHeadlight` | 0.00 | 0.30 | 전조등 (emissive `#fff3d6`, strength **3.5**) |
| `M_EmissiveTaillight` | 0.00 | 0.30 | 후미등 (emissive `#ff4b3a`, strength **3.0**) |

발광은 `KHR_materials_emissive_strength` 확장으로 표현했습니다(`extensionsUsed`에 기록됨). Godot 4.2+ 임포터가 그대로 읽습니다.

---

## 4. Godot 4 임포트

1. `assets/models/*.glb`를 프로젝트로 드래그. 임포트 설정(Advanced):
   - **Meshes > Ensure Tangents**: 꺼짐 (노멀맵 없음 → 불필요)
   - **Meshes > Generate LODs**: 꺼짐 (샘플은 저폴리)
   - **Meshes > Vertex Color > Is sRGB**: **꺼짐** (우리 `COLOR_0`는 이미 선형)
   - **Materials**: 기본(Extract) — glTF 머티리얼이 그대로 넘어옵니다.
2. 임포트한 씬을 열면 루트 `reststop_main` 아래에 머티리얼별 메시 노드가 있습니다.
   버텍스 컬러가 안 보이면 각 `StandardMaterial3D`에서 **Vertex Color > Use As Albedo**를 켜고
   **Vertex Color > Is sRGB**는 끄세요.
3. 발광이 너무 밝거나 어두우면 각 머티리얼의 `Emission Energy`만 조절하면 됩니다(지오메트리는 그대로).

---

## 5. 카메라 · 노을 라이팅 (합의된 값)

| 항목 | 값 |
|---|---|
| `Camera3D` | Perspective, **FOV 34°**, near 0.1, far 150 |
| 리그 yaw | **−35°** (Y축) |
| 카메라 pitch | **−40°** (X축) |
| 거리(슬랜트) | 본관 기준 **19 m**, 바라보는 높이 **1.9 m** |
| `DirectionalLight3D` | 색 **#ffb07a**, energy **1.6**, 회전 **pitch 23.6° / yaw −30°** (고도 약 24° 노을) |
| 그림자 | 켜짐, `SHADOW_PARALLEL_2_SPLITS`, `directional_shadow_max_distance 45`, bias 0.03, normal_bias 1.5, `shadow_blur 1.0` |
| `WorldEnvironment` | Sky(ProceduralSky) 상단 `#f2a184` / 지평선 `#ffd9b0`, ambient=SKY, Tonemap Filmic, Glow 0.55 (threshold 1.0), Fog `#ffb98a` density 0.008 · aerial 0.35 · sun_scatter 0.25 |
| `OmniLight3D` | 씬 전체 **최대 4~6개**, 그림자 끔 권장 |
| 알전구 | **전부 Emissive 머티리얼만** 사용(실광원 금지) — 개수가 많아 OmniLight로 만들면 모바일에서 프레임이 무너집니다 |

`assets/godot_spec/sunset_lighting.gd`가 위 값을 그대로 세팅하는 `@tool` 스크립트입니다.
`Node3D`에 붙이면 `CameraRig/Camera3D`, `SunsetSun`, `WorldEnvironment`를 없으면 만들고 값을 맞춥니다.

### 바닥 그림자 데칼 가이드
- `assets/godot_spec/shadow_blob_decal.png` (256×256, 알파 방사형) — 부드러운 접지 그림자용.
- 사용법: `Decal` 노드를 모델 바로 아래(`y ≈ 0.05`)에 두고
  `size = Vector3(2.2, 1.0, 2.2)`, `texture_albedo = shadow_blob_decal.png`,
  `albedo_mix = 0.75`, `upper_fade = 0.2`, `lower_fade = 0.3`, `distance_fade_enabled = true`.
- 태양 그림자가 이미 지면에 지는 낮 시간대에는 `albedo_mix`를 0.3 이하로 낮추세요.
  밤/노을 전환 프리셋에서는 0.8까지 올려 "부드러운 접지"를 살립니다.
- 모든 모델의 피벗이 바닥 중앙이라 데칼을 모델 위치에 그대로 복사하면 정렬됩니다.

---

## 6. GridMap / MeshLibrary

- `GridMap.cell_size` = **(2, 2, 2)** — 1타일 = 2 m와 일치.
- MeshLibrary에 넣을 때 **아이템 트랜스폼**으로 피벗을 보정하세요(피벗이 발자국 중앙이므로):
  `offset = ((Nx − 1) × cell / 2, 0, (Nz − 1) × cell / 2)`

| 모델 | Nx × Nz | 아이템 오프셋 (m) |
|---|---|---|
| `road_tile` | 1 × 1 | `(0, 0, 0)` (단, `y = −0.14` 로 내려 깔기) |
| `grass_tile` | 1 × 1 | `(0, 0, 0)` (단, `y = −0.14`) |
| `parking_tile` | 1 × 2 | `(0, 0, 1.0)` |
| `snack_stall` | 2 × 2 | `(1.0, 0, 1.0)` |
| `gazebo` | 2 × 2 | `(1.0, 0, 1.0)` |
| `restroom` | 1 × 1 | `(0, 0, 0)` |
| `storage` | 2 × 1 | `(1.0, 0, 0)` |
| `signpost` | 1 × 1 | `(0, 0, 0)` |
| `sign_parking` | 1 × 1 | `(0, 0, 0)` |
| `sign_sunset` | 2 × 1 | `(1.0, 0, 0)` |
| `reststop_main` | 4 × 3 | `(3.0, 0, 2.0)` |
| `car_sedan` / `car_suv` / `car_bus` / `tree_*` / `props_*` | — | `(0, 0, 0)` — GridMap보다 일반 노드 배치 권장 |

MeshLibrary 만드는 순서: `.glb` 임포트 → MeshLibrary 리소스 생성 → **Add Item from Scene**으로 추가 →
각 아이템 name(`reststop_main` 등)과 위 오프셋 입력. MeshLibrary 에디터에서 프리뷰가 바로 보입니다.

---

## 7. 웹 2D용 스프라이트 · 이음매 타일

| 파일 | 내용 |
|---|---|
| `assets/web_sprites/{모델명}.png` | 23종 전부. **투명 배경 RGBA 768×768**, FOV 34 / pitch −40 / yaw −35, 노을 라이팅 동일 |
| `assets/web_sprites/road_tile_seamless.png` | 512×512, 정투영 탑다운, 2.0 m × 2.0 m, X/Z repeat 시 이음매 없음 |
| `assets/web_sprites/grass_tile_seamless.png` | 512×512, 위와 동일 |
| `assets/web_sprites/manifest.json` | 스프라이트별 `px_per_m`, `ground_anchor_px`, `camera_dist_m`, `bbox_m` |

스프라이트는 모델마다 프레임에 꽉 차게 개별 렌더했기 때문에 `px_per_m`이 서로 다릅니다.
여러 스프라이트를 같은 축척으로 놓으려면 `targetPxPerM / px_per_m` 배율로 그리고,
`ground_anchor_px`(발바닥 기준 픽셀)를 기준점으로 정렬하세요.

```js
const s = targetPxPerM / sprite.px_per_m;
ctx.drawImage(img,
  x - sprite.ground_anchor_px[0] * s, y - sprite.ground_anchor_px[1] * s,
  img.width * s, img.height * s);
```

### 7-1. 축척·앵커 실측 검증 (8차 배치 · `tools/verify_integration.py`)

23종을 **1타일 = 2.0 m** 등각 격자에 실제로 얹어 확인한 값입니다(`tools/integration_report.json`).

| 항목 | 실측 |
|---|---|
| `ground_anchor_px` ↔ 피벗(0,0,0) 재투영 | 최대 0.05 px |
| `px_per_m` ↔ `(size/2)/tan(fov/2) ÷ camera_dist_m` | 최대 0.009 % |
| `bbox_m` X/Z ↔ `game_data` `footprint_tiles` × 2.0 m | 9/9 일치 |
| 겹침 정렬(앵커 y 오름차순 = 먼 것부터) | 겹치는 79쌍 전부 정확 |
| 2D 합성 ↔ 3D .glb 정투영 재렌더 | bbox Δ ≤ 14 px, 무게중심 Δ ≤ 7.2 px |

- **지면 원근 잔차**: 스프라이트는 모델별 원근 카메라(거리 4.0~23.7 m)로 구워져,
  지면 발자국 모서리가 정투영 격자와 최대 **28.6 cm**(본관) 벗어납니다(손님 1.2~1.6 cm).
  피벗·앵커는 정확하므로 단일 배치는 무해하지만, **같은 스프라이트를 반복 타일링하면 이음매가 보입니다**
  → 바닥은 `*_seamless.png`(512 px 정투영)를 `repeat` 하세요.
- **밤 합성(웹)**: `multiply #5c94f5`(채널 곱 0.36/0.58/0.96, alpha 1.0) → 같은 스프라이트
  `overlay` α 0.20 → 가로등 `#ffb26b` alpha 0.22 / R 3.2 m · 처마 `#ffb98a` alpha 0.20 / R 3.0 m
  `lighter` 가산(지면 등각이라 세로 0.62 압축, falloff `(1−(r/R)²)²`).
  3D 밤 렌더 대비 평균 오차: 노을 원본 52.5 → 틴트만 12.2 → +overlay 10.9 → +발광마스크 9.5 (/255).
- Godot(3D)은 위 2D 파라미터와 무관하게 `omni_light_budget = 6` 안에서 7차 배치의 옴니 2개
  (가로등 1.00/3.2 m, 처마 0.65/3.0 m)를 그대로 쓰면 됩니다.


---

## 8. 게임 수치 — `assets/data/game_data.json`

한 파일에 다음이 들어 있습니다(웹 수치 루프에 그대로 연결).

- `economy` — 하루 길이, 시작 자본, 평판·팁 계수
- `vehicles.sedan` / `suv` / `bus` — `stop_weight`, `passengers_min/max`, `stay_sec_min/max`,
  `spend_min/max`, `leave_conditions`(`wait_sec` · `no_parking` · `sold_out`), 모델·스프라이트 경로
- `facilities` — 본관·가판대·주차면·정자·가로등·벤치의 1레벨 수치와 업그레이드 비용/효과, 유지비
- `facilities.restroom` / `facilities.storage` (5차) — 부속 건물 2종의 1레벨 수치를 `level_1` 중첩 없이 시설 레벨에 바로 넣었습니다
  (`build_cost`·`repair_cost`·`maintenance_cost_per_day`·`unlock_chapter`·`footprint_tiles`·`power_use` + 화장실 청결도 키, 창고 재고 키). 숫자는 제안값, 키는 확정
- `decor.signage` (6차) — 안내 표지판 3종은 **`facilities` 가 아니라 `decor` 아래**입니다. `display_name`·`model`·`sprite`·
  `footprint_tiles`·`build_cost`·`maintenance_cost_per_day`·`unlock_chapter`·`satisfaction_bonus` + `signpost.directions`(색상 코딩표),
  `sign_sunset.panel_text`("노을전망")가 들어 있고, 수치는 뮤즈 지정값(8,000 / 6,000 / 15,000 · 유지비 0 · 1/1/2챕터 · [1,1]/[1,1]/[2,1] · 0.02/0.01/0.03)입니다
- `intro` — 초반 4컷 병맛 인트로(컷별 제목·지문·대사)
- `bubbles` — 손님 말풍선(입장/주문/만족/대기짜증/노을/이탈/떠남)
- `web_hints` — 타일 높이·스프라이트 축척·이음매 사용법 요약

---

## 9. 검증 결과 (`python3 tools/validate_models.py`)

| 모델 | X | Y | Z | 결과 |
|---|---|---|---|---|
| reststop_main | 8.00 | 4.57 | 6.00 | OK |
| snack_stall | 4.00 | 2.89 | 4.00 | OK |
| car_sedan | 1.60 | 1.40 | 3.40 | OK |
| car_suv | 1.75 | 1.55 | 3.70 | OK |
| car_bus | 2.00 | 2.30 | 5.20 | OK |
| parking_tile | 2.00 | 0.14 | 4.00 | OK |
| road_tile | 2.00 | 0.14 | 2.00 | OK |
| grass_tile | 2.00 | 0.14 | 2.00 | OK |
| tree_pine | 1.90 | 2.88 | 1.90 | OK |
| tree_autumn | 1.90 | 3.14 | 1.90 | OK |
| gazebo | 4.00 | 4.61 | 4.00 | OK |
| props_streetlamp | 1.41 | 3.32 | 0.87 | OK |
| props_bench | 1.75 | 0.94 | 0.59 | OK |
| restroom | 2.00 | 2.94 | 2.00 | OK |
| storage | 4.00 | 2.85 | 2.00 | OK |
| signpost | 2.00 | 2.54 | 2.00 | OK |
| sign_parking | 2.00 | 2.51 | 2.00 | OK |
| sign_sunset | 4.00 | 2.61 | 2.00 | OK |

검사 항목(전부 통과, 오류 0건):
- GLB 컨테이너 헤더/청크 길이 일치, `asset.version == 2.0`
- 모든 프리미티브에 `POSITION` / `NORMAL` / `COLOR_0` 존재, 인덱스 범위 정상
- 노멀 단위길이(±1e-4), `COLOR_0` ∈ [0,1], **퇴화 삼각형 0개**
- 와인딩 일관성(면 노멀 vs 기하 노멀 일치율 **99.9% 이상**)
- 스펙 대비 실측 크기 오차 **≤ 2 mm**, 피벗 규칙(X/Z 중심 0, min Y = 0) 충족
- 타일 모델(본관·가판대·주차면·정자·도로·잔디·화장실·창고·표지판 3종)의 발자국이 2.0 m 정수배
- `game_data.json`이 참조하는 모델·스프라이트 38개 경로 존재, 스프라이트 PNG ≥ 512 px · RGBA
- 부속 건물 시설 키 전체 존재·`seats` 0·값 범위·`footprint_tiles` ↔ 실측 크기 일치·`level_1` 중복 금지
- 안내 표지판 3종의 **높이 밴드**(2.2~2.6 / 2.2~2.7 / 2.4~3.0 m)와 **머티리얼 화이트리스트**(새 머티리얼 0개)
- `decor.signage` 키 전체 존재·**뮤즈 지정값 일치**·`footprint_tiles` ↔ 실측 크기·model/sprite 경로·manifest 등록·`facilities` 중복 금지
- `pygltflib` 파싱 성공, `trimesh` 씬 로드 성공(빈 지오메트리 0, NaN 없음)
  - 두 리더가 **설치되지 않은 환경에서는 SKIP** 으로 표시하고 자체 검사만으로 exit 0 (뮤즈 환경에서도 그대로 통과)

재생성: `python3 tools/build_models.py` → `python3 tools/validate_models.py` → `python3 tools/render_preview.py` → `python3 tools/render_sprites.py`

---

## 10. 성능 예산 / 주의점

- 23종 합계 **36,292 삼각형** — 모바일(스냅드래곤 중급)에서 수백 개 배치해도 문제 없는 수준.
- 반투명 없음(`M_Glass`도 불투명) → 정렬 이슈 없음.
- 알전구는 모델 하나당 10~40개 수준의 작은 구(6×3 세그먼트)라 버텍스 부담이 적습니다.
- 그림자: `DirectionalLight3D` 하나만, `max_distance 45 m` 권장.
- `reststop_main` 높이 4.57 m · `gazebo` 4.61 m — 지붕이 큰 랜드마크이므로 뒤에 다른 오브젝트를 붙일 때
  처마 높이(본관 2.7 m / 정자 2.6 m)를 기준으로 하세요.
- `car_bus`는 길이 5.2 m라 주차면(1×2 = 2×4 m)에 들어가지 않습니다. 도로(`road_tile`) 위 정차 또는
  버스 전용 3×2 칸을 따로 두세요.
