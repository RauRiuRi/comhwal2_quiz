#!/usr/bin/env python3
"""컴활 2급 필기 데이터 전수 점검 — 피클 탭 + 모모·버드·하크·뮤즈·Cue 탭 + 문어(2026 1~13회 520문항) 탭.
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
EXPECT = {"r1": 40, "r2": 40, "r3": 19, "r4": 40, "r5": 40, "r6": 40, "r7": 40, "r8": 40}
NEW_TABS = ["momo", "bird", "hack", "muse", "cue"]
TAB_NAMES = {"momo": "모모", "bird": "버드", "hack": "하크", "muse": "뮤즈", "cue": "Cue"}
OCTOPUS_TAB = "octopus"
OCTOPUS_TOTAL = 520
OCTOPUS_ROUNDS = {"r%d" % n: 40 for n in range(1, 14)}
AREA_OK = ("컴퓨터 일반", "스프레드시트 일반")


def norm(s):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", s))


def load_js_obj(path, prefix_re):
    t = path.read_text(encoding="utf-8")
    m = re.search(prefix_re, t, re.S)
    if not m:
        raise ValueError(f"prefix not found in {path.name}")
    body = m.group(1).strip()
    if body.endswith(";"):
        body = body[:-1]
    return json.loads(body), t


def check_summary(tid, summ, errs, warns):
    nsec = sum(len(c["sections"]) for c in summ)
    kinds = Counter()
    for c in summ:
        if not c.get("id") or not c.get("title"):
            errs.append(f"{tid}: 요약 장 id/title 없음")
        if not c.get("sections"):
            errs.append(f"{tid}: 빈 장 {c.get('title')}")
        for s in c["sections"]:
            if not s.get("t") or not s.get("blocks"):
                errs.append(f"{tid}: 빈 섹션 {c['title']} / {s.get('t')}")
            for b in s["blocks"]:
                kinds[b["k"]] += 1
                if b["k"] == "table":
                    if not b.get("rows"):
                        errs.append(f"{tid}: 빈 표 {s['t']}")
                    w = len(b.get("head") or b["rows"][0])
                    if any(len(r) != w for r in b["rows"]):
                        errs.append(f"{tid}: 표 열 수 불일치 {s['t']}")
                elif b["k"] in ("p", "tip", "trap"):
                    x = b.get("x", "")
                    if isinstance(x, list):
                        if not x or any(not str(i).strip() for i in x):
                            errs.append(f"{tid}: 빈 블록 {s['t']}")
                    elif not str(x).strip():
                        errs.append(f"{tid}: 빈 블록 {s['t']}")
                elif b["k"] == "ul":
                    if not b.get("x") or any(not str(i).strip() for i in b["x"]):
                        errs.append(f"{tid}: 빈 목록 {s['t']}")
                elif b["k"] == "links":
                    if not b.get("x"):
                        errs.append(f"{tid}: 빈 링크 목록 {s['t']}")
                    else:
                        for l in b["x"]:
                            if not str(l.get("t", "")).strip() or not str(l.get("u", "")).startswith("https://"):
                                errs.append(f"{tid}: 링크 항목 형식 오류 {l}")
                else:
                    errs.append(f"{tid}: 알 수 없는 블록 {b['k']}")
    if summ[0].get("id") != "nums":
        errs.append(f"{tid}: 첫 장 id가 nums가 아님")


def check_tab(tid, errs, warns, stats_all, seen_ids):
    qs = json.loads((HERE / f"{tid}_q.json").read_text(encoding="utf-8"))
    summ = json.loads((HERE / f"{tid}_summary.json").read_text(encoding="utf-8"))
    data_js, raw_q = load_js_obj(ROOT / "data" / f"{tid}.js", r"window\.VAR_INS_DATA\." + tid + r"\s*=\s*(\{.*\})\s*;\s*$")
    summ_js, raw_s = load_js_obj(ROOT / "data" / f"{tid}_summary.js", r"window\.VAR_INS_SUMMARY\." + tid + r"\s*=\s*(\[.*\])\s*;\s*$")

    # 데이터 JS == 원본 JSON
    if data_js.get("questions") != qs:
        errs.append(f"{tid}: data/{tid}.js 문항이 tools/{tid}_q.json 과 다름")
    if data_js.get("id") != tid or data_js.get("rounds") != [
            {"id": "r1", "name": "1회차", "sub": "40문항"}, {"id": "r2", "name": "2회차", "sub": "40문항"}]:
        errs.append(f"{tid}: id/rounds 설정 오류")
    if data_js.get("exam") != {"items": 40, "minutes": 40, "pass": 60, "perSubject": 40, "perItem": 5,
                               "passText": "과목당 40점 이상 + 평균 60점 이상"}:
        errs.append(f"{tid}: exam 설정 오류")
    if summ_js != summ:
        errs.append(f"{tid}: data/{tid}_summary.js 요약이 tools/{tid}_summary.json 과 다름")

    ids = [q["id"] for q in qs]
    if len(ids) != 80 or len(set(ids)) != 80:
        errs.append(f"{tid}: 문항 수/id 고유 {len(ids)}/{len(set(ids))}")
    dup = [i for i in ids if i in seen_ids]
    if dup:
        errs.append(f"{tid}: 전체 탭 id 중복 {dup[:3]}")
    seen_ids.update(ids)
    for q in qs:
        tag = q["id"]
        if q["area"] not in AREA_OK:
            errs.append(f"{tag} area {q['area']}")
        if q.get("type") != "choice" or len(q["opts"]) != 4:
            errs.append(f"{tag} 4지선다 아님")
        if not (isinstance(q["ans"], int) and 0 <= q["ans"] < 4):
            errs.append(f"{tag} ans 범위")
        if len(set(norm(o) for o in q["opts"])) != 4:
            errs.append(f"{tag} 보기 중복")
        if any(not o.strip() for o in q["opts"]):
            errs.append(f"{tag} 빈 보기")
        if not q["stem"].strip() or len(q["exp"].strip()) < 5:
            errs.append(f"{tag} 발문/해설 비어 있음")
        if "<span" in q["exp"] or "<span" in q["stem"] or any("<span" in o for o in q["opts"]):
            errs.append(f"{tag} 변환 안 된 span 태그")
    cnt = Counter(q["round"] for q in qs)
    if cnt != {"r1": 40, "r2": 40}:
        errs.append(f"{tid}: 회차별 문항 {dict(cnt)}")
    for r in ("r1", "r2"):
        a = Counter(q["area"] for q in qs if q["round"] == r)
        if a["컴퓨터 일반"] != 20 or a["스프레드시트 일반"] != 20:
            errs.append(f"{tid} {r} 과목 비중 {dict(a)}")
    stems = Counter(norm(q["stem"]) for q in qs)
    if any(v > 1 for v in stems.values()):
        errs.append(f"{tid}: 발문 중복 " + ", ".join(k for k, v in stems.items() if v > 1)[:80])
    stats = {}
    for label, sub in [("r1", [q for q in qs if q["round"] == "r1"]), ("r2", [q for q in qs if q["round"] == "r2"]), ("all", qs)]:
        dist = Counter(q["ans"] for q in sub)
        strict_long = 0
        for q in sub:
            ls = [len(norm(o)) for o in q["opts"]]
            if ls[q["ans"]] == max(ls) and ls.count(max(ls)) == 1:
                strict_long += 1
        stats[label] = {"n": len(sub), "ans": [dist.get(i, 0) for i in range(4)],
                        "longest_ans": strict_long, "longest_pct": round(strict_long / len(sub) * 100, 1)}
        if max(dist.values()) > len(sub) * 0.6:
            warns.append(f"{tid} {label} 정답 번호 편중 {dict(dist)}")
    stats_all[tid] = {"questions": len(qs), "rounds": dict(cnt), "areas": dict(Counter(q["area"] for q in qs)),
                      "summary": {"chapters": len(summ), "sections": sum(len(c["sections"]) for c in summ)},
                      "stats": stats}
    check_summary(tid, summ, errs, warns)
    return qs, summ


def check_octopus(errs, warns, seen_ids, app, sw, js_as):
    """문어 탭 — 문어CBT 2026년 1~13회 기출 복원 520문항 · 워크시트 표 73개 · SVG 도해 1개."""
    tid = OCTOPUS_TAB
    qs = json.loads((HERE / "octopus_q.json").read_text(encoding="utf-8"))
    summ = json.loads((HERE / "octopus_summary.json").read_text(encoding="utf-8"))
    data_js, _ = load_js_obj(ROOT / "data" / f"{tid}.js", r"window\.VAR_INS_DATA\." + tid + r"\s*=\s*(\{.*\})\s*;\s*$")
    summ_js, _ = load_js_obj(ROOT / "data" / f"{tid}_summary.js", r"window\.VAR_INS_SUMMARY\." + tid + r"\s*=\s*(\[.*\])\s*;\s*$")
    if data_js.get("questions") != qs:
        errs.append(f"{tid}: data/{tid}.js 문항이 tools/{tid}_q.json 과 다름")
    if summ_js != summ:
        errs.append(f"{tid}: data/{tid}_summary.js 요약이 tools/{tid}_summary.json 과 다름")
    if data_js.get("id") != tid:
        errs.append(f"{tid}: id {data_js.get('id')}")
    if data_js.get("exam") != {"items": 40, "minutes": 40, "pass": 60, "perSubject": 40, "perItem": 5,
                               "passText": "과목당 40점 이상 + 평균 60점 이상"}:
        errs.append(f"{tid}: exam 설정 오류")
    rounds = data_js.get("rounds", [])
    if [r.get("id") for r in rounds] != ["r%d" % n for n in range(1, 14)]:
        errs.append(f"{tid}: rounds id 순서 오류 {[r.get('id') for r in rounds]}")
    if [r.get("name") for r in rounds] != ["%d회" % n for n in range(1, 14)]:
        errs.append(f"{tid}: rounds 이름 오류 {[r.get('name') for r in rounds]}")
    for n, r in enumerate(rounds, 1):
        if ("https://www.sqldpass.com/blog/past-exam/computer-literacy-2-2026-%d" % n) not in (r.get("source") or ""):
            errs.append(f"{tid}: {r.get('id')} 출처 URL 누락")

    ids = [q["id"] for q in qs]
    if len(ids) != OCTOPUS_TOTAL or len(set(ids)) != OCTOPUS_TOTAL:
        errs.append(f"{tid}: 문항 수/id 고유 {len(ids)}/{len(set(ids))} != {OCTOPUS_TOTAL}")
    dup = [i for i in ids if i in seen_ids]
    if dup:
        errs.append(f"{tid}: 다른 탭과 id 중복 {dup[:3]}")
    seen_ids.update(ids)
    cnt = Counter(q["round"] for q in qs)
    if cnt != OCTOPUS_ROUNDS:
        errs.append(f"{tid}: 회차별 문항 {dict(cnt)}")
    for r in OCTOPUS_ROUNDS:
        a = Counter(q["area"] for q in qs if q["round"] == r)
        if a["컴퓨터 일반"] != 20 or a["스프레드시트 일반"] != 20:
            errs.append(f"{tid} {r} 과목 비중 {dict(a)}")

    n_tbl_q = n_tbl = n_fig_q = 0
    for q in qs:
        tag = q["id"]
        if q["area"] not in AREA_OK:
            errs.append(f"{tag} area {q['area']}")
        if q.get("type") != "choice" or len(q["opts"]) != 4:
            errs.append(f"{tag} 4지선다 아님")
        if not (isinstance(q["ans"], int) and 0 <= q["ans"] < 4):
            errs.append(f"{tag} ans 범위")
        if len(set(norm(o) for o in q["opts"])) != 4:
            errs.append(f"{tag} 보기 중복")
        if any(not o.strip() for o in q["opts"]):
            errs.append(f"{tag} 빈 보기")
        if not q["stem"].strip() or len(q["exp"].strip()) < 10:
            errs.append(f"{tag} 발문/해설 비어 있음")
        for fld in [q["stem"], q["exp"]] + q["opts"]:
            if "<span" in fld or "<table" in fld or "<svg" in fld or "<div" in fld:
                errs.append(f"{tag} 변환 안 된 HTML 태그")
                break
        ph = [int(x) for x in re.findall(r"\{\{표(\d+)\}\}", q["stem"])]
        tbls = q.get("tables", [])
        if len(ph) != len(tbls) or sorted(ph) != list(range(1, len(tbls) + 1)):
            errs.append(f"{tag} 표 자리표시자 불일치 {ph} vs {len(tbls)}")
        for t in tbls:
            w = len(t["head"])
            if not t["head"] or not t["rows"] or any(len(r) != w for r in t["rows"]):
                errs.append(f"{tag} 표 구조 오류")
        if tbls:
            n_tbl_q += 1
            n_tbl += len(tbls)
        if q.get("fig"):
            n_fig_q += 1
            if not (ROOT / q["fig"]).exists():
                errs.append(f"{tag} 그림 파일 없음 {q['fig']}")
            if ("./" + q["fig"]) not in sw:
                errs.append(f"{tag} 그림이 sw.js ASSETS 에 없음 {q['fig']}")

    stems = Counter(norm(q["stem"]) for q in qs)
    same_round_dup = []
    cross_round_dup = []
    for k, v in stems.items():
        if v > 1:
            items = [(q["id"], q["round"]) for q in qs if norm(q["stem"]) == k]
            rs = [r for _, r in items]
            if len(set(rs)) < len(rs):
                same_round_dup.append(items)
            else:
                cross_round_dup.append({"stem": k[:60], "items": items})
    for it in same_round_dup:
        errs.append(f"{tid}: 같은 회차 안 발문 중복 " + ", ".join(i for i, _ in it))

    stats = {}
    for label, sub in [("all", qs)] + [("r%d" % n, [q for q in qs if q["round"] == "r%d" % n]) for n in range(1, 14)]:
        dist = Counter(q["ans"] for q in sub)
        stats[label] = {"n": len(sub), "ans": [dist.get(i, 0) for i in range(4)]}
        if max(dist.values()) > len(sub) * 0.6:
            warns.append(f"{tid} {label} 정답 번호 편중 {dict(dist)}")

    check_summary(tid, summ, errs, warns)
    link_n = sum(len(b.get("x") or []) for c in summ for s in c["sections"] for b in s["blocks"] if b["k"] == "links")
    if link_n < 14:
        errs.append(f"{tid}: 문어CBT 원문 출처 링크 {link_n}개")

    # sw.js / index.html 등록
    for fn in (f"./data/{tid}.js", f"./data/{tid}_summary.js"):
        if fn not in sw:
            errs.append(f"sw.js ASSETS 누락 {fn}")
    for fn in ("data/octopus.js", "data/octopus_summary.js"):
        if f'<script src="{fn}"></script>' not in (ROOT / "index.html").read_text(encoding="utf-8"):
            errs.append(f"index.html script 누락 {fn}")

    # assistants.js 메타
    m = re.search(r"window\.VAR_INS_ASSISTANTS\s*=\s*(\[.*?\]);", js_as, re.S)
    assistants = json.loads(m.group(1)) if m else []
    a = next((x for x in assistants if x["id"] == tid), None)
    if not a:
        errs.append(f"assistants.js {tid} 항목 없음")
    else:
        c = a.get("counts", {})
        if a.get("name") != "문어" or a.get("initial") != "문":
            errs.append(f"assistants.js {tid} 이름/배지 오류")
        if a.get("status") != "ready" or c.get("questions") != OCTOPUS_TOTAL or c.get("explain") != OCTOPUS_TOTAL:
            errs.append(f"assistants.js {tid} status/counts 오류 {a}")
        if c.get("chapters") != len(summ) or c.get("sections") != sum(len(ch["sections"]) for ch in summ):
            errs.append(f"assistants.js {tid} chapters/sections 불일치 {c}")
        if a.get("pdfs"):
            errs.append(f"assistants.js {tid} pdfs 는 없어야 함")

    return {"questions": len(qs), "rounds": dict(cnt), "areas": dict(Counter(q["area"] for q in qs)),
            "summary": {"chapters": len(summ), "sections": sum(len(ch["sections"]) for ch in summ), "links": link_n},
            "table_questions": n_tbl_q, "tables": n_tbl, "figure_questions": n_fig_q,
            "cross_round_dup_stems": len(cross_round_dup), "stats": stats}


def main():
    errs, warns = [], []
    qs = json.loads((HERE / "comhwal2_q.json").read_text(encoding="utf-8"))
    summ = json.loads((HERE / "comhwal2_summary.json").read_text(encoding="utf-8"))
    js_pickle = (ROOT / "data" / "pickle.js").read_text(encoding="utf-8")
    js_summ = (ROOT / "data" / "pickle_summary.js").read_text(encoding="utf-8")
    js_as = (ROOT / "data" / "assistants.js").read_text(encoding="utf-8")
    app = (ROOT / "app.js").read_text(encoding="utf-8")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")

    # 1) 피클 문항 구조 (v1.0 그대로)
    ids = [q["id"] for q in qs]
    if len(ids) != len(set(ids)):
        errs.append("id 중복")
    if len(qs) != 299:
        errs.append(f"문항 수 {len(qs)} != 299")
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
    dup_stems = []
    for k, v in stems.items():
        if v > 1:
            ids_ = [(q["id"], q["round"]) for q in qs if norm(q["stem"]) == k]
            rounds_ = [r for _, r in ids_]
            if len(set(rounds_)) < len(rounds_):
                errs.append("같은 회차 안 발문 중복: " + ", ".join(i for i, _ in ids_))
            else:
                dup_stems.append({"stem": k[:60], "items": ids_})
    for r in ("r1", "r2", "r4", "r5", "r6", "r7", "r8"):
        a = Counter(q["area"] for q in qs if q["round"] == r)
        if a["컴퓨터 일반"] != 20 or a["스프레드시트 일반"] != 20:
            errs.append(f"{r} 과목 비중 {dict(a)}")
    r3 = [q for q in qs if q["round"] == "r3"]
    if any(q["area"] != "컴퓨터 일반" for q in r3):
        errs.append("r3 과목이 컴퓨터 일반이 아닌 문항")
    # 1-2) data/pickle.js == 원본 JSON, 회차 메타(3회차 r4 · 4회차 r5 · 2027 개정 r3)
    pk_data, _ = load_js_obj(ROOT / "data" / "pickle.js", r"window\.VAR_INS_DATA\.pickle\s*=\s*(\{.*\})\s*;\s*$")
    if pk_data.get("questions") != qs:
        errs.append("data/pickle.js 문항이 tools/comhwal2_q.json 과 다름")
    rmeta = [(r.get("id"), r.get("name")) for r in pk_data.get("rounds", [])]
    want_meta = [("r1", "1회차"), ("r2", "2회차"), ("r4", "3회차"), ("r5", "4회차"), ("r6", "26상시1"), ("r7", "26상시2"), ("r8", "26상시3"), ("r3", "2027 개정")]
    if rmeta != want_meta:
        errs.append(f"data/pickle.js rounds 메타 {rmeta} != {want_meta}")
    for r in pk_data.get("rounds", []):
        if r.get("id") in ("r4", "r5") and "https://www.itafterschool.kr/exam/" not in (r.get("source") or ""):
            errs.append(f"data/pickle.js {r.get('id')} 출처 표기 누락")
        if r.get("id") in ("r6", "r7", "r8") and "https://www.sinagong.co.kr/pds/003002001/past-exams/" not in (r.get("source") or ""):
            errs.append(f"data/pickle.js {r.get('id')} 출처 표기 누락")
    # 1-3) 그림 문항: 파일 존재 + 서비스워커 precache
    fig_qs = [q for q in qs if q.get("fig")]
    for q in fig_qs:
        if q["round"] not in ("r6", "r7", "r8"):
            errs.append(f"{q['id']} 기존 회차에 fig 필드")
        fp = ROOT / q["fig"]
        if not fp.exists():
            errs.append(f"{q['id']} 그림 파일 없음 {q['fig']}")
        if ('./' + q["fig"]) not in sw:
            errs.append(f"{q['id']} 그림이 sw.js ASSETS 에 없음 {q['fig']}")
    for q in qs:
        if q["round"] in ("r6", "r7", "r8") and ("아래 그림" in q["stem"] or "아래와 같" in q["stem"]) and not q.get("fig"):
            errs.append(f"{q['id']} 그림 문항인데 fig 없음")

    # 2) 정답 분포·보기 길이 편향
    stats = {}
    for label, sub in [("r1", [q for q in qs if q["round"] == "r1"]),
                       ("r2", [q for q in qs if q["round"] == "r2"]),
                       ("r3", r3),
                       ("r4", [q for q in qs if q["round"] == "r4"]),
                       ("r5", [q for q in qs if q["round"] == "r5"]),
                       ("r6", [q for q in qs if q["round"] == "r6"]),
                       ("r7", [q for q in qs if q["round"] == "r7"]),
                       ("r8", [q for q in qs if q["round"] == "r8"]),
                       ("all", qs)]:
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

    # 3) 피클 요약본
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

    # 4) 신규 5개 탭 (모모·버드·하크·뮤즈·Cue)
    tabs_stats = {}
    seen_ids = set(ids)
    tab_data = {}
    for tid in NEW_TABS:
        tab_data[tid] = check_tab(tid, errs, warns, tabs_stats, seen_ids)
        if not (ROOT / "data" / f"{tid}_summary.js").exists():
            errs.append(f"data/{tid}_summary.js 없음")

    # 4-2) 문어 탭 (2026년 1~13회 520문항 · 표·SVG 도해)
    octo_stats = check_octopus(errs, warns, seen_ids, app, sw, js_as)

    # 5) 금지 키워드
    for f in list((ROOT / "data").glob("*.js")) + [ROOT / "app.js", ROOT / "index.html", ROOT / "style.css",
                                                   ROOT / "manifest.json", ROOT / "sw.js"]:
        t = f.read_text(encoding="utf-8")
        for kw in FORBIDDEN:
            if kw in t:
                errs.append(f"금지 키워드 {kw} in {f.name}")

    # 6) 설정값
    if "'comhwal2_quiz_v1'" not in app:
        errs.append("localStorage 키 comhwal2_quiz_v1 아님")
    if "nh_risk_quiz_gemini_key_v1" not in app:
        errs.append("Gemini 공용 키 상수 없음")
    if "comhwal2-quiz-v5" not in sw:
        errs.append("sw.js CACHE 이름 v5 아님")
    if "컴활2급" not in (ROOT / "manifest.json").read_text(encoding="utf-8"):
        errs.append("manifest short_name")
    if "'v1.4'" not in app:
        errs.append("VERSION_TAG v1.4 아님")
    if '"date": "2026-12-27"' not in js_as:
        errs.append("시험 날짜 2026-12-27 아님")
    if '"pass": 60' not in js_as or '"perSubject": 40' not in js_as:
        errs.append("합격 기준 60/40 아님")

    # sw.js ASSETS 에 신규 데이터 파일 포함
    for tid in NEW_TABS:
        for fn in (f"./data/{tid}.js", f"./data/{tid}_summary.js"):
            if fn not in sw:
                errs.append(f"sw.js ASSETS 누락 {fn}")
        if f'<script src="data/{tid}.js"></script>' not in (ROOT / "index.html").read_text(encoding="utf-8"):
            errs.append(f"index.html script 누락 data/{tid}.js")
        if f'<script src="data/{tid}_summary.js"></script>' not in (ROOT / "index.html").read_text(encoding="utf-8"):
            errs.append(f"index.html script 누락 data/{tid}_summary.js")

    # 7) assistants.js 메타 (status ready · counts · pdfs) 와 PDFS(app.js) 일치
    m = re.search(r"window\.VAR_INS_ASSISTANTS\s*=\s*(\[.*?\]);", js_as, re.S)
    assistants = json.loads(m.group(1)) if m else []
    amap = {a["id"]: a for a in assistants}
    if [a["id"] for a in assistants] != ["pickle", "momo", "click", "bird", "hack", "cue", "muse", "octopus"]:
        errs.append("assistants.js 탭 순서 오류")
    pdfs_all = {}
    for pm in re.finditer(r"\{ href: '([^']+)', file: '([^']+)', title: '([^']+)', sub: '([^']*)', pages: (\d+), size: '([^']+)' \}", app):
        pdfs_all.setdefault(pm.group(1).split("/")[1], []).append(pm.group(1))
    for tid in NEW_TABS:
        a = amap.get(tid, {})
        if a.get("status") != "ready":
            errs.append(f"assistants.js {tid} status ready 아님")
        c = a.get("counts", {})
        st = tabs_stats.get(tid, {})
        if c.get("questions") != 80 or c.get("explain") != 80:
            errs.append(f"assistants.js {tid} questions/explain 카운트 {c}")
        if c.get("chapters") != st.get("summary", {}).get("chapters") or c.get("sections") != st.get("summary", {}).get("sections"):
            errs.append(f"assistants.js {tid} chapters/sections 카운트 불일치 {c} vs {st.get('summary')}")
        if a.get("pdfs") != pdfs_all.get(tid):
            errs.append(f"assistants.js {tid} pdfs 가 app.js PDFS 와 불일치 {a.get('pdfs')} vs {pdfs_all.get(tid)}")

    # 8) PDFS 파일 존재 + 페이지 수 일치
    for m in re.finditer(r"href: '([^']+)', file: '([^']+)', title: '[^']+', sub: '[^']*', pages: (\d+), size: '(\\d+) KB'", app):
        href = ROOT / m.group(1)
        if not href.exists():
            errs.append(f"PDF 없음 {m.group(1)}")
            continue
        kb = round(href.stat().st_size / 1024)
        if kb != int(m.group(4)):
            errs.append(f"{m.group(1)} size '{m.group(4)} KB' != 실제 {kb} KB")
        try:
            import pymupdf
            doc = pymupdf.open(str(href))
            if doc.page_count != int(m.group(3)):
                errs.append(f"{m.group(1)} pages {m.group(3)} != 실제 {doc.page_count}")
            doc.close()
        except ImportError:
            pass
    if '\"ch-99\"' not in js_pickle or '\"ch-1\"' not in js_pickle or '\"ch-299\"' not in js_pickle:
        errs.append("data/pickle.js 문항 누락")
    if '\"ch10\"' not in js_summ or '\"nums\"' not in js_summ:
        errs.append("data/pickle_summary.js 장 누락")

    out = {"questions": len(qs), "rounds": dict(cnt), "summary": {"chapters": len(summ), "sections": nsec, "kinds": dict(kinds)},
           "figures": len(fig_qs), "duplicate_stems": dup_stems, "stats": stats, "tabs": tabs_stats, "octopus": octo_stats,
           "errors": errs, "warnings": warns}
    (HERE / "check_data_report.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("RESULT:", "PASS" if not errs else "FAIL")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
