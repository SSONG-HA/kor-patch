"""PoE2 UI 라벨 사전 보강 (v2.0.4).

PoE1 쪽 tools/ui_labels.py 의 표를 그대로 쓰고, PoE2 에만 있는 항목
(정신력·희귀도, 보조 젬 혈통 분류, 젬 레벨 옵션, 젬 레벨 기본값 설명)을 더합니다.

사용: python3 poe2/tools/ui_labels.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import DATA  # noqa: E402  (poe2/data)

SPEC = importlib.util.spec_from_file_location(
    "kor_ui_labels", os.path.join(HERE, "..", "..", "tools", "ui_labels.py"))
POE1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(POE1)

# PoE2 에만 있는 스킬 탭 문구
SKILL_UI = dict(POE1.SKILL_UI)
SKILL_UI.update({
    "Lineage": "혈통",
    "Non-Lineage": "일반",
    "Normal Maximum": "일반 최대",
    "Not Corrupted": "타락하지 않음",
    "Corrupted": "타락",
    "+1 to Gem Level": "젬 레벨 +1",
    "-1 to Gem Level": "젬 레벨 -1",
    "All gems default to their highest valid corrupted gem level.\n"
    "Awakened gems default to their highest valid non-corrupted gem level.":
        "일반 젬은 타락한 최고 유효 레벨로,\n"
        "각성 젬은 타락하지 않은 최고 유효 레벨로 시작합니다.",
    "All gems default to their highest valid non-corrupted gem level that your character meets the level requirement for.\n"
    "This hides gems with a minimum level requirement above your character level, preventing them from showing up in the dropdown list.":
        "캐릭터가 레벨 요구 조건을 충족하는 타락하지 않은 최고 유효 레벨로 모든 젬을 시작합니다.\n"
        "이렇게 하면 캐릭터 레벨보다 높은 최소 레벨 요구가 있는 젬이 목록에 나타나지 않습니다.",
})

# PoE2 스탯 이름 (Modules/Data.lua 의 powerStatList)
STATS = dict(POE1.STATS)
STATS.update({
    "Spirit": "정신력",
    "Rarity of Items found": "발견하는 아이템 희귀도",
})

SLOTS = dict(POE1.SLOTS)
ITEM_TYPES = dict(POE1.ITEM_TYPES)


def main() -> None:
    ui_path = os.path.join(DATA, "ui_ko.json")
    ui = json.load(open(ui_path, encoding="utf-8"))
    before = len(ui)
    for table in (SKILL_UI, POE1.MISC_TABS, POE1.STAT_SIDEBAR):
        for k, v in table.items():
            ui.setdefault(k, v)
    # 버튼 폭에 맞춘 짧은 표기 (상단 바 저장·가져오기 버튼). PoE2 도 같은 레이아웃이다.
    for k, v in POE1.SHORT_BUTTONS.items():
        ui[k] = v
    # 설정 탭 항목은 두 게임의 문구가 같은 것이 대부분이다 (없는 항목은 그냥 남는다).
    cfg_path = os.path.join(HERE, "..", "..", "data", "config_ko.json")
    if os.path.exists(cfg_path):
        for k, v in json.load(open(cfg_path, encoding="utf-8")).items():
            ui.setdefault(k, v)
    ui.setdefault(POE1.ITEMS_HELP, POE1.ITEMS_HELP_KO)
    ui.setdefault(POE1.NOTES_HELP, POE1.NOTES_HELP_KO)
    with open(ui_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ui, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("ui_ko.json %d -> %d entries" % (before, len(ui)))

    family = {}
    for label, ko in STATS.items():
        family.setdefault(label, ko)
        family.setdefault("Minion " + label, "소환수 " + ko)
        family.setdefault("Sort by " + label, ko + " 순 정렬")
        family.setdefault("Sort by Minion " + label, "소환수 " + ko + " 순 정렬")
    for table in (SLOTS, ITEM_TYPES):
        for k, v in table.items():
            family.setdefault(k, v)
    out = os.path.join(DATA, "ui_family_ko.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(family, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("ui_family_ko.json %d entries" % len(family))


if __name__ == "__main__":
    main()
