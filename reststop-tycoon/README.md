# 휴게소 타이쿤 — 샘플 3D 에셋 (Godot 4 · 웹)

「시골 휴게소 힐링 타이쿤」 샘플 씬용 **로우폴리 복셀풍 미니어처 13종 + 손님 캐릭터 4종(2차 배치) + 본관 2레벨 외관 1종(3차 배치) + 시간대 배경 레이어 14종(4차 배치) + 부속 건물 2종(5차 배치) + 안내 표지판 3종(6차 배치)**과,
그 표지판 배치 장면을 **낮·노을·밤**으로 다시 렌더한 **야간 연출 검증 프리뷰(7차 배치)**이고,
**9차 배치에서 이 에셋들로 만든 모바일 플레이어블 웹 프로토타입**이 이 폴더에서 바로 실행되고,
**10차 배치에서 버스 단체 연출 · 4시간대 배경 지연 로딩 · 초반 밸런스를 다듬었고,**
**11차 배치에서 지평선 안개 블렌딩 · 접지 그림자 · 합성 사운드(BGM/SFX) · 시설 5레벨 · 버스 러시 · 일일 목표를 넣었습니다.**
아기자기한 블록형 3D, 따뜻한 나무·기와·아스팔트 톤, 노을 조명에 맞춘 알전구/창문 발광을 포함합니다.
같은 에셋을 웹(2D 스프라이트)에서도 쓸 수 있게 **투명 배경 PNG 스프라이트 + 이음매 없는 바닥 타일**을 같이 넣었습니다.

| 에셋 | 크기 (m) | 타일 | 미리보기 |
|---|---|---|---|
| `reststop_main.glb` — 휴게소 본관 (1레벨) | 8.00 × 4.57 × 6.00 | 4 × 3 | ![](previews/reststop_main.png) |
| `reststop_main_lv2.glb` — 휴게소 본관 2레벨 | 8.00 × 6.90 × 6.00 | 4 × 3 | ![](previews/reststop_main_lv2.png) | ![](previews/reststop_main.png) |
| `snack_stall.glb` — 간식 가판대 | 4.00 × 2.89 × 4.00 | 2 × 2 | ![](previews/snack_stall.png) |
| `restroom.glb` — 화장실 (5차) | 2.00 × 2.94 × 2.00 | 1 × 1 | ![](previews/restroom.png) |
| `storage.glb` — 창고 (5차) | 4.00 × 2.85 × 2.00 | 2 × 1 | ![](previews/storage.png) |
| `signpost.glb` — 이정표 (6차) | 2.00 × 2.54 × 2.00 | 1 × 1 | ![](previews/signpost.png) |
| `sign_parking.glb` — 주차 입구 표지 (6차) | 2.00 × 2.51 × 2.00 | 1 × 1 | ![](previews/sign_parking.png) |
| `sign_sunset.glb` — 노을 전망 안내판 (6차) | 4.00 × 2.61 × 2.00 | 2 × 1 | ![](previews/sign_sunset.png) |
| `car_sedan.glb` — 소형 세단 | 1.60 × 1.40 × 3.40 | — | ![](previews/car_sedan.png) |
| `car_suv.glb` — SUV | 1.75 × 1.55 × 3.70 | — | ![](previews/car_suv.png) |
| `car_bus.glb` — 관광버스 | 2.00 × 2.30 × 5.20 | 1 × 2.6 | ![](previews/car_bus.png) |
| `parking_tile.glb` — 주차면 | 2.00 × 0.14 × 4.00 | 1 × 2 | ![](previews/parking_tile.png) |
| `road_tile.glb` — 아스팔트 도로 | 2.00 × 0.14 × 2.00 | 1 × 1 | ![](previews/road_tile.png) |
| `grass_tile.glb` — 잔디 | 2.00 × 0.14 × 2.00 | 1 × 1 | ![](previews/grass_tile.png) |
| `tree_pine.glb` — 소나무 | 1.90 × 2.88 × 1.90 | 1 × 1 | ![](previews/tree_pine.png) |
| `tree_autumn.glb` — 단풍나무 | 1.90 × 3.14 × 1.90 | 1 × 1 | ![](previews/tree_autumn.png) |
| `gazebo.glb` — 전망대 정자 | 4.00 × 4.61 × 4.00 | 2 × 2 | ![](previews/gazebo.png) |
| `props_streetlamp.glb` — 가로등 | 1.41 × 3.32 × 0.87 | — | ![](previews/props_streetlamp.png) |
| `props_bench.glb` — 나무 벤치 | 1.75 × 0.94 × 0.59 | — | ![](previews/props_bench.png) |
| `npc_traveler.glb` — 배낭 여행객 | 0.66 × 1.24 × 0.60 | — | ![](previews/npc_traveler.png) |
| `npc_driver.glb` — 버스 기사님 | 0.73 × 1.27 × 0.46 | — | ![](previews/npc_driver.png) |
| `npc_hiker.glb` — 등산객 | 0.72 × 1.23 × 0.54 | — | ![](previews/npc_hiker.png) |
| `npc_office.glb` — 출장 직장인 | 0.75 × 1.28 × 0.41 | — | ![](previews/npc_office.png) |

그리드 배치 검증 장면: `previews/scene_grid_test.png`
(본관 + 가판대(본관 옆 전면) + 도로 + 주차면 + 버스/SUV/세단 + 나무 + 정자 + 소품 + 손님 4종 배치)
손님 사용 장면 클로즈업: `previews/scene_npcs.png`
(가판대 `npc_traveler` · 본관 앞 `npc_office` · 버스 옆 `npc_driver` · 정자로 가는 `npc_hiker`)
본관 1레벨 ↔ 2레벨 비교 장면: `previews/scene_lv1_vs_lv2.png`
(같은 4×3타일 발자국에 나란히 세운 `reststop_main` 4.57 m 와 `reststop_main_lv2` 6.90 m)
부속 건물 배치 장면: `previews/scene_annexes.png`
(본관 2레벨 좌우에 화장실(1×1타일)·창고(2×1타일) + 손님·가로등·벤치)
안내 표지판 배치 장면: `previews/scene_signage.png`
(이정표는 본관 입구 앞, 주차 표지는 주차장 입구 모서리, 전망 안내판은 정자 가는 길목 — 차량·손님·정자와 함께)
배경 레이어 위 노을 풀 씬: `previews/scene_bg_sunset.png` (하늘+산+도로 원경 위에 본관 2레벨·간식 코너·차량·손님·나무·가로등)
4시간대 비교(아침·낮·노을·밤 2×2): `previews/scene_bg_4times.png`
낮·노을·밤 3단 비교(표지판 배치 장면, 같은 카메라): `previews/scene_day_sunset_night.png`
밤 전체 장면 / 밤 표지판 3종 클로즈업 / 노을→밤 전환 5단: `previews/scene_night.png` · `previews/scene_night_signs.png` · `previews/scene_dusk_transition.png`
밤 옴니 후보안 비교(발광만 ↔ 웜 포인트 2개): `previews/scene_night_omniproposal_compare.png`
웹 통합 검증(23종 축척·앵커 정렬 디버그 시트): `previews/integration_anchor_grid.png`
밤 스프라이트 톤 검증(노을→틴트→overlay→가로등 풀 / 개체별 정답 대조): `previews/integration_night_sprites.png`
밤 표지판 3종 확대(육안 가독 검수): `previews/integration_night_signs.png`

## 규격 요약

- **1 타일 = 2.0 m × 2.0 m**, 단위는 미터
- **피벗 = 바닥 · 발자국 중앙** (`bbox_min.y = 0`, X/Z 중심 `= 0`) → 노드를 `(x, 0, z)`에 놓으면 바닥에 딱 붙습니다
- **정면 = +Z** (간판·출입구·카운터가 보이는 쪽), 합의된 카메라 리그(yaw −35°)가 +Z 쪽에서 봅니다
- **플랫 셰이딩**(면별 노멀) + **COLOR_0 선형 버텍스 컬러** → 색은 메시에 들어 있고 머티리얼은 흰 base
- 발광: `KHR_materials_emissive_strength` (창문 1.15, 알전구 3.0, 헤드라이트 3.5, 테일라이트 3.0)
- **손님 캐릭터 4종**: 약 2.6등신 치비 비율, 키 **1.23~1.28 m**(검사 허용 1.15~1.35 m), 1×1 m 안에 서는 발자국
  (세단 1.40 m·벤치 좌판 0.45 m·가판대 카운터 0.95 m 옆에 세워도 비율이 맞습니다)
- **바닥 타일 높이**: `road_tile`·`grass_tile`은 두께 0.14 m → `y = −0.14`에 놓으면 표면이 정확히 `y = 0`.
  `parking_tile`은 얇은 패드(상면 ≈ 0.04)라 `y = 0`에 놓습니다.

## 폴더

```
assets/models/        23종 .glb (시설·차량·타일·소품 13 + 손님 4 + 본관 2레벨 1 + 부속 건물 2 + 표지판 3)
assets/godot_spec/    scene_spec.md (규격서) · sunset_lighting.gd (노을 리그) · shadow_blob_decal.png
assets/web_sprites/   23종 투명 PNG(768px) + road/grass 이음매 타일(512px) + manifest.json
assets/web_sprites/backgrounds/   시간대 배경 14종 (하늘 4 · 산 5 · 도로 5, 1080×1920 RGBA)
assets/data/          game_data.json (차량 밸런스 · 시설 수치 · 손님 4종 · 시간대 4종 · 인트로 4컷 · 말풍선)
previews/             노을 라이팅 오프스크린 렌더 (z-buffer, 실제 .glb 로드) + 배경 합성 씬
tools/                glb_builder.py · build_models.py · validate_models.py
                      render_preview.py · render_sprites.py
                      build_backgrounds.py · render_scene_bg.py · patch_bg_data.py
                      render_times.py (낮·노을·밤 검증 렌더 · tools/night_report.json)
                      verify_integration.py (23종 축척·앵커 + 밤 톤 통합 검증 · tools/integration_report.json)
```

## 웹에서 쓰기 (2D 스프라이트)

- `assets/web_sprites/{모델명}.png` — **투명 배경 RGBA 768×768**, 고정 카메라 FOV 34 / pitch −40 / yaw −35,
  프리뷰와 같은 노을 라이팅. 파일명은 `.glb`와 동일합니다(`car_bus.png` 등).
- `assets/web_sprites/road_tile_seamless.png` · `grass_tile_seamless.png` — **512×512 정사각, 정투영 탑다운**.
  2.0 m × 2.0 m 를 덮고, X/Z 양방향으로 `repeat` 하면 이음매가 보이지 않습니다.
- `assets/web_sprites/manifest.json` — 스프라이트별 `px_per_m`(피벗 평면 기준 축척)과
  `ground_anchor_px`(발바닥 기준 픽셀)가 들어 있어 여러 스프라이트를 같은 축척으로 정렬할 수 있습니다.

```js
// 예: 같은 축척으로 두 스프라이트 맞추기 (targetPxPerM 기준)
const s = targetPxPerM / sprite.px_per_m;
ctx.drawImage(img, x - sprite.ground_anchor_px[0] * s, y - sprite.ground_anchor_px[1] * s, W * s, H * s);
```

## Godot 4에서 쓰기

1. `assets/models/*.glb`를 프로젝트로 드래그 (임포트 옵션: Ensure Tangents 끔, LOD 끔, **Vertex Color Is sRGB 끔**)
2. `assets/godot_spec/sunset_lighting.gd`를 빈 `Node3D`에 붙이면 `CameraRig/Camera3D`,
   `SunsetSun`, `WorldEnvironment`가 자동으로 만들어집니다 (FOV 34 / pitch −40 / yaw −35 / 노을 #ffb07a)
3. 모델을 `(2.0 × (i + Nx/2), 0, 2.0 × (j + Nz/2))` 위치에 배치 → 타일 그리드에 정확히 맞습니다
4. GridMap을 쓴다면 `cell_size = (2,2,2)`, 아이템 오프셋 `((Nx−1), 0, (Nz−1)) × cell/2`
5. 바닥 타일은 `road_tile`/`grass_tile`을 `y = −0.14`에, `parking_tile`을 `y = 0`에 놓습니다

자세한 수치·검증 결과는 **[assets/godot_spec/scene_spec.md](assets/godot_spec/scene_spec.md)** 참고.

## 재생성 · 검증

```bash
pip install -r requirements.txt     # numpy, matplotlib, Pillow (pygltflib·trimesh는 선택)
python3 tools/build_models.py       # .glb 생성 (numpy만 필요, glTF 2.0 바이너리 직접 작성)
python3 tools/validate_models.py    # 자체 파서 + (있으면) pygltflib·trimesh 검증 → 오류 0건
python3 tools/render_preview.py     # previews/*.png 재렌더 (z-buffer 소프트웨어 렌더러)
python3 tools/render_sprites.py     # assets/web_sprites/*.png 재렌더 (투명 PNG + 이음매 타일)
python3 tools/build_backgrounds.py  # assets/web_sprites/backgrounds/*.png 재생성 (하늘 4 + 산 + 도로 원경)
python3 tools/render_scene_bg.py    # previews/scene_bg_sunset.png · previews/scene_bg_4times.png 재합성
python3 tools/render_times.py       # previews/scene_day_sunset_night.png 등 낮·노을·밤 검증 프리뷰 + tools/night_report.json
python3 tools/verify_integration.py # previews/integration_anchor_grid.png · integration_night_sprites.png · integration_night_signs.png + tools/integration_report.json
```

`validate_models.py`는 **pygltflib / trimesh가 설치되지 않은 환경에서도 exit 0** 입니다.
그 두 리더는 두 번째 의견일 뿐이라, 없으면 `SKIP`으로 표시하고 자체 glTF 파서·지오메트리 검사·
스펙 크기·피벗 규칙 검사만으로 판정합니다(`pip install pygltflib trimesh` 하면 삼중 검증).
추가로 `assets/data/game_data.json`이 참조하는 모델·스프라이트 경로 존재 여부와
스프라이트 PNG의 512px 이상·RGBA 여부도 같이 검사합니다.

검증 항목: GLB 컨테이너/청크 길이, accessor·인덱스 범위, 단위 노멀, COLOR_0 범위,
**퇴화 삼각형 0개**, 와인딩 일관성 99.9% 이상, 스펙 대비 크기 오차 ≤ 2 mm, 피벗 규칙,
타일 정합, 데이터 참조, (설치 시) pygltflib·trimesh 로드.

## 본관 2레벨 외관 (3차 배치)

`reststop_main_lv2.glb` 은 1레벨 `reststop_main.glb` 과 **같은 4×3타일 발자국(8.00 × 6.00 m)**, 같은 피벗·정면·머티리얼로 만든
증축 외관입니다. 1레벨의 벽체·창·출입구·3단 계단은 그대로 두고 그 위에 한 층을 얹어, 발자국은 그대로인데 실루엣만 확실히 커집니다(4.57 m → 6.90 m).

- **2층 증축**: 1층 지붕(기와 스커트 + 처마 서까래) 위로 2층 회벽 + 목재 프레임, 전면에 가로로 긴 **목재 발코니**
  (난간·발코니 기둥·손님 테이블 2개 + 따뜻한 등롱 4개)를 내밀고, 2층 앞면에는 **불 켜진 미서기문**과 좌우 창을 둡니다.
- **확장 간판**: 발코니 난간 중앙에 1레벨보다 큰 목재 프레임 간판(3.44 m) + 전구 9개 + 양끝 등롱 — 입구 위에서 바로 보입니다.
- **측면 외부 계단**: -X 측면 데크에서 발코니 앞모서리까지 올라가는 14단 오픈 트레드 계단(난간·지지 기둥·스트링거),
  발코니 끝 난간에는 계단이 닿는 **게이트**를 비워 둡니다.
- **7단 기와지붕**: 1레벨과 같은 조판 방식에 처마 알전구(앞 17 + 측면 11×2), 매다는 등롱 2쌍, 용마루 양끝 장식 + 발광 구슬.
- 머티리얼은 기존 4종(`M_Surface`·`M_Wood`·`M_EmissiveWindow`·`M_EmissiveWarm`)만 씁니다(새 머티리얼 0개).
- 웹은 `reststop_main_lv2.png`(768×768 RGBA) + `manifest.json` 항목으로 같은 방식(`px_per_m` 53.0, `ground_anchor_px`)으로 올리면 됩니다.
- `game_data.json` 의 `facilities.main_hall.level_2` 에 `model`·`sprite`·`seats_delta: 6`·`service_time_delta_sec: -1.0` 와
  합산값(`seats: 18`, `serve_sec_per_customer: 5.0`)을 넣고, `upgrades[0].visual = "level_2"` 로 연결했습니다(최종 밸런스는 웹판에서 확정).
- `validate_models.py` 가 **2레벨 높이 > 1레벨**과 **level_2 델타 ↔ 절대값 일치**를 같이 검사합니다.

## 부속 건물 (5차 배치)

본관 옆에 붙는 작은 건물 2종입니다. 둘 다 발자국이 **2.0 m 타일 정수배**라 그리드에 그대로 놓이고,
피벗(바닥·중앙)·정면(`+Z`)·머티리얼 규칙은 다른 모델과 같습니다. **새 머티리얼은 0개** —
`M_Surface`·`M_Wood`·`M_EmissiveWindow`·`M_EmissiveWarm` 만 씁니다(청회색 슬레이트·강판 톤은 `COLOR_0` 버텍스 컬러).

| 모델 | 실측 bbox (m) | 타일 | 삼각형 | 포인트 |
|---|---|---|---|---|
| `restroom.glb` — 화장실 | 2.00 × 2.94 × 2.00 | 1 × 1 | 2,036 | 남녀 2칸·문 2개(남 파랑/여 로즈 픽토그램), 청회색 슬레이트 6단 지붕, 타일 웨인스코트, 처마 홈통·다운스파우트, 루버 환기창(발광), 앞벽등 2개, 처마 명판 |
| `storage.glb` — 창고 | 4.00 × 2.85 × 2.00 | 2 × 1 | 2,632 | 문 1개(미서기 철판문+레일·롤러, 상단 창 3칸 발광), 널판 벽+철판 스트랩, 높은 루버창, **골강판 단슬로프 지붕**(앞처마가 하역 데크를 덮음), 박스 더미·드럼통 2개·손수레 |

- **화장실**: 지붕만 본관 기와와 다른 청회색 슬레이트로 확실히 구분되고, 벽등·문 창이 발광해 밤에도 입구가 보입니다.
  문 2개는 각각 폭 0.56 m·높이 1.74 m, 문 위 판은 왼쪽 파랑(남)·오른쪽 로즈(여)입니다.
- **창고**: 지게차는 2레벨 업그레이드 소품으로 보류하고, 1레벨에는 **박스·드럼통·손수레**만 넣었습니다.
  지붕은 6단 얕은 슬로프 + 12줄 골(코러게이션)이라 철판으로 읽힙니다.
- `game_data.json > facilities.restroom` / `facilities.storage` 에 뮤즈가 확정한 **1레벨 수치 키를 시설 레벨에 바로** 넣었습니다
  (`level_1` 중첩 없음 — 본관·가판대와 다른 점이니 웹 수치 루프에서 `facilities.restroom.build_cost` 처럼 바로 읽으세요).

| 키 | restroom | storage |
|---|---|---|
| `build_cost` / `repair_cost` / `maintenance_cost_per_day` | 60,000 / 12,000 / 2,500 | 45,000 / 9,000 / 1,200 |
| `unlock_chapter` / `footprint_tiles` / `power_use`(kW) | 1 / [1, 1] / 0.6 | 2 / [2, 1] / 0.4 |
| `seats` | 0 | 0 |
| 전용 키 | `capacity_users_per_hour` 120 · `cleanliness_decay_per_hour` 6 · `cleaning_time_min` 30 · `complaint_threshold` 40 · `satisfaction_bonus` 0.10 | `storage_capacity` 120 · `spoilage_reduction_pct` 25 · `restock_speed_bonus_pct` 30 |

- 화장실 청결도는 **0~100 스케일**로 게임 시간당 6씩 떨어지고, `cleaning_time_min`(게임 분) 청소 액션으로 회복합니다.
  `complaint_threshold`(40) 아래로 내려가면 손님 불만·평판 하락으로 물립니다. 1게임일 = 24게임시간 = 300초 기준입니다.
- 수치는 **제안값**입니다(키는 뮤즈 확정). 웹판 밸런스에서 숫자만 바꾸면 됩니다.
- `validate_models.py` 가 화장실·창고의 **필수 키 전체·seats 0·값 범위·footprint_tiles ↔ 실측 크기 일치·`level_1` 중복 금지**를 검사합니다(오류 0건).
- 배치 예: 본관 2레벨 `(0, 0, -3.0)` 기준으로 화장실 `(-5.5, 0, 0.4)`, 창고 `(5.4, 0, 0.7)` — `previews/scene_annexes.png`.

## 안내 표지판 (6차 배치)

길 안내용 표지판 3종입니다. 발자국은 **2.0 m 타일 정수배**(1×1 · 1×1 · 2×1)이고,
피벗(바닥·중앙)·정면(`+Z`)·플랫 셰이딩·`COLOR_0` 규칙은 다른 모델과 같습니다.
**새 머티리얼은 0개** — `M_Surface`·`M_Wood`·`M_EmissiveWindow`·`M_EmissiveWarm` 만 씁니다.

| 모델 | 실측 bbox (m) | 타일 | 삼각형 | 포인트 |
|---|---|---|---|---|
| `signpost.glb` — 이정표 | 2.00 × 2.54 × 2.00 | 1 × 1 | 648 | 나무 지주 + **3방향 날개**(화장실 파랑 −X · 주차 청록 +X · 정자 주황 +Z), 날개마다 계단형 복셀 화살촉 + 발광 픽토그램, 지주 상단 작은 발광등 |
| `sign_parking.glb` — 주차 입구 표지 | 2.00 × 2.51 × 2.00 | 1 × 1 | 472 | 철제 지주 + 아스팔트 발판(흰 주차선 모서리), 큰 **P** 픽토그램 + 진입 방향 화살표 패널, 상단 등 + 패널 하향등 + 테두리 백라이트 |
| `sign_sunset.glb` — 노을 전망 안내판 | 4.00 × 2.61 × 2.00 | 2 × 1 | 2,292 | 두 기둥 + 게시판: **노을 그림 패널**(하늘 7단·해·능선 3겹·도로·소나무·구름) + **벤치 방향 화살표 밴드** + 매다는 명판 `노을전망` + 얕은 목조 지붕·처마등 2개 |

- **글자는 픽토그램 + 색상 코딩만**: 작은 화면에서 한글은 뭉개지고 픽토그램은 언어 무관이라
  화장실(파랑)·주차(청록)·정자·벤치(주황)로 구분합니다. 한글은 노을 게시판 명판 `노을전망` 4자만 넣었고,
  읽지 않아도 그림만으로 뜻이 통합니다.
- **발광**: 지주 상단 등과 픽토그램 획은 `M_EmissiveWarm`(3.0), 노을 게시판의 해·하늘 판은
  더 부드러운 `M_EmissiveWindow`(1.15)를 씁니다. 주차 표지의 큰 `P` 는 **어두운 청록**으로 두고
  패널 테두리·상단 등·하향등이 빛나게 했습니다 — P 획 자체를 3.0 발광으로 두면 블룸에서 흰 덩어리로
  날아가 글자가 사라져서, 실제 발광 주차 표지처럼 "밝은 판 + 어두운 글자"로 뒤집었습니다.
- **바닥 포장 패드**가 발자국을 정확히 채우므로 `normalize` 배율이 1.0이고 늘어나지 않습니다.
- `game_data.json > decor.signage` (v1.5.0) — **`facilities` 가 아니라 `decor` 아래**입니다.

| 키 | 표시명 | build_cost | maintenance/일 | unlock | footprint | satisfaction_bonus |
|---|---|---|---|---|---|---|
| `signpost` | 이정표 | 8,000 | 0 | 1 | [1, 1] | 0.02 |
| `sign_parking` | 주차 입구 표지 | 6,000 | 0 | 1 | [1, 1] | 0.01 |
| `sign_sunset` | 노을 전망 안내판 | 15,000 | 0 | 2 | [2, 1] | 0.03 |

수치는 **뮤즈 지정값 그대로**입니다(밸런스는 웹판에서 조정). `signpost` 항목에는 색상 코딩표(`directions`)와
발광 설명이, `sign_sunset` 에는 `panel_text: "노을전망"` 이 같이 들어 있습니다.
- `validate_models.py` 가 **세 모델의 높이 밴드(2.2~2.6 / 2.2~2.7 / 2.4~3.0 m)·머티리얼 화이트리스트**와
  **`decor.signage` 키·지정값 일치·footprint_tiles↔실측 크기·model/sprite 경로·manifest 등록·
  `facilities` 중복 금지**를 검사합니다(오류 0건).
- 배치 예: 본관 2레벨 `(0, 0, -3.2)` 기준으로 이정표 `(-1.05, 0, 1.65)`(입구 앞),
  주차 표지 `(-7.0, 0, 0.10)`(주차장 입구 모서리), 전망 안내판 `(4.20, 0, 3.85)`(정자 가는 길목) — `previews/scene_signage.png`.

## 밤·가로등 연출 검증 (7차 배치)

6차 표지판 배치 장면(`previews/scene_signage.png`)을 **같은 구도·같은 카메라**(목표 `(0.35, 1.15, 3.2)` ·
거리 25.5 m · FOV 34 / pitch −35 / yaw −35)로 **낮·노을·밤** 세 번 렌더해 야간 연출을 검증했습니다.
**모델·머티리얼·스프라이트·데이터는 하나도 바꾸지 않았고**(새 머티리얼 0개), 조명 값만 시간대별로 갈아끼웠습니다.

- **조명 출처**: `assets/data/game_data.json > time_of_day` 의 `sun_color` · `ambient_color` ·
  `ambient_strength` · `light_intensity` · `lantern_on` · `window_glow` · `fog_color`.
  값은 **승인된 노을 리그(`render_preview.py`) 대비 상대값**으로 환산해 씁니다
  (예: 밤 `light_intensity` 0.35 / 노을 0.9 → 태양광 0.39배, 색은 `#9fb0d8`).
- **점등 규칙**: `lantern_on` 이 `M_EmissiveWarm`(가로등·처마 알전구·표지판 등·전조등)의 ON/OFF,
  `window_glow > 0` 이 `M_EmissiveWindow`(창문·노을 패널)의 ON/OFF 입니다.
  발광 세기(3.0 / 1.15)는 머티리얼 속성이라 시간대와 무관하게 그대로 둡니다.
  → 낮은 전부 OFF, 노을·밤은 ON. 그래서 노을→밤 경계에서 **발광이 꺼졌다 켜지는 팝이 없습니다.**
- 검증용 렌더러는 `tools/render_times.py` (같은 z-buffer·톤커브·블룸, 조명 상수만 프리셋).
  노을 패널이 기존 승인 프리뷰와 **픽셀 평균차 0.54/255(p99 1.0)** 로 일치하는 것을 확인했습니다.

### 1) 표지판 3종 야간 식별성

| 표지판 | 밤 장면 휘도(0~1) | 대비 | 판정 |
|---|---|---|---|
| `signpost` 이정표 | 날개 면 0.25 / 픽토그램 획 0.83 | 약 **7.5:1** | 화장실(파랑)·주차(청록)·정자(주황) **3/3 식별** |
| `sign_parking` 주차 표지 | 패널 면 0.49 / **P 획 0.21** | 약 **3.0:1** (노을 3.0:1) | **P 식별 OK** — 밝은 판 + 어두운 청록 글자 반전이 밤에도 유효 |
| `sign_sunset` 노을 안내판 | 명판 0.53 / `노을전망` 글자 0.05 | 약 **5.5:1** (노을 11:1) | 명판·노을 그림·벤치 화살표 모두 식별 |

- **블룸 번짐 없음**: 밤 장면의 표지판·본관·정자·가로등·손님 박스에서 **포화(≥0.985) 픽셀 0.00%**.
  오히려 노을 패널이 더 뜹니다(본관 박스 23.9% · 이정표 박스 12.2% — 따뜻한 태양광 + 크림색 벽).
  즉 **밤에 발광을 낮출 이유가 없습니다**(strength 조정 불필요).
- 근거 이미지: `previews/scene_night_signs.png`, 개별 `previews/scene_night_signpost.png` ·
  `scene_night_sign_parking.png` · `scene_night_sign_sunset.png`, 수치 `tools/night_report.json`.

### 2) 본관·정자·표지판·가로등 밝기 밸런스 (밤)

| 구역 | 평균 휘도 | p95 | 포화% |
|---|---|---|---|
| 본관 2레벨 | 0.237 | 0.584 | 0.00 |
| 정자 | 0.201 | 0.262 | 0.00 |
| 이정표 | 0.343 | 0.899 | 0.00 |
| 주차 표지 | 0.278 | 0.571 | 0.00 |
| 노을 안내판 | 0.247 | 0.419 | 0.00 |
| 가로등 | 0.263 | 0.454 | 0.00 |
| 손님(등산객) | 0.232 | 0.392 | 0.00 |

- 최고/최저 = 0.343 / 0.201 ≈ **1.7:1** 로, 표지판이 길 안내 역할만큼만 밝고 본관·정자를 덮지 않습니다.
  프레임 평균은 낮 0.668 → 노을 0.546 → 밤 0.216.
- **가로등이 손님·시설을 묻지 않음**: 가로등 바로 옆 등산객(0.232)은 노을 때 0.483에서 52% 수준으로 내려갈 뿐
  형체·색이 그대로 읽히고, 포화 픽셀 0.00%.

### 3) 노을 → 밤 전환 (연속성)

- 조명 파라미터를 선형 보간한 5단(0·25·50·75·100%)에서 프레임 평균은
  **0.546 → 0.495 → 0.428 → 0.341 → 0.217** 로 단조 감소하고, 발광은 전 구간 켜진 상태라 **팝 없음**.
- 다만 구간별 하락률이 9% → 14% → 20% → **36%** 로 뒤로 갈수록 커집니다(어두운 색일수록 sRGB에서 값이 급히 떨어짐).
  웹에서 하늘 PNG를 크로스페이드할 때 **마지막 25%가 '불 끄는' 느낌**으로 몰리므로,
  전환 시간 1.5~2초 + ease-in-out, 또는 중간 `dusk` 스톱(보라빛 하늘 1장)을 두는 편이 자연스럽습니다.
- 중간 프레임의 하늘은 분홍↔남색 선형 보간이라 50% 부근이 탁한 자주색이 됩니다. 하늘만 `multiply` 틴트로
  어둡게 내리거나 dusk 스톱을 끼우면 색이 죽지 않습니다.
- 이미지: `previews/scene_dusk_transition.png`.

### 4) 씬 단계 후보값 (모델 변경 없음 · **아직 씬에 적용하지 않음**)

발광만으로는 **가로등 아래 지면에 빛 웅덩이가 생기지 않습니다**(실제 씬에 옴니/포인트 라이트가 0개).
밤 분위기를 살리려면 아래 2개를 추가하는 것을 후보로 제안합니다(`scene_night_omniproposal_compare.png`).

| 라이트 | 위치 (m) | energy | range | 색 | 비고 |
|---|---|---|---|---|---|
| 가로등 머리 | `(1.60, 3.15, 5.60)` | **1.00** | **3.2 m** | `#ffb26b` | 그림자 OFF(모바일), attenuation 1.0 |
| 본관 처마(입구) | `(0.00, 2.70, -0.15)` | **0.65** | **3.0 m** | `#ffb98a` | 그림자 OFF |

- 더 밝게 갈 때: 가로등 1.30 / 4.0 m, 처마 0.90 / 3.6 m, 이정표 등 0.60 / 2.4 m 까지가 과하지 않은 구간입니다
  (3개로 늘리면 지면 풀이 넓게 번져 밤 느낌이 옅어집니다).
- 옴니 예산은 `sunset_lighting.gd` 의 `omni_light_budget = 6` 이내(2개 사용).
- **웹(2D) 대응**: 같은 자리에 방사형 그라데이션 풀 — 색 `#ffb26b`, alpha 0.20~0.25, 반지름 3.0~3.5 m(1.5~1.75타일),
  `screen`/가산 합성. 스프라이트는 이미 노을 조명으로 구워져 있으므로 밤에는 기존처럼 어둡게+가로등 풀만 얹으면 됩니다.
- `M_EmissiveWarm`(3.0)·`M_EmissiveWindow`(1.15) **strength 는 그대로 두는 것을 권장**합니다.
  그래도 전구 코어의 흰 클리핑이 거슬리면 `M_EmissiveWarm` 3.0 → **2.4**(−20%)가 첫 후보값입니다.


## 웹·Godot 통합 검증 (8차 배치)

`assets/web_sprites/manifest.json` 만으로 **1타일 = 2.0 m** 등각 격자(카메라 yaw −35 / pitch −40)에
23종을 실제로 얹어 보고, 축척·앵커와 밤 톤을 수치로 확인했습니다. 모델·스프라이트·매니페스트·
`game_data.json` 은 **하나도 바꾸지 않았고**(이번 배치는 검증만), 새 검증 도구만 추가했습니다.

```bash
python3 tools/verify_integration.py     # → previews/integration_anchor_grid.png
                                        #   previews/integration_night_sprites.png
                                        #   previews/integration_night_signs.png
                                        #   tools/integration_report.json  (실패 시 exit 1)
```

### 1) 축척 · ground_anchor 정렬 — 23/23 PASS

| 검사 | 결과 |
|---|---|
| `ground_anchor_px` == 피벗(0,0,0) 재투영 | 최대 **0.05 px** |
| `px_per_m` == (size/2)/tan(fov/2) ÷ `camera_dist_m` | 최대 **0.009 %** |
| `bbox_m` X/Z == `game_data` `footprint_tiles` × 2.0 m | **9/9 일치** (본관·가판대·화장실·창고·주차면·정자·표지판 3종) |
| 타일 정수배 발자국 | 12/23 (나머지는 차량·소품·손님 = m 단위 배치) |
| 바닥 타일 실루엣 ↔ 투영 발자국 | `road_tile`·`grass_tile` **≤ 1 px**, `parking_tile` 9 px(패드 베벨+원근) |
| 겹침 정렬(Y-sort) | 겹치는 **79쌍 전부** 앞/뒤 정확, 발자국 타일 충돌 **0건** |
| 상대 크기 비율 | **10/10** (손님 1.23~1.28 m < 세단 1.40 < SUV 1.55 < 버스 2.30, 손님 대비 본관 2레벨 5.5배·화장실 2.35배) |
| 2D 합성 ↔ 같은 배치 3D .glb 정투영 재렌더 | 실루엣 bbox Δ **≤ 14 px(0.54 m)**, 무게중심 Δ **≤ 7.2 px(0.28 m)** |

- **깊이 정렬 = 앵커 y 정렬**: 이 카메라에서 `depth ∝ −screen_y` 라서, 앵커 y 오름차순(= 먼 것부터)으로
  그리면 79쌍 모두 앞 개체가 나중에 그려집니다. 별도 depth 버퍼 없이 `y` 정렬만으로 정확합니다.
- **원근 구이 잔차(중요)**: 스프라이트는 모델마다 `camera_dist_m`(4.0~23.7 m)에서 원근 렌더되어 있어,
  지면이 정투영 등각 격자와 발자국 모서리에서 최대 **28.6 cm**(본관 1레벨, 캔버스 15.4 px @54 px/m)
  어긋납니다. 앵커(피벗) 자체는 0.05 px 로 정확하므로 **단일 배치 건물·차량·손님은 문제 없고**,
  같은 스프라이트를 바둑판처럼 반복하면 이음매가 보입니다 →
  **바닥은 `road_tile_seamless.png`·`grass_tile_seamless.png`(512 px 정투영)를 `repeat`** 하십시오.
- 잔차 크기 순: 본관 28.6 / 본관 lv2 25.1 / 가판대 16.4 / 정자 13.8 cm … 손님 1.2~1.6 cm.
- 배치 시트에는 **2 m 격자선 · 발자국 외곽(청록) · 앵커 십자(빨강) · 발자국 타일수 라벨**이 찍혀 있어
  접지점을 눈으로 바로 대조할 수 있습니다(`previews/integration_anchor_grid.png` ①②③).

### 2) 밤 스프라이트 톤 — 정답(3D 밤 렌더) 대비 실측

정답은 **같은 모델을 `game_data.json > time_of_day` 의 밤 조명으로 다시 구운 스프라이트**입니다
(지오메트리·카메라 동일, 조명만 밤). 여기에 웹 캔버스에서 쓸 수 있는 조합을 맞춰 봤습니다.

| 합성 | 정답 대비 평균 오차(MAE/255) |
|---|---|
| 노을 원본 그대로 (틴트 없음) | 52.5 |
| A. multiply 틴트만 | 12.2 |
| B. multiply + 같은 스프라이트 `overlay` | **10.9** |
| D. multiply + `overlay` + 발광 마스크 복원 | **9.5** |

- **틴트 색은 역산값**: 3D 밤/노을 픽셀비를 10종에서 뽑아 격자 탐색 →
  `night_tint_rgb = #5c94f5` (채널 곱 **0.36 / 0.58 / 0.96**, `multiply`, alpha 1.0).
  같은 방식의 단순 평균값은 `#4e79e6`(0.31/0.47/0.90)였는데, 격자 탐색이 MAE 1.3 더 낮았습니다.
- **overlay 한 번이 핵심**: multiply 만 하면 창문·전구까지 같이 어두워져 밤의 매력이 죽습니다.
  같은 스프라이트를 `overlay` α 0.20 으로 한 번 더 그리면 **밝은 픽셀만 비선형으로 되살아납니다**
  (어두운 면은 그대로, 밝은 면은 ~2배). 추가 애셋 없이 캔버스 2패스로 끝납니다.
- **발광 마스크(선택)**: 가로등·전조등처럼 발광이 강한 스프라이트는 마스크가 확실히 낫습니다
  (streetlamp MAE 18.3 → **11.0**, car_bus 16.0 → **11.8**). 로드 시 1회
  `getImageData` 로 휘도 0.78 이상 픽셀 마스크를 만들면 새 PNG 없이 D 품질이 나옵니다.
- **표지판 3종은 밤 틴트를 약하게 줄 필요 없음** — 마스크(D)로 충분합니다.
  대비비(밝은 면/어두운 면): 주차 P **4.14**(정답 4.17) · 노을 안내판 2.77(정답 3.32) ·
  이정표 1.82(정답 2.55). 확대 시트 `previews/integration_night_signs.png` 에서 픽토그램·`노을전망` 명판이
  모두 읽힙니다(육안 PASS).

```js
// 웹 캔버스 권장 순서 — 플레이필드(지면+스프라이트)를 오프스크린 p 에 그린 뒤
ctx.drawImage(p, 0, 0);                          // 1) 노을 스프라이트 그대로
ctx.globalCompositeOperation = "multiply";
ctx.fillStyle = "#5c94f5";                       // 2) 밤 틴트 (alpha 1.0)
ctx.fillRect(px, py, pw, ph);                    //    플레이필드 영역에만
ctx.globalCompositeOperation = "overlay";
ctx.globalAlpha = 0.20;                          // 3) 창문·전구 되살리기
ctx.drawImage(p, px, py, pw, ph, px, py, pw, ph);
ctx.globalAlpha = 1;
ctx.globalCompositeOperation = "lighter";        // 4) 가로등 가산 풀 (아래 값)
```

### 3) 가로등 가산 풀 (#ffb26b · alpha 0.20~0.25 · R 3.0~3.5 m)

| alpha · R | 지면 평균 휘도 | 포화 픽셀 | 풀 중심 상승 | 이정표 / 등산객 |
|---|---|---|---|---|
| 기준(풀 없음) | 0.219 | 0.00 % | – | 0.314 / 0.363 |
| 0.20 · 3.0 m | 0.225 | 0.00 % | +0.149 | 0.314 / 0.363 |
| 0.25 · 3.0 m | 0.226 | 0.00 % | +0.185 | 0.331 / 0.391 |
| 0.20 · 3.5 m | 0.227 | 0.00 % | +0.150 | 0.332 / 0.372 |
| 0.25 · 3.5 m | 0.229 | 0.00 % | +0.185 | 0.353 / 0.402 |

- 네 조합 모두 **포화 0.00 %** — 가로등이 표지판·손님을 태우거나 묻지 않습니다.
  가장 센 조합에서도 이정표 +11 %, 등산객 +11 % 로 형체·색이 그대로 읽힙니다.
- 권장: **가로등 `#ffb26b` alpha 0.22 / R 3.2 m · 본관 처마 `#ffb98a` alpha 0.20 / R 3.0 m**,
  `lighter` 가산, 지면이 등각이라 세로 **0.62 압축**, falloff `(1−(r/R)²)²`.
  이 값이면 지면 평균 +3~4 %, 풀 중심 +0.15~0.19 로 "가로등 아래 웅덩이"가 보이면서 밤이 옅어지지 않습니다.
- 앵커 위치(월드 m): 가로등 `(2.9, 2.3)` · 본관 처마 `(0.0, 0.6)` — 6차 표지판 씬 기준 오프셋.

### 4) Godot(3D) 쪽 대응

- 위 틴트·풀은 **2D 스프라이트 전용**입니다. 3D 씬은 이미 `render_times.py` 로 검증한
  `time_of_day` 조명(7차 배치)을 그대로 쓰면 되고, 옴니 2개(가로등 1.00/3.2 m, 처마 0.65/3.0 m)를
  같은 자리에 두면 2D 풀과 같은 분포가 됩니다.
- 3D 쪽 축척·앵커는 `(2.0 × (i + Nx/2), 0, 2.0 × (j + Nz/2))` 배치 규칙 그대로 검증됐습니다
  (23종 모두 `bbox_min.y = 0`, X/Z 중심 0 → 1 m 오차 없음).

## 플레이어블 웹 프로토타입 (9차 배치)

`reststop-tycoon/` 폴더를 그대로 GitHub Pages 로 열면 **모바일에서 바로 플레이**됩니다 →
**https://kgy7247.github.io/oi-muse-bunker/reststop-tycoon/**

8차에서 검증한 규칙을 **하나도 바꾸지 않고** 그대로 엔진으로 옮겼습니다. 에셋·매니페스트·`game_data.json` 은
손대지 않았고, 새 파일은 `index.html` · `game.css` · `game.js` 세 개(+ 이 문서와 `previews/web_proto/`)입니다.

| 파일 | 역할 |
|---|---|
| `index.html` | 화면 골격 — 캔버스·상단 HUD·하단 건설 시트·인트로·설정/실측 모달 |
| `game.css` | 모바일 한 손 UI (390×844 세로, safe-area 대응, 가로 스크롤 없음) |
| `game.js` | 등각 렌더러 + 스프라이트 로더 + 밤 톤 + 게임 루프 (외부 라이브러리 0개, 빌드 없음) |
| `audio.js` | 11차 — Web Audio 합성 BGM/효과음 엔진 (음원 파일 0개) |

### 1) 8차 검증값 → 실제 렌더링

- **스프라이트 로더**: `assets/web_sprites/manifest.json` 의 `px_per_m` · `ground_anchor_px` 로 배치.
  화면 스케일 `ppm` 은 판(플롯) 전체가 390 px 폭에 들어오도록 계산해 **1타일 = 2.0 m · 17.3 px/m** 로 고정.
  23종 중 실제 사용 21종(도로·잔디 타일은 seamless 텍스처로 대체).
- **Y-sort**: 엔티티를 `depth = sin(yaw)·x − cos(yaw)·z` 내림차순(먼 것부터)으로 그립니다.
  이 카메라에서 `depth ∝ −screen_y` 라 정렬만으로 앞뒤 가림이 정확합니다(8차 79쌍 검증 그대로).
- **바닥**: `road_tile_seamless.png` · `grass_tile_seamless.png` 를 캔버스 등각 변환 행렬로 `repeat`.
  원근 구이 잔차(28.6 cm)는 단일 배치라 드러나지 않고, 반복 이음매도 생기지 않습니다.
- **밤 톤(런타임, 새 PNG 0장)**: 스프라이트·지면을 **로드 시 1회** `#5c94f5` multiply → 같은 그림 `overlay` α0.20 →
  휘도 `0.78↑` 발광 마스크를 `lighter` 로 복원해 **밤 버전 캔버스를 구워** 둡니다(8차 레시피 그대로, 프레임 비용 0).
  낮↔밤은 두 버전을 α 크로스페이드.
- **가로등·처마 풀**: `#ffb26b` α0.22 / R 3.2 m, `#ffb98a` α0.20 / R 3.0 m, 세로 0.62 압축 `lighter` 가산.
  노을·밤(`lantern_on`)에만 켜집니다.
- **시간대**: `game_data.json > time_of_day` 4종(아침·낮·노을·밤)의 하늘/산/도로 원경을 **페이즈별 1장으로 미리 합성**해
  두고 1.7 s ease-in-out 크로스페이드. 상단 HUD 버튼으로 즉시 전환(선택한 구간으로 게임 시계도 이동), 자동 75초/구간.

### 2) 게임플레이 루프 (모바일 세로 390×844 한 손)

- **인트로**: `game_data.intro` 의 병맛 4컷(퇴사 이튿날 → 관광버스 → 국밥 한 그릇 → 노을)을 만화 패널로 표시, 건너뛰기 가능.
- **건설·업그레이드**: 하단 시트의 건설 칩 → 지도 위 **빈 슬롯이 점선으로 점멸** → 탭하면 완공.
  `restroom` 60,000 · `storage` 45,000 · `gazebo` 160,000 · 표지판 3종 8,000/6,000/15,000 · 벤치 9,000 · 가로등 18,000 (전부 `game_data` 값).
  본관을 탭하면 정보 카드 → **Lv.1 → Lv.2 (180,000원, 외관 `reststop_main_lv2` 로 스왑, 좌석 +6·응대 −1초)**, Lv.3(420,000원, 단가 +15%).
- **차량·손님**: 도로에서 세단/SUV/버스가 `stop_weight`(9차 0.55/0.30/0.15 → **10차 0.60/0.32/0.08**)로 진입 → 빈 주차면(5칸)으로 → 손님 1~4명(버스는 12~30명 중 4명으로 압축 연출)이 내려
  `facility_weights` 대로 본관·가판대·정자로 걸어가 주문 → 응대 → **결제(10차: 차량 1대 총액 ÷ 스프라이트 수 × 손님 배수 × 시설 배수 + 팁)** → 만족 대사 → (35% 확률) 화장실 → 차로 복귀 → 차량 출발.
  주차비 1,000원, 평판 3명마다 +1, 불만 −2.
- **화장실 청결도**: 게임 시간당 6씩 감소(하루 144) → 40 미만이면 손님이 불만. 카드의 **청소하기**(게임 30분 = 실 6.3초)로 100 회복.
- **하루**: 300초 = 24게임시간, 날이 바뀌면 유지비(9차 본관 20,000 + 가판대 8,000 → **10차 42,000 + 14,000** + 지은 시설) 차감·가판대 재고 40 리셋·청결 +6.
- **HUD**: 매출(원)·평판(%)·시계·시간대·청결 게이지, 매출/팁은 머리 위 `+금액` 으로 뜹니다.

### 3) 모바일 390×844 · DPR 2 실측 (Playwright, GitHub Pages 라이브)

| 항목 | 값 |
|---|---|
| 콘솔 에러 | **0건** (경고 0) |
| 네트워크 404 / 4xx | **0건** (39 리소스) |
| 가로 넘침 | `scrollWidth 390 = clientWidth 390`, 세로도 844 고정 |
| 첫 로딩 전송량 | **2,325 KB** (스프라이트 1,223 · 4시간대 배경 1,003 · 코드 76 · JSON 24) |
| 로드 완료 | **약 580 ms** (캐시 없는 첫 방문, 스프라이트 야간 베이크 포함) |
| FPS | **60** (rAF 5초 평균 60.2, 60 Hz 기준 상한) |
| 캔버스 | 780×1688 (=390×844 @DPR2) |
| 스프라이트 | 21종 |

실측값은 게임 안 **⚙ 설정 → 실측** 표와 `window.__rst.perf()` 로 언제든 다시 볼 수 있습니다.

### 4) 캡처 (390×844 @2x)

`previews/web_proto/01_intro.jpg` 인트로 4컷 · `02_day.jpg` 기본 휴게소(낮) · `03_buildmode.jpg` 건설 모드(빈 슬롯 점멸) ·
`04_built.jpg` 화장실·창고·정자·표지판 완공 · `05_traffic.jpg` 차량·손님·매출 · `06_sunset.jpg` 노을 ·
`07_night.jpg` 밤(가로등 풀·창문 발광) · `08_morning.jpg` 아침 · `09_settings.jpg` 설정·실측 표
한 장 요약: `00_sheet_2x2.jpg` (낮·노을·밤·건설 모드 2×2)

10차(라이브 캡처, `previews/web_proto_10/`) — `01_day.jpg` 낮 · `02_traffic.jpg` 차량·손님·매출 ·
`03_bus_group.jpg` **버스 단체 말풍선 + `단체 ×15` 배지** · `04_firstload.jpg` **첫 로딩 1,512.6 KB** 실측 표 ·
`05_sunset.jpg` 노을 · `06_night.jpg` 밤. 한 장 요약 `00_sheet_2x2.jpg`.

### 5) 남은 것 / 다음 배치 후보

- ~~**로딩 용량**~~ → **10차에서 지연 로딩 적용** (2,325 → 1,595 KB, 아래 6절).
- ~~**밸런스**~~ → **10차에서 초반 2~3분 밸런스 조정** (아래 6절).
- ~~**손님 4명 압축**~~ → **10차에서 단체 말풍선·인원 배지로 보완** (아래 6절).
- ~~**사운드 없음**~~ → **11차에서 Web Audio 합성 BGM·효과음 적용** (아래 7절).
- ~~**다 지은 뒤 할 게 없음**~~ → **11차에서 시설 5레벨·버스 러시·일일 목표** (아래 7절).
- ~~**배경·건물이 동동 뜸**~~ → **11차에서 지평선 안개 블렌딩·접지 그림자** (아래 7절).
- **Godot 쪽**: 웹 숫자 확정 뒤로 미룸.

### 6) 10차 배치 — 버스 단체 · 배경 지연 로딩 · 초반 밸런스 (2026-12-14)

뮤즈 확정(작업방 msg 186) 3가지를 그대로 반영했습니다. **에셋·매니페스트 무변경**,
`index.html`·`game.js`·`game_data.json`·이 문서만 수정했습니다.

**① 버스 단체 말풍선 + 인원 배지**
- 손님 스프라이트 상한은 그대로 **최대 4명**(`economy.max_group_sprites` = `vehicles.bus.max_group_sprites` = 4).
  버스 12~30명은 4명으로 압축해 내립니다.
- 버스가 **주차를 마친 순간** 버스 위에 단체 말풍선이 뜹니다 — 문구는 `game_data.bubbles.group`에서 뽑고 `{n}`을 실제 인원으로 치환
  (`🚌 단체 21명 하차!` / `단체 손님 ×28명 도착!` / `28명 단체, 잠깐 쉬어갑니다`). 주차 중에는 **`단체 ×21` 배지**가 계속 붙습니다.
  단체 말풍선은 일반 손님 말풍선에 밀려 사라지지 않게 우선순위(keep)가 있습니다.
- 결제는 **1인 객단가(시설 메뉴 단가) × 손님 배수 × 이 스프라이트가 대표하는 인원(heads = 실제 인원 ÷ 스프라이트 수)** 입니다.
  버스 21명이면 스프라이트 4명이 각각 5.25명분을 계산해 **합계가 21명분**(2.5~8만원)이 됩니다.
  9차는 시설 메뉴 단가를 스프라이트 수(4명)만큼만 받아 버스가 4명분으로 줄어 있었습니다.
- 실측(10분 × 6회): 버스 **1~4대**(도착 46대 중 2~9%), 단체 인원 누적 30~153명.
- 첫 버스는 `economy.first_bus_delay_sec`(75초) 전에는 나오지 않습니다 — 초반 루프가 단체 매출로 건너뛰지 않게.

**② 4시간대 배경 지연 로딩 + 다음 시간대 프리페치**
- 첫 로딩에는 **시작 시간대(낮) 배경 3장만** 받습니다 → **1,595 KB** (9차 2,325 KB 대비 **−31%**, 목표 1.6 MB 달성).
- 첫 화면이 뜬 1.4초 뒤 **다음 시간대 1세트만** 유휴에 프리페치하고, 시간대가 바뀔 때마다 그다음 세트를 이어 받습니다.
  프리페치 세트는 전환 순간에 이미 캔버스로 합성돼 있어 **전환에 네트워크 대기가 없습니다**(실측 프리페치 15~25 ms/세트).
- HUD에서 아직 안 받은 시간대를 바로 누르면 그 세트만 받아 준비되는 대로 전환합니다(전환 로직 동일).
- 계측: ⚙ 설정의 `첫 로딩 전송량`(스냅샷) / `현재 누적`(프리페치 포함) / `배경 시간대 n/4 · 프리페치 …`,
  `window.__rst.perf()`의 `transferKB`(첫 로딩) · `transferNowKB` · `bgPhases` · `prefetched` · `prefetchMs`.

**③ 초반 2~3분 밸런스**
| 항목 | 9차 | 10차 |
|---|---|---|
| 시작 자금 | 150,000 | **60,000** |
| 차량 스폰 간격 | 6.5~11.5초 고정 | **11~17초** (주차칸이 비면 6~9초로 앞당김) |
| 차량 비중 (세단/SUV/버스) | 0.55 / 0.30 / 0.15 | **0.60 / 0.32 / 0.08** |
| 체류 (세단/SUV/버스) | 8~16 / 12~22 / 25~45초 | **20~32 / 26~38 / 42~60초** |
| 일 유지비 (본관+가판대) | 20,000 + 8,000 | **42,000 + 14,000** (화장실 3,500 · 창고 2,000 · 정자 6,000) |
| 결제 | 시설 메뉴 단가 × 스프라이트 수 | **시설 메뉴 단가 × 손님 배수 × heads(인원/스프라이트)** — 버스는 인원분 합계 |
| 1인 객단가 | 본관 4,000~9,000 · 가판대 1,500~4,000 · 정자 2,500 고정 | **본관 3,000~5,000 · 가판대 1,500~2,800 · 정자 1,800** (`facilities.*.menu_price_*`, `gazebo.per_guest_price`) |
| 유지비 차감 | 무제한 마이너스 | **현금 0원 아래로 내려가지 않음** (모자라면 알림) |

자동 구매(표지판 → 주차표지 → 벤치 → 창고 → 화장실 → Lv.2) 시뮬레이션 **6회**:

| 이정표 | 도달 시간 |
|---|---|
| 표지판·주차표지·벤치 (23,000원) | 0~3초 (시작 60,000원에서 바로) |
| 창고 45,000원 | **15~27초** |
| 화장실 60,000원 | **87~121초** (≈1.5~2분) |
| 본관 **Lv.2** 180,000원 | **238~499초** (≈4.0~8.3분, 평균 ≈5.6분 · 버스가 몇 대 뜨느냐로 갈림) |

- 총매출 **34~59천원/분**(평균 48.7), 일 유지비는 매출의 **약 23~28%**(기본 56,000원/일, 전 시설 67,500원/일).
  → 적자 없이 성장하되 날이 바뀔 때 유지비가 눈에 보이는 대역.
- 차량 **4.6대/분**(46대/10분), 5칸 중 동시 주차 **피크 4칸**(10분 내내 4칸까지 참). 5칸을 항상 채우려면 10대/분이 필요해 매출이 2.4배가 되므로 5칸은 상한으로 두고 피크 4칸을 씁니다.
- 이탈 0건(가판대 재고 40/일이 병목이 되기 전), 평판은 3명 결제마다 +1.

**④ 라이브 실측 — 390×844 · DPR 2 · 캐시 없는 첫 방문 (GitHub Pages)**

| 항목 | 9차 | 10차 |
|---|---|---|
| 첫 로딩 전송량 | 2,325 KB | **1,512.6 KB (−35%)** |
| 첫 화면 리소스 | 39건 | **31건** (배경은 시작 시간대 3장만) |
| 로드 완료 | 약 580 ms | 1,482 ms (이번 측정 회선 기준) |
| 프리페치 | — | 노을 **477 ms** · 밤 322 ms · 아침 380 ms (각 1세트, 첫 화면 뒤) |
| 콘솔 에러 / 4xx | 0 / 0 | **0 / 0** |
| 가로·세로 넘침 | 0 | **0** (`sw 390 = cw 390`, `sh 844 = ch 844`) |
| FPS | 60 | **60** (rAF 평균 58~60) |
| 캔버스 | 780×1688 | 780×1688 |


### 7) 11차 배치 — 배경 블렌딩 · 접지 그림자 · 사운드 · 5레벨 · 러시 · 일일 목표 (2026-12-14)

건엽님 실기기 피드백(09:05) — **"뒤에배경이랑 건물이랑 너무 동동뜨고 ㅋㅋ 건물짓고나서 할게없네 사운드는?"**
에 그대로 대응했습니다. **에셋·매니페스트 무변경**, `index.html`·`game.css`·`game.js`·`game_data.json`(+`audio.js`, `tools/check_levels.py`) 수정.

**① 지평선 블렌딩 — 하늘·잔디가 뚝 끊기던 경계 제거**
- 원경 PNG(하늘 1150 px 지평선) 바로 아래에 **페이즈별 안개 띠 + 그라데이션**을 깝니다. 안개 색은 `time_of_day.<phase>.haze_color` / `fog_color`를 그대로 씀니다.
- 그 위에 **근경 언덕 2줄 → 나무 실루엣 줄 → 울타리 → 안개 띠** 순서로 겹쳐
  `원경 → 안개 → 근경 → 잔디` 로 이어지는 공기 원근 4단을 만듭니다(안개는 지평선에서 가장 진하고 위아래 100~120 px에서 0).
- 울타리는 화면 공간에서 지평선 +30 px를 따라가고 양끝은 안개에 사라집니다(월드 z 고정으로 그리면 아이소 선을 따라 사선으로 멀리 올라가 담장처럼 보여서 바꿈).
- 4시간대 모두 **빌드 시 1회 구워 캔버스로 캐시**합니다(프레임 비용은 blit 1장). 리사이즈 때만 다시 굽 습니다.

**② 접지 그림자(AO) — 건물·차량·손님·나무가 땅에 쫙 붙게**
- 기존 0.22 α 단일 타원을 버리고 **2겹**: ① 발밑에 진한 접지 AO(α 0.52, 스프라이트 발자크 0.76배) ② 해 반대쪽으로 번지는 소프트 드롭 섀도우(α 0.26, 1.32배).
- 재질은 128 px 라디얼 그라데이션 1장을 캐시해 스케일해서 씀니다(얼리 이동·그라데이션 재생성 없음).
- 차량·손님처럼 이전에 그림자가 아예 없던 엔티티에도 들어가고, 밤에는 강도를 0.40배로 줄여 가로등 빛과 싸우지 않게 했습니다.
- 나무·소품(decor)은 방향 오프셋을 0.06 m로 줄여 줄기가 그림자에서 떨어져 보이던 문제를 없앴습니다.

**③ 사운드 — Web Audio 합성, 음원 파일 0개**
- `audio.js` 새 파일. **BGM**: 74 BPM 4마디 Cmaj7–Am7–Fmaj7–G7 루프 — 사인 패드 2겹 + 베이스 + 펜타토닉 아르페지오(삼각파) + 소프트 킥·햇,
  생성 IR 컨볼루션 리버브로 로파이 공간을 만듭니다. 시간대별 무드(아침 70 / 낮 78 / 노을 73 / 밤 64 BPM, 컷오프 1350~3000 Hz, 아르페지오 밀도, 밤엔 벨)로 바뀝니다.
- **효과음 10종**: 탭 · 코인 · 건설 · 업그레이드 · 버스 · 러시 · 목표달성 · 청소 · 오류 · 레벨업. 같은 소리는 60~400 ms 간격으로 제한합니다.
- **모바일 자동재생**: 첫 `pointerdown/touchstart/keydown` 에서 `AudioContext.resume()` + BGM 시작. HUD의 **🔊/🔇 토글**과 설정의 `소리 끄기` 체크박스가 같은 상태를 쓰고 `localStorage(rst_muted)`에 유지됩니다.
- 러시 중엔 템포 ×1.14 · 컷오프 ×1.55 · 셰이커가 더해져 피버를 받쳐 줍니다.

**④ 시설별 Lv.1~5 업그레이드**
- `game_data.json > facilities.<key>.levels[0..4]` 가 **단일 기준**입니다(각 레벨 `cost` · 효과 · `effect` 설명).
  본관·가판대·화장실·창고·정자·벤치·가로등·안내판 3종까지 **10종 전부** 5레벨이 있고, 1레벨 `cost`는 0(건설비)입니다.
- 본관은 `levels[1].visual = reststop_main_lv2` 에서 **외관이 2층으로 스왑**(기존 3차 에셋 그대로), 3~5레벨은 좌석·단가·응대 시간이 계속 올라갑니다.
- 레벨이 오르면 시설 위에 **`Lv.3` 배지**(Lv.5는 금색 `MAX`), 선택하면 **별 5개**가 뜨고, 누를 때마다 `Lv.N` 이 떠오릅니다.
- 효과가 실제 루프에 붙어 있습니다: 본관 좌석/응대/단가 · 가판대 재고/단가 · 화장실 청결 감소/청소 시간/불만 기준/만족 · 창고 재고 보너스+보충 속도(가판대 응대 단축) ·
  정자 기분/체류/팁/이용 단가 · 벤치·안내판 만족(팁에 반영, `moodBonusTotal`) · 가로등 정지 확률(노을·밤 스폰 간격). 유지비도 레벨별로 올라갑니다.

**⑤ 버스 러시 (수동 발동)**
- 우하단 **러시 버튼**(쿨타임 링과 남은 초 표시). 누르면 **15초** 동안 차량 스폰 간격 ×0.4, 결제·주차비 **×1.5**, **버스 2대 즉시 투입**.
- 화면엔 따뜻한 피버 비네트 + 속도선 + 불티 + `🔥 버스 러시 13.4s` 배너, 사운드는 러시 모드로 전환.
- 쿨타임 **60초**(발동 시점부터). 러시 중 재발동·충전 중 발동은 거절하고 토스트로 남은 초를 알려 줍니다. 수치는 `economy.bus_rush`.

**⑥ 일일 목표 3개**
- `daily_goals.goals` — 손님 응대 / 매출 / 버스 러시. 목표는 `base_target + (일차−1) × per_day_growth`(상한 `max_target`)로 매일 올라갑니다.
- HUD의 **🎯 0/3 칩**(진행 미니바)을 누르면 패널이 열리고 목표별 진행 바·보상이 보입니다. 달성 즉시 **보너스 코인**(응대 8,000 / 매출 12,000 / 러시 6,000원)이 들어오고 토스트·사운드가 납니다.
- 보상은 **목표 난이도 순서**로 커집니다 — 러시는 쿨 60초면 하루(300초) 최대 5회라 2회는 공짜에 가까워 6,000원, 매출 목표는 업그레이드 없이는 늦게 차서 12,000원. (11차 소패치에서 러시 12,000 → 6,000원 역전을 정리, `game_data.json` version `1.7.1`.)
- 날이 바뀌면 진행도가 0으로 돌아가고 목표 수치가 다음 날 것으로 바뀝니다.

**⑦ 데이터 검증 도구 추가**
- `tools/check_levels.py` — 10종 × 5레벨의 레벨 번호·비용 단조성·필수 효과 키·레거시 `level_1` 미러 일치 + `economy.bus_rush`·`daily_goals`·`audio` 범위를 검사합니다.
  `python3 tools/check_levels.py` → **errors 0 · warnings 0** (`tools/levels_report.json`).
- 기존 `tools/validate_models.py` → **total errors 0** 그대로(에셋·경로·부속 건물 키 검증 통과).

**⑧ 390×844 · DPR 2 실측 (Playwright — 로컬 + GitHub Pages 라이브)**

| 항목 | 11차 |
|---|---|
| 콘솔 에러 / 경고 | **0 / 0** (장시간 시뮬 포함) |
| 네트워크 4xx | **0건** |
| 가로·세로 넘침 | **0 / 0** (`sw 390 = cw 390`) |
| FPS | **60** (라이브 rAF 평균 59.8, 12시설·차량·손님·배지·그림자 포함) |
| 캔버스 | 780×1688 · DPR 2 · 스프라이트 21종 |
| 첫 로딩 (라이브) | **738 ms · 1,530.5 KB · 리소스 34건** (10차와 동일한 받을 것만 받기) |
| 프리페치 | 노을 **50 ms** (첫 화면 뒤 1세트) |
| 사운드 | 첫 탭에 `ctxState=running` · BGM 노트 9→85개 스케줄 · 음소거 시 `playing=false` · 새로고침 뒤 🔇 유지 |
| 업그레이드 | 라이브에서도 본관 탭→카드→`Lv.2 업그레이드` 버튼→`휴게소 본관 Lv.2` 확인 |
| 러시 | 발동 15.0초 · 버스 2대 즉시 · 재발동 거절 · 60초 쿨다운 · 종료 후 자동 해제 |
| 일일 목표 | 1일차 8명/45,000원 → **2일차 10명/57,000원**으로 리셋·재달성 확인 |
| 데이터 검증 | `check_levels.py` 0/0 · `validate_models.py` 0 errors |

**⑨ 캡처 (`previews/web_proto_11/`, 390×844 @2x)**
`01_day.jpg` 낮(지평선 안개·그림자) · `02_horizon_blend.jpg` 지평선 클로즈업 · `03_info_upgrade_max.jpg` 정자 Lv.5 카드+`MAX` 배지 ·
`04_goals.jpg` 일일 목표 3개 · `05_bus_rush.jpg` 러시(버스 2대·배너·피버 버튼) · `06_sunset.jpg` 노을 · `07_night.jpg` 밤 ·
`08_firstload_perf.jpg` 첫 로딩 실측 표 · 한 장 요약 `00_sheet_2x2.jpg`.

**⑩ 남은 후보**
- Godot 쪽 동일 수치 반영(웹 밸런스 확정 뒤).
- 시설 외관 3~5레벨 전용 스프라이트(지금은 배지·별·수치로만 차이).
- 일일 목표 종류 확장(청소·업그레이드·정자 이용).

## 성능

23종 합계 **36,292 삼각형 / 108,876 버텍스**, 반투명 없음, 텍스처 없음(버텍스 컬러만).
알전구는 모두 Emissive 머티리얼이라 실광원 부담이 없습니다.

## 게임 수치

`assets/data/game_data.json` — 차량별(`sedan`/`suv`/`bus`) `stop_weight`, 탑승 인원, 체류 시간,
객단가, 이탈 조건(`wait_sec`, `no_parking`, `sold_out`), 시설(본관·가판대·주차면·정자·가로등·벤치)
기본 수치와 업그레이드, 인트로 4컷 대사, 손님 말풍선(입장/주문/만족/대기짜증/노을/이탈)이 한 파일에 들어 있습니다.

10차에서 늘어난 키 — `economy.starting_cash`(60,000) · `spawn_interval_sec`(11~17초) ·
`spawn_interval_when_quiet_sec`(6~9초) · `quiet_bays`(1) · `max_vehicles`(7) ·
`max_group_sprites`(4) · `first_bus_delay_sec`(75) · `vehicles.bus.max_group_sprites`(4) ·
`bubbles.group`(단체 말풍선 문구, `{n}` = 실제 인원) · `facilities.gazebo.level_1.per_guest_price`(1,800).
스폰 간격·상한·객단가는 전부 이 파일에서 읽으므로, 밸런스는 `game_data.json`만 고쳐 조정합니다.

`npcs` 섹션(2차 배치) — 손님 4종(`traveler`/`driver`/`hiker`/`office`)마다
표시명·모델·스프라이트·키(m)·`spawn_weight`(손님 한 명이 이 캐릭터일 확률, 합 1.0),
`vehicle_affinity`(세단/SUV/버스별 등장 확률, 차량별 합 1.0), `facility_weights` +
`preferred_facility`(내린 뒤 향하는 시설 비율과 최우선 시설), `spend_multiplier`(차량 객단가 배수),
`stay_bonus_sec`, `walk_speed_mps`, `tip_bonus`, 전용 대사(`enter`/`order`/`happy`/`leave`)가 있습니다.

| 손님 | 키 | 선호 시설 | 객단가 배수 | 차량 비중 (세단/SUV/버스) |
|---|---|---|---|---|
| `traveler` 배낭 여행객 | 1.24 m | `snack_stall` | ×0.90 | 0.55 / 0.30 / 0.15 |
| `driver` 버스 기사님 | 1.27 m | `snack_stall` | ×1.15 | 0.05 / 0.10 / 0.85 |
| `hiker` 등산객 | 1.23 m | `gazebo` | ×1.05 | 0.35 / 0.50 / 0.15 |
| `office` 출장 직장인 | 1.28 m | `reststop_main` | ×1.25 | 0.60 / 0.10 / 0.30 |

## 시간대 배경 레이어 (4차 배치)

하늘만 갈아끼우면 시간대가 바뀌도록 **레이어를 분리**했습니다. 모두 **1080×1920 세로 9:16 RGBA**이고,
지평선은 **y = 1150 px**, 그 아래 1200 px 부터 웹 놀이터(땅)가 올라옵니다. 그리드는 4 px 아트 그리드입니다.

| 레이어 | 파일 | 알파 | z |
|---|---|---|---|
| 하늘 4종 | `sky_morning.png` · `sky_day.png` · `sky_sunset.png` · `sky_night.png` | 불투명(알파 255) | 0 |
| 먼 산 능선 (공용) | `mountains_far.png` | 능선 위 투명 | 10 |
| 먼 산 능선 (틴트) | `mountains_far_{morning,day,sunset,night}.png` | **공용과 알파 동일** | 10 |
| 도로 원경 (공용) | `road_horizon.png` | 도로·가드레일만 | 20 |
| 도로 원경 (틴트) | `road_horizon_{morning,day,sunset,night}.png` | **공용과 알파 동일** | 20 |

- **하늘**: 아래로 갈수록 밝아지는 그라데이션을 40~72단으로 끊고 4 px 베이어 디더로 경계를 풀어
  은은한 밴딩을 냈습니다. 구름·별·해·달은 4 px 블록으로 찍어 복셀 톤을 맞췄습니다.
  아침(분홍 안개) · 낮(맑은 하늘+뭉게구름) · 노을(보라→주황+능선 뒤로 지는 해) · 밤(남색+별+초승달).
- **산 능선**: 3겹(먼/중간/가까운) 실루엣을 프랙털 노이즈 + 산군(massif) 엔벨로프로 만들어 능선마다 값이 다릅니다.
  꼭대기에는 2~8 px 따뜻한 림라이트가 해 쪽에서 강합니다. **실루엣은 공용이고 톤만 시간대별로 바꿉니다.**
- **도로 원경**: 휴게소 뒤로 완만히 휘어 지나가는 고속도로 한 줄 — 아스팔트·차선 파선·갓길선·가드레일(레일 2줄+기둥)과
  작은 차량 2대. 위아래 가장자리는 알파를 흘려 땅/안개와 이어 붙입니다.
- **알파 처리**: 전부 스트레이트 알파로 저장하고 반투명 경계에 검은 테두리가 없는지
  `validate_models.py`가 검사합니다(경계 픽셀 휘도 < 0.055 비율 2% 이하).

### 웹에서 쓰는 법

```js
// 1) 하늘만 바꾸기 — manifest.backgrounds.time_of_day[time] 이 정확한 파일을 알려줍니다
const bg = manifest.backgrounds;
const t = bg.time_of_day[currentTime];          // {sky, mountains, road}
draw(bg.layers[t.sky]);                          // 하늘 (불투명)
draw(bg.layers[t.mountains]);                    // 산 능선 (투명)
draw(bg.layers[t.road]);                         // 도로 원경 (투명)

// 2) 공용 PNG 한 장만 쓰고 tint 로 톤 바꾸기 (game_data.json > time_of_day)
const d = gameData.time_of_day[currentTime];
ctx.globalCompositeOperation = "multiply";       // mountains_tint / road_tint
ctx.globalAlpha = d.haze_alpha;                  // haze_color 를 한 번 더 얹으면 대기 원근
```

`manifest.json > backgrounds`에는 `canvas_px` · `horizon_y_px` · `ground_y_px` · `z_order` ·
`layers`(파일·role·z_index·크기·tint_of) · `time_of_day`(시간대→레이어 키)가 들어 있고,
`game_data.json > time_of_day`에는 시간대마다 `sky/mountains/road` 경로, `ambient_color`, `sun_color`,
`sun_screen_xy`(0~1 화면 좌표), `light_intensity`, `lantern_on`, `window_glow`, `fog_color`,
`fog_opacity`, `mood_text`, `cycle_share`, `mountains_tint`/`road_tint`/`haze_color`/`haze_alpha`가 들어 있습니다.
`cycle_share`(낮/밤 길이)는 **제안값**이니 웹판 밸런스에서 확정하세요.

### 프리뷰에 대해

`previews/scene_bg_sunset.png` · `scene_bg_4times.png`는 배경 레이어 위에 **웹 스프라이트 18종**(5차 부속 건물 2종은 `scene_annexes.png`, 6차 표지판 3종은 `scene_signage.png`)을
`manifest`의 `px_per_m` · `ground_anchor_px` 규칙으로 등각 그리드에 올려 합성한 것입니다(3D 재렌더 아님).
스프라이트는 노을 조명으로 미리 렌더된 것이라, 아침/낮/밤 패널은 시간대 톤을 **근사 적용**한 것입니다
(밤은 어둡게+채도 낮춤, 창문 발광 유지, 가로등 불빛 풀 추가). 실제 웹에서 시간대별 스프라이트를
따로 렌더하려면 같은 카메라로 `render_sprites.py`를 시간대별 조명 프리셋으로 돌리면 됩니다.
