# 자료 넣는 방법 (다른 AI 탭 채우기)

이 앱은 **AI 비서 8탭 × (요약본 · 문제집 · 해설집)** 구조입니다.
v1.4까지 **피클 · 모모 · 버드 · 하크 · Cue · 뮤즈 · 문어 7탭**이 채워져 있습니다 — 피클 299문항(1회차 40 · 2회차 40 · 3회차 40 · 4회차 40 · 26상시1·2·3 각 40 · 2027 개정 19) + 5탭 각 80문항(1회차 40 · 2회차 40)과 요약본 + 문어 520문항(2026년 1~13회, 회차당 40문항, 요약본 대신 출제영역·출처 링크 안내).
**클릭 탭**만 빈 템플릿이라 ‘아직 없어요’ 안내 화면이 나옵니다.

수호님이 보내준 자료(텍스트·PDF·사진)를 정리해 **해당 id 파일 하나만** 채우면 앱을 고치지 않아도 바로 렌더링됩니다.
파일은 이미 `index.html`에 로드되어 있으므로 새 파일을 추가할 필요가 없습니다.

## 파일

| 탭 | 파일 |
|---|---|
| 피클 | `data/pickle.js` (문제) + `data/pickle_summary.js` (요약) — 생성물 `tools/build_pickle.py` |
| 모모 | `data/momo.js` + `data/momo_summary.js` — 생성물 `tools/build_tabs.py` |
| 클릭 | `data/click.js` (빈 템플릿) |
| 버드 | `data/bird.js` + `data/bird_summary.js` |
| 하크 | `data/hack.js` + `data/hack_summary.js` |
| Cue | `data/cue.js` + `data/cue_summary.js` |
| 뮤즈 | `data/muse.js` + `data/muse_summary.js` |
| 문어 | `data/octopus.js` (문제) + `data/octopus_summary.js` (안내·출처) — 생성물 `tools/build_octopus.py` |

## 문제집·해설집 (questions)

```js
window.VAR_INS_DATA.momo = {
  id: "momo",
  exam: { items: 40, minutes: 40, pass: 60, perSubject: 40, perItem: 5, passText: "과목당 40점 이상 + 평균 60점 이상" },
  rounds: [ { id: "r1", name: "1회차", sub: "40문항" }, { id: "r2", name: "2회차", sub: "40문항" } ],
  hideParts: false,   /* true면 문제집·해설집에서 과목별/장별 분리·선택 UI를 숨긴다 */
  summary: [ /* 아래 참고 */ ],
  questions: [
    {
      id: "momo-1",          // 앱 전체에서 고유해야 함(진행률·오답노트 키)
      round: "r1",           // rounds의 id
      area: "컴퓨터 일반",    // '컴퓨터 일반' | '스프레드시트 일반' (과목별 성적·과락 판정에 사용)
      type: "choice",        // 컴활 필기는 전부 "choice" (4지선다)
      stem: "발문 (옵션: <u>않은</u> 강조 가능)",
      opts: ["보기1", "보기2", "보기3", "보기4"],
      ans: 0,                // 정답 인덱스(0부터)
      exp: "해설 2~3문장<br><b>함정 — 오답 포인트</b>",
      fig: "figs/pickle/ch-202.jpg"   // (선택) 표·그림 문항 이미지 경로. 있으면 발문 아래에 표시한다
    }
  ]
};
```

- **문어 탭의 워크시트 표**는 문항에 `tables: [{ "head": ["부서", "판매액"], "rows": [["영업", ">=500"], ["", "<200"]] }]`를 넣고, `stem` 안에 표가 들어갈 자리에 `{{표1}}`, `{{표2}}` … 자리표시자를 둡니다. 앱이 표를 `esc()`한 `<table>`로 그려 풀이 화면·오답노트·해설집·결과 화면에 표시합니다.
- 요약 블록에는 `{ "k": "links", "x": [{ "t": "제목", "u": "https://…" }] }`(출처 링크 카드)와 장의 `defaultOpen: true`(기본 펼침)도 쓸 수 있습니다.

- `area`는 반드시 `컴퓨터 일반` 또는 `스프레드시트 일반`이어야 과목별 점수·과락 계산이 맞는다.
- 해설집은 `questions`를 그대로 읽어 문제·보기·정답·해설을 펼쳐 보여줍니다(별도 데이터 불필요).
- 회차(세트)는 몇 개든 됩니다. `rounds`에 넣은 만큼 문제집·해설집에 칩이 생기고, `sub`가 세트 힌트로 표시됩니다.
- 여러 줄 발문은 `?` 뒤에 `<br>`로 줄을 나누고, 표는 `값 | 값 | 값` 형태로 한 줄씩 적으면 됩니다.

## 요약본 (summary)

```js
summary: [
  {
    id: "nums",          // 첫 장은 id를 "nums"로 두면 번호 대신 ★로 표시된다
    title: "시험 한눈에",
    sub: "필기 + 실기",
    sections: [
      { t: "1-1. 시험 한눈에", blocks: [
        { "k": "p",   "x": "문단 (**굵게** 또는 <b>굵게</b> 지원, <br> 줄바꿈)" },
        { "k": "ul",  "x": ["항목1", "항목2"] },
        { "k": "table", "head": ["구분", "내용"], "rows": [["A", "B"]] },
        { "k": "tip",  "label": "시험 포인트", "x": "..." },
        { "k": "tip",  "label": "★ 시험 포인트", "x": ["여러 줄이면 배열", "배열도 됨"] },
        { "k": "trap", "label": "함정", "x": "..." }
      ] }
    ]
  }
]
```

## PDF 자료 다운로드

각 탭 하단의 `PDF 자료 다운로드` 카드는 `app.js`의 `PDFS` 표(탭 id 별 `href`·`file`·`title`·`sub`·`pages`·`size`)를 읽어 그립니다.
PDF 파일은 `pdfs/{탭 id}/`에 ASCII 파일명으로 두고, 새 PDF를 추가할 때는 `PDFS`에 항목을 늘린 뒤 `sw.js` `CACHE`를 올립니다.
PDF는 서비스워커 precache(`ASSETS`)에 넣지 않습니다(용량이 커 첫 로딩을 느리게 함).
