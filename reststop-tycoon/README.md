# 휴게소 타이쿤 — 샘플 3D 에셋 (Godot 4)

「시골 휴게소 힐링 타이쿤」 샘플 씬용 **로우폴리 복셀풍 미니어처 4종**입니다.
아기자기한 블록형 3D, 따뜻한 나무·기와·아스팔트 톤, 노을 조명에 맞춘 알전구/창문 발광을 포함합니다.

| 에셋 | 크기 | 타일 | 미리보기 |
|---|---|---|---|
| `reststop_main.glb` — 휴게소 본관 | 8.00 × 4.57 × 6.00 m | 4 × 3 | ![](previews/reststop_main.png) |
| `snack_stall.glb` — 간식 가판대 | 4.00 × 2.89 × 4.00 m | 2 × 2 | ![](previews/snack_stall.png) |
| `car_sedan.glb` — 소형 세단 | 1.60 × 1.40 × 3.40 m | — | ![](previews/car_sedan.png) |
| `parking_tile.glb` — 주차면 | 2.00 × 0.14 × 4.00 m | 1 × 2 | ![](previews/parking_tile.png) |

그리드 배치 검증 장면: `previews/scene_grid_test.png`

## 규격 요약

- **1 타일 = 2.0 m × 2.0 m**, 단위는 미터
- **피벗 = 바닥 · 발자국 중앙** (`bbox_min.y = 0`, X/Z 중심 `= 0`) → 노드를 `(x, 0, z)`에 놓으면 바닥에 딱 붙습니다
- **정면 = +Z** (간판·출입구·카운터가 보이는 쪽), 합의된 카메라 리그(yaw −35°)가 +Z 쪽에서 봅니다
- **플랫 셰이딩**(면별 노멀) + **COLOR_0 선형 버텍스 컬러** → 색은 메시에 들어 있고 머티리얼은 흰 base
- 발광: `KHR_materials_emissive_strength` (창문 1.15, 알전구 3.0, 헤드라이트 3.5, 테일라이트 3.0)

## 폴더

```
assets/models/        4종 .glb
assets/godot_spec/    scene_spec.md (규격서) · sunset_lighting.gd (노을 리그) · shadow_blob_decal.png
previews/             노을 라이팅 오프스크린 렌더 (z-buffer, 실제 .glb 로드)
tools/                glb_builder.py · build_models.py · validate_models.py · render_preview.py
```

## Godot 4에서 쓰기

1. `assets/models/*.glb`를 프로젝트로 드래그 (임포트 옵션: Ensure Tangents 끔, LOD 끔, **Vertex Color Is sRGB 끔**)
2. `assets/godot_spec/sunset_lighting.gd`를 빈 `Node3D`에 붙이면 `CameraRig/Camera3D`,
   `SunsetSun`, `WorldEnvironment`가 자동으로 만들어집니다 (FOV 34 / pitch −40 / yaw −35 / 노을 #ffb07a)
3. 모델을 `(2.0 × (i + Nx/2), 0, 2.0 × (j + Nz/2))` 위치에 배치 → 타일 그리드에 정확히 맞습니다
4. GridMap을 쓴다면 `cell_size = (2,2,2)`, 아이템 오프셋 `((Nx−1), 0, (Nz−1)) × cell/2`

자세한 수치·검증 결과는 **[assets/godot_spec/scene_spec.md](assets/godot_spec/scene_spec.md)** 참고.

## 재생성 · 검증

```bash
python3 tools/build_models.py      # .glb 생성 (numpy만 필요, glTF 2.0 바이너리 직접 작성)
python3 tools/validate_models.py   # 자체 파서 + pygltflib + trimesh 3중 검증 → 오류 0건
python3 tools/render_preview.py    # previews/*.png 재렌더 (z-buffer 소프트웨어 렌더러)
```

검증 항목: GLB 컨테이너/청크 길이, accessor·인덱스 범위, 단위 노멀, COLOR_0 범위,
**퇴화 삼각형 0개**, 와인딩 일관성 99.9% 이상, 스펙 대비 크기 오차 ≤ 2 mm, 피벗 규칙, pygltflib·trimesh 로드.

## 성능

4종 합계 **7,760 삼각형 / 22,320 버텍스**, 반투명 없음, 텍스처 없음(버텍스 컬러만).
알전구는 모두 Emissive 머티리얼이라 실광원 부담이 없습니다.
