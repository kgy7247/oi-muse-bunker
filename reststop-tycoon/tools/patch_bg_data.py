"""One-shot patch (ALREADY APPLIED): manifest.json > backgrounds and game_data.json >
time_of_day.  Kept so the numbers stay reproducible and reviewable.

Rerunning it rewrites the same values (the JSON gets re-serialised with 2-space indent, so a
git diff may look bigger than the change).  It is NOT part of the build pipeline: the two JSON
files are the source of truth, build_backgrounds.py only writes the PNGs.

Run: python3 tools/patch_bg_data.py
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "web_sprites")
DATA = os.path.join(ROOT, "assets", "data", "game_data.json")

BG_DIR = "assets/web_sprites/backgrounds"
TIMES = ("morning", "day", "sunset", "night")

TINT = {
    "morning": dict(tint="#fff7ff", haze="#ffdcc6", haze_alpha=0.20),
    "day": dict(tint="#e0f5ff", haze="#cfe2e4", haze_alpha=0.30),
    "sunset": dict(tint="#ffe0d6", haze="#ffc9a0", haze_alpha=0.18),
    "night": dict(tint="#566699", haze="#26314c", haze_alpha=0.26),
}

TIME_DATA = {
    "morning": dict(
        display_name="아침", clock="06:10", cycle_share=0.25,
        ambient_color="#a9a2c0", ambient_strength=0.38,
        sun_color="#ffcf9e", sun_screen_xy=[0.300, 0.454], light_intensity=0.80,
        lantern_on=False, window_glow=0.16,
        fog_color="#ffdcc6", fog_opacity=0.30,
        sky_saturation=0.88,
        mood_text="안개가 걷히는 조용한 아침, 첫 차가 천천히 들어옵니다.",
    ),
    "day": dict(
        display_name="낮", clock="12:40", cycle_share=0.25,
        ambient_color="#dce8ee", ambient_strength=0.55,
        sun_color="#fff3d2", sun_screen_xy=[0.700, 0.271], light_intensity=1.00,
        lantern_on=False, window_glow=0.00,
        fog_color="#dfe8e0", fog_opacity=0.18,
        sky_saturation=1.00,
        mood_text="햇살이 내리쬐는 한낮, 주차장이 가장 붐빕니다.",
    ),
    "sunset": dict(
        display_name="노을", clock="18:20", cycle_share=0.25,
        ambient_color="#ffb98c", ambient_strength=0.45,
        sun_color="#ffb07a", sun_screen_xy=[0.615, 0.499], light_intensity=0.90,
        lantern_on=True, window_glow=0.65,
        fog_color="#ffc9a0", fog_opacity=0.20,
        sky_saturation=1.00,
        mood_text="처마 알전구가 하나둘 켜지고, 하늘 미쳤다는 말이 나오는 시간.",
    ),
    "night": dict(
        display_name="밤", clock="22:10", cycle_share=0.25,
        ambient_color="#46527a", ambient_strength=0.30,
        sun_color="#9fb0d8", sun_screen_xy=[0.735, 0.245], light_intensity=0.35,
        lantern_on=True, window_glow=1.00,
        fog_color="#2b3550", fog_opacity=0.26,
        sky_saturation=0.95,
        mood_text="가로등 불빛만 남은 고요한 밤, 늦은 버스가 한 대 들어옵니다.",
    ),
}


def patch_manifest():
    path = os.path.join(SPR, "manifest.json")
    m = json.load(open(path))
    layers = {}
    for t in TIMES:
        layers[f"sky_{t}"] = {
            "file": f"{BG_DIR}/sky_{t}.png", "role": "sky", "z_index": 0,
            "size_px": [1080, 1920], "opaque": True, "time_of_day": t,
        }
    layers["mountains_far"] = {
        "file": f"{BG_DIR}/mountains_far.png", "role": "mountains", "z_index": 10,
        "size_px": [1080, 1920], "opaque": False, "silhouette": "shared (neutral base)",
        "tintable": True,
        "alpha_note": "transparent above the three ridge lines; the same alpha in every tint",
    }
    for t in TIMES:
        layers[f"mountains_far_{t}"] = {
            "file": f"{BG_DIR}/mountains_far_{t}.png", "role": "mountains", "z_index": 10,
            "size_px": [1080, 1920], "opaque": False, "time_of_day": t,
            "tint_of": "mountains_far",
        }
    layers["road_horizon"] = {
        "file": f"{BG_DIR}/road_horizon.png", "role": "road", "z_index": 20,
        "size_px": [1080, 1920], "opaque": False, "silhouette": "shared (neutral base)",
        "tintable": True, "alpha_note": "highway band + guardrail only; alpha fades at both edges",
    }
    for t in TIMES:
        layers[f"road_horizon_{t}"] = {
            "file": f"{BG_DIR}/road_horizon_{t}.png", "role": "road", "z_index": 20,
            "size_px": [1080, 1920], "opaque": False, "time_of_day": t,
            "tint_of": "road_horizon",
        }

    m["backgrounds"] = {
        "canvas_px": [1080, 1920],
        "aspect": "9:16 portrait (mobile first)",
        "horizon_y_px": 1150,
        "ground_y_px": 1200,
        "art_px": 4,
        "note": "하늘만 갈아끼우면 시간대가 바뀝니다. 산 능선·도로 실루엣은 공용이고, 시간대별 tint PNG 또는 "
                "game_data.json > time_of_day 의 tint 값으로 톤만 바꿉니다. 지평선 1150px 아래로는 놀이터(땅)가 올라옵니다.",
        "z_order": ["sky", "mountains", "road"],
        "layers": layers,
        "time_of_day": {
            t: {"sky": f"sky_{t}", "mountains": f"mountains_far_{t}", "road": f"road_horizon_{t}"}
            for t in TIMES
        },
    }
    json.dump(m, open(path, "w"), indent=2, ensure_ascii=False)
    print("manifest.json: backgrounds section with", len(layers), "layers")


def patch_game_data():
    d = json.load(open(DATA))
    order = list(TIMES)
    tod = {
        "order": order,
        "default": "day",
        "cycle_length_sec": d["economy"]["day_length_sec"],
        "note": "day_length_sec 을 4구간으로 나눠 씁니다. cycle_share 는 제안값이고, 낮/밤 길이 밸런스는 웹판에서 확정하세요. "
                "sun_screen_xy 는 화면 기준 0~1 좌표(1080×1920), lantern_on 이면 가로등 불빛 풀을 켭니다.",
        "layers": {
            "sky": "assets/web_sprites/backgrounds/sky_{}.png",
            "mountains": "assets/web_sprites/backgrounds/mountains_far_{}.png",
            "road": "assets/web_sprites/backgrounds/road_horizon_{}.png",
        },
        "tint_note": "mountains_tint / road_tint 는 공용 PNG에 곱하는 값, haze 는 그 위에 섞는 색과 세기입니다.",
    }
    for t in TIMES:
        e = dict(TIME_DATA[t])
        e["sky"] = f"assets/web_sprites/backgrounds/sky_{t}.png"
        e["mountains"] = f"assets/web_sprites/backgrounds/mountains_far_{t}.png"
        e["road"] = f"assets/web_sprites/backgrounds/road_horizon_{t}.png"
        e["mountains_tint"] = TINT[t]["tint"]
        e["road_tint"] = TINT[t]["tint"]
        e["haze_color"] = TINT[t]["haze"]
        e["haze_alpha"] = TINT[t]["haze_alpha"]
        tod[t] = e
    d["time_of_day"] = tod
    d["version"] = "1.3.0"
    json.dump(d, open(DATA, "w"), indent=2, ensure_ascii=False)
    print("game_data.json: time_of_day", order)


if __name__ == "__main__":
    patch_manifest()
    patch_game_data()
