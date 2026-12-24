#!/usr/bin/env python3
"""컴활 2급 필기 피클 데이터(tools/comhwal2_q.json) ↔ PDF 3종 전수 대조.

- pdfs/pickle/comhwal2_questions.pdf : 기출유형 문제지 1·2회 80문항 (발문·보기)
- pdfs/pickle/comhwal2_answers.pdf   : 정답 및 해설지 (빠른 정답표·문항별 정답·해설)
- pdfs/pickle/comhwal2_summary.pdf   : 핵심요약집 (쪽수 확인)

검사 항목: 1·2회차 80문항의 정답 불일치 0, 발문 불일치 0, 해설(본문+함정) 불일치 0, 보기 문구 차이 목록.
사용: python3 tools/pdf_crosscheck.py   (pymupdf 필요)
"""
import json
import pathlib
import re
import sys

import pymupdf

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PDFS = ROOT / "pdfs" / "pickle"
CIRC = {"①": 0, "②": 1, "③": 2, "④": 3}


def pdf_lines(path):
    doc = pymupdf.open(str(path))
    out = []
    for p in doc:
        out.extend(p.get_text().split("\n"))
    return doc.page_count, out


def parse_questions(path):
    _, raw = pdf_lines(path)
    t = "\n".join(raw)
    m1 = t.index("\n1회\n")
    m2 = t.index("\n2회\n")
    parts = [("r1", t[m1:m2]), ("r2", t[m2:])]
    out = []
    for rid, pt in parts:
        qs = []
        cur = None
        area = None
        skip_page_no = False
        for ln in pt.split("\n"):
            s = ln.strip()
            if not s or s.startswith("====="):
                continue
            if skip_page_no:
                skip_page_no = False
                if re.match(r"^\d+$", s):
                    continue
            if s == "컴퓨터활용능력 2급 기출유형 문제지 · 라우":
                skip_page_no = True
                continue
            if s == "답안 체크":
                break
            if s in ("1과목 컴퓨터 일반", "2과목 스프레드시트 일반"):
                area = s
                continue
            if (re.match(r"^\d+ ~ \d+번", s) or s.startswith("컴퓨터활용능력") or s.startswith("2027~2029")
                    or s.startswith("40문항 · 40분") or s in ("1회", "2회")):
                continue
            if s.isdigit():
                n = int(s)
                if 1 <= n <= 40 and (cur is None or len(cur["opts"]) >= 4):
                    if cur and len(cur["opts"]) == 4:
                        out.append(cur)
                    cur = {"round": rid, "no": n, "area": area, "stem": [], "opts": []}
                    continue
            mo = re.match(r"^([①②③④])\s*(.*)$", s)
            if mo and cur is not None:
                cur["opts"].append(mo.group(2).strip())
                continue
            if cur is not None:
                if cur["opts"]:
                    cur["opts"][-1] += " " + s
                else:
                    cur["stem"].append(s)
        if cur and len(cur["opts"]) == 4:
            out.append(cur)
    for q in out:
        q["stem"] = " ".join(q["stem"]).strip()
    return out


def parse_answers(path):
    _, raw = pdf_lines(path)
    lines = []
    skip = 0
    for s in (x.strip() for x in raw):
        if not s:
            continue
        if s.startswith("컴퓨터활용능력 2급 · 정답 및 해설지") or s.startswith("2027~2029 출제기준"):
            continue
        if s.startswith("컴퓨터활용능력 2급 정답 및 해설지 · 라우"):
            skip = 1
            continue
        if skip:
            skip = 0
            if re.match(r"^\d+$", s):
                continue
        lines.append(s)
    i1 = lines.index("제1회 해설")
    i2 = lines.index("제2회 해설")
    res = []
    for block, rid in [(lines[i1:i2], "r1"), (lines[i2:], "r2")]:
        cur = None
        area = None
        no = 1
        for s in block:
            if s in ("1과목 컴퓨터 일반", "2과목 스프레드시트 일반"):
                area = s
                continue
            if re.match(r"^\d+ ~ \d+번$", s):
                continue
            m = re.match(r"^정답\s*([①②③④])$", s)
            if m:
                if cur:
                    res.append(cur)
                cur = {"round": rid, "no": no, "area": area, "ans": CIRC[m.group(1)], "lines": []}
                no += 1
                continue
            if cur is not None:
                cur["lines"].append(s)
        if cur:
            res.append(cur)
    for a in res:
        while a["lines"] and re.match(r"^\d{1,2}$", a["lines"][-1]):
            a["lines"] = a["lines"][:-1]
        a["stem"] = a["lines"][0] if a["lines"] else ""
        a["exp"] = " ".join(a["lines"][1:]) if len(a["lines"]) > 1 else ""
    return res


def parse_quick_table(path):
    """PDF 2쪽 빠른 정답표(제1회·제2회) → {'r1': {1: ans, ...}, 'r2': {...}}"""
    doc = pymupdf.open(str(path))
    lines = [l.strip() for l in doc[1].get_text().split("\n") if l.strip()]
    segs, cur, nums, ans, state = {}, None, [], [], "num"

    def flush():
        nonlocal nums, ans
        if cur and len(nums) == len(ans) and nums:
            for n, a in zip(nums, ans):
                segs.setdefault(cur, {})[n] = a
        nums, ans = [], []

    for s in lines:
        if s in ("제1회", "제2회"):
            flush(); cur = s; state = "num"; continue
        if cur is None:
            continue
        if state == "num" and re.fullmatch(r"\d+", s):
            nums.append(int(s)); continue
        if re.fullmatch(r"[①②③④]", s):
            ans.append("①②③④".index(s)); state = "ans"; continue
        if state == "ans" and re.fullmatch(r"\d+", s):
            if len(nums) == len(ans):
                flush()
            nums.append(int(s)); state = "num"; continue
    flush()
    return {"r1": segs.get("제1회", {}), "r2": segs.get("제2회", {})}


def norm(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return re.sub(r"\s+", "", s)


def loose(s):
    return (norm(s).replace("·", "").replace("ㆍ", "").replace(",", "")
            .replace("(", "").replace(")", "").replace("~", "").replace("-", "")
            .replace("—", "").replace("–", ""))


def main():
    qs = json.loads((HERE / "comhwal2_q.json").read_text(encoding="utf-8"))
    cert = {q["id"]: q for q in qs}
    pdfq = parse_questions(PDFS / "comhwal2_questions.pdf")
    pdfa = parse_answers(PDFS / "comhwal2_answers.pdf")
    sum_pages, _ = pdf_lines(PDFS / "comhwal2_summary.pdf")
    q_pages, _ = pdf_lines(PDFS / "comhwal2_questions.pdf")
    a_pages, _ = pdf_lines(PDFS / "comhwal2_answers.pdf")

    ans_bad, stem_bad, exp_bad, opt_diff = [], [], [], []
    checked = 0
    for rid, base in [("r1", 1), ("r2", 41)]:
        pq = [q for q in pdfq if q["round"] == rid]
        pa = [a for a in pdfa if a["round"] == rid]
        assert len(pq) == 40 and len(pa) == 40, (len(pq), len(pa))
        for n in range(40):
            checked += 1
            c = cert["ch-%d" % (base + n)]
            p = pq[n]
            a = pa[n]
            if c["ans"] != a["ans"]:
                ans_bad.append((rid, n + 1, c["ans"], a["ans"]))
            if norm(c["stem"]) != norm(p["stem"]) or norm(c["stem"]) != norm(a["stem"]):
                stem_bad.append((rid, n + 1, c["stem"], p["stem"]))
            ce = re.sub(r"<br><b>(.*?)</b>", r" \1", c["exp"])
            ct = re.search(r"<br><b>(.*?)</b>", c["exp"])
            parts = re.split(r"\s*오답 포인트\s*", a["exp"], maxsplit=1)
            if loose(ce.replace(ct.group(1), "", 1) if ct else ce) != loose(parts[0]):
                exp_bad.append(("MAIN", rid, n + 1))
            if ct:
                trap = re.sub(r"^함정\s*—\s*", "", ct.group(1))
                if loose(trap) != loose(parts[1] if len(parts) > 1 else ""):
                    exp_bad.append(("TRAP", rid, n + 1, norm(trap)[:60], norm(parts[1])[:60] if len(parts) > 1 else ""))
            if [norm(o) for o in c["opts"]] != [norm(o) for o in p["opts"]]:
                opt_diff.append((rid, n + 1, c["opts"], p["opts"]))

    # 빠른 정답표(2쪽) ↔ 문항별 해설 정답 ↔ 데이터 정답
    qt = parse_quick_table(PDFS / "comhwal2_answers.pdf")
    quick_bad = []
    for rid, base in [("r1", 1), ("r2", 41)]:
        for n in range(1, 41):
            c = cert["ch-%d" % (base + n - 1)]
            q = qt[rid].get(n)
            if q is None or q != c["ans"]:
                quick_bad.append((rid, n, q, c["ans"]))

    def quick_counts(rid):
        return {i: sum(1 for q in pdfa if q["round"] == rid and q["ans"] == i) for i in range(4)}
    result = {
        "pdf_pages": {"summary": sum_pages, "questions": q_pages, "answers": a_pages},
        "pdf_questions_parsed": len(pdfq),
        "pdf_answers_parsed": len(pdfa),
        "compared_1_2_round": checked,
        "quick_table_mismatch": len(quick_bad),
        "answer_mismatch": len(ans_bad),
        "stem_mismatch": len(stem_bad),
        "explanation_mismatch": len(exp_bad),
        "option_text_diff_count": len(opt_diff),
        "quick_counts": {r: quick_counts(r) for r in ("r1", "r2")},
        "details": {"quick": quick_bad, "ans": ans_bad, "stem": stem_bad, "exp": exp_bad,
                    "option_diff_ids": [f"{r}-{n}" for r, n, _, _ in opt_diff]},
    }
    (HERE / "pdf_crosscheck_report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    ok = not (quick_bad or ans_bad or stem_bad or exp_bad) and checked == 80
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
