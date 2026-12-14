"""11차 데이터 검증 — 시설 5레벨 · 버스 러시 · 일일 목표 · 오디오 값.

웹(game.js)이 game_data.json 의 `facilities.<key>.levels[0..4]` 만 읽어 업그레이드를
계산하므로, 레벨 표가 빠지거나 비용이 뒤집히면 화면에서 바로 망가집니다. 이 스크립트는
그 표를 독립적으로 검사하고 결과를 tools/levels_report.json 에 남깁니다.

Run: python3 tools/check_levels.py
Exit code: 0 = 문제 없음, 1 = 오류 있음
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "assets", "data", "game_data.json")
OUT = os.path.join(ROOT, "tools", "levels_report.json")

# 시설 종류별로 levels 각 단계가 반드시 가져야 하는 효과 키
REQUIRED = {
    "main_hall": ("seats", "serve_sec_per_customer", "menu_price_min", "menu_price_max", "price_mul", "upkeep_per_day"),
    "snack_stall": ("serve_sec_per_customer", "menu_price_min", "menu_price_max", "price_mul", "stock_per_day", "upkeep_per_day"),
    "restroom": ("cleanliness_decay_per_hour", "cleaning_time_min", "complaint_threshold", "satisfaction_bonus", "upkeep_per_day"),
    "storage": ("storage_capacity", "spoilage_reduction_pct", "restock_speed_bonus_pct", "stall_stock_bonus", "upkeep_per_day"),
    "gazebo": ("mood_bonus", "stay_sec_bonus", "tip_bonus", "per_guest_price", "upkeep_per_day"),
    "streetlamp": ("evening_traffic_bonus", "light_radius_m"),
    "bench": ("mood_bonus",),
    "signpost": ("satisfaction_bonus",),
    "sign_parking": ("satisfaction_bonus",),
    "sign_sunset": ("satisfaction_bonus",),
}
LEVELS = 5


def entry(data: dict, key: str):
    fac = data.get("facilities", {})
    if key in fac:
        return fac[key]
    return (data.get("decor", {}).get("signage", {}) or {}).get(key)


def main() -> int:
    errors, warnings, info = [], [], {}
    with open(DATA, encoding="utf-8") as fh:
        data = json.load(fh)

    info["version"] = data.get("version")
    seen = {}
    for key, fields in REQUIRED.items():
        e = entry(data, key)
        if not isinstance(e, dict):
            errors.append(f"{key}: 항목이 없습니다")
            continue
        levels = e.get("levels")
        if not isinstance(levels, list) or len(levels) != LEVELS:
            errors.append(f"{key}: levels 는 {LEVELS}개여야 합니다 (지금 {len(levels) if isinstance(levels, list) else 'None'})")
            continue
        prev_cost = -1
        for i, lv in enumerate(levels):
            want = i + 1
            if lv.get("level") != want:
                errors.append(f"{key}.levels[{i}].level 은 {want} 이어야 합니다 (지금 {lv.get('level')})")
            cost = lv.get("cost")
            if not isinstance(cost, (int, float)):
                errors.append(f"{key}.levels[{i}].cost 가 숫자가 아닙니다")
            else:
                if want == 1 and cost != 0:
                    errors.append(f"{key}: 1레벨 cost 는 0 (지금 {cost})")
                if want > 1 and cost <= 0:
                    errors.append(f"{key}: {want}레벨 cost 는 0보다 커야 합니다")
                if want > 1 and cost <= prev_cost:
                    errors.append(f"{key}: 업그레이드 비용이 단조 증가하지 않습니다 ({prev_cost} → {cost})")
                prev_cost = cost if want > 1 else prev_cost
            for f in fields:
                if f not in lv:
                    errors.append(f"{key}.levels[{i}] 에 {f} 가 없습니다")
                elif not isinstance(lv[f], (int, float)):
                    errors.append(f"{key}.levels[{i}].{f} 가 숫자가 아닙니다")
            if not lv.get("effect"):
                warnings.append(f"{key}.levels[{i}] 에 effect 설명이 없습니다")
        seen[key] = {"levels": len(levels), "costs": [lv.get("cost") for lv in levels]}

    # 레거시 level_1/level_2 미러가 levels 와 어긋나지 않는지 (있는 키만)
    for key in ("main_hall", "snack_stall", "gazebo"):
        e = entry(data, key) or {}
        lv1, lv2, levels = e.get("level_1"), e.get("level_2"), e.get("levels") or []
        if isinstance(lv1, dict) and levels:
            for k, v in lv1.items():
                if k in levels[0] and isinstance(v, (int, float)) and abs(v - levels[0][k]) > 1e-9:
                    warnings.append(f"{key}: level_1.{k}={v} 가 levels[0].{k}={levels[0][k]} 와 다릅니다")
        if isinstance(lv2, dict) and len(levels) > 1:
            for k in ("seats", "serve_sec_per_customer"):
                if k in lv2 and k in levels[1] and abs(lv2[k] - levels[1][k]) > 1e-9:
                    warnings.append(f"{key}: level_2.{k}={lv2[k]} 가 levels[1].{k}={levels[1][k]} 와 다릅니다")

    # 버스 러시
    rush = (data.get("economy", {}) or {}).get("bus_rush")
    if not isinstance(rush, dict):
        errors.append("economy.bus_rush 가 없습니다")
    else:
        for k, lo, hi in (("cooldown_sec", 10, 600), ("duration_sec", 3, 120), ("spawn_mul", 0.1, 1.0), ("coin_mul", 1.0, 5.0)):
            v = rush.get(k)
            if not isinstance(v, (int, float)) or not (lo <= v <= hi):
                errors.append(f"economy.bus_rush.{k} 는 {lo}~{hi} 범위여야 합니다 (지금 {v})")
        if not isinstance(rush.get("bus_spawn"), int) or rush.get("bus_spawn", 0) < 1:
            errors.append("economy.bus_rush.bus_spawn 는 1 이상의 정수여야 합니다")
        info["bus_rush"] = {k: rush.get(k) for k in ("cooldown_sec", "duration_sec", "spawn_mul", "coin_mul", "bus_spawn")}

    # 일일 목표
    goals = (data.get("daily_goals", {}) or {}).get("goals")
    if not isinstance(goals, list) or len(goals) != 3:
        errors.append("daily_goals.goals 는 3개여야 합니다")
    else:
        metrics = set()
        for g in goals:
            if g.get("metric") not in ("served", "earned", "rush"):
                errors.append(f"daily_goals.{g.get('id')}: metric 은 served/earned/rush 중 하나여야 합니다")
            metrics.add(g.get("metric"))
            for k in ("id", "label", "base_target", "reward"):
                if k not in g:
                    errors.append(f"daily_goals.{g.get('id')}: {k} 가 없습니다")
            if g.get("reward", 0) <= 0:
                errors.append(f"daily_goals.{g.get('id')}: reward 는 0보다 커야 합니다")
            if g.get("max_target") is not None and g["max_target"] < g.get("base_target", 0):
                errors.append(f"daily_goals.{g.get('id')}: max_target 이 base_target 보다 작습니다")
            if "{target}" not in str(g.get("label", "")):
                warnings.append(f"daily_goals.{g.get('id')}: label 에 {{target}} 자리표시자가 없습니다")
        if metrics != {"served", "earned", "rush"}:
            warnings.append(f"daily_goals 지표가 다양하지 않습니다: {sorted(metrics)}")
        info["daily_goals"] = [{k: g.get(k) for k in ("id", "metric", "base_target", "max_target", "reward")} for g in goals]

    # 오디오
    audio = data.get("audio") or {}
    bpm, bgm, sfx = audio.get("bgm_bpm"), audio.get("bgm_volume"), audio.get("sfx_volume")
    if not isinstance(bpm, (int, float)) or not (40 <= bpm <= 180):
        errors.append(f"audio.bgm_bpm 범위 오류 ({bpm})")
    for name, v in (("bgm_volume", bgm), ("sfx_volume", sfx)):
        if not isinstance(v, (int, float)) or not (0 <= v <= 1):
            errors.append(f"audio.{name} 는 0~1 이어야 합니다 ({v})")
    info["audio"] = {"bgm_bpm": bpm, "bgm_volume": bgm, "sfx_volume": sfx}

    report = {"ok": not errors, "errors": errors, "warnings": warnings, "info": info}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    for k, v in seen.items():
        print(f"  {k:<12} levels={v['levels']} costs={v['costs']}")
    print(f"errors: {len(errors)}  warnings: {len(warnings)}  (report: {os.path.relpath(OUT, ROOT)})")
    for e in errors:
        print("  ERROR", e)
    for w in warnings:
        print("  WARN ", w)
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
