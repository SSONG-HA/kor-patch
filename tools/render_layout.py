"""실제 PoB 컨트롤 배치를 그려 글자 넘침·겹침을 눈으로 확인합니다.

헤드리스 PoB 를 띄워 빌드를 읽고, 상단 바·탭 버튼·왼쪽 사이드바(스탯 목록)·스킬 목록의
**실제 좌표와 크기**를 받아 그 위에 한글 라벨을 그립니다. 글자 폭은 패처 자신의
DrawStringWidth(= 화면에 그릴 때 쓰는 값)로 재기 때문에, 라벨이 박스를 넘으면
그대로 빨간 표시가 생깁니다.

사용:
    TEST_POB=/path/to/pob BUILD=/path/to/build.xml \
        python3 tools/render_layout.py --out /workspace/downloads/pob-kr-patcher-v2.0.5-검증/topbar.png
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.environ.get("LUAJIT_PATH", "/workspace/.local/lib/python3.12/site-packages"))
from lupa.luajit21 import LuaRuntime  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POB = os.environ.get("TEST_POB", "/workspace/tmpwork/install_test/pob")
BUILD = os.environ.get("BUILD", "/workspace/scratch/builds/미니언-테스트.xml")
FONT_PATH = os.environ.get(
    "KR_FONT", os.path.join(HERE, "cache", "NotoSansKR.ttf"))

PALETTE = {
    "0": (0, 0, 0), "1": (234, 0, 0), "2": (0, 200, 0), "3": (0, 0, 200),
    "4": (255, 255, 0), "5": (255, 0, 255), "6": (0, 255, 255), "7": (255, 255, 255),
    "8": (180, 180, 180), "9": (100, 100, 100),
}

DUMP = r"""
local out = {}
local function add(tag, c, extra)
  if type(c) ~= "table" or not c.GetPos or not c.GetSize then return end
  if c.shown == false then return end
  local x, y = c:GetPos()
  local w, h = c:GetSize()
  local mt = getmetatable(c)
  local cls = mt and mt._className or "?"
  local label
  local ok, val = pcall(function()
    if not c.GetProperty then return nil end
    return c:GetProperty("label")
  end)
  if ok and type(val) == "string" then label = val end
  if not label then label = extra end
  if not label then return end
  local ko = KR.translate(label) or label
  out[#out+1] = { tag = tag, cls = cls, x = x, y = y, w = w, h = h, label = label, ko = ko,
                  tw = DrawStringWidth(math.max(8, h - 4), "VAR", ko) }
end
local c = build.controls
for _, key in ipairs({"back","save","saveAs","levelScalingButton","characterLevel","classDrop","ascendDrop"}) do
  add("top", c[key])
end
for _, key in ipairs({"modeImport","modeNotes","modeConfig","modeTree","modeSkills","modeItems","modeCalcs","modeParty","modeCompare"}) do
  add("tab", c[key])
end
-- 상단 빌드 이름 줄 (커스텀 Draw 라 문자열을 직접 만든다)
local bn = c.buildName
if bn then
  local x, y = bn:GetPos()
  local w, h = bn:GetSize()
  local text = "Current build:  " .. build.buildName
  out[#out+1] = { tag = "top", cls = "BuildName", x = x, y = y, w = math.max(w, 200), h = 20,
                  label = text, ko = KR.translate("^7" .. text) or text,
                  tw = DrawStringWidth(16, "VAR", KR.translate("^7" .. text) or text) }
end
-- 왼쪽 스탯 목록
local sb = c.statBox
if sb then
  local sx, sy = sb:GetPos()
  local sw = sb:GetSize()
  local y = sy + 2
  for _, it in ipairs(sb.list or {}) do
    if type(it) == "table" then
      local text = it[1] or it.lhsString
      if type(text) == "string" and #text > 0 then
        local height = it.height or 16
        local center = it.align == "CENTER_X"
        local ko = KR.translate(text) or text
        out[#out+1] = { tag = "stat", cls = "Stat", x = sx + (center and 0 or 4), y = y,
                        w = sw - 8, h = height, label = text, ko = ko,
                        tw = DrawStringWidth(math.max(8, height), "VAR", ko), center = center }
      end
      y = y + (it.height or 16)
    end
  end
end
-- 스킬 탭 소켓 그룹 목록
local st = build.skillsTab
if st and st.controls and st.controls.groupList then
  local gl = st.controls.groupList
  local gx, gy = gl:GetPos()
  local gw, gh = gl:GetSize()
  out[#out+1] = { tag = "listbox", cls = "List", x = gx, y = gy, w = gw, h = gh, label = "", ko = "", tw = 0 }
  local y = gy + 4
  for i, sg in ipairs(st.socketGroupList or {}) do
    local ok, row = pcall(function() return gl:GetRowValue(1, i, sg) end)
    if ok and type(row) == "string" then
      local ko = KR.translate(row) or row
      out[#out+1] = { tag = "row", cls = "Row", x = gx + 6, y = y, w = gw - 24, h = 16,
                      label = row, ko = ko, tw = DrawStringWidth(16, "VAR", ko) }
    end
    y = y + 16
    if y > gy + gh - 16 then break end
  end
end
return require("dkjson").encode(out)
"""


def parse_runs(text: str):
    """PoB 색상 코드를 떼면서 (문자열, 색) 조각으로 나눕니다."""
    pieces, buf, i, n = [], [], 0, len(text)
    color = (255, 255, 255)
    while i < n:
        ch = text[i]
        if ch == "^" and i + 1 < n:
            nxt = text[i + 1]
            if nxt == "x" and i + 8 <= n:
                try:
                    rgb = int(text[i + 2:i + 8], 16)
                    if buf:
                        pieces.append(("".join(buf), color))
                        buf = []
                    color = ((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255)
                    i += 8
                    continue
                except ValueError:
                    pass
            elif nxt.isdigit():
                if buf:
                    pieces.append(("".join(buf), color))
                    buf = []
                color = PALETTE.get(nxt, (255, 255, 255))
                i += 2
                continue
        buf.append(ch)
        i += 1
    if buf:
        pieces.append(("".join(buf), color))
    return pieces or [("", color)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/workspace/scratch/layout.png")
    ap.add_argument("--build", default=BUILD)
    ap.add_argument("--size", default="900x760")
    ap.add_argument("--tags", default="", help="쉼표로 구분한 태그만 그립니다 (top,tab,stat,row,listbox)")
    args = ap.parse_args()
    w, h = (int(v) for v in args.size.lower().split("x"))

    os.chdir(POB)
    lua = LuaRuntime(unpack_returned_tuples=True, encoding="utf-8")
    lua.execute("arg={}\npackage.path='./?.lua;./lua/?.lua;./?/init.lua;./lua/?/init.lua;'..package.path\n"
                "dofile('HeadlessWrapper.lua')")
    g = lua.globals()
    g["loadBuildFromXML"](open(args.build, encoding="utf-8").read(), os.path.basename(args.build))
    g["runCallback"]("OnFrame")
    rows = json.loads(lua.execute(DUMP))
    if args.tags:
        want = {t.strip() for t in args.tags.split(",") if t.strip()}
        rows = [r for r in rows if r["tag"] in want]

    ui = Image.new("RGB", (w, h), (18, 19, 22))
    draw = ImageDraw.Draw(ui)
    fonts = {}

    def font(height):
        key = max(8, int(height))
        f = fonts.get(key)
        if not f:
            f = ImageFont.truetype(FONT_PATH, key)
            fonts[key] = f
        return f

    overflow = []
    for r in rows:
        x, y, cw, ch = r["x"], r["y"], r["w"], r["h"]
        if r["cls"] == "List":
            draw.rectangle((x, y, x + cw, y + ch), outline=(70, 72, 80))
            continue
        if not r["ko"]:
            continue
        box = (x, y, x + max(cw, 1), y + max(ch, 1))
        draw.rectangle(box, outline=(60, 62, 70))
        over = r["tw"] > cw - 4
        if over:
            overflow.append((r["cls"], r["label"], cw, r["tw"]))
            draw.rectangle(box, outline=(220, 60, 60), width=2)
        size = max(8, int(ch) - 4)
        f = font(size)
        text_x = x + 2
        if r["cls"] in ("ButtonControl", "BuildName") or r.get("center"):
            text_x = x + max(2, (max(cw, r["tw"]) - r["tw"]) / 2)
        for piece, color in parse_runs(r["ko"]):
            draw.text((text_x, y + 2), piece, font=f, fill=color)
            text_x += draw.textlength(piece, font=f)
        if r["cls"] == "Stat" and r.get("center"):
            pass

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    ui.save(args.out)
    print(args.out)
    print("controls: %d, overflow: %d" % (len(rows), len(overflow)))
    for cls, label, cw, tw in overflow[:15]:
        print("   %-14s w=%3d tw=%5.1f  %s" % (cls, cw, tw, label[:50]))


if __name__ == "__main__":
    main()
