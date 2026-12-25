#!/usr/bin/env python3
"""컴활 2급 필기 — 모모·버드·하크·뮤즈·Cue 탭 데이터 ↔ PDF 원문 전수 대조.

각 탭 PDF(pdfs/{id}/*.pdf)를 pypdf(다른 추출 엔진)로 다시 읽어
  · 문항 수 · 발문 · 보기 4개 · 해설이 PDF 원문에 그대로 있는지(공백 무시 부분 문자열)
  · 정답이 PDF 정답표·해설의 정답 표시와 100% 같은지
를 문항별로 확인한다. (PDF에서 추출이 깨진 3글자는 아래 PDF_FIX 로만 허용)

사용: python3 tools/pdf_crosscheck_tabs.py   (pypdf 필요)
"""
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

CIRC = "①②③④"
CIRC_IDX = {c: i for i, c in enumerate(CIRC)}

# 데이터에는 사람이 읽을 수 있게 복원한 글자 (PDF 원문 추출에는 이렇게 깨져 있음)
PDF_FIX = {
    "hack": [("μs", "\x00s"), ("(4)는 HDD 설명입니다.", "\x00는 HDD 설명입니다.")],
    "cue": [("-16,384~16,383", "-16,38416,383")],
}


def norm(s):
    return re.sub(r"\s+", "", s)


def read_text(path):
    import pypdf
    r = pypdf.PdfReader(str(path))
    return "\n".join((p.extract_text() or "") for p in r.pages)


def combine_fix(tid, s):
    for data_sub, pdf_sub in PDF_FIX.get(tid, []):
        s = s.replace(data_sub, pdf_sub)
    return s


def parse_answers_momo(text):
    table, expl = {}, {}
    # 정답표: 숫자 10개 줄 → 원문자 10개 줄
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for i in range(len(lines) - 1):
        a, b = lines[i].split(), lines[i + 1].split()
        if len(a) == 10 and all(x.isdigit() for x in a) and len(b) == 10 and all(x in CIRC_IDX for x in b):
            for n, c in zip(a, b):
                table[int(n)] = CIRC_IDX[c]
    for m in re.finditer(r"(?m)^(\d+)\s+([①②③④])\s", text):
        expl[int(m.group(1))] = CIRC_IDX[m.group(2)]
    return table, expl


def parse_answers_bird(text):
    table, expl = {}, {}
    for m in re.finditer(r"(?m)^(\d+)\s+([①②③④])\s", text):
        n = int(m.group(1))
        # 1회 1~40, 2회 1~40 → 나중 값이 이전을 덮지 않도록 두 번 나오는지 확인
        table.setdefault(n, []).append(CIRC_IDX[m.group(2)])
    return table, {}


def parse_answers_hack(text):
    table, expl = {}, {}
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for pi, l in enumerate(lines):
        if "정답 및 해설" in l:
            nums, ans = [], []
            j = pi + 1
            while j < len(lines) and not re.match(r"^\d+\.\s", lines[j]):
                s = lines[j]
                if re.fullmatch(r"\d+", s):
                    nums.append(int(s))
                elif re.fullmatch(r"\(\d\)", s):
                    ans.append(int(s[1]) - 1)
                j += 1
            if len(nums) == 40 and len(ans) == 40 and nums == list(range(1, 41)):
                table.setdefault("rounds", []).append(dict(zip(nums, ans)))
    for m in re.finditer(r"(\d+)\.\s.*?정답\s*\((\d)\)", text):
        expl.setdefault(int(m.group(1)), []).append(int(m.group(2)) - 1)
    return table, expl


def parse_answers_muse(text):
    table, expl = {}, {}
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    pairs = []
    for i in range(len(lines) - 1):
        if re.fullmatch(r"\d+", lines[i]) and lines[i + 1] in CIRC_IDX:
            pairs.append((int(lines[i]), CIRC_IDX[lines[i + 1]]))
    # 1회 40쌍, 2회 40쌍
    table["rounds"] = [dict(pairs[k:k + 40]) for k in (0, 40) if len(pairs) >= 40]
    for m in re.finditer(r"(?m)^(\d+)번\s+([①②③④])", text):
        expl.setdefault(int(m.group(1)), []).append(CIRC_IDX[m.group(2)])
    return table, expl


def parse_answers_cue(text):
    table, expl = {}, {}
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    rounds = []
    cur = None
    for i, l in enumerate(lines):
        if re.fullmatch(r"[12]회 정답", l):
            cur = {}
            rounds.append(cur)
            for j in range(i + 1, min(i + 30, len(lines))):
                if "해설" in lines[j]:
                    break
                for n, c in re.findall(r"(\d+)\s+([①②③④])", lines[j]):
                    cur[int(n)] = CIRC_IDX[c]
    table["rounds"] = rounds
    for m in re.finditer(r"(?m)^(\d+)\.\s*([①②③④])", text):
        expl.setdefault(int(m.group(1)), []).append(CIRC_IDX[m.group(2)])
    return table, expl


def main():
    report = {"tabs": {}, "errors": []}
    errs = report["errors"]
    from pypdf import PdfReader  # noqa: F401
    for tid in ["momo", "bird", "hack", "muse", "cue"]:
        pdf_dir = ROOT / "pdfs" / tid
        files = sorted(pdf_dir.glob("*.pdf"))
        texts = {f.name: read_text(f) for f in files}
        full = norm("\n".join(texts.values()))
        data_js = (ROOT / "data" / f"{tid}.js").read_text(encoding="utf-8")
        bm = re.search(r"window\.VAR_INS_DATA\." + tid + r"\s*=\s*(\{.*\})\s*;\s*$", data_js, re.S)
        body = bm.group(1).strip()
        if body.endswith(";"):
            body = body[:-1]
        qs = json.loads(body)["questions"]
        if tid == "momo":
            alltext = texts["momo_mock_2sets.pdf"]
            p2 = alltext.index("제2회 정답표")
            t1, e1 = parse_answers_momo(alltext[:p2])
            t2, e2 = parse_answers_momo(alltext[p2:])
            ans_by_round = {"r1": t1, "r2": t2}
            ex_by_round = {"r1": e1, "r2": e2}
        elif tid == "bird":
            alltext = texts["bird_summary_and_mock_2sets.pdf"]
            p1 = alltext.index("1회 정답표")
            p2 = alltext.index("2회 정답표")
            regs = {"r1": alltext[p1:p2], "r2": alltext[p2:]}
            ans_by_round = {}
            for rid, reg in regs.items():
                got = {}
                for m in re.finditer(r"(?m)^(\d+)\s+([①②③④])\s", reg):
                    got.setdefault(int(m.group(1)), CIRC_IDX[m.group(2)])
                ans_by_round[rid] = got
            ex_by_round = {"r1": None, "r2": None}
        elif tid == "hack":
            htext = texts["hack_mock_2sets.pdf"]
            t, expl = parse_answers_hack(htext)
            rds = t.get("rounds", [])
            ans_by_round = {"r1": rds[0] if len(rds) > 0 else {}, "r2": rds[1] if len(rds) > 1 else {}}
            # 해설 "N. … 정답 (k)" 표시도 회차별로 40개씩 모아 대조
            seq = [int(m.group(2)) - 1 for m in re.finditer(r"(?m)^(\d+)\.\s.*?정답\s*\((\d)\)", htext)]
            ex_by_round = {"r1": {i + 1: seq[i] for i in range(40)} if len(seq) >= 40 else None,
                           "r2": {i + 1: seq[40 + i] for i in range(40)} if len(seq) >= 80 else None}
        elif tid == "muse":
            mtext = texts["muse_summary_and_mock_2sets.pdf"]
            t, expl = parse_answers_muse(mtext)
            rds = t.get("rounds", [])
            ans_by_round = {"r1": rds[0] if len(rds) > 0 else {}, "r2": rds[1] if len(rds) > 1 else {}}
            seq = [CIRC_IDX[m.group(2)] for m in re.finditer(r"(?m)^(\d+)번\s*([①②③④])", mtext)]
            ex_by_round = {"r1": {i + 1: seq[i] for i in range(40)} if len(seq) >= 40 else None,
                           "r2": {i + 1: seq[40 + i] for i in range(40)} if len(seq) >= 80 else None}
        else:  # cue
            ctext = texts["cue_answers.pdf"]
            t, expl = parse_answers_cue(ctext)
            rds = t.get("rounds", [])
            ans_by_round = {"r1": rds[0] if len(rds) > 0 else {}, "r2": rds[1] if len(rds) > 1 else {}}
            # 해설은 과목별로 1~20번이 다시 시작 → 회차별 등장 순서대로 40개
            ex_by_round = {}
            for rid, head, nxt in (("r1", r"1\s*회\s*해설", r"2\s*회\s*해설"), ("r2", r"2\s*회\s*해설", None)):
                p0 = re.search(head, ctext).start()
                p1 = re.search(nxt, ctext).start() if nxt else len(ctext)
                reg = ctext[p0:p1]
                seq = [CIRC_IDX[m.group(2)] for m in re.finditer(r"(?m)^(\d+)\.\s*([①②③④])", reg)]
                ex_by_round[rid] = {i + 1: seq[i] for i in range(40)} if len(seq) >= 40 else None

        tab_rep = {"pdfs": list(texts), "questions": len(qs), "checked_stem": 0, "checked_opt": 0, "checked_exp": 0,
                   "ans_table_match": 0, "ans_expl_marker_match": 0, "mismatches": []}
        mm = tab_rep["mismatches"]
        for q in qs:
            rnd = q["round"]
            num = int(q["id"].split("-")[1]) - (0 if rnd == "r1" else 40)
            stem = norm(combine_fix(tid, q["stem"]))
            if stem and stem in full:
                tab_rep["checked_stem"] += 1
            else:
                mm.append({"id": q["id"], "field": "stem", "text": q["stem"][:60]})
            for oi, o in enumerate(q["opts"]):
                on = norm(combine_fix(tid, o))
                if on and on in full:
                    tab_rep["checked_opt"] += 1
                else:
                    mm.append({"id": q["id"], "field": f"opt{oi + 1}", "text": o[:60]})
            en = norm(combine_fix(tid, q["exp"]))
            if en and en in full:
                tab_rep["checked_exp"] += 1
            else:
                mm.append({"id": q["id"], "field": "exp", "text": q["exp"][:60]})
            tans = ans_by_round[rnd].get(num) if ans_by_round.get(rnd) else None
            if tans is None:
                mm.append({"id": q["id"], "field": "ans_missing_in_pdf_table"})
            elif tans == q["ans"]:
                tab_rep["ans_table_match"] += 1
            else:
                mm.append({"id": q["id"], "field": "ans", "data": q["ans"], "pdf": tans})
            if ex_by_round.get(rnd):
                eans = ex_by_round[rnd].get(num)
                if eans is None:
                    mm.append({"id": q["id"], "field": "expl_missing_in_pdf"})
                elif eans == q["ans"]:
                    tab_rep["ans_expl_marker_match"] += 1
                else:
                    mm.append({"id": q["id"], "field": "expl_ans", "data": q["ans"], "pdf": eans})
        tab_rep["ok"] = not mm
        report["tabs"][tid] = tab_rep
        if mm:
            errs.append(f"{tid}: {len(mm)} mismatches")
        print(f"{tid}: q={len(qs)} stem={tab_rep['checked_stem']} opt={tab_rep['checked_opt']} exp={tab_rep['checked_exp']} "
              f"ans_table={tab_rep['ans_table_match']} ans_expl={tab_rep['ans_expl_marker_match']} mismatches={len(mm)}")
        for m in mm[:10]:
            print("   ", m)
    (HERE / "pdf_crosscheck_tabs_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("RESULT:", "PASS" if not errs else "FAIL")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
