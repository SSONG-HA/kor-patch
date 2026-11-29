"""스킬 젬의 설명문·능력치 문구·태그를 poedb us/kr 젬 페이지에서 짝지어 수집합니다.

PoB 는 젬 툴팁을 이렇게 그립니다.

    <이름>            Data/Gems.lua 의 name               → gems.json
    <태그 줄>          gem.tagString ("Lightning, Spell, AoE") → gem_tags.json
    <정보 줄>          Level/Cost/Cast Time …             → ui_ko.json
    <설명문>           grantedEffect.description          → skill_desc.json   ← 이 파일이 채움
    <능력치 줄>        StatDescriptions 로 렌더한 문장      → skill_stats.json ← 이 파일이 채움

poedb 의 젬 페이지에는 게임이 실제로 그리는 툴팁(`newItemPopup GemPopup`)이 그대로 있어,
영문/한글 페이지를 슬러그로 짝지으면 설명문과 능력치 문장을 1:1 로 얻을 수 있습니다.
능력치 값은 poedb 가 레벨 범위(`(6—198)`)로 보여 주므로, 값 자리는 `%1 %2` 자리표시로 바꾸고
런타임 숫자 정규화(`shape`)에 맞는 키를 만듭니다.

Usage:
    python3 tools/skills.py                # 전체 젬
    python3 tools/skills.py --limit 20     # 앞 20개만 (점검용)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, POB, fetch, load_json, load_lua_table, lua_to_py, page_links, save_json  # noqa: E402
from items import shape  # noqa: E402

PAGES = ["Skill_Gems", "Support_Gems", "Transfigured_Gems", "Exceptional"]
NDASH = re.compile(r'<span class="ndash">—</span>')
MARK = "\x01"


# ------------------------------------------------------------------ poedb pages

def fold(text: str) -> str:
    """발음 구별 부호를 뗀 비교용 이름 ("Maelström" -> "Maelstrom")."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def gem_pages() -> dict[str, str]:
    """영문 젬 이름 -> poedb 슬러그 (목록 페이지의 링크 글자 기준)."""
    out: dict[str, str] = {}
    for page in PAGES:
        us = page_links(fetch("https://poedb.tw/us/" + page, page + "_us.html"), "us")
        for slug, label in us.items():
            label = re.sub(r"\s+", " ", label).strip()
            out.setdefault(label, slug)
            out.setdefault(fold(label), slug)
    return out


def popup_blocks(html: str) -> list[str]:
    html = NDASH.sub("—", html)
    starts = [m.start() for m in re.finditer(r'newItemPopup GemPopup', html)]
    blocks = []
    for s in starts:
        e = html.find("itemboximage", s)
        blocks.append(html[s:e if e > 0 else s + 40000])
    return blocks


def text_of(raw: str) -> str:
    raw = NDASH.sub("—", raw)
    raw = re.sub(r"<br\s*/?>", "\n", raw)
    raw = re.sub(r"<[^>]+>", "", raw)
    return raw.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">") \
              .replace("&quot;", '"').replace("&#39;", "'").replace("&nbsp;", " ").strip()


def split_marks(raw: str) -> tuple[str, list[str]]:
    """`<span class='mod-value'>…</span>` 자리를 \\x01 로 바꾸고 값 목록을 돌려줍니다."""
    vals: list[str] = []

    def rep(m):
        vals.append(text_of(m.group(1)))
        return MARK

    s = re.sub(r"<span class=['\"]mod-value['\"]>(.*?)</span>", rep, raw, flags=re.S)
    return text_of(s), vals


def expand_lines(text: str, vals: list[str]) -> list[tuple[str, list[str]]]:
    """한 div 안의 여러 줄(`<br/>`)을 줄 단위로 나누고 값 목록을 줄마다 배분합니다."""
    out, vi = [], 0
    for piece in text.split("\n"):
        c = piece.count(MARK)
        out.append((piece, vals[vi:vi + c]))
        vi += c
    return out


def parse_popup(block: str) -> dict:
    name = re.search(r'<div class="itemName typeLine">\s*<span class="lc">(.*?)</span>', block, re.S)
    descs = [text_of(x) for x in re.findall(r'<div class="secDescrText">(.*?)</div>', block, re.S)]
    stats = [expand_lines(*split_marks(x))
             for x in re.findall(r'<div class="explicitMod">(.*?)</div>', block, re.S)]
    quals = [expand_lines(*split_marks(x))
             for x in re.findall(r'<div class="qualityMod">(.*?)</div>', block, re.S)]
    tags = [(href, text_tag)
            for href, text_tag in re.findall(r'class="GemTags"[^>]*href="([^"]*)"[^>]*>(.*?)</a>', block, re.S)]
    tags = [(h, text_of(t)) for h, t in tags]
    return {
        "name": text_of(name.group(1)) if name else "",
        "descs": [d for d in descs if d],
        "stats": stats,
        "quality": quals,
        "tags": tags,
    }


def pick_popup(html: str, kr_name: str) -> dict | None:
    blocks = popup_blocks(html)
    parsed = [parse_popup(b) for b in blocks]
    for p in parsed:
        if p["name"] == kr_name:
            return p
    return parsed[0] if parsed else None


# ------------------------------------------------------------------ templates

def en_line(text: str, vals: list[str]) -> str:
    """영문 능력치 줄: 자리표시를 값으로 되돌리고 레벨 범위는 한 레벨 값으로 줄입니다.

    poedb 는 레벨 범위를 `(21—321)` 처럼 보여 주지만 PoB 는 한 레벨 값(`321`)을 그립니다.
    괄호만 지우면 `21—321 to 32—482` 가 두 숫자로 갈라져 키가 달라지므로 괄호 안 첫 값을 씁니다.
    """
    out = text
    for v in vals:
        out = out.replace(MARK, v, 1)
    out = out.replace(MARK, "")
    out = re.sub(r"\(\s*([-+]?[\d][\d.,]*)\s*[-~—]\s*[\d][\d.,]*\s*\)", r"\1", out)
    out = re.sub(r"\(\s*([-+]?[\d][\d.,]*)\s*\)", r"\1", out)
    return out


def sig(s: str) -> str:
    """값 비교용 지문: 숫자·부호·소수점만 남깁니다."""
    return re.sub(r"[^0-9.,+\-]", "", s)


def head(s: str) -> str:
    """값의 첫 숫자 ("(21—321)" -> "21", "21-32" -> "21", "+4" -> "4")."""
    m = re.search(r"[-+]?[\d][\d.,]*", s.replace("\u2014", "-"))
    return m.group(0).lstrip("+") if m else ""


def tokens(line: str) -> list[str]:
    """런타임이 보는 숫자 토큰 목록 (shape 와 같은 규칙)."""
    s = line.replace("\u2014", "-").replace("\u2013", "-")
    s = re.sub(r"(?<=\d)\s+to\s+(?=\d)", "-", s)
    from items import NUM_TOKEN_RE
    return NUM_TOKEN_RE.findall(s)


def mark_tokens(en_vals: list[str], toks: list[str]) -> list[int] | None:
    """영문 값 자리표시가 각각 몇 번째 숫자 토큰인지 찾습니다."""
    heads = [head(t) for t in toks]
    out: list[int] = []
    pos = 0
    for v in en_vals:
        want = head(v)
        idx = None
        for j in range(pos, len(toks)):
            if heads[j] == want:
                idx = j
                break
        if idx is None and out:
            # "(6—198) to (32—1122)" 처럼 두 값이 한 토큰("6-198-32-1122")으로 합쳐진 경우
            idx = out[-1]
        if idx is None:
            return None
        out.append(idx)
        pos = idx
    return out


def kr_template(kr_text: str, kr_vals: list[str], en_vals: list[str], toks: list[str]) -> str | None:
    """한글 줄의 자리표시를 런타임 숫자 토큰 순번(%1 %2 …)으로 바꿉니다."""
    marks = mark_tokens(en_vals, toks)
    if marks is None:
        return None
    # 한글 쪽 값 순서를 영문 값 순서에 맞춘다 (어순이 달라도 숫자가 제자리에 들어가게)
    used: set[int] = set()
    order: list[int] = []
    for j, v in enumerate(kr_vals):
        idx = None
        for i, ev in enumerate(en_vals):
            if i not in used and sig(ev) == sig(v):
                idx = i
                break
        if idx is None:
            idx = j
            while idx in used and idx + 1 < len(en_vals):
                idx += 1
        used.add(idx)
        order.append(idx)
    out = kr_text
    for i in order:
        out = out.replace(MARK, "%%%d" % (marks[i] + 1), 1)
    if MARK in out:
        return None
    return out


def mergeable(tpl: str, n_tok: int, n_mark: int) -> tuple[bool, str]:
    """템플릿이 런타임 치환으로 온전히 채워지는지 확인합니다."""
    nums = sorted({int(x) for x in re.findall(r"%(\d+)", tpl)})
    if nums and max(nums) > n_tok:
        return False, "토큰 부족"
    if n_mark == n_tok + 1:
        # "6 to 32" 처럼 두 값이 한 토큰으로 합쳐진 경우: "…~…" 두 칸은 한 칸으로 합친다
        if re.search(r"%\d+~%\d+", tpl):
            return True, ""
        return False, "범위 합침 불가"
    if n_tok > n_mark:
        # 줄 안의 고정 숫자(예: "위세 5당 … 최대 30까지")는 그대로 두면 된다
        return True, ""
    return True, ""


def is_stat_id(text: str) -> bool:
    """poedb 가 접어서 보여 주는 숨은 능력치 id 줄 ("arc chain distance [35]")."""
    return bool(re.fullmatch(r"[a-z0-9\[\] ,.\+\-_/:%]+", text)) and " [" in text


def pair_lines(en: list[list[tuple[str, list[str]]]],
               kr: list[list[tuple[str, list[str]]]]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """영문 능력치 줄 -> (키, 한글 템플릿) 목록."""
    out, skipped = [], []
    for i, entry in enumerate(en):
        if i >= len(kr):
            break
        kentry = kr[i]
        if len(kentry) != len(entry):
            skipped.append("줄 수 %d≠%d: %s" % (len(entry), len(kentry),
                                              entry[0][0].replace(MARK, "#")[:40] if entry else ""))
            continue
        if [len(v) for _, v in entry] != [len(v) for _, v in kentry]:
            skipped.append("줄 나눔 위치 다름: " + entry[0][0].replace(MARK, "#")[:40])
            continue
        for (etext, evals), (ktext, kvals) in zip(entry, kentry):
            if is_stat_id(etext):
                continue
            if len(kvals) != len(evals):
                skipped.append("값 수 %d≠%d: %s" % (len(evals), len(kvals), etext.replace(MARK, "#")[:40]))
                continue
            if not evals:
                # 숫자가 없는 줄은 그대로 1:1
                key = shape(etext)
                if ktext.strip():
                    out.append((key, ktext, etext))
                continue
            line = en_line(etext, evals)
            key = shape(line)
            toks = tokens(line)
            tpl = kr_template(ktext, kvals, evals, toks)
            if not tpl:
                skipped.append("값 매칭 실패: " + line[:40])
                continue
            ok, why = mergeable(tpl, len(toks), len(evals))
            if not ok:
                skipped.append("%s: %s" % (why, line[:40]))
                continue
            if "#" in key and not re.search(r"%\d+", tpl):
                # 숫자를 박아 넣은 문형: 영문 숫자와 한글 숫자가 같을 때만 그 줄에 쓸 수 있다
                en_nums = [sig(t) for t in toks]
                kr_nums = [sig(x) for x in re.findall(r"\d[\d.,]*", tpl)]
                if en_nums != kr_nums:
                    skipped.append("고정 숫자: " + line[:40])
                    continue
            out.append((key, tpl, line))
    return out, skipped


# ------------------------------------------------------------------ main

def pob_gem_names() -> list[str]:
    if not POB:
        return sorted(load_json("gems.json"))
    path = os.path.join(POB, "Data", "Gems.lua")
    if not os.path.exists(path):
        return sorted(load_json("gems.json"))
    gems = lua_to_py(load_lua_table(path))
    names = []
    for v in gems.values():
        if isinstance(v, dict) and v.get("name"):
            names.append(v["name"])
    names.extend(pob_gem_meta().keys())
    return sorted(set(names))


def pob_gem_meta() -> dict[str, dict]:
    """PoB 가 실제로 그리는 젬 이름과 설명문을 계산합니다.

    - `Data/Gems.lua` 의 `name` + `Modules/Data.lua` 가 만드는 바알 변형 젬 이름
      (`"Vaal " .. 바알 스킬 baseTypeName`)
    - `Data/Skills/*.lua` 의 `description` (바알 젬은 두 번째 효과의 설명을 씁니다)

    자동 갱신 워크플로가 이 값으로 사전 키를 만들므로, PoB 가 그리는 문자열과 정확히 같아야 합니다.
    """
    if not POB or not os.path.isdir(os.path.join(POB, "Data", "Skills")):
        return {}
    try:
        import sys as _sys
        _sys.path.insert(0, "/workspace/.local/lib/python3.12/site-packages")
        from lupa.luajit21 import LuaRuntime
    except ImportError:
        return {}
    files = [f[:-4] for f in sorted(os.listdir(os.path.join(POB, "Data", "Skills")))
             if f.endswith(".lua")]
    lua = LuaRuntime(unpack_returned_tuples=True, encoding="utf-8")
    res = lua.execute("""
POB = %r
package.path = POB.."/?.lua;"..POB.."/?/init.lua;"..package.path
function copyTable(src, dup) local out = {} for k, v in pairs(src) do
  if dup and type(v) == "table" then out[k] = copyTable(v, true) else out[k] = v end end return out end
function round(v) return math.floor(v + 0.5) end
pcall(dofile, POB.."/Data/Global.lua")
local skills = {}
local function makeSkillMod(...) return {} end
local function makeFlagMod(...) return {} end
local function makeSkillDataMod(...) return {} end
for _, f in ipairs({%s}) do
  pcall(function() dofile(POB.."/Data/Skills/"..f..".lua")(skills, makeSkillMod, makeFlagMod, makeSkillDataMod) end)
end
local gems = dofile(POB.."/Data/Gems.lua")
local out = {}
for _, gem in pairs(gems) do
  if gem.name then
    local skill = gem.vaalGem and skills[gem.secondaryGrantedEffectId] or skills[gem.grantedEffectId]
    out[gem.name] = { name = gem.name, desc = skill and skill.description or "" }
  end
  if gem.vaalGem and gem.secondaryGrantedEffectId then
    for _, alt in ipairs({ "AltX", "AltY" }) do
      local s = skills[gem.secondaryGrantedEffectId .. alt]
      if s and s.baseTypeName then
        local n = "Vaal " .. s.baseTypeName
        if not out[n] then
          out[n] = { name = n, desc = s.description or "" }
        end
      end
    end
  end
end
return out
""" % (POB, ", ".join('"%s"' % f for f in files)))
    out = {}
    for name, meta in res.items():
        desc = meta["desc"] or ""
        out[str(name)] = {"desc": str(desc)}
    return out


def resolve_slug(name: str, pages: dict[str, str]) -> tuple[str | None, str]:
    """이름 -> (슬러그, 대체 사유). 바알 변형 젬은 원본 바알 스킬 페이지를 쓴다."""
    if name in pages:
        return pages[name], ""
    if name + " Support" in pages:
        return pages[name + " Support"], ""
    if fold(name) in pages:
        return pages[fold(name)], ""
    if fold(name + " Support") in pages:
        return pages[fold(name + " Support")], ""
    if name.startswith("Vaal ") and " of " in name:
        base = name.split(" of ")[0]
        if base in pages:
            return pages[base], "vaal-base"
    return None, "missing"


def vaal_gem_names(names: list[str]) -> dict[str, str]:
    """바알 변형 젬 이름을 기존 젬 이름 규칙으로 조립합니다 ("바알 " + 원본 이름).

    poedb 에 페이지가 없는 이름이라도 `Vaal Arc` → `바알 연쇄 번개` 처럼 앞에 `바알 ` 만 붙으면
    인게임 표기와 같습니다.
    """
    try:
        known = load_json("gems.json")
    except FileNotFoundError:
        return {}
    out = {}
    for name in names:
        if not name.startswith("Vaal ") or name in known:
            continue
        base = known.get(name[5:])
        if base:
            out[name] = "바알 " + base
    return out


def add_stat(table: dict[str, str], key: str, tpl: str) -> None:
    """같은 키에 여러 문형이 오면 자리표시가 많은 쪽을 남깁니다.

    "200% increased Knockback Distance"(고정값)와 "50% increased Knockback Distance"(젬 레벨에 따라 변함)는
    숫자를 지운 키가 같습니다. 자리표시가 있는 문형은 두 경우 모두 맞게 그리므로 그쪽을 씁니다.
    """
    old = table.get(key)
    if old is None or len(re.findall(r"%\d+", tpl)) > len(re.findall(r"%\d+", old)):
        table[key] = tpl


def prune_stats(table: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """숫자를 박아 넣은 문형은 위험합니다.

    키가 `#` 를 갖는데 한글에 자리표시가 없으면, 다른 값의 줄에서 고정 숫자가 그대로 보입니다.
    반대로 키에 `#` 가 없는데 한글에 숫자가 있으면 그 숫자는 근거 없는 값입니다.
    """
    out, dropped = {}, []
    for key, tpl in table.items():
        # 키에 숫자 자리가 있는데 한글에 자리표시가 없으면 다른 값의 줄에 고정 숫자가 그대로 보인다.
        # (반대 경우 — 키에 숫자 자리가 없는데 한글에 "1초" 처럼 숫자가 있는 것 — 는 정상 번역이다)
        if "#" in key and not re.search(r"%\d+", tpl):
            dropped.append(key)
            continue
        # 키에 숫자 자리가 없는데 한글에 '%' 만 남아 있으면 숫자가 빠진 문형이다
        if "#" not in key and "%" in tpl:
            dropped.append(key)
            continue
        out[key] = tpl
    return out, dropped


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--start", type=int, default=0, help="앞에서 건너뛸 젬 수 (나눠 돌릴 때)")
    ap.add_argument("--append", action="store_true", help="기존 결과에 이어 붙이기")
    args = ap.parse_args()

    pages = gem_pages()
    meta = pob_gem_meta()
    names = pob_gem_names()
    if args.start:
        names = names[args.start:]
    if args.limit:
        names = names[:args.limit]
    print("poedb 슬러그 %d개, PoB 젬 %d개" % (len(pages), len(names)))

    desc_map: dict[str, str] = {}
    stat_map: dict[str, str] = {}
    tag_map: dict[str, str] = {}
    if args.append:
        for fname, target in (("skill_desc.json", desc_map), ("skill_stats.json", stat_map),
                              ("gem_tags.json", tag_map)):
            if os.path.exists(os.path.join(DATA, fname)):
                target.update(load_json(fname))
    report = {"gems": 0, "desc": 0, "stat_lines": 0, "missing": [], "vaal": [], "skipped": []}

    for n, name in enumerate(names):
        slug, why = resolve_slug(name, pages)
        if not slug:
            report["missing"].append(name)
            continue
        try:
            us = pick_popup(fetch("https://poedb.tw/us/" + slug, "gem_%s_us.html" % slug), name)
            kr = pick_popup(fetch("https://poedb.tw/kr/" + slug, "gem_%s_kr.html" % slug), "")
        except Exception as exc:  # noqa: BLE001
            report["skipped"].append([name, "fetch: %s" % exc])
            continue
        if not us or not kr:
            report["skipped"].append([name, "popup 없음"])
            continue
        report["gems"] += 1
        if why == "vaal-base":
            report["vaal"].append(name)

        # 이름·태그
        for href, label in kr["tags"]:
            if href and label:
                tag_map.setdefault(href, label)

        # 설명문: PoB 가 실제로 그리는 문장을 키로, 같은 젬 페이지의 한글 설명을 값으로 둔다.
        # (poedb 영문과 PoB 문장이 미묘하게 다른 젬이 있어 페이지 영문을 키로 쓰면 조회가 빗나간다)
        page_en = "\n".join(us["descs"]).strip()
        en_desc = meta.get(name, {}).get("desc") or page_en
        en_desc = en_desc.strip()
        kr_desc = "\n".join(kr["descs"]).strip()
        if en_desc and kr_desc and len(en_desc) > 10:
            desc_map[en_desc] = kr_desc
            if en_desc != page_en:
                report.setdefault("desc_text_diff", []).append(name)
            for a, b in zip(page_en.split("\n"), kr_desc.split("\n")):
                if a.strip() and b.strip():
                    desc_map[a.strip()] = b.strip()
            if en_desc != page_en:
                for a, b in zip(en_desc.split("\n"), kr_desc.split("\n")):
                    if a.strip() and b.strip():
                        desc_map[a.strip()] = b.strip()
            report["desc"] += 1

        # 능력치 줄 (일반 + 퀄리티)
        for key, tpl, line in pair_lines(us["stats"], kr["stats"])[0]:
            add_stat(stat_map, key, tpl)
            report["stat_lines"] += 1
        for key, tpl, line in pair_lines(us["quality"], kr["quality"])[0]:
            add_stat(stat_map, key, tpl)
            report["stat_lines"] += 1

        if (n + 1) % 50 == 0:
            print("  %d/%d … 설명 %d, 능력치 %d, 태그 %d" % (
                n + 1, len(names), len(desc_map), len(stat_map), len(tag_map)))

    stat_map, dropped = prune_stats(stat_map)
    report["dropped"] = dropped
    save_json("skill_desc.json", desc_map)
    save_json("skill_stats.json", stat_map)
    save_json("gem_tags.json", tag_map)
    save_json("gem_names_extra.json", vaal_gem_names(names))
    save_json("skills_report.json", report)
    print("완료: 젬 %d, 설명 %d, 능력치 문형 %d, 태그 %d" % (
        report["gems"], len(desc_map), len(stat_map), len(tag_map)))
    print("슬러그 없음 %d, 바알 대체 %d, 건너뜀 %d" % (
        len(report["missing"]), len(report["vaal"]), len(report["skipped"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
