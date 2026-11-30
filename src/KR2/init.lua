-- PoB-KR2 : 초기화 및 후크 설치 (Path of Building PoE2)
-- Path of Building Community Fork 의 화면 그리기 계층만 가로채 한글로 표시합니다.
-- 계산 엔진(파서/수치 계산)은 전혀 건드리지 않습니다.

if KR_PATCHER_LOADED then return end
KR_PATCHER_LOADED = true

-- ── 자동 업데이트 ────────────────────────────────────────────────────────────
-- PoB 본체(Path of Building.exe)를 직접 실행해도 최신 한글 패치를 따라가게 한다.
--   ① 지난번에 미리 받아 둔 패치가 있으면 데이터를 읽기 전에 반영한다. (KR/_update → KR, 로컬 복사만)
--   ② 6시간에 한 번, 뒤에서 최신 패치를 확인해 KR/_update 에 받아 둔다. (PoB 로딩을 막지 않는다)
-- PoB 는 자기 폴더를 작업 디렉터리로 실행되므로 여기서는 상대 경로만 쓴다.
-- (한글 사용자 이름이 들어간 절대 경로는 cmd.exe 를 거치면 깨지므로 %LOCALAPPDATA% 확장에 맡긴다)
do
	local hasIo = type(io) == "table" and type(io.open) == "function"
	local hasExec = type(os) == "table" and type(os.execute) == "function"
	-- config.lua 에 autoUpdate = false 를 두면 이 블록을 통째로 건너뛴다.
	local cfgOk, cfg = pcall(dofile, ((_G.KR_ROOT or "KR2") .. "/config.lua"))
	local auto = not (cfgOk and type(cfg) == "table" and cfg.autoUpdate == false)
	if auto and hasIo and hasExec then
		local launcher = '"%LOCALAPPDATA%\\PoB-KR-Patcher\\PoB-KR-Patcher.exe"'
		local root = _G.KR_ROOT or "KR"

		-- 작업 디렉토리가 PoB 폴더가 아닐 수도 있으므로 상대 경로와 KR_ROOT 둘 다 시도한다.
		local function readLine(rel)
			local paths = { "KR2/" .. rel, root .. "/" .. rel }
			for i = 1, #paths do
				local f = io.open(paths[i], "r")
				if f then
					local line = f:read("*l")
					f:close()
					return line
				end
			end
			return nil
		end

		-- ① 미리 받아 둔 패치 반영 (동기: 데이터를 읽기 전에 끝나야 한다)
		if readLine("_update/pending.txt") then
			pcall(os.execute, 'start /wait /min "" ' .. launcher .. ' --apply-staged --quiet --game poe2')
		end

		-- ② 주기적 확인 (비동기: 기다리지 않는다)
		local last = tonumber(readLine("_update/lastcheck.txt") or "") or 0
		local now = os.time and os.time() or 0
		if now > 0 and now - last >= 6 * 3600 then
			pcall(os.execute, 'start /min "" ' .. launcher .. ' --bg-update --game poe2')
		end
	end
end

local KR = {
	version = "2.0.5",
	enabled = true,
	stats = { draw = 0, korean = 0, miss = 0 },
}
_G.KR = KR

local format = string.format
local ROOT = (_G.KR_ROOT or "KR2")

local ok, err = pcall(function()
	local draw = dofile(ROOT .. "/draw.lua")
	local font = draw.font
	local shape = draw.shape
	local fill = draw.fill

	local exact = dofile(ROOT .. "/Data/exact.lua")
	local templates = dofile(ROOT .. "/Data/templates.lua")

	local origDrawString = DrawString
	local origDrawStringWidth = DrawStringWidth
	KR.origDrawString = origDrawString
	KR.origDrawStringWidth = origDrawStringWidth

	pcall(function()
		local cfg = dofile(ROOT .. "/config.lua")
		if type(cfg) == "table" then
			if cfg.enabled ~= nil then KR.enabled = cfg.enabled and true or false end
			if cfg.baseline then KR.baseline = cfg.baseline end
		end
	end)

	local cache = {}

	--- 앞쪽 색상 이스케이프를 분리
	local function splitPrefix(text)
		local i, n = 1, #text
		while i <= n do
			local j = draw.readEscape(text, i, n)
			if not j then break end
			i = j
		end
		return text:sub(1, i - 1), text:sub(i)
	end

	--- 문자열을 색상 코드와 글자 조각으로 나눕니다.
	-- (소켓 그룹 목록 행처럼 "이름^xRRGGBB (Active)^xRRGGBB (FullDPS) ^7색" 처럼
	--  색상 코드가 중간중간에 붙은 줄을 조각별로 번역하기 위해 씁니다)
	local function colorSegments(s)
		local out, buf, i, n = {}, {}, 1, #s
		local function flush()
			if #buf > 0 then
				out[#out + 1] = { text = table.concat(buf) }
				buf = {}
			end
		end
		while i <= n do
			local c = s:sub(i, i)
			if c == "^" then
				local j = draw.readEscape(s, i, n)
				if j then
					flush()
					out[#out + 1] = { code = s:sub(i, j - 1) }
					i = j
				else
					buf[#buf + 1] = c
					i = i + 1
				end
			else
				buf[#buf + 1] = c
				i = i + 1
			end
		end
		flush()
		return out
	end

	--- 색상 코드와 홈 색 구분자("-") 만으로 이루어진 구간인지 확인합니다.
	-- (소켓 그룹 목록 오른쪽의 "^x7070FFB^7-^x70FF70G" 같은 홈 색 표시)
	local function isColorRun(s)
		local i, n = 1, #s
		local hasGem = false
		while i <= n do
			local j = draw.readEscape(s, i, n)
			if j then
				i = j
			else
				local c = s:sub(i, i)
				if c == "-" or c == " " then
					i = i + 1
				elseif c:find("[RGBW]") then
					hasGem = true
					i = i + 1
				else
					return false
				end
			end
		end
		return hasGem
	end

	-- 소켓 그룹 목록 행에 붙는 꼬리표 (PoB: SkillListControl:GetRowValue)
	local ROW_SUFFIX = {
		[" (Active)"] = " (활성)",
		[" (Disabled)"] = " (비활성)",
		[" (Forced Active)"] = " (강제 활성)",
		[" (FullDPS)"] = " (전체 DPS)",
		[" (Current)"] = " (현재)",
	}
	-- 긴 꼬리표부터 찾아야 " (Forced Active)" 가 " (Active)" 로 잘리지 않습니다
	local ROW_SUFFIX_ORDER = { " (Forced Active)", " (Disabled)", " (FullDPS)", " (Current)", " (Active)" }

	-- 스탯 값 옆 괄호 표시 (Modules/BuildDisplayStats.lua 의 suffix)
	local PLAYER_TAG = {
		Guard = "수호",
		Immune = "면역",
	}

	local translate

	--- 문자열 끝에 붙은 색상 코드를 떼어냅니다 -> (본문, 색상 코드)
	local function stripTailCode(t)
		local body, code = t:match("^(.-)(%^x%x%x%x%x%x%x)$")
		if body then return body, code end
		body, code = t:match("^(.-)(%^%d)$")
		if body then return body, code end
		return t, ""
	end

	--- 이름 하나를 번역합니다. 소켓 수 표시("6L ", "3S ")가 앞에 붙어 있어도 떼고 조회합니다.
	-- (사용자 PoB 는 소켓 그룹 이름 앞에 "6L Holy Relic - Main Links" 처럼 홈 수를 붙여 그립니다)
	local function translateName(s)
		local r = translate(s)
		if r then return r end
		local count, rest = s:match("^(%d+%s*[LS])%s+(.+)$")
		if count and rest ~= "" then
			r = translate(rest)
			if r then return count .. " " .. r end
		end
		-- 사용자가 적은 소켓 그룹 이름이라도 "신성한 유물 - 메인 링크" 처럼
		-- 아는 말로 이루어져 있으면 조각별로 번역합니다.
		for _, sep in ipairs({ " - ", ", " }) do
			if s:find(sep, 1, true) then
				local parts, hit = {}, false
				local pos = 1
				local okAll = true
				while true do
					local i = s:find(sep, pos, true)
					local piece = s:sub(pos, (i and i - 1) or #s)
					local t = translate(piece)
					if t then hit = true; parts[#parts + 1] = t
					else parts[#parts + 1] = piece end
					if not i then break end
					pos = i + #sep
				end
				if hit and okAll then return table.concat(parts, sep) end
			end
		end
		return nil
	end

	--- 꼬리표(" (Active)", " (FullDPS)")를 모두 번역합니다 -> (본문, 번역된 꼬리표)
	local function takeRowSuffixes(t)
		local suffix = ""
		local changed = false
		while true do
			local head, suf = t:match("^(.-)( %([%a][%w%s]*%))$")
			if not (head and ROW_SUFFIX[suf]) then break end
			suffix = ROW_SUFFIX[suf] .. suffix
			t = head
			changed = true
		end
		return t, suffix, changed
	end

	--- 이름 목록 + 꼬리표("A, B (Active)")를 번역합니다. 조각이 모두 사전에 있을 때만.
	local function translateLabel(t)
		local head, suffix, changed = takeRowSuffixes(t)
		if changed then
			if head == "" then return suffix end
			local body, code = stripTailCode(head)
			local r = translateName(body)
			if r then return r .. code .. suffix end
			return nil
		end
		local body, code = stripTailCode(t)
		local r = translateName(body)
		if r then return r .. code end
		return nil
	end

	--- 한 줄을 번역합니다. 앞 색상 코드는 떼고 조회하고, 번역되면 색상 코드를 되붙입니다.
	-- (여러 줄 라벨의 "^7Usage Tips:" 처럼 색상 코드가 줄마다 붙는 경우를 잡습니다)
	local function translateLine(line)
		local r = translate(line)
		if r then return r end
		local prefix, body = splitPrefix(line)
		if prefix ~= "" then
			local inner = translate(body)
			if inner then return prefix .. inner end
		end
		return nil
	end

	function translate(text)
		-- 여러 줄 라벨(사용 팁·도움말 블록): 줄마다 번역하고 줄바꿈을 유지한다
		if text:find("\n", 1, true) then
			local parts, hit, pos = {}, false, 1
			while true do
				local i = text:find("\n", pos, true)
				local line = text:sub(pos, (i and i - 1) or #text)
				local r = translateLine(line)
				if r then hit = true; parts[#parts + 1] = r else parts[#parts + 1] = line end
				if not i then break end
				pos = i + 1
			end
			if hit then return table.concat(parts, "\n") end
		end
		-- PoB 가 지원하지 않는 속성 뒤에 붙이는 꼬리표: 앞부분만 번역하고 꼬리표는 그대로 붙인다
		local core = text:match("^(.-) %^8%(Not supported in PoB yet%)$")
		if core then
			-- 앞 색상 코드를 떼고 본문만 조회한다 (떼지 않으면 사전 키와 맞지 않는다)
			local p, b = splitPrefix(core)
			local inner = translate(b)
			if inner then return p .. inner .. " ^8(PoB 미지원)" end
		end
		-- 노드를 할당해야 쓸 수 있는 속성 안내
		local needNode = text:match("^Requires allocation of node: (.+)$")
		if needNode then
			local inner = exact[needNode] or needNode
			return "노드 할당 필요: " .. inner
		end
		-- 젬 분류(혈통 보조 등) 이름은 고유 명칭이라 그대로 둔다
		local category = text:match("^Category: (.+)$")
		if category then return "분류: " .. category end
		local t = exact[text]
		if t then return t end
		-- 앞에 공백이 붙은 이름 (" Leap Slam", 스킬 이름 줄)
		local lead = text:match("^%s+(.+)$")
		if lead then
			t = exact[lead]
			if t then return " " .. t end
			local r2 = translate(lead)
			if r2 then return " " .. r2 end
		end
		-- PoB 데이터에는 끝에 공백이 붙은 이름이 있다 ("Mana ", "Shattered Piercing ")
		local trimmed = text:gsub("%s+$", "")
		if trimmed ~= text then
			t = exact[trimmed]
			if t then return t end
		end
		local key, nums = shape(text)
		local tpl = templates[key]
		if tpl then
			if #nums == 0 then return tpl end
			return fill(tpl, nums)
		end
		-- "스킬A, 스킬B" · 젬 태그 줄("Lightning, Spell, AoE") 형태:
		-- 조각이 모두 번역되면 이어붙임. (조각 앞에 붙은 색상 코드는 떼고 조회한다)
		if text:find(", ", 1, true) then
			local parts, allHit = {}, true
			for piece in text:gmatch("[^,]+") do
				local p = piece:gsub("^%s+", ""):gsub("%s+$", "")
				local _, body = splitPrefix(p)
				if #body > 0 then p = body end
				local pp = exact[p]
				if not pp then allHit = false break end
				parts[#parts + 1] = pp
			end
			if allHit and #parts > 1 then
				return table.concat(parts, ", ")
			end
		end
		-- "고유/베이스 이름, 베이스 종류" 형태: 뒤쪽 베이스 이름만 번역
		-- (태그 줄 · 스킬 나열은 위에서 먼저 처리되므로 여기에는 이름+베이스만 남는다)
		do
			local pos = 1
			while true do
				local i = text:find(", ", pos, true)
				if not i then break end
				local tail = text:sub(i + 2)
				local tt = exact[tail]
				if tt then
					return text:sub(1, i + 1) .. tt
				end
				pos = i + 2
			end
		end
		-- "A / B" 형태 (숙련 선택지 목록 라벨): 조각이 모두 번역되면 이어붙임
		if text:find(" / ", 1, true) then
			local parts, allHit, pos = {}, true, 1
			while true do
				local i = text:find(" / ", pos, true)
				local piece = text:sub(pos, (i and i - 1) or #text)
				piece = piece:gsub("^%s+", ""):gsub("%s+$", "")
				local pp = exact[piece]
				if not pp then allHit = false break end
				parts[#parts + 1] = pp
				if not i then break end
				pos = i + 3
			end
			if allHit and #parts > 1 then
				return table.concat(parts, " / ")
			end
		end
		-- "Sockets: W=W=W" 형태: 홈 색 표시는 그대로 두고 머리말만 번역
		local socks = text:match("^Sockets: ([BGRWA= ]+)$")
		if socks then return "홈: " .. socks end

		-- "Item sockets: G=W=W=W" 형태 (스킬 탭 장착 위치 아래 줄)
		do
			local body = text:match("^Item sockets: (.*)$")
			if body then return "아이템 소켓: " .. (translate(body) or body) end
		end

		-- 소켓 그룹 툴팁의 출처 줄: "Source: <색>이름"
		do
			local body = text:match("^Source: (.*)$")
			if body then
				local p, b = splitPrefix(body)
				local t = exact[b] or (b ~= body and translate(b)) or translate(body)
				if t then return "출처: " .. p .. t end
			end
		end

		-- 젬 이름 입력 오류 안내 (스킬 탭 젬 선택 팝업)
		do
			local name = text:match("^Ambiguous gem name '(.-)'$")
			if name then return "젬 이름이 모호합니다: '" .. name .. "'" end
			local unknown = text:match("^Unrecognised gem name '(.-)'$")
			if unknown then return "알 수 없는 젬 이름: '" .. unknown .. "'" end
		end

		-- 소켓 그룹 목록의 한 줄: "이름목록 <색>(Active)<색>(FullDPS) ^7<홈 색 표시>"
		-- 왼쪽 목록에는 젬 이름이 영어 그대로 남아 있었습니다 (v2.0.3 제보).
		-- 꼬리의 홈 색 표시는 색상 코드와 [RGBW-] 만으로 이루어진 구간입니다.
		do
			local pos = 1
			while true do
				local i = text:find(" ^7", pos, true)
				if not i then break end
				local tail = text:sub(i + 3)
				if tail:find("[RGBW]") and isColorRun(tail) then
					local core = text:sub(1, i - 1)
					local parts, hit = {}, false
					for _, seg in ipairs(colorSegments(core)) do
						if seg.code then
							parts[#parts + 1] = seg.code
						else
							local r = translateLabel(seg.text)
							if r then
								hit = true
								parts[#parts + 1] = r
							else
								-- 사용자 지정 라벨처럼 사전에 없는 이름이어도 꼬리표는 번역합니다
								local s2, suf, changed = takeRowSuffixes(seg.text)
								if changed then
									hit = true
									parts[#parts + 1] = s2 .. suf
								else
									parts[#parts + 1] = seg.text
								end
							end
						end
					end
					if hit then return table.concat(parts) .. " ^7" .. tail end
				end
				pos = i + 1
			end
		end

		-- 소켓 그룹 툴팁의 젬 줄: "<색>젬 이름 ^7<레벨>.../<품질>..."
		do
			local col, gname, rest = text:match("^(%^x%x%x%x%x%x%x)(.-) %^7(%d.*)$")
			if col and gname ~= "" then
				local g = exact[gname] or translate(gname)
				if g then return col .. g .. " ^7" .. rest end
			end
		end

		-- 목록 이름 + 꼬리표가 붙은 줄 (홈 색 표시가 없는 줄)
		do
			for _, suf in ipairs(ROW_SUFFIX_ORDER) do
				if #text > #suf and text:sub(-#suf) == suf then
					local h, suffix, changed = takeRowSuffixes(text)
					if changed then
						local hp, hb = splitPrefix(h)
						local body, code = stripTailCode(hb)
						local r = (body ~= "" and translateName(body)) or nil
						if r then return hp .. r .. code .. suffix end
						-- 이름은 사전에 없어도 꼬리표는 번역합니다 (사용자 지정 라벨)
						if h ~= "" then return h .. suffix end
					end
				end
			end
		end

		-- 사이드바 스탯 줄: 라벨 뒤에 콜론이 붙은 형태("Average Damage:", "Minion:")
		-- PoB 는 labelColor..label..":" 로 그리므로 콜론까지 한 문자열입니다.
		do
			local body = text:match("^(.-):$")
			if body and body ~= "" and not body:find("[%^\n]") then
				local r = translateName(body)
				if r then return r .. ":" end
			end
		end

		-- 주 스킬 안내줄: "Summon Holy Relic's attack Trigger", "X's Trigger", "X Trigger"
		do
			local name = text:match("^(.-)'s attack Trigger$")
			if name then
				local t = translate(name)
				if t then return t .. "의 공격 트리거" end
			else
				name = text:match("^(.-)'s Trigger$")
				if name then
					local t = translate(name)
					if t then return t .. "의 트리거" end
				end
			end
			local head3 = text:match("^(.-) Trigger$")
			if head3 and head3 ~= "" then
				local t = translate(head3)
				if t then return t .. " 트리거" end
			end
		end

		-- 소켓 수 표시가 붙은 이름: "6L Holy Relic - Main Links", "3S Trigger Weapon"
		do
			local count, rest = text:match("^(%d+%s*[LS])%s+(.+)$")
			if count then
				local r = translateName(rest)
				if r then return count .. " " .. r end
			end
		end

		-- 상단 빌드 이름 줄: "Current build:  이름"
		do
			local rest = text:match("^Current build:%s*(.*)$")
			if rest then return "현재 빌드: " .. rest end
		end

		-- "스킬이름 B-G-R" 형태: 앞쪽 이름만 번역 (소켓 수 표시가 붙어 있어도)
		local head2, cols = text:match("^(.-) ([BGRW%-]+)$")
		if head2 and cols then
			local hh = translateName(head2)
			if hh then return hh .. " " .. cols end
		end
		-- "이름 (태그) ..." 형태: 앞쪽 이름만 번역
		local head, rest = text:match("^(.-) %((.*)$")
		if head and rest then
			local hh = exact[head]
			if hh then return hh .. " (" .. rest end
		end

		-- 계산 탭의 숫자 범위: "110,510 to 165,753"
		do
			local a, b = text:match("^(%d[%d,%.]*) to (%d[%d,%.]*)$")
			if a and b then return a .. " ~ " .. b end
		end

		-- 스탯 값 뒤 괄호 꼬리표: "39,664 (Guard)" · "12,345 (Immune)"
		do
			local body, tag = text:match("^(.*)%s%((%a+)%)$")
			if body and PLAYER_TAG[tag] then
				local b = translate(body)
				return (b or body) .. " (" .. PLAYER_TAG[tag] .. ")"
			end
		end

		-- 스킬 이름 + 부위: "Carrion Golem: Combo Attack" · "Holy Relic: Nova"
		do
			local name, part = text:match("^(.-): (.+)$")
			if name and part then
				local n2, p2 = translate(name), translate(part)
				if n2 and p2 then return n2 .. ": " .. p2 end
				if n2 then return n2 .. (": ") .. part end
			end
		end

		-- 아이템 교체 안내: "(replacing Doom Loop, Iolite Ring)"
		do
			local body = text:match("^%(replacing (.+)%)$")
			if body then
				local a = translate(body)
				return "(교체: " .. (a or body) .. ")"
			end
		end
		return nil
	end

	--- 색상 이스케이프를 보존한 번역
	local function translateEx(text)
		local c = cache[text]
		if c ~= nil then
			if c == false then return nil end
			return c
		end
		local prefix, body = splitPrefix(text)
		local res = translate(text)
		if not res and prefix ~= "" then
			-- 앞 색상 코드를 뺀 본문: 중간에 색상 코드가 섞인 줄("Level: ^x8888FF26")은
			-- 본문 그대로 사전에 넣어 두므로 색상 정보가 유지된다.
			res = translate(body)
		end
		if not res then
			local plain = text:gsub("%^x%x%x%x%x%x%x", ""):gsub("%^%d", "")
			res = translate(plain)
			if not res then
				-- 젬 툴팁은 색상 코드 뒤에 오른쪽 정렬용 공백이 잔뜩 붙는다
				-- ("^x6F9A98      Attack"). 공백을 하나로 줄여 다시 찾는다.
				local compact = plain:gsub("%s+", " "):gsub("^ ", ""):gsub(" $", "")
				if compact ~= plain then res = translate(compact) end
			end
			if res and prefix == "" and body then
				-- 문자열 중간 색상은 색상 정보 없이 번역문만 사용
			end
		end
		if res then
			if prefix ~= "" and res:sub(1, #prefix) ~= prefix then res = prefix .. res end
		else
			res = false
		end
		cache[text] = res
		return res or nil
	end

	KR.translate = translateEx

	local function hasHangul(s)
		-- 한글 음절(U+AC00~U+D7A3), 자모(U+1100~U+11FF), 호환 자모(U+3130~U+318F)
		if s:find("[\234-\237][\128-\191][\128-\191]") then return true end
		if s:find("\225[\132-\133][\128-\191]") then return true end
		if s:find("\227[\132-\133][\128-\191]") then return true end
		return false
	end

	local function screenWidth()
		local w = GetVirtualScreenSize()
		return w or 1920
	end

	function DrawString(x, y, align, height, fontName, text)
		KR.stats.draw = KR.stats.draw + 1
		if type(text) == "number" then text = tostring(text) end
		if type(text) ~= "string" or not KR.enabled or height <= 1 or #text == 0 then
			return origDrawString(x, y, align, height, fontName, text)
		end
		local kr = translateEx(text)
		if not kr then
			KR.stats.miss = KR.stats.miss + 1
			if hasHangul(text) then
				-- 사전에 없는 한글(사용자 메모, 직접 입력한 이름 등)도 아틀라스로 그립니다
				KR.stats.korean = KR.stats.korean + 1
				local r0, g0, b0 = GetDrawColor()
				draw.draw(x, y, align, height, fontName, text, {
					origDraw = origDrawString,
					origWidth = origDrawStringWidth,
					screenW = screenWidth(),
					base = KR.baseline,
					color = { r0 or 1, g0 or 1, b0 or 1 },
				})
				origDrawString(x, y, align, height, fontName, "")
				return
			end
			return origDrawString(x, y, align, height, fontName, text)
		end
		if not hasHangul(kr) then
			return origDrawString(x, y, align, height, fontName, kr)
		end
		KR.stats.korean = KR.stats.korean + 1
		local r, g, b = GetDrawColor()
		local drew = draw.draw(x, y, align, height, fontName, kr, {
			origDraw = origDrawString,
			origWidth = origDrawStringWidth,
			screenW = screenWidth(),
			base = KR.baseline,
			color = { r or 1, g or 1, b or 1 },
		})
		if drew then
			-- 툴팁 색상 추적용 엔진 상태 동기화
			origDrawString(x, y, align, height, fontName, "")
		end
	end

	function DrawStringWidth(height, fontName, text)
		if type(text) == "number" then text = tostring(text) end
		if type(text) ~= "string" or not KR.enabled or height <= 1 then
			return origDrawStringWidth(height, fontName, text)
		end
		local kr = translateEx(text)
		if not kr then
			if hasHangul(text) then
				return draw.width(text, height, fontName, origDrawStringWidth)
			end
			return origDrawStringWidth(height, fontName, text)
		end
		if not hasHangul(kr) then
			return origDrawStringWidth(height, fontName, kr)
		end
		return draw.width(kr, height, fontName, origDrawStringWidth)
	end

	KR.toggle = function()
		KR.enabled = not KR.enabled
		cache = {}
		print(format("[PoB-KR2] %s", KR.enabled and "한글 표시 켜짐" or "한글 표시 꺼짐 (영문 원본)"))
	end

	-- F2 로 한/영 전환 (main 객체가 준비된 뒤 한 번만 감쌉니다)
	local function installKeyHook()
		local m = _G.main
		if type(m) == "table" and type(m.OnKeyDown) == "function" then
			local orig = m.OnKeyDown
			m.OnKeyDown = function(self, key, doubleClick)
				if key == "F2" then
					KR.toggle()
					return
				end
				return orig(self, key, doubleClick)
			end
			KR.keyHooked = true
		end
	end

	--- 버튼 글자가 버튼 폭을 넘으면 글자를 줄여 그립니다.
	-- 한글 라벨은 영문보다 넓어서 PoB 가 잡아 둔 버튼 폭을 넘기 쉽습니다
	-- (예: "Save As" -> "다른 이름으로 저장" 이 옆 버튼을 침범).
	-- 버튼 종류(상단 바·탭·각 탭의 버튼)를 가리지 않고 한 곳에서 처리합니다.
	local function installButtonFit()
		local okClass, classOrErr = pcall(function()
			-- PoB 2.x: Classes/Common.lua 의 공용 클래스 표에 등록됩니다.
			local c = _G.common and _G.common.classes and _G.common.classes["ButtonControl"]
			if c then return c end
			if type(_G.getClass) == "function" then return _G.getClass("ButtonControl") end
			error("no ButtonControl class")
		end)
		if not okClass or type(classOrErr) ~= "table" or type(classOrErr.Draw) ~= "function" then
			return false
		end
		local ButtonClass = classOrErr
		if ButtonClass.__krFit then return true end
		ButtonClass.__krFit = true
		local origDraw = ButtonClass.Draw
		local widthCache = {}
		local function widthOf(text, height)
			local key = height .. "\1" .. text
			local w = widthCache[key]
			if not w then
				w = draw.width(text, height, "VAR", origDrawStringWidth)
				widthCache[key] = w
			end
			return w
		end
		ButtonClass.Draw = function(self, viewPort)
			local okLabel, label = pcall(function() return self:GetProperty("label") end)
			local baseOver = self.overSizeText
			local text
			if okLabel and type(label) == "string" and #label > 0
				and label ~= "+" and label ~= "-" and label ~= "x" then
				text = translateEx(label) or label
			end
			if text and hasHangul(text) then
				local okSize, w, h = pcall(function()
					local cw, ch = self:GetSize()
					return cw, ch
				end)
				if okSize and type(w) == "number" and type(h) == "number" and w > 0 and h > 6 then
					local need = widthOf(text, h - 4)
					if need > w - 4 then
						local extra = 0
						for _ = 1, 6 do
							extra = extra + 1
							local size = h - 4 - extra * 2
							if size < 8 then break end
							if widthOf(text, size) <= w - 4 then break end
						end
						self.overSizeText = (baseOver or 0) - extra
					end
				end
			end
			local ret = origDraw(self, viewPort)
			self.overSizeText = baseOver
			return ret
		end
		KR.buttonFit = true
		return true
	end

	local baseDraw = DrawString
	function DrawString(x, y, align, height, fontName, text)
		if not KR.keyHooked then installKeyHook() end
		if not KR.buttonFit then pcall(installButtonFit) end
		return baseDraw(x, y, align, height, fontName, text)
	end
	KR.draw = baseDraw

	font.init()
	installKeyHook()
	pcall(installButtonFit)
	KR.installButtonFit = installButtonFit
	KR.ready = true
	local nExact, nTpl = 0, 0
	for _ in pairs(exact) do nExact = nExact + 1 end
	for _ in pairs(templates) do nTpl = nTpl + 1 end
	KR.counts = { exact = nExact, templates = nTpl }
	print(format("[PoB-KR2] 한글 패처 %s 로드 완료 (사전 %d개, 템플릿 %d개)", KR.version, nExact, nTpl))
end)

if not ok then
	print("[PoB-KR2] 초기화 실패: " .. tostring(err))
end

return KR
