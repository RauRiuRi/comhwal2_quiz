/* AI 비서 탭 정의 — 순서·이름·색. 자료는 data/{id}.js 에 있다. */
window.VAR_INS_ASSISTANTS = [
  { "id": "pickle", "name": "피클", "initial": "피", "a1": "#2E9E5B", "a2": "#6BCB8F", "role": "요약·문제·해설" },
  {
    "id": "momo", "name": "모모", "initial": "모", "a1": "#EF7F2C", "a2": "#F7B267", "role": "핵심요약·모의기출 2회",
    "status": "ready", "counts": { "chapters": 8, "sections": 17, "questions": 80, "explain": 80 },
    "pdfs": ["pdfs/momo/momo_summary.pdf", "pdfs/momo/momo_mock_2sets.pdf"]
  },
  { "id": "click",  "name": "클릭", "initial": "클", "a1": "#2F6FEB", "a2": "#6BA1F5", "role": "준비 중" },
  {
    "id": "bird", "name": "버드", "initial": "버", "a1": "#7C5CF0", "a2": "#A88CF6", "role": "단기 요약·모의고사 2회",
    "status": "ready", "counts": { "chapters": 4, "sections": 11, "questions": 80, "explain": 80 },
    "pdfs": ["pdfs/bird/bird_summary_and_mock_2sets.pdf"]
  },
  {
    "id": "hack", "name": "하크", "initial": "하", "a1": "#0F766E", "a2": "#3FA79C", "role": "핵심요약·실전모의 2회",
    "status": "ready", "counts": { "chapters": 3, "sections": 5, "questions": 80, "explain": 80 },
    "pdfs": ["pdfs/hack/hack_summary.pdf", "pdfs/hack/hack_mock_2sets.pdf"]
  },
  {
    "id": "cue", "name": "Cue",  "initial": "C", "a1": "#D9579B", "a2": "#EE8CBE", "role": "압축요약·연습 2회분",
    "status": "ready", "counts": { "chapters": 7, "sections": 12, "questions": 80, "explain": 80 },
    "pdfs": ["pdfs/cue/cue_summary.pdf", "pdfs/cue/cue_questions.pdf", "pdfs/cue/cue_answers.pdf"]
  },
  {
    "id": "muse", "name": "뮤즈", "initial": "뮤", "a1": "#C7374A", "a2": "#E58796", "role": "요약·모의고사 2회차",
    "status": "ready", "counts": { "chapters": 8, "sections": 21, "questions": 80, "explain": 80 },
    "pdfs": ["pdfs/muse/muse_summary_and_mock_2sets.pdf"]
  },
  {
    "id": "octopus", "name": "문어", "initial": "문", "a1": "#4338CA", "a2": "#818CF8", "role": "2026 기출 1~13회 · 520문항",
    "status": "ready", "counts": { "chapters": 1, "sections": 3, "questions": 520, "explain": 520 }
  }
];

/* 시험 정보 — 헤더 D-day 와 모의고사 기본값 */
window.VAR_INS_EXAM = {
  "name": "컴퓨터활용능력 2급 필기",
  "short": "컴활 2급 필기",
  "date": "2026-12-27",
  "items": 40,
  "minutes": 40,
  "pass": 60,
  "perSubject": 40,
  "perItem": 5,
  "passText": "과목당 40점 이상 + 평균 60점 이상"
};
