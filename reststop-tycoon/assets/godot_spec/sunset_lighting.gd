@tool
extends Node3D
class_name ReststopSunsetRig

## 「시골 휴게소 힐링 타이쿤」 노을 라이팅 리그 (Godot 4)
##
## 이 노드에 붙이면 아래를 없으면 만들고, 있으면 값만 맞춥니다.
##   CameraRig (Node3D, yaw)  └─ Camera3D (pitch, FOV 34)
##   SunsetSun (DirectionalLight3D, #ffb07a)
##   WorldEnvironment (노을 Sky + Fog + Glow, Filmic)
##
## 규격 문서: assets/godot_spec/scene_spec.md
##   - 1 타일 = 2.0 m, 모델 피벗 = 바닥·발자국 중앙, 정면 = +Z
##   - 알전구는 Emissive 머티리얼만 사용하고 OmniLight3D는 4~6개 이하로 제한

@export_group("Camera")
## 리그를 Y축으로 도는 각도(도). 모델 정면(+Z)이 화면을 향하도록 -35를 씁니다.
@export var rig_yaw: float = -35.0
## 카메라를 아래로 내려다보는 각도(도). Godot 회전 규약대로 음수.
@export var camera_pitch: float = -40.0
@export var camera_fov: float = 34.0
## 바라보는 점까지의 슬랜트 거리(m). 본관(8x6) 기준 19 m.
@export var camera_distance: float = 19.0
## 바라보는 점의 높이(m). 건물 허리 높이 근처.
@export var look_at_height: float = 1.9

@export_group("Sunset sun")
@export var sun_color: Color = Color("#ffb07a")
@export var sun_energy: float = 1.6
## 고도 약 24도 노을. (pitch 23.6, yaw -30) = 카메라 왼쪽 어깨 뒤에서 비스듬히
@export var sun_pitch: float = 23.6
@export var sun_yaw: float = -30.0
@export var shadow_max_distance: float = 45.0
@export var shadow_enabled: bool = true

@export_group("Environment")
@export var sky_top: Color = Color("#f2a184")
@export var sky_horizon: Color = Color("#ffd9b0")
@export var fog_color: Color = Color("#ffb98a")
@export var fog_density: float = 0.008
@export var glow_intensity: float = 0.55

@export_group("Ground shadow decal")
## assets/godot_spec/shadow_blob_decal.png 를 넣으면 모델 아래에 부드러운 접지 그림자를 만듭니다.
@export var shadow_decal: Texture2D
@export var shadow_decal_size: Vector3 = Vector3(2.2, 1.0, 2.2)
@export var shadow_decal_mix: float = 0.75

@export_group("Budget guard")
## 씬에 둘 수 있는 OmniLight3D 상한 (알전구는 Emissive만 쓸 것)
@export var omni_light_budget: int = 6


func _ready() -> void:
	_apply()


func _apply() -> void:
	# ---- camera rig -------------------------------------------------------
	var pivot := _get_or_create("CameraRig", Node3D.new(), self) as Node3D
	pivot.rotation_degrees = Vector3(0.0, rig_yaw, 0.0)

	var cam := _get_or_create("Camera3D", Camera3D.new(), pivot) as Camera3D
	var elevation := deg_to_rad(absf(camera_pitch))
	cam.position = Vector3(
		0.0,
		look_at_height + camera_distance * sin(elevation),
		camera_distance * cos(elevation)
	)
	cam.rotation_degrees = Vector3(camera_pitch, 0.0, 0.0)
	cam.fov = camera_fov
	cam.near = 0.1
	cam.far = 150.0
	cam.current = true

	# ---- sunset key light -------------------------------------------------
	var sun := _get_or_create("SunsetSun", DirectionalLight3D.new(), self) as DirectionalLight3D
	sun.rotation_degrees = Vector3(sun_pitch, sun_yaw, 0.0)
	sun.light_color = sun_color
	sun.light_energy = sun_energy
	sun.light_angular_distance = 1.0
	sun.shadow_enabled = shadow_enabled
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = shadow_max_distance
	sun.directional_shadow_split_1 = 0.25
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.5
	sun.shadow_blur = 1.0

	# ---- sunset sky / fog / glow -----------------------------------------
	var we := _get_or_create("WorldEnvironment", WorldEnvironment.new(), self) as WorldEnvironment
	we.environment = _make_environment()

	# ---- optional soft contact shadow ------------------------------------
	if shadow_decal != null:
		var decal := _get_or_create("ShadowBlob", Decal.new(), self) as Decal
		decal.position = Vector3(0.0, 0.05, 0.0)
		decal.size = shadow_decal_size
		decal.texture_albedo = shadow_decal
		decal.albedo_mix = shadow_decal_mix
		decal.distance_fade_enabled = true
		decal.distance_fade_begin = 40.0
		decal.distance_fade_length = 8.0

	_warn_light_budget()


func _make_environment() -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY

	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = sky_top
	sky_mat.sky_horizon_color = sky_horizon
	sky_mat.ground_bottom_color = Color("#5f5b45")
	sky_mat.ground_horizon_color = Color("#ffcf9c")
	sky_mat.sky_curve = 0.15
	sky_mat.ground_curve = 0.05
	sky_mat.sun_angle_max = 30.0
	sky_mat.sun_curve = 0.15
	sky_mat.sky_energy_multiplier = 1.0
	sky_mat.ground_energy_multiplier = 0.6
	sky.sky_material = sky_mat
	env.sky = sky

	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_energy = 1.0

	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0

	env.glow_enabled = true
	env.glow_intensity = glow_intensity
	env.glow_strength = 1.0
	env.glow_bloom = 0.12
	env.glow_hdr_threshold = 1.0
	env.glow_hdr_scale = 2.0

	env.fog_enabled = true
	env.fog_light_color = fog_color
	env.fog_light_energy = 0.8
	env.fog_sun_scatter = 0.25
	env.fog_density = fog_density
	env.fog_aerial_perspective = 0.35
	env.fog_sky_affect = 0.4

	env.adjustment_enabled = true
	env.adjustment_contrast = 1.03
	env.adjustment_saturation = 1.06

	# SSAO는 기본 꺼둠 — 모바일에서 비용이 크고, 로우폴리 블록에는 이득이 적습니다.
	env.ssao_enabled = false
	return env


func _get_or_create(node_name: String, fallback: Node, parent: Node) -> Node:
	var existing := parent.get_node_or_null(NodePath(node_name))
	if existing != null:
		return existing
	fallback.name = node_name
	parent.add_child(fallback)
	return fallback


func _warn_light_budget() -> void:
	if not is_inside_tree():
		return
	var omni_count := get_tree().get_nodes_in_group("omni_light").filter(
		func(n): return n is OmniLight3D
	).size()
	if omni_count > omni_light_budget:
		push_warning("OmniLight3D %d개 — 예산 %d개 초과. 알전구는 Emissive 머티리얼만 쓰세요." % [omni_count, omni_light_budget])
