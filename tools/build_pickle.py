#!/usr/bin/env python3
"""컴활 2급 필기 피클 탭 데이터 빌드.

원본: tools/comhwal2_q.json (299문항: 1회차 40 · 2회차 40 · 3회차 40 · 4회차 40 · 26상시1 40 · 26상시2 40 · 26상시3 40 · 2027 개정 19)
      tools/comhwal2_summary.json (요약본 11장 40섹션)
산출: data/pickle.js, data/pickle_summary.js
사용: python3 tools/build_pickle.py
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
    {"id": "r4", "name": "3회차", "sub": "2025 상시 5회 · 40문항",
     "source": "컴활 PASS · https://www.itafterschool.kr/exam/2025-05.html"},
    {"id": "r5", "name": "4회차", "sub": "2025 상시 2회 · 40문항",
     "source": "컴활 PASS · https://www.itafterschool.kr/exam/2025-02.html"},
    {"id": "r6", "name": "26상시1", "sub": "2026 상시 1회 · 40문항",
     "source": "길벗 시나공 · https://www.sinagong.co.kr/pds/003002001/past-exams/388"},
    {"id": "r7", "name": "26상시2", "sub": "2026 상시 2회 · 40문항",
     "source": "길벗 시나공 · https://www.sinagong.co.kr/pds/003002001/past-exams/410"},
    {"id": "r8", "name": "26상시3", "sub": "2026 상시 3회 · 40문항",
     "source": "길벗 시나공 · https://www.sinagong.co.kr/pds/003002001/past-exams/411"},
    {"id": "r3", "name": "2027 개정", "sub": "19문항"},
]


def main():
    qs = json.loads((HERE / "comhwal2_q.json").read_text(encoding="utf-8"))
    summ = json.loads((HERE / "comhwal2_summary.json").read_text(encoding="utf-8"))
    ids = [q["id"] for q in qs]
    assert len(ids) == len(set(ids)) == 299, "문항 id 중복/개수 오류"
    for q in qs:
        assert q["area"] in ("컴퓨터 일반", "스프레드시트 일반")
        assert q["round"] in ("r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8")
        assert len(q["opts"]) == 4 and 0 <= q["ans"] < 4
        assert q["opts"] == [o.strip() for o in q["opts"]]
        if "fig" in q:
            assert (ROOT / q["fig"]).exists(), q["fig"]
    from collections import Counter as _C
    assert _C(q["round"] for q in qs) == {"r1": 40, "r2": 40, "r3": 19, "r4": 40, "r5": 40, "r6": 40, "r7": 40, "r8": 40}
    for rid in ("r1", "r2", "r4", "r5", "r6", "r7", "r8"):
        a = _C(q["area"] for q in qs if q["round"] == rid)
        assert a == {"컴퓨터 일반": 20, "스프레드시트 일반": 20}, (rid, a)
    payload = {"id": "pickle", "exam": EXAM, "rounds": ROUNDS, "questions": qs}
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    (ROOT / "data" / "pickle.js").write_text(
        "/* 컴활 2급 필기 299문항 — 1회차 40 · 2회차 40 · 3회차 40 · 4회차 40 · 26상시1 40 · 26상시2 40 · 26상시3 40 · 2027 개정 19 (tools/build_pickle.py) */\n"
        "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
        "window.VAR_INS_DATA.pickle = " + body + ";\n",
        encoding="utf-8",
    )
    (ROOT / "data" / "pickle_summary.js").write_text(
        "/* 컴활 2급 필기 핵심요약 — 11장 40섹션 (tools/build_pickle.py)\n"
        "   컴퓨터 일반 ①~④ · 스프레드시트 일반 ①~③ · 실기 함수/단축키 · 2027 개정 출제기준\n"
        "   블록 타입: p(문단) · ul(목록) · table(표) · tip(초록 콜아웃) · trap(빨강 함정) */\n"
        "window.VAR_INS_SUMMARY = window.VAR_INS_SUMMARY || {};\n"
        "window.VAR_INS_SUMMARY.pickle = " + json.dumps(summ, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )
    from collections import Counter
    print("wrote data/pickle.js", len(qs), "questions", dict(Counter(q["round"] for q in qs)), dict(Counter(q["area"] for q in qs)))
    print("wrote data/pickle_summary.js", len(summ), "chapters", sum(len(c["sections"]) for c in summ), "sections")


if __name__ == "__main__":
    main()
