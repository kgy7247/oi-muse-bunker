# 휴게소 타이쿤 — Godot 4 샘플 씬 규격 (뮤즈용)

「시골 휴게소 힐링 타이쿤」 샘플 씬에 바로 꽂아 쓰는 **로우폴리 복셀풍 3D 에셋 4종**의 규격서입니다.
모든 수치는 실제 `.glb`를 세 가지 리더(자체 파서 / pygltflib / trimesh)로 다시 읽어 **실측**한 값입니다.

---

## 1. 파일 목록과 실측 크기

| 파일 | 역할 | 실측 바운딩박스 (m) | 타일 | 삼각형 | 버텍스 | 용량 |
|---|---|---|---|---|---|---|
| `assets/models/reststop_main.glb` | 휴게소 본관 | 8.00 × 4.57 × 6.00 | 4 × 3 | 4,440 | 13,320 | 577 KB |
| `assets/models/snack_stall.glb` | 간식 가판대 | 4.00 × 2.89 × 4.00 | 2 × 2 | 1,816 | 5,448 | 245 KB |
| `assets/models/car_sedan.glb` | 소형 세단 | 1.60 × 1.40 × 3.40 | (0.8 × 1.7) | 880 | 2,640 | 122 KB |
| `assets/models/parking_tile.glb` | 주차면 바닥 | 2.00 × 0.14 × 4.00 | 1 × 2 | 624 | 1,872 | 84 KB |

미리보기(PBR 없이 노을 라이팅만 적용한 오프스크린 렌더): `previews/*.png`
- `reststop_main.png` (히어로 3/4 뷰), `reststop_main_front.png` (정면), `snack_stall.png`,
  `car_sedan.png`, `parking_tile.png`, `scene_grid_test.png` (1타일 = 2 m 배치 검증)

---

## 2. 좌표 · 그리드 · 피벗 규칙 (반드시 이대로)

- **단위**: 미터(m), `+Y` 업, 오른손 좌표계 (glTF 표준)
- **1 타일 = 2.0 m × 2.0 m**
- **피벗(원점)**: 모든 모델의 **바닥 · 발자국 중앙**
  - 실측: `bbox_min.y == 0`, `(bbox_min.x + bbox_max.x) / 2 == 0`, `(bbox_min.z + bbox_max.z) / 2 == 0`
  - 즉 노드를 `(x, 0, z)`에 놓으면 바닥에 딱 붙고, 발자국 중앙이 그 점에 옵니다.
- **정면**: `+Z` (간판 · 출입구 · 카운터가 보이는 쪽). 카메라 리그(yaw −35°)가 +Z 쪽에 서므로 정면이 화면을 향합니다.
- **타일 배치 공식**: 발자국이 `(i, j)` 셀에서 시작하고 타일 수가 `Nx × Nz`이면
  `pivot = (2.0 × (i + Nx / 2), 0, 2.0 × (j + Nz / 2))`
  - 예) 본관(4×3)을 `(0,0)` 셀에 놓으면 → `pivot = (4.0, 0, 3.0)`
  - 예) 주차면(1×2)을 `(0,0)` 셀에 두면 → `pivot = (1.0, 0, 2.0)`

배치 예 (그대로 씬에 옮겨 검증한 값, `previews/scene_grid_test.png`):

```
본관      pivot (0,   0, 0.4)   # 4x3, 중심이 원점 근처
가판대    pivot (6.0, 0, -1.0)  # 2x2
주차면 4칸 pivot (-3,0,5.2) (-1,0,5.2) (1,0,5.2) (3,0,5.2)
세단      pivot (-1.0, 0, 5.6)  # 2x4 베이 안, 앞범퍼가 +Z(카메라) 쪽
```

### 주차면 방향
`parking_tile`은 **−Z에서 차가 들어와 +Z(휠스토퍼 반대쪽)** 로 주차하는 형태입니다.
휠스토퍼(노랑/검정)는 `z = −1.46`(모델 로컬), 흰 주차선은 바닥에서 **0.01 m 위**(`y = 0.004~0.01`).

---

## 3. 메시 · 머티리얼 규격

- **플랫 셰이딩**: 박스마다 면(面)별로 정점을 분리(24 verts/box), 면 노멀을 그대로 저장 → 블록감 유지. 스무딩 그룹 없음.
- **버텍스 컬러**: `COLOR_0` = **선형(linear) RGBA float32**. 색은 전부 버텍스 컬러에 들어 있고, 머티리얼 `baseColorFactor`는 흰색(1,1,1,1)입니다.
- **머티리얼(모델별로 필요한 것만 포함)**

| 이름 | metallic | roughness | 비고 |
|---|---|---|---|
| `M_Surface` | 0.00 | 0.82 | 기본(아스팔트·플라스터·바닥) |
| `M_Wood` | 0.00 | 0.72 | 목재 |
| `M_Metal` | 0.75 | 0.38 | 냄비·휠허브·루프캐리어 |
| `M_Glass` | 0.15 | 0.12 | 세단 유리·진열장 |
| `M_EmissiveWindow` | 0.00 | 0.55 | 창문 (emissive `#ffb45c`, strength **1.15**) |
| `M_EmissiveWarm` | 0.00 | 0.45 | 알전구·간판등 (emissive `#ffbf72`, strength **3.0**) |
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
| `parking_tile` | 1 × 2 | `(0, 0, 1.0)` |
| `snack_stall` | 2 × 2 | `(1.0, 0, 1.0)` |
| `reststop_main` | 4 × 3 | `(3.0, 0, 2.0)` |
| `car_sedan` | — (1타일 미만) | `(0, 0, 0)` — GridMap보다 일반 노드 배치 권장 |

MeshLibrary 만드는 순서: `.glb` 임포트 → MeshLibrary 리소스 생성 → **Add Item from Scene**으로 4종 추가 →
각 아이템 name(`reststop_main` 등)과 위 오프셋 입력. MeshLibrary 에디터에서 프리뷰가 바로 보입니다.

---

## 7. 검증 결과 (`node tools/validate_models.py`)

| 모델 | X | Y | Z | 결과 |
|---|---|---|---|---|
| reststop_main | 8.00 | 4.57 | 6.00 | OK |
| snack_stall | 4.00 | 2.89 | 4.00 | OK |
| car_sedan | 1.60 | 1.40 | 3.40 | OK |
| parking_tile | 2.00 | 0.14 | 4.00 | OK |

검사 항목(전부 통과, 오류 0건):
- GLB 컨테이너 헤더/청크 길이 일치, `asset.version == 2.0`
- 모든 프리미티브에 `POSITION` / `NORMAL` / `COLOR_0` 존재, 인덱스 범위 정상
- 노멀 단위길이(±1e-4), `COLOR_0` ∈ [0,1], **퇴화 삼각형 0개**
- 와인딩 일관성(면 노멀 vs 기하 노멀 일치율 **99.9% 이상**)
- 스펙 대비 실측 크기 오차 **≤ 2 mm**, 피벗 규칙(X/Z 중심 0, min Y = 0) 충족
- `pygltflib` 파싱 성공, `trimesh` 씬 로드 성공(빈 지오메트리 0, NaN 없음)

재생성: `python3 tools/build_models.py` → `python3 tools/validate_models.py` → `python3 tools/render_preview.py`

---

## 8. 성능 예산 / 주의점

- 4종 합계 **7,760 삼각형** — 모바일(스냅드래곤 중급)에서 수백 개 배치해도 문제 없는 수준.
- 반투명 없음(`M_Glass`도 불투명) → 정렬 이슈 없음.
- 알전구는 모델 하나당 18~40개 수준의 작은 구(6×3 세그먼트)라 버텍스 부담이 적습니다.
- 그림자: `DirectionalLight3D` 하나만, `max_distance 45 m` 권장.
- `reststop_main`은 높이 4.57 m — 3 m 벽보다 지붕이 크게 솟은 형태이므로, 건물 뒤에 다른 오브젝트를 붙일 때 eave 높이(2.7 m)를 기준으로 하세요.
