#!/usr/bin/env python3
"""컴활 2급 필기 피클 탭 데이터 전수 점검.
사용: python3 tools/check_data.py
"""
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
FORBIDDEN = ["\ubcc0\uc561", "GM" + "DB", "GM" + "AB", "GM" + "SB", "\ub4c0\ub808\uc774\uc158", "\uc608\uc815\uc774\uc728"]
EXPECT = {"r1": 40, "r2": 40, "r3": 19}


def norm(s):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", s))


def main():
    errs, warns = [], []
    qs = json.loads((HERE / "comhwal2_q.json").read_text(encoding="utf-8"))
    summ = json.loads((HERE / "comhwal2_summary.json").read_text(encoding="utf-8"))
    js_pickle = (ROOT / "data" / "pickle.js").read_text(encoding="utf-8")
    js_summ = (ROOT / "data" / "pickle_summary.js").read_text(encoding="utf-8")
    js_as = (ROOT / "data" / "assistants.js").read_text(encoding="utf-8")
    app = (ROOT / "app.js").read_text(encoding="utf-8")

    # 1) 문항 구조
    ids = [q["id"] for q in qs]
    if len(ids) != len(set(ids)):
        errs.append("id 중복")
    if len(qs) != 99:
        errs.append(f"문항 수 {len(qs)} != 99")
    cnt = Counter(q["round"] for q in qs)
    for r, n in EXPECT.items():
        if cnt[r] != n:
            errs.append(f"{r} 문항 수 {cnt[r]} != {n}")
    for q in qs:
        tag = q["id"]
        if q["area"] not in ("컴퓨터 일반", "스프레드시트 일반"):
            errs.append(f"{tag} area {q['area']}")
        if q.get("type") != "choice" or len(q["opts"]) != 4:
            errs.append(f"{tag} 4지선다 아님")
        if not (0 <= q["ans"] < 4):
            errs.append(f"{tag} ans 범위")
        if len(set(norm(o) for o in q["opts"])) != 4:
            errs.append(f"{tag} 보기 중복")
        if any(not o.strip() for o in q["opts"]):
            errs.append(f"{tag} 빈 보기")
        if not q["stem"].strip() or len(q["exp"].strip()) < 10:
            errs.append(f"{tag} 발문/해설 비어 있음")
        if "<span" in q["exp"]:
            errs.append(f"{tag} 변환 안 된 span 태그")
    stems = Counter(norm(q["stem"]) for q in qs)
    if any(v > 1 for v in stems.values()):
        errs.append("발문 중복: " + ", ".join(k for k, v in stems.items() if v > 1))
    # 과목 비중
    for r in ("r1", "r2"):
        a = Counter(q["area"] for q in qs if q["round"] == r)
        if a["컴퓨터 일반"] != 20 or a["스프레드시트 일반"] != 20:
            errs.append(f"{r} 과목 비중 {dict(a)}")
    r3 = [q for q in qs if q["round"] == "r3"]
    if any(q["area"] != "컴퓨터 일반" for q in r3):
        errs.append("r3 과목이 컴퓨터 일반이 아닌 문항")

    # 2) 정답 분포·보기 길이 편향
    stats = {}
    for label, sub in [("r1", [q for q in qs if q["round"] == "r1"]),
                       ("r2", [q for q in qs if q["round"] == "r2"]),
                       ("r3", r3), ("all", qs)]:
        dist = Counter(q["ans"] for q in sub)
        strict_long = 0
        tie_long = 0
        for q in sub:
            ls = [len(norm(o)) for o in q["opts"]]
            if ls[q["ans"]] == max(ls):
                if ls.count(max(ls)) == 1:
                    strict_long += 1
                else:
                    tie_long += 1
        stats[label] = {"n": len(sub), "ans": [dist.get(i, 0) for i in range(4)],
                        "longest_ans": strict_long, "longest_pct": round(strict_long / len(sub) * 100, 1),
                        "tie_longest_ans": tie_long}
        if max(dist.values()) > len(sub) * 0.4:
            warns.append(f"{label} 정답 번호 편중 {dict(dist)}")
        if strict_long / len(sub) > 0.45:
            warns.append(f"{label} 가장 긴 보기가 (단독으로) 정답인 비율 {stats[label]['longest_pct']}%")

    # 3) 요약본
    if len(summ) != 11:
        errs.append(f"요약 장 수 {len(summ)} != 11")
    nsec = sum(len(c["sections"]) for c in summ)
    if nsec != 40:
        errs.append(f"요약 섹션 수 {nsec} != 40")
    kinds = Counter()
    for c in summ:
        if not c.get("id") or not c.get("title"):
            errs.append("요약 장 id/title 없음")
        for s in c["sections"]:
            if not s.get("t") or not s.get("blocks"):
                errs.append(f"빈 섹션 {c['title']} / {s.get('t')}")
            for b in s["blocks"]:
                kinds[b["k"]] += 1
                if b["k"] == "table":
                    if not b.get("rows"):
                        errs.append(f"빈 표 {s['t']}")
                    w = len(b.get("head") or b["rows"][0])
                    if any(len(r) != w for r in b["rows"]):
                        errs.append(f"표 열 수 불일치 {s['t']}")
                elif b["k"] in ("p", "tip", "trap"):
                    if not str(b.get("x", "")).strip():
                        errs.append(f"빈 블록 {s['t']}")
                elif b["k"] == "ul":
                    if not b.get("x") or any(not str(i).strip() for i in b["x"]):
                        errs.append(f"빈 목록 {s['t']}")
                else:
                    errs.append(f"알 수 없는 블록 {b['k']}")
    titles = " ".join(c["title"] for c in summ) + " " + " ".join(s["t"] for c in summ for s in c["sections"])
    for need in ("컴퓨터 일반", "스프레드시트 일반", "2026년 시험과 2027년 시험"):
        if need not in titles:
            warns.append(f"요약 제목에 '{need}' 없음")
    has_apply = any("적용 시점" == b.get("label") for c in summ for s in c["sections"] for b in s["blocks"])
    if not has_apply:
        warns.append("적용 시점 메모 없음")

    # 4) 금지 키워드
    for f in list((ROOT / "data").glob("*.js")) + [ROOT / "app.js", ROOT / "index.html", ROOT / "style.css",
                                                   ROOT / "manifest.json", ROOT / "sw.js"]:
        t = f.read_text(encoding="utf-8")
        for kw in FORBIDDEN:
            if kw in t:
                errs.append(f"금지 키워드 {kw} in {f.name}")

    # 5) 설정값
    if "'comhwal2_quiz_v1'" not in app:
        errs.append("localStorage 키 comhwal2_quiz_v1 아님")
    if "nh_risk_quiz_gemini_key_v1" not in app:
        errs.append("Gemini 공용 키 상수 없음")
    if "comhwal2-quiz-v1" not in (ROOT / "sw.js").read_text(encoding="utf-8"):
        errs.append("sw.js CACHE 이름")
    if "컴활2급" not in (ROOT / "manifest.json").read_text(encoding="utf-8"):
        errs.append("manifest short_name")
    if "'v1.0'" not in app:
        errs.append("VERSION_TAG v1.0 아님")
    if '"date": "2026-12-27"' not in js_as:
        errs.append("시험 날짜 2026-12-27 아님")
    if '"pass": 60' not in js_as or '"perSubject": 40' not in js_as:
        errs.append("합격 기준 60/40 아님")

    # 6) PDFS 파일 존재
    for m in re.finditer(r"href: '([^']+)', file: '([^']+)'", app):
        href = ROOT / m.group(1)
        if not href.exists():
            errs.append(f"PDF 없음 {m.group(1)}")
    # pickle.js / pickle_summary.js 에 데이터가 실제로 들어갔는지
    if '"ch-99"' not in js_pickle or '"ch-1"' not in js_pickle:
        errs.append("data/pickle.js 문항 누락")
    if '"ch10"' not in js_summ or '"nums"' not in js_summ:
        errs.append("data/pickle_summary.js 장 누락")

    out = {"questions": len(qs), "rounds": dict(cnt), "summary": {"chapters": len(summ), "sections": nsec, "kinds": dict(kinds)},
           "stats": stats, "errors": errs, "warnings": warns}
    (HERE / "check_data_report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("RESULT:", "PASS" if not errs else "FAIL")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
