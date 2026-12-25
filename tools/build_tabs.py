#!/usr/bin/env python3
"""컴활 2급 필기 — 모모·버드·하크·뮤즈·Cue 탭 데이터 빌드.

원본: tools/{id}_q.json (문항) · tools/{id}_summary.json (요약)
산출: data/{id}.js, data/{id}_summary.js   (id = momo, bird, hack, muse, cue)
사용: python3 tools/build_tabs.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

EXAM = {
    "items": 40,
    "minutes": 40,
    "pass": 60,
    "perSubject": 40,
    "perItem": 5,
    "passText": "과목당 40점 이상 + 평균 60점 이상",
}

ROUNDS = [
    {"id": "r1", "name": "1회차", "sub": "40문항"},
    {"id": "r2", "name": "2회차", "sub": "40문항"},
]

TABS = {
    "momo": {"label": "모모", "desc": "핵심요약본 · 모의기출 2회(80문항)"},
    "bird": {"label": "버드", "desc": "단기 합격 요약 · 모의고사 2회(80문항)"},
    "hack": {"label": "하크", "desc": "핵심 요약 · 실전 모의고사 2회(80문항)"},
    "muse": {"label": "뮤즈", "desc": "요약본 · 모의고사 2회차(80문항)"},
    "cue": {"label": "Cue", "desc": "이틀 합격 압축 요약 · 실전 연습 2회분(80문항)"},
}


def build(tid):
    qs = json.loads((HERE / f"{tid}_q.json").read_text(encoding="utf-8"))
    summ = json.loads((HERE / f"{tid}_summary.json").read_text(encoding="utf-8"))
    ids = [q["id"] for q in qs]
    assert len(ids) == len(set(ids)) == 80, f"{tid}: 문항 id 중복/개수 오류 {len(ids)}"
    for q in qs:
        assert q["area"] in ("컴퓨터 일반", "스프레드시트 일반"), (tid, q["id"])
        assert q["round"] in ("r1", "r2"), (tid, q["id"])
        assert q.get("type") == "choice" and len(q["opts"]) == 4 and 0 <= q["ans"] < 4, (tid, q["id"])
        assert q["opts"] == [o.strip() for o in q["opts"]], (tid, q["id"])
        assert q["stem"].strip() and len(q["exp"].strip()) >= 5, (tid, q["id"])
    payload = {"id": tid, "exam": EXAM, "rounds": ROUNDS, "questions": qs}
    meta = TABS[tid]
    (ROOT / "data" / f"{tid}.js").write_text(
        f"/* 컴활 2급 필기 {meta['label']} 탭 80문항 — 1회차 40 · 2회차 40 ({meta['desc']}, tools/build_tabs.py) */\n"
        "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
        f"window.VAR_INS_DATA.{tid} = " + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )
    (ROOT / "data" / f"{tid}_summary.js").write_text(
        f"/* 컴활 2급 필기 {meta['label']} 탭 요약 — {len(summ)}장 {sum(len(c['sections']) for c in summ)}섹션 (tools/build_tabs.py)\n"
        "   블록 타입: p(문단) · ul(목록) · table(표) · tip(초록 콜아웃) · trap(빨강 함정) */\n"
        "window.VAR_INS_SUMMARY = window.VAR_INS_SUMMARY || {};\n"
        f"window.VAR_INS_SUMMARY.{tid} = " + json.dumps(summ, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )
    from collections import Counter
    print(f"wrote data/{tid}.js", len(qs), "questions", dict(Counter(q["round"] for q in qs)), dict(Counter(q["area"] for q in qs)))
    print(f"wrote data/{tid}_summary.js", len(summ), "chapters", sum(len(c["sections"]) for c in summ), "sections")


def main():
    for tid in TABS:
        build(tid)


if __name__ == "__main__":
    main()
