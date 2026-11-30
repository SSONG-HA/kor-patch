# PoB-KR-Patcher — 제작 노트

Path of Building 의 화면 글자를 인게임 한국어 명칭으로 보여 주는 경량 패처.
**한 실행 파일(PoB-KR-Patcher.exe)** 이 PoE1(PoB Community Fork)과 PoE2(Path of Building PoE2)를
각각 패치합니다.

- 배포: https://github.com/SSONG-HA/kor-patch/releases (v2.0.0 부터 PoE1·PoE2 통합)
- 계산 엔진은 건드리지 않고 `DrawString` / `DrawStringWidth` 만 감싸므로 **계산값은 영문판과 완전히 같습니다.**

## 구조

```
app/                     통합 런처 (C#, net48, 단일 exe)
src/KR/                  PoE1 런타임 + 사전 + 폰트 아틀라스  → 배포 자산 KR-data.zip
src/KR2/                 PoE2 런타임 + 사전 + 폰트 아틀라스  → 배포 자산 KR-data-poe2.zip
  init.lua               후크 설치 (DrawString / DrawStringWidth), F2 전환, 자동 업데이트
  draw.lua               한글 레이아웃·그리기 (색상 이스케이프, 정렬, 개행)
  font.lua               글리프 아틀라스 로딩/선택 (DPI 배율 대응, 전체 음절 폴백)
  shape.lua              숫자 정규화(템플릿 키) — 파이썬 shape() 와 동일 규칙
  Data/exact.lua         영→한 정확 일치 사전
  Data/templates.lua     숫자 자리표시(%1 %2) 문구 템플릿
  Fonts/kr_*.png         크기별 글리프 아틀라스 (12~64px) + kr_full.png(11,172자 폴백)
  Fonts/metrics.lua      아틀라스 메트릭 (반드시 PNG 와 같은 실행에서 생성)
tools/                   PoE1 데이터 파이프라인 (poedb)
  gems.py                젬 이름, passives.py 패시브, items.py 아이템, cluster.py·legion.py 주얼
  skills.py              젬 툴팁의 설명문·능력치 문장·태그 (poedb us/kr 젬 페이지 대조)
  emit_lua.py            data/*.json → src/KR/Data/{exact,templates}.lua
  bake_font.py           사전에 쓰인 모든 글자로 PNG 아틀라스 + metrics.lua 생성
poe2/tools/              PoE2 데이터 파이프라인 (poe2db + PoB2 데이터)
scripts/make_payload.py  src/KR·src/KR2 → 내장 payload zip + build json
```

## 동작 방식

- PoB의 모든 텍스트는 전역 `DrawString`/`DrawStringWidth`를 지난다. 이 둘만 덮어쓴다.
- 문자열 → 사전 조회(정확 일치 → 숫자 템플릿 → "이름, 베이스" / 나열형 / "이름 (태그)" 조합)
  → 결과가 ASCII면 엔진 폰트로 그대로, 한글이면 아틀라스 쿼드로 그린다.
- `Modules/Main.lua` 맨 앞에 로더 한 줄을 넣고, 나머지는 각 데이터 폴더(KR / KR2)에만 둔다.

## PoE2 데이터 수집 (`poe2/tools/`)

| 스크립트 | 하는 일 | 결과 |
|---|---|---|
| `tree.py` | poe2db 한글/영문 패시브 트리(JSON) + PoB2 `TreeData/*/tree.lua` 를 **노드 ID** 로 짝짓기 | `tree_names.json`, `tree_stats.json`, `tree_classes.json` |
| `gems.py` | poe2db 젬 목록 4종의 슬러그 ↔ PoB2 `Data/Gems.lua` 이름 | `gems.json` |
| `items.py` | poe2db 아이템 클래스 페이지의 `ModsView` JSON(영/한 같은 순서) → 숫자가 같을 때만 채택. 베이스·유니크 이름도 같은 페이지에서 | `mods_exact.json`, `mods_static.json`, `bases.json`, `uniques.json` |
| `properties.py` | 아이템·젬 창의 고정 문구(슬롯별 문장, 속성 줄) | `properties_exact.json`, `properties_templates.json` |
| `emit_lua.py` | 위 JSON + `ui_ko.json` + `calcs_ko.json` → 런타임 사전 | `src/KR2/Data/exact.lua`, `templates.lua` |
| `bake_font.py` | 사전에 쓰인 **모든 글자**를 스캔해 PNG 아틀라스 + metrics.lua 를 한 번에 생성 | `src/KR2/Fonts/*` |

PoE2 는 노드 ID 체계가 게임과 같아서, PoE1 처럼 슬러그를 추측하지 않고도 트리 문구를 정확히 맞출 수 있습니다.

## PoE1 데이터 수집 — 스킬 젬 문장 (`tools/skills.py`)

PoB 는 젬 툴팁을 `Data/Gems.lua`(이름) + `Data/Skills/*.lua`(설명문·능력치)로 그립니다.
poedb 의 젬 페이지에는 게임이 실제로 그리는 툴팁(`newItemPopup GemPopup`)이 그대로 있어,
us/kr 페이지를 슬러그로 짝지으면 다음을 1:1 로 얻습니다.

| 산출물 | 내용 | 쓰이는 곳 |
|---|---|---|
| `data/skill_desc.json` | 젬 설명문 (PoB 가 그리는 문장 → 한글) | `exact.lua` |
| `data/skill_stats.json` | 능력치 문장 틀 (`Deals # to # Lightning Damage`) | `templates.lua` |
| `data/gem_tags.json` | 젬 태그 단어 (Spell→주문, AoE→효과 범위 …) | `exact.lua` |
| `data/gem_names_extra.json` | 바알 변형 젬 이름 (`바알 ` + 원본) | `exact.lua` |
| `data/skill_aliases.json` | PoB 문장이 게임 문장과 단수/복수만 다른 줄 | `templates.lua` |

- poedb 는 레벨 범위를 `(6—198)` 로 보여 주므로, 값을 자리표시(`%1`)로 바꾸고 영문/한글의
  숫자 순서를 값으로 맞춰 어순이 달라도 숫자가 제자리에 들어가게 합니다.
- 숫자를 박아 넣은 문형(다른 레벨에서 값이 달라지는 줄)은 사전에서 제외합니다.
- `POB_SRC` 가 있으면 `Data/Gems.lua`·`Data/Skills` 를 읽어 PoB 가 그리는 이름·설명문을 그대로 키로 씁니다.

## 재생성 (PoE1)

```bash
export POB_SRC=/path/to/PathOfBuilding/src      # Data/Gems.lua, Data/Skills, TreeData
python3 tools/gems.py && python3 tools/passives.py && python3 tools/items.py
python3 tools/cluster.py && python3 tools/legion.py && python3 tools/skills.py
python3 tools/emit_lua.py && python3 tools/bake_font.py
python3 tools/verify.py
```

## 재생성 (PoE2)

```bash
export POB2_SRC=/path/to/PathOfBuilding-PoE2/src      # PoB2 원본 체크아웃
python3 poe2/tools/tree.py
python3 poe2/tools/gems.py
python3 poe2/tools/items.py
python3 poe2/tools/properties.py
python3 poe2/tools/emit_lua.py
python3 poe2/tools/bake_font.py
python3 poe2/tools/verify.py
```

## 검증

```bash
# PoE2 런타임·화면 검증 (PoB2 를 KR2 와 함께 복사해 둔 폴더를 TEST_POB 로 지정)
TEST_POB=/path/to/pob2-with-kr2 python3 poe2/tools/test_runtime.py
TEST_POB=/path/to/pob2-with-kr2 python3 poe2/tools/audit_render.py    # 실제 화면·툴팁 번역률
python3 poe2/tools/verify.py                                          # 문법·폰트 정합성·커버리지
```

- `test_runtime.py` — 한글 켬/끔 계산값 동일, 8개 화면 그리기, F2 전환, 사전 조회 표본, 미등록 글자
- `audit_render.py` — 화면에 실제로 그려지는 문자열과 노드/아이템/젬 툴팁 전부를 모아 번역률 측정
- `verify.py` — v1.1.2 때 한글이 깨진 원인(아틀라스 ↔ metrics 불일치)을 매번 검사

## v2.0.5 — 사이드바·상단 바·설정 탭 전수 한글화

사용자가 실제 화면(소환수 빌드)을 보내 "여전히 영어가 많다"고 지적한 뒤, **화면에 그려지는 문자열을
DrawString 단위로 전부 수집**해 남은 영어를 정리했습니다. (`audit_render.py` 가 8개 화면의
모든 DrawString 을 기록하도록 넓혔습니다)

- **왼쪽 스탯 패널**: `Minion:` · `Player:` · `Average Damage:` · `Poison DPS:` ·
  `Skill Cooldown:` `Life Recovery:` `Life Leech/On Hit Rate:` `Active Minion Limit:` 등이
  모두 한글이 됩니다. 원인은 PoB 가 `라벨 + ":"` 한 문자열로 그리는데 사전에는 콜론 없는 라벨만
  있어서 빗나간 것이었고, **콜론을 떼고 본문만 조회하는 규칙**을 후크에 넣어 사이드바 스탯
  라벨 168종이 한 번에 해결됐습니다. `displayStats` 라벨 95종 번역도 보강했습니다.
- **주 스킬 안내·소환수 스킬**: `Summon Holy Relic's attack Trigger` → `신성한 유물 소환의 공격 트리거`,
  `Holy Relic: Nova` → `신성한 유물: 폭발` 처럼 스킬 이름과 부위를 함께 번역합니다.
  PoB 스킬 이름 사전(`data/pob_skills_ko.json`)을 새로 만들어 소환수·부위 이름을 채웠습니다.
- **소켓 그룹 목록**: 실제 PoB 는 이름 앞에 홈 수(`6L `, `3S `)를 붙여 그립니다. 앞의 홈 수를
  떼고 조회하도록 고쳐, 사용자 지정 라벨(`Holy Relic - Main Links`)도 조각별로 번역되어
  `6L 신성한 유물 - 메인 링크 (활성) (전체 DPS)` 처럼 나옵니다. 꼬리표는 색상 코드 위치와
  무관하게 번역합니다.
- **상단 바 버튼**: `다른 이름으로 저장`·`빌드 가져오기/내보내기` 가 박스를 넘어 옆 버튼을 침범하던
  문제를 두 가지로 고쳤습니다. ① 좁은 버튼에 맞춘 짧은 표기(`다른 이름`, `가져오기/내보내기`)
  ② 한글 라벨이 버튼 폭을 넘으면 글자를 줄여 그리는 **자동 맞춤**(모든 버튼 공통).
- **설정 탭**: `Modules/ConfigOptions.lua` 의 항목 라벨 684개를 전수 번역했습니다
  (`# of Frenzy Charges (if not maximum):` → `격노 충전 수 (최대가 아닐 때):`).
- **기타**: `현재 빌드:`, `경고 N개`, `(수호)`·`(면역)` 값 꼬리표, `110,510 to 165,753` → `110,510 ~ 165,753`,
  비교 줄 `+1,017.9 평균 피해 (+4.1%)`, `Minion Skill:` · `Show Minion Stats:`,
  아이템 교체 안내 `(replacing X)` → `(교체: X)`.
- **검증**: 실측 번역률(영문이 든 문자열 기준) **98.2%**(스킬 탭·사이드바·숙련 100%).
  `render_layout.py` 로 상단 바·탭·사이드바·스킬 목록의 실제 컨트롤 좌표에 한글 라벨을 그려
  넘침 0건을 확인했습니다.

## v2.0.4 — 스킬 탭 전면 한글화

- 왼쪽 소켓 그룹 목록의 젬 이름·`(활성)`·`(전체 DPS)` 표시, 소켓 그룹 툴팁의
  `활성 스킬 #N:` 머리말과 젬 줄(`이름 레벨/품질`), 장착 위치 드롭다운(투구·갑옷·장화…),
  `아이템 소켓:` 줄, `사용 팁:` 4줄이 모두 한글로 나옵니다. (PoE1 · PoE2 동일)
- 여러 줄 라벨을 줄 단위로 번역하도록 후크를 넓혀, 아이템 탭·메모 탭의 도움말 블록도 한글입니다.
- 아이템/트리/비교 탭의 정렬·필터 드롭다운(생명력·에너지 보호막·소환수 … 220개)도 한글입니다.

## 알려진 한계

- PoE1 젬 툴팁은 v2.0.3 부터 설명문·능력치 문장·태그까지 한글로 나옵니다(문장 단위 97% 이상).
  남는 것은 젬 플레이버 문구(poedb 젬 페이지에 없음)와, 게임 문장과 표현이 다른 PoB 전용 줄입니다.
- PoE2 젬 툴팁의 능력치 설명 문장(`Data/StatDescriptions` 문장 틀)은 아직 영문입니다.
  poe2db 한글 페이지에 같은 문장 틀이 없어 자동 대조가 어렵습니다 (다음 과제).
- 리그 이름(Abyss, Settlers …)과 트리 버전 문자열(3.30 (ruthless))은 고유 명칭·버전 표기라 영문 그대로 둡니다.
- 트리 노드 툴팁의 괄호 설명문(고유 아이템·스킬 설명에서 온 문장)과 유니크 아이템 플레이버 문구는
  게임 한국어 문장 원본이 없어 영문으로 남습니다.
- 설정 탭의 지도 속성 프리셋 목록(`Enemy Resist  …  Resistant`)은 PoB `Data/ModMap.lua` 가
  라벨과 옵션 이름을 한 줄에 붙여 그리는 형태라 영문으로 남습니다.
- 플레이어가 지은 희귀 아이템 이름은 그대로 표시합니다.
- PoB2 가 개발 중(beta)이라 파일 구조가 바뀌면 `verify.py` 의 기준 경로를 갱신해야 합니다.
