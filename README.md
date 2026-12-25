# 컴활 2급 필기 학습 — AI별 요약·문제·해설

컴퓨터활용능력 2급 필기(2026-12-27 광주상공회의소 응시) 대비 PWA.
`https://rauriuri.github.io/comhwal2_quiz/`

`var_ins_quiz` v2.2의 7탭 틀(피클 · 모모 · 클릭 · 버드 · 하크 · Cue · 뮤즈)을 복제한 앱이다. **v1.1에서 피클에 이어 모모·버드·하크·뮤즈·Cue 5개 탭에 각각 요약본과 모의고사 2회분(80문항)·PDF 자료를 탑재**했고, 클릭 탭만 빈 상태다. **v1.2에서는 피클 탭에 실제 기출 2회분(3회차 · 2025 상시 5회, 4회차 · 2025 상시 2회, 각 40문항)을 추가**해 피클 179문항, 전체 앱 579문항(피클 179 + 5탭 400)이 됐다.

## 시험 기준 (헤더·결과 판정에 반영)

- 필기 2과목 **40문항(컴퓨터 일반 20 + 스프레드시트 일반 20) · 40분 · 객관식 4지선다**
- 문항당 5점, **과목당 40점 이상 + 평균 60점 이상** 합격 (한 과목이라도 40점 미만이면 과락)
- 응시일 2026-12-27 → D-day 자동 계산. 실전 모의고사 결과는 과목별 100점 환산·통과/과락 배지를 보여 준다.
- 2026년 12월 시험은 2024~2026 기준(Windows 10), 2027-01-01부터는 2027~2029 기준(Windows 11 · AI 기초 · AI 윤리)이다. 요약 첫 장에 두 기준의 대조표와 ‘적용 시점’ 메모를 넣었다.

## 피클 탭 구성

- **요약본**: 11장 40섹션 — 시험 한눈에(★) · 컴퓨터 일반 ①~④ · 스프레드시트 일반 ①~③ · 실기 필수 엑셀 함수 · 실기 감점 포인트 & 기본 단축키 · 2027 개정 출제기준(AI · Windows 11). 표 36 · 문단 14 · 목록 5 · TIP 8 · 함정 1개 블록.
- **문제집**: 179문항 — `1회차` 40 · `2회차` 40 · `3회차` 40 · `4회차` 40 · `2027 개정` 19 · `전체` 179. 회차별로 과목 20/20(1·2·3·4회차), 2027 개정은 컴퓨터 일반만. 과목 필터(컴퓨터 일반 / 스프레드시트 일반), 즉시 채점, 실전 모의고사(40분 타이머 · 제출 후 일괄 채점), AI 새 40문항, 오답노트.
- **실전 모의고사 과목 균형**: 두 과목이 모두 있는 목록에서 모의고사를 시작하면 과목별 20문항씩 고르게 출제한다(전체 179문항에서도 컴퓨터 일반 20 · 스프레드시트 일반 20).
- **해설집**: 회차별(40·40·40·40·19·전체 179) 정답·보기·해설 펼침 + 검색. 해설 끝의 **함정 — …** 은 굵게 표시.
- **PDF 자료 다운로드**: 요약본·문제집·해설집 어느 화면에서든 하단에 카드 3개.
  - `pdfs/pickle/comhwal2_summary.pdf` → `컴활2급_핵심요약집.pdf` (10쪽 · 277 KB)
  - `pdfs/pickle/comhwal2_questions.pdf` → `컴활2급_기출유형_문제지.pdf` (11쪽 · 186 KB)
  - `pdfs/pickle/comhwal2_answers.pdf` → `컴활2급_기출유형_정답및해설지.pdf` (9쪽 · 255 KB)
  - 원본 3종을 바이트 그대로 복사했고(ASCII 파일명), 서비스워커는 PDF를 precache하지 않고 네트워크 우선으로 받는다.
- **클릭 탭만 빈 상태**: 자료가 없으면 빈 상태 안내 화면이 나온다. `data/{id}.js`에 자료를 채우면 앱을 고치지 않고 바로 렌더링된다(`data/README.md`).

## v1.1에서 추가된 5개 탭 (모모 · 버드 · 하크 · 뮤즈 · Cue)

각 탭 모두 **모의고사 2회분 80문항**(회차당 40 = 컴퓨터 일반 20 + 스프레드시트 일반 20, 4지선다)과 요약본을 갖는다. 문항 id 접두사는 `mm-`(모모) · `bd-`(버드) · `hk-`(하크) · `ms-`(뮤즈) · `cu-`(Cue).

| 탭 | 요약본 | 문항 | PDF 자료 (`pdfs/{id}/`) |
|---|---|---|---|
| 모모 `momo` | 8장 17섹션 (시험 한눈에 · 컴퓨터 일반 ①~③ · 스프레드시트 일반 ①~③ · 시험 직전 1분 치트시트) | 80 (r1 40 · r2 40) | `momo_summary.pdf` (4쪽) · `momo_mock_2sets.pdf` (6쪽, 정답표·핵심 해설 포함) |
| 버드 `bird` | 4장 11섹션 (시험 개요·학습 플랜 · 보안과 운영체제 · 엑셀 함수와 참조 · 채점·실기 참고·출처) | 80 | `bird_summary_and_mock_2sets.pdf` (16쪽, 요약 1~4쪽 + 모의고사 2회분 + 정답·해설) |
| 하크 `hack` | 3장 5섹션 (시험 한눈에 · 1과목 컴퓨터 일반 25항목 · 2과목 스프레드시트 일반 18항목 표) | 80 | `hack_summary.pdf` (2쪽) · `hack_mock_2sets.pdf` (16쪽, 정답·해설 포함) |
| 뮤즈 `muse` | 8장 21섹션 (시험 개요·이틀 계획 · 컴퓨터 일반 ①~③ · 스프레드시트 일반 ①~③ · 시험 직전 함정 목록) | 80 | `muse_summary_and_mock_2sets.pdf` (18쪽, 요약 1~8쪽 + 모의고사 1·2회차 + 정답·해설) |
| Cue `cue` | 7장 12섹션 (이틀 합격 압축 요약 — 시험 구조·플랜 · 컴퓨터 일반 ①~③ · 스프레드시트 일반 ①~② · 확인한 자료) | 80 | `cue_summary.pdf` (6쪽) · `cue_questions.pdf` (8쪽) · `cue_answers.pdf` (5쪽) |

- 원본 PDF를 바이트 그대로 복사해 ASCII 파일명으로 넣었다(`pdfs/{id}/`). 서비스워커 `CACHE`는 **`comhwal2-quiz-v3`**이며, 새 `data/*.js`까지 precache에 넣고 PDF는 네트워크 우선으로 받는다.
- `data/assistants.js`의 `momo`·`bird`·`hack`·`muse`·`cue`는 `"status": "ready"` + `counts`(chapters·sections·questions·explain) + `pdfs`(다운로드 링크 목록)를 갖고, PDF 카드의 실제 표(PDFS)는 `app.js`에 있다(둘의 일치는 `tools/check_data.py`가 검증).
- `tools/pdf_crosscheck_tabs.py`가 pypdf(다른 추출 엔진)로 각 PDF를 다시 읽어 **발문 80/80 · 보기 320/320 · 해설 80/80이 PDF 원문에 있는지, 정답이 PDF 정답표(·해설 표시)와 80/80 같은지**를 대조한다 → 불일치 0건.
- 원문 PDF의 추출 손상 3곳만 복원했다: 하크 요약 `μs`(PDF에선 `\x00s`), 하크 모의 2회 5번 해설 `(4)는 HDD 설명입니다.`(PDF에선 `\x00는`), Cue 2회 6번 보기 ④ `-16,384~16,383`(PDF에선 물결표 소실). 그 밖의 원문 특이사항(보기 번호 편중 등)은 보고서 참고.

## v1.2에서 추가한 실제 기출 3·4회차 (피클 탭)

수호님 요청("컴활 실제 기출문제를 찾아서 3·4회차 넣어줘")으로 2024~2026 출제기준(Windows 10)의 실제 기출 2회분을 컴활 PASS(itafterschool.kr)에서 가져와 추가했다. 두 회차 모두 **그림·표·워크시트 그림 없이 텍스트만으로 풀 수 있고 보기가 잘리지 않는 회차**로 골랐다(2026 상시 1회는 35·37번 그림 누락, 6·36번 보기 잘림이 있어 제외).

| 세트 | 시험 회차 | 문항 | 구성 | 출처 |
|---|---|---|---|---|
| `3회차` (`r4`) | 2025년 상시 5회 | 40 (`ch-100`~`ch-139`) | 컴퓨터 일반 20 + 스프레드시트 일반 20 | `https://www.itafterschool.kr/exam/2025-05.html` |
| `4회차` (`r5`) | 2025년 상시 2회 | 40 (`ch-140`~`ch-179`) | 컴퓨터 일반 20 + 스프레드시트 일반 20 | `https://www.itafterschool.kr/exam/2025-02.html` |

- 기존 `1회차`(r1) · `2회차`(r2) · `2027 개정`(r3, 19문항)은 손대지 않았고, `rounds` 배열에서 새 두 세트를 `2회차` 뒤에 넣어 칩 순서를 `1회차 · 2회차 · 3회차 · 4회차 · 2027 개정 · 전체`로 했다(기존 `r3` id는 유지해 저장된 진도·오답 키를 보존).
- 발문·보기·정답은 원문 그대로이고, 해설은 원문을 바탕으로 다듬었다(특히 5회 15·23·39번, 2회 26번 보강). 여러 줄 발문은 `<br>`로 줄을 나눴다.
- 회차 메타에 `source`(출처 URL)를 넣었다. 기존 문항과 발문·보기가 겹치는 문항은 없고, 두 회차 사이에도 중복 발문은 없다. 정답 분포는 3회차 11/10/11/8, 4회차 6/15/8/11.

## 데이터 출처와 전수 대조

| 원본 | 사용 |
|---|---|
| `downloads/study/컴활2급_기출유형_문제지.pdf` (11쪽) | 1·2회차 80문항 발문·보기 |
| `downloads/study/컴활2급_기출유형_정답및해설지.pdf` (9쪽) | 빠른 정답표·문항별 정답·해설·오답 포인트 |
| `downloads/study/컴활2급_핵심요약집.pdf` (10쪽) | 요약본 내용 |
| `downloads/study/cert_pwa/data/certs.js` (컴퓨터활용능력 2급) | 요약 11장(HTML) + 문항 99개(1·2회차 80 + 2027 개정 19) |
| `https://www.itafterschool.kr/exam/2025-05.html` (컴활 PASS) | 3회차 40문항 — 2025년 상시 5회 발문·보기·정답 (해설은 정리·보강) |
| `https://www.itafterschool.kr/exam/2025-02.html` (컴활 PASS) | 4회차 40문항 — 2025년 상시 2회 발문·보기·정답 (해설은 정리·보강) |

- `tools/pdf_crosscheck.py`로 PDF 80문항과 앱 1·2회차 80문항을 대조: **빠른 정답표 불일치 0 · 정답 불일치 0 · 발문 불일치 0 · 해설(본문+함정) 불일치 0**. 보기 문구는 17문항에서 차이가 있는데, PDF 원문 대신 cert_pwa의 길이 균형 버전을 썼다(정답·해설은 동일, 정답 보기가 유독 길던 편향을 줄인 수정본).
- PDF 80문항은 cert_pwa 1·2회차 80문항과 같은 문제(문항 번호 1:1)라서 **중복 수록하지 않고** cert_pwa의 99문항(2027 개정 19문항 포함)을 한 세트로 구성했다. 2027 개정 19문항은 PDF에 없다.
- 요약본은 cert_pwa의 11장 HTML을 이 앱의 블록 형식(p·ul·table·tip·trap)으로 변환하고, PDF에만 있던 ‘적용 시점’·‘이 책 활용법’·‘시험 안내’ 메모를 TIP으로 보탰다.
- **정답 분포(179문항)**: ① 44 · ② 53 · ③ 40 · 42 — 고른 편. 회차별 1회차 10/11/10/9, 2회차 10/11/9/10, 3회차 11/10/11/8, 4회차 6/15/8/11, 2027 개정 7/6/2/4.
- **단독으로 가장 긴 보기가 정답인 문항**: 전체 47/179(26.3%) — 1회차 22.5%, 2회차 22.5%, 3회차 20.0%, 4회차 27.5%, 2027 개정 52.6%(10/19, cert_pwa 신규분 원문 그대로).
- `tools/check_data.py`가 위 수치와 구조(문항 수·보기 4개·id 중복·발문 중복·요약 블록·금지 키워드 0건 등)를 매번 점검한다.

## var_ins_quiz v2.2에서 바뀐 핵심

- 헤더·제목·manifest·SW 캐시·아이콘: **컴활 2급 필기** (`comhwal2-quiz-v1`, 테마 `#12335C`, 아이콘 ‘컴활 2급 필기’).
- `VAR_INS_EXAM`: 이름 `컴퓨터활용능력 2급 필기` · 날짜 `2026-12-27` · 40문항/40분 · 평균 60점 · 과목당 40점.
- 과목(area): `컴퓨터 일반` / `스프레드시트 일반` (배지에는 `1과목 컴퓨터 일반` / `2과목 스프레드시트 일반`).
- 채점·결과: 평균 점수 + **과목별 100점 환산 · 통과/과락 배지**, 과락 시 ‘과락 과목이 있어요’와 과락 과목 안내. 최근 기록 배지도 합격 여부 기준.
- `pickMock`: 두 과목이면 20/20 균형 출제.
- AI 프롬프트(AI 새 40문항·AI 변형): 컴활 2급 필기 출제위원, 전부 4지선다, 컴퓨터 일반/스프레드시트 일반 비중, Windows 11·MS Office 2021·AI 기초/윤리 기준, 해설에 `<br><b>함정 — …</b>` 허용.
- `localStorage` 키: `comhwal2_quiz_v1` (진도·오답·UI 상태). Gemini 키는 기존 도메인 공용 `nh_risk_quiz_gemini_key_v1` 유지. 구버전 탭 이관 코드(부이→모모 등)와 원본 앱의 종목·시험 기본값과 문구는 모두 교체했다.
- 버전 태그 `v1.2` (v1.0 → v1.1: 5개 탭 추가, `CACHE` `comhwal2-quiz-v2` → v1.2: 피클 3·4회차 80문항 추가, `CACHE` `comhwal2-quiz-v3`).

## 파일

```
index.html              앱 셸
style.css               디자인 토큰·모바일 레이아웃 (결과 과목 점수 줄 추가)
app.js                  라우팅·요약 렌더·퀴즈·채점(과락)·해설·Gemini
data/assistants.js      7탭 정의 + 시험 정보
data/pickle.js          179문항 (생성물 — tools/build_pickle.py)
data/pickle_summary.js  요약 11장 40섹션 (생성물 — tools/build_pickle.py)
data/{momo,bird,hack,muse,cue}.js · data/{id}_summary.js  각 탭 80문항·요약 (생성물 — tools/build_tabs.py)
data/click.js           빈 템플릿
data/README.md          자료 넣는 형식
pdfs/pickle/*.pdf       PDF 3종 (ASCII 파일명, 원본 그대로)
pdfs/{momo,bird,hack,muse,cue}/*.pdf  v1.1 추가 PDF 9종 (원본 그대로)
sw.js, manifest.json, icon-192.png, icon-512.png
tools/comhwal2_q.json         문항 원본 179개 (cert_pwa 1·2·2027 99개 + 컴활 PASS 3·4회차 80개)
tools/comhwal2_summary.json   요약 원본 (블록 형식)
tools/build_pickle.py         원본 JSON → data/pickle.js · data/pickle_summary.js
tools/build_tabs.py           tools/{id}_q.json · {id}_summary.json → data/{id}.js · data/{id}_summary.js (5탭)
tools/{momo,bird,hack,muse,cue}_q.json · *_summary.json   v1.1 5탭 원본 JSON
tools/check_data.py           데이터 전수 점검 (피클 + 5탭 · 정답 분포·길이 편향·요약 구조·금지 키워드·PDFS 일치)
tools/pdf_crosscheck.py       피클 PDF 3종 ↔ 데이터 전수 대조 (정답표·정답·발문·해설)
tools/pdf_crosscheck_tabs.py  5탭 PDF 9종 ↔ 데이터 전수 대조 (발문·보기·해설·정답표)
tools/test_ui.py              Playwright 통합 검증 (390·360·다크, 스크린샷 저장)
tools/check_data_report.json · pdf_crosscheck_report.json   점검 결과
```

## 검증

```bash
python3 tools/build_pickle.py      # 데이터 재생성
python3 tools/build_tabs.py        # v1.1 5탭 데이터 재생성
python3 tools/check_data.py        # 데이터 전수 점검
python3 tools/pdf_crosscheck.py    # 피클 PDF ↔ 데이터 대조 (pymupdf 필요)
python3 tools/pdf_crosscheck_tabs.py  # 5탭 PDF ↔ 데이터 대조 (pypdf 필요)
python3 tools/test_ui.py           # 로컬 서버 + Playwright 통합 검증 → ../comhwal2_quiz_screens/
```

데이터를 바꾼 뒤에는 `sw.js`의 `CACHE` 버전을 올린다.

## 배포

GitHub `RauRiuRi/comhwal2_quiz` (`main`) → Settings → Pages → Branch `main` / `/ (root)` Save.
