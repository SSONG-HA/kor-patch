"""UI 라벨 사전 보강 (v2.0.4).

1) data/ui_ko.json 에 스킬 탭·도움말 블록·탭 공통 라벨을 손번역으로 더한다.
2) data/ui_family_ko.json 을 만든다 — PoB `data.powerStatList` 의 스탯 이름과
   그 파생형("Minion …", "Sort by …"), 장착 부위·아이템 유형·속성 촉매 등
   드롭다운 목록 라벨을 기계적으로 만든다.

사용: python3 tools/ui_labels.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA  # noqa: E402


# ── 1) 스킬 탭 / 공통 라벨 (손번역) ─────────────────────────────────────────────
SKILL_UI = {
    # 왼쪽 아래 사용 팁 (PoB SkillsTab.lua 의 groupTip 라벨)
    "Usage Tips:": "사용 팁:",
    "- You can copy/paste socket groups using Ctrl+C and Ctrl+V.":
        "- Ctrl+C / Ctrl+V 로 소켓 그룹을 복사·붙여넣기 할 수 있습니다.",
    "- Ctrl + Click to enable/disable socket groups.":
        "- Ctrl + 클릭으로 소켓 그룹을 켜고 끕니다.",
    "- Ctrl + Right click to include/exclude in FullDPS calculations.":
        "- Ctrl + 우클릭으로 전체 DPS 계산에 넣거나 뺍니다.",
    "- Right click to set as the Main skill group.":
        "- 우클릭으로 주 스킬 그룹으로 지정합니다.",

    # 장착 위치 아래 소켓 줄
    "This item cannot have sockets": "이 아이템에는 소켓을 만들 수 없습니다",
    "No item is equipped in this slot.": "이 부위에 장착된 아이템이 없습니다.",
    "Select the item in which this skill is socketed.":
        "이 스킬이 장착된 아이템을 선택하십시오.",
    "Rebuild the item's sockets to match the groups assigned to it.":
        "이 아이템에 지정된 그룹에 맞게 소켓을 다시 만듭니다.",
    "This will allow the skill to benefit from modifiers on the item that affect socketed gems.":
        "이렇게 하면 이 스킬이 아이템의 장착된 젬 관련 속성 효과를 받습니다.",

    # 소켓 그룹 툴팁
    "Inactive Gems:": "비활성 젬:",
    "(Unsupported)": "(미지원)",
    "(Disabled)": "(비활성)",
    "(Superseded)": "(대체됨)",
    "(Cannot apply to any of the active skills)": "(어떤 활성 스킬에도 적용되지 않음)",
    "Note: this group is disabled because it is socketed in the inactive weapon set.":
        "참고: 이 그룹은 비활성 무기 세트에 장착되어 있어 꺼져 있습니다.",
    "You cannot delete this group, but it will disappear if you lose the above sources.":
        "이 그룹은 삭제할 수 없습니다. 위 출처를 잃으면 사라집니다.",
    "Custom Modifiers": "사용자 속성",

    # 상단 바 레벨 조정 버튼 · 계산 탭 소환수 패널
    "Auto": "자동",
    "Manual": "수동",
    "Minion Skill:": "소환수 스킬:",
    "Show Minion Stats:": "소환수 스탯 표시:",

    # 경고 패널 · 아이템 안내
    "Warnings": "경고",
    "Activating this flask will give you:": "이 플라스크를 활성화하면 다음을 얻습니다:",
    "# of Nearby Non-Golem Minions:": "주변 비골렘 소환수 수:",

    # 스킬 세트 관리 / 젬 선택 팝업
    "Manage Skill Sets": "스킬 세트 관리",
    "Remove this gem.": "이 젬을 제거합니다.",
    "Remove this imbued support.": "이 부여된 보조 젬을 제거합니다.",
    "Match Character Level": "캐릭터 레벨에 맞추기",
    "Level 1": "레벨 1",
    "Awakened Maximum": "각성 최고 레벨",
    "Corrupted Maximum": "타락 최고 레벨",
    "Non-Exceptional": "일반 젬",
    "All gems default to level 1.": "모든 젬을 1레벨로 시작합니다.",
    "All gems default to their highest valid non-corrupted gem level.":
        "모든 젬을 타락하지 않은 최고 유효 레벨로 시작합니다.",
    "All gems default to their highest valid corrupted gem level.":
        "모든 젬을 타락한 최고 유효 레벨로 시작합니다.",
    "At +20% Quality:": "품질 +20%일 때:",
    "Enabling this gem will give you:": "이 젬을 켜면 다음을 얻습니다:",
    "Disabling this gem will give you:": "이 젬을 끄면 다음을 얻습니다:",
    "Setting to 20 quality will give you:": "품질을 20으로 맞추면 다음을 얻습니다:",
    "Note: `count` integer value scales the DPS of associated skill by a scalar.":
        "참고: `count` 정수 값은 연관 스킬의 DPS를 배수로 조정합니다.",
    "To be used with totems, minions, shot-gunning of projectiles (e.g., VD, magma-orbs),":
        "토템, 소환수, 투사체 다중 발사(예: VD, 용암 구슬)에 쓰이며,",
    "multi-hit projectiles (e.g. ball-lightning), traps, mines.":
        "다중 타격 투사체(예: 번개 구슬), 함정, 지뢰에도 씁니다.",

    # 아이템 탭
    "Equipped items:": "장착한 아이템:",

    # 계산 탭
    "Dmg. Mit. Regen": "피해 완화·재생",
    "Enemy Degens:": "적 지속 피해:",

    # 사이드바 섹션 머리말 (Modules/Build.lua RefreshStatList)
    "Minion": "소환수",
    "Player": "플레이어",
    "Skill disabled": "스킬 비활성",
    "Current build": "현재 빌드",
    "Skill Set": "스킬 세트",
    "Main": "메인",

    # 공통
    "<< Back": "<< 뒤로",
    "-- Select Metric --": "-- 지표 선택 --",
    "No league": "리그 없음",
    "Race Events": "레이스 이벤트",
    # Viscera(내장) 아이템 부위
    "Head": "머리",
    "Body": "몸통",
    "Arm": "팔",
    "Leg": "다리",
}

# 아이템 탭 도움말 블록 (ItemsTab.lua 의 displayItemTip, 줄바꿈까지 그대로)
ITEMS_HELP = (
    "Double-click an item from one of the lists,\n"
    "or copy and paste an item from in game\n"
    "(hover over the item and Ctrl+C) to view or edit\n"
    "the item and add it to your build. You can\n"
    "also clone an item within Path of Building by\n"
    "copying and pasting it with Ctrl+C and Ctrl+V.\n"
    "\n"
    "You can Control + Click an item to equip it, or\n"
    "drag it onto the slot.  This will also add it to\n"
    "your build if it's from the unique/template list.\n"
    "If there's 2 slots an item can go in,\n"
    "holding Shift will put it in the second."
)
ITEMS_HELP_KO = (
    "목록에서 아이템을 더블클릭하거나\n"
    "게임에서 아이템을 복사해 붙여넣으면\n"
    "(아이템에 마우스를 올리고 Ctrl+C)\n"
    "아이템을 확인·편집하고 빌드에 추가할 수 있습니다.\n"
    "Ctrl+C / Ctrl+V 로 Path of Building 안에서\n"
    "아이템을 복제할 수도 있습니다.\n"
    "\n"
    "Ctrl + 클릭으로 아이템을 장착하거나\n"
    "부위로 끌어다 놓아도 됩니다. 유니크/템플릿 목록에서\n"
    "고른 아이템이면 빌드에도 함께 추가됩니다.\n"
    "넣을 수 있는 부위가 두 곳이면\n"
    "Shift 를 누른 채로 놓으면 두 번째 부위에 들어갑니다."
)

# 메모 탭 도움말 블록 (NotesTab.lua)
NOTES_HELP = (
    "You can use Ctrl +/- (or Ctrl+Scroll) to zoom in and out and Ctrl+0 to reset.\n"
    "This field also supports different colors.  Using the caret symbol (^) followed by a Hex code or a number (0-9) will set the color.\n"
    "Below are some common color codes PoB uses:\t"
)
NOTES_HELP_KO = (
    "Ctrl + +/- (또는 Ctrl+휠)로 화면을 확대·축소하고 Ctrl+0 으로 되돌릴 수 있습니다.\n"
    "이 입력란은 색상 코드도 지원합니다. 캐럿(^) 뒤에 16진 코드나 숫자(0-9)를 쓰면 그 색으로 표시됩니다.\n"
    "PoB 가 쓰는 대표 색상 코드는 다음과 같습니다:\t"
)

# 파티 탭 도움말 (PartyTab.lua) — 폭에 맞춰 다시 줄바꿈되므로 문단 전체를 한 키로 둔다
PARTY_HELP = (
    "To import a build it must be exported with \"Export support\" enabled in the import/export tab\n"
    "\tAuras with the highest effect will take priority, your curses will take priority over a support's\n"
    "\t\n"
    "\tAll of these effects can be found in the Calcs tab"
)
PARTY_HELP_KO = (
    "빌드를 가져오려면 가져오기/내보내기 탭에서 \"보조 내보내기\"를 켜고 내보내야 합니다\n"
    "\t효과가 가장 높은 오라가 우선하며, 저주는 보조의 저주보다 우선합니다\n"
    "\t\n"
    "\t이 효과들은 모두 계산 탭에서 확인할 수 있습니다"
)


# ── 1-2) 사이드바 스탯 라벨 (Modules/BuildDisplayStats.lua) ──────────────────
# 화면에는 label..":" 형태로 그려지므로 런타임이 콜론을 떼고 본문만 찾습니다.
STAT_SIDEBAR = {
    "%Inc Armour from Tree": "트리 방어도 증가 %",
    "%Inc ES from Tree": "트리 에너지 보호막 증가 %",
    "%Inc Evasion from Tree": "트리 회피 증가 %",
    "%Inc Life from Tree": "트리 생명력 증가 %",
    "%Inc Mana from Tree": "트리 마나 증가 %",
    "Activations per Brand": "브랜드당 활성화 횟수",
    "Active Minion Limit": "활성 소환수 제한",
    "Attachment Range": "부착 거리",
    "Attack Dodge Chance": "공격 회피 확률",
    "Attack Rate": "공격 속도",
    "Attack/Cast Rate": "공격/시전 속도",
    "Aura Duration": "오라 지속시간",
    "Aura Effect Mod": "오라 효과",
    "Average Burst Damage": "평균 폭발 피해",
    "Average Dmg. inc. Ignite": "점화 포함 평균 피해",
    "Avg. Mines per Throw": "투척당 평균 지뢰",
    "Avg. Traps per Throw": "투척당 평균 함정",
    "Bounces Count": "튕김 횟수",
    "Burning Ground DPS": "불타는 지면 DPS",
    "Cast Time": "시전 시간",
    "Caustic Ground DPS": "부식성 지면 DPS",
    "Channel Time": "집중 시간",
    "Combined Total Damage": "합산 총 피해",
    "Corrupting Blood DPS": "부패한 피 DPS",
    "Curse Effect Mod": "저주 효과",
    "Damage inc. Impale": "관통 포함 피해",
    "Decay DPS": "부패 DPS",
    "Dexterity Required": "민첩 요구",
    "ES Leech/Gain per Hit": "에너지 보호막 흡수/명중당 획득",
    "ES Recovery": "에너지 보호막 회복",
    "Effective Crit Chance": "유효 치명타 확률",
    "Enemy Life Equivalent": "적 생명력 환산",
    "Energy Shield Cost": "에너지 보호막 소모",
    "Fork Count": "분기 횟수",
    "Full Dot DPS": "전체 지속 피해 DPS",
    "Hit Chance": "명중 확률",
    "Hit Rate": "명중 속도",
    "Impale DPS": "관통 DPS",
    "Impale Damage": "관통 피해",
    "Intelligence Required": "지능 요구",
    "Life Leech/Gain per Hit": "생명력 흡수/명중당 획득",
    "Life Leech/On Hit Rate": "생명력 흡수/명중 시 회복량",
    "Life Recoverable": "회복 가능 생명력",
    "MH Accuracy": "주무기 정확도",
    "Mana Leech/Gain per Hit": "마나 흡수/명중당 획득",
    "Mana Leech/On Hit Rate": "마나 흡수/명중 시 회복량",
    "Mana Recovery": "마나 회복",
    "Max Chain Count": "최대 연쇄 횟수",
    "Max Eff. KF Attack Rate": "최대 유효 KF 공격 속도",
    "Max Number of Seals": "최대 인장 수",
    "Mine Throwing Time": "지뢰 투척 시간",
    "Mirage Burning Ground DPS": "환영 불타는 지면 DPS",
    "Mirage Caustic Ground DPS": "환영 부식성 지면 DPS",
    "Net ES Recovery": "순 에너지 보호막 회복",
    "Net Life Recovery": "순 생명력 회복",
    "Net Mana Recovery": "순 마나 회복",
    "OH Accuracy": "보조무기 정확도",
    "Omniscience": "전지",
    "Omniscience Required": "전지 요구",
    "Pierce Count": "관통 횟수",
    "Proj, Split Count": "투사체 분할 횟수",
    "Proj. Speed Mod": "투사체 속도",
    "Projectile Count": "투사체 수",
    "PvP Average Damage": "PvP 평균 피해",
    "PvP Average Hit": "PvP 평균 명중 피해",
    "PvP Hit DPS": "PvP 명중 DPS",
    "PvP Hit Taken": "PvP 받는 피격",
    "Quantity Multiplier": "수량 배율",
    "Rage Cost": "격노 소모",
    "Rage Cost per second": "초당 격노 소모",
    "Rage Regen": "격노 재생",
    "Reservation DPS": "점유 DPS",
    "Reserve Duration": "점유 지속시간",
    "Seal Gain Frequency": "인장 획득 빈도",
    "Secondary Duration": "보조 지속시간",
    "Skill Cooldown": "스킬 재사용 대기시간",
    "Skill DPS": "스킬 DPS",
    "Soul Cost": "영혼 소모",
    "Soul Gain Prevent.": "영혼 획득 방지",
    "Stored Uses": "충전 사용 횟수",
    "Strength Required": "힘 요구",
    "Sustainable Trauma": "지속 가능한 외상",
    "Time to Gain Max Seals": "최대 인장 획득 시간",
    "Total DPS inc. Bleed": "출혈 포함 총 DPS",
    "Total DPS inc. Impale": "관통 포함 총 DPS",
    "Total Damage per Bleed": "출혈당 총 피해",
    "Total Damage per Ignite": "점화당 총 피해",
    "Total Degen": "총 손실",
    "Total Explode Chance": "총 폭발 확률",
    "Total Mirage DPS": "환영 전체 DPS",
    "Total Net Recovery": "총 순 회복",
    "Total Wisp DPS": "위습 전체 DPS",
    "Totem Placement Time": "토템 설치 시간",
    "Trap Cooldown": "함정 재사용 대기시간",
    "Trap Throwing Time": "함정 투척 시간",
}

# 버튼 폭이 좁아 긴 라벨이 옆 버튼을 침범하는 곳 (PoB 가 잡아 둔 폭에 맞춘 짧은 표기)
SHORT_BUTTONS = {
    "Save As": "다른 이름",
    "Import/Export Build": "가져오기/내보내기",
    "Manual": "수동",
    "Auto": "자동",
}


# ── 2) PoB data.powerStatList 라벨 (Modules/Data.lua) ─────────────────────────
STATS = {
    "Offence/Defence": "공격/방어",
    "Name": "이름",
    "Full DPS": "전체 DPS",
    "Combined DPS": "합산 DPS",
    "Hit DPS": "명중 DPS",
    "Impale + Hit DPS": "관통 + 명중 DPS",
    "Average Hit": "평균 명중 피해",
    "Attack/Cast Speed": "공격/시전 속도",
    "DoT DPS": "지속 피해 DPS",
    "Bleed DPS": "출혈 DPS",
    "Ignite DPS": "점화 DPS",
    "Poison DPS": "중독 DPS",
    "Life": "생명력",
    "Life regen": "생명력 재생",
    "Life leech": "생명력 흡수",
    "Armour": "방어도",
    "Evasion": "회피",
    "Energy Shield": "에너지 보호막",
    "Recoverable ES": "회복 가능 에너지 보호막",
    "Energy Shield regen": "에너지 보호막 재생",
    "Energy Shield leech": "에너지 보호막 흡수",
    "Mana": "마나",
    "Mana regen": "마나 재생",
    "Mana leech": "마나 흡수",
    "Ward": "수호",
    "Strength": "힘",
    "Dexterity": "민첩",
    "Intelligence": "지능",
    "Total Attributes": "총 속성",
    "Melee avoid chance": "근접 회피 확률",
    "Spell avoid chance": "주문 회피 확률",
    "Projectile avoid chance": "투사체 회피 확률",
    "Effective Hit Pool": "유효 생명력 풀",
    "Eff. Maximum Hit Taken": "유효 최대 피격",
    "Taken Phys dmg": "받는 물리 피해",
    "Taken Lightning dmg": "받는 번개 피해",
    "Taken Cold dmg": "받는 냉기 피해",
    "Taken Fire dmg": "받는 화염 피해",
    "Taken Chaos dmg": "받는 카오스 피해",
    "Crit Chance": "치명타 확률",
    "Crit Multiplier": "치명타 피해 배율",
    "Bleed Chance": "출혈 확률",
    "Freeze Chance": "동결 확률",
    "Ignite Chance": "점화 확률",
    "Shock Chance": "감전 확률",
    "Move speed": "이동 속도",
    "Light Radius": "광원 반경",
    "Block Chance": "막기 확률",
    "Spell Block Chance": "주문 막기 확률",
    "Spell Suppression Chance": "주문 억제 확률",
}

# 장착 부위 (SkillsTab groupSlot · ItemDB slot 필터)
SLOTS = {
    "None": "없음",
    "Weapon 1": "무기 1",
    "Weapon 2": "무기 2",
    "Weapon 1 (Swap)": "무기 1 (교체)",
    "Weapon 2 (Swap)": "무기 2 (교체)",
    "Weapon 1 Swap": "무기 1 교체",
    "Weapon 2 Swap": "무기 2 교체",
    "Helmet": "투구",
    "Body Armour": "갑옷",
    "Gloves": "장갑",
    "Boots": "장화",
    "Amulet": "목걸이",
    "Ring 1": "반지 1",
    "Ring 2": "반지 2",
    "Ring 3": "반지 3",
    "Belt": "허리띠",
    "Jewel": "주얼",
    "Flask": "플라스크",
    "Quiver": "화살통",
    "Shield": "방패",
}

# 아이템 유형 (아이템 탭 유니크/레어 목록 필터)
ITEM_TYPES = {
    "Jewellery": "장신구",
    "One Handed Melee": "한손 근접",
    "Two Handed Melee": "양손 근접",
    "Claw": "클로",
    "Dagger": "단검",
    "One Handed Axe": "한손 도끼",
    "One Handed Mace": "한손 철퇴",
    "One Handed Sword": "한손 검",
    "Sceptre": "셉터",
    "Staff": "지팡이",
    "Two Handed Axe": "양손 도끼",
    "Two Handed Mace": "양손 철퇴",
    "Two Handed Sword": "양손 검",
    "Wand": "마법봉",
}

# 아이템 확보 경로 · 영향력 · 촉매 · 검색 방식 · 요구 조건
MISC_ITEMS = {
    "Any source": "모든 획득 경로",
    "Unobtainable": "획득 불가",
    "Vendor Recipe": "상점 조합식",
    "Upgraded": "업그레이드",
    "Boss Item": "보스 아이템",
    "Core Drop Pool": "기본 드롭 풀",
    "Elder": "장로",
    "Warlord": "전쟁군주",
    "Hunter": "사냥꾼",
    "Redeemer": "구원자",
    "Searing Exarch": "불타는 대행자",
    "Eater of Worlds": "세계 포식자",
    "Catalyst": "촉매",
    "Abrasive (Attack)": "연마 (공격)",
    "Accelerating (Speed)": "가속 (속도)",
    "Dextral (Suffix)": "우측 (접미어)",
    "Fertile (Life & Mana)": "비옥 (생명력 및 마나)",
    "Imbued (Caster)": "부여 (시전)",
    "Intrinsic (Attribute)": "본질 (속성)",
    "Noxious (Physical & Chaos Damage)": "유독 (물리 및 카오스 피해)",
    "Sinistral (Prefix)": "좌측 (접두어)",
    "Tempering (Defense)": "담금질 (방어)",
    "Turbulent (Elemental)": "난류 (원소)",
    "Unstable (Critical)": "불안정 (치명타)",
    "Names": "이름",
    "Modifiers": "속성",
    "Current level": "현재 레벨",
    "Current attributes": "현재 속성",
    "Current useable": "현재 사용 가능",
    "Current Loadout": "현재 장비 구성",
    "Unused Items": "미사용 아이템",
    "Rare Templates": "레어 템플릿",
}

# 파티 탭 · 계산 탭 계산 모드, 트리 탭 화면 필터
MISC_TABS = {
    "Unbuffed": "버프 없음",
    "Buffed": "버프 포함",
    "In Combat": "전투 중",
    "Show Unallocated": "미할당만 표시",
    "Show Unallocated & Clusters": "미할당 및 군 주얼 표시",
    "Show Allocated": "할당된 노드 표시",
    "Manage trees... (ctrl-m)": "패시브 트리 관리... (ctrl-m)",
    "Custom": "사용자 지정",
}


def main() -> None:
    ui_path = os.path.join(DATA, "ui_ko.json")
    ui = json.load(open(ui_path, encoding="utf-8"))
    before = len(ui)
    for table in (SKILL_UI, STAT_SIDEBAR, MISC_ITEMS, MISC_TABS):
        for k, v in table.items():
            ui.setdefault(k, v)
    for k, v in SHORT_BUTTONS.items():
        ui[k] = v
    # 젬·패시브·유니크·베이스의 정식 이름이 기준입니다.
    # 보조 사전에 같은 영문 키가 있으면 정식 이름을 남기고 건너뜁니다.
    official = {}
    for fname in ("gems.json", "passives_names.json", "uniques.json", "bases.json",
                  "gem_names_extra.json"):
        path = os.path.join(DATA, fname)
        if os.path.exists(path):
            for k, v in json.load(open(path, encoding="utf-8")).items():
                official.setdefault(k, v)
    for name, label in (("pob_skills_ko.json", "스킬 이름 사전"), ("config_ko.json", "설정 항목 사전")):
        path = os.path.join(DATA, name)
        if not os.path.exists(path):
            continue
        extra = json.load(open(path, encoding="utf-8"))
        before = len(ui)
        skipped = []
        for k, v in extra.items():
            if k in official and official[k] != v:
                skipped.append(k)
                continue
            ui.setdefault(k, v)
        print("%s %d개 (신규 %d, 정식 이름 우선 %d)" % (label, len(extra), len(ui) - before, len(skipped)))
    ui.setdefault(ITEMS_HELP, ITEMS_HELP_KO)
    ui.setdefault(NOTES_HELP, NOTES_HELP_KO)
    ui.setdefault(PARTY_HELP, PARTY_HELP_KO)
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
