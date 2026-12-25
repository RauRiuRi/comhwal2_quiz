#!/usr/bin/env python3
"""컴활 2급 필기 문어(octopus) 탭 데이터 빌드 — 문어CBT 2026년 1~13회 기출 복원 520문항.

원본 HTML: downloads/study/comhwal2_quiz_source_octopus/computer-literacy-2-2026-{1..13}.html
           (https://www.sqldpass.com/blog/past-exam/computer-literacy-2-2026-N)
산출: tools/octopus_q.json, tools/octopus_summary.json
      data/octopus.js, data/octopus_summary.js
      figs/octopus/*.svg (문항 안의 SVG 도해 — <img> 태그는 없었음)
사용: python3 tools/build_octopus.py [--src <html 폴더>]
"""
import argparse
import json
import pathlib
import re
import sys
from collections import Counter

from lxml import html as LH

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT.parent / "comhwal2_quiz_source_octopus"
FIGS = ROOT / "figs" / "octopus"
SITE = "https://www.sqldpass.com/blog/past-exam/computer-literacy-2-2026-{}"
LIST_URL = "https://www.sqldpass.com/past-exams?cert=COMPUTER_LITERACY_2"
N_ROUNDS = 13
PER_ROUND = 40

EXAM = {
    "items": 40,
    "minutes": 40,
    "pass": 60,
    "perSubject": 40,
    "perItem": 5,
    "passText": "과목당 40점 이상 + 평균 60점 이상",
}


def clean_ws(s):
    return re.sub(r"\s+", " ", s or "").strip()


def inline_html(el, state):
    """문항-md 안의 인라인 요소를 앱 rich() 형식으로 변환한다(원문 텍스트는 이스케이프하지 않는다)."""
    out = []
    if el.text:
        out.append(el.text)
    for ch in el:
        tag = ch.tag.lower() if isinstance(ch.tag, str) else ""
        if tag in ("strong", "b"):
            out.append("<b>" + inline_html(ch, state) + "</b>")
        elif tag in ("u", "ins"):
            out.append("<u>" + inline_html(ch, state) + "</u>")
        elif tag == "br":
            out.append("<br>")
        elif tag in ("script", "style"):
            pass
        else:
            # a, span, em, i, sup, sub, p, h4 ... → 안쪽 글자만 남긴다
            out.append(inline_html(ch, state))
        if ch.tail:
            out.append(ch.tail)
    return "".join(out)


def read_table(tbl):
    head = [clean_ws(th.text_content()) for th in tbl.xpath("./thead/tr/th")]
    rows = []
    for tr in tbl.xpath("./tbody/tr"):
        cells = [clean_ws(td.text_content()) for td in tr]
        if len(cells) != len(head):
            raise ValueError("표 열 수 불일치: %r" % (cells,))
        rows.append(cells)
    if not head or not rows:
        raise ValueError("빈 표")
    return {"head": head, "rows": rows}


def save_svg(svg, qid):
    """문항 안 SVG 도해를 figs/octopus/{qid}.svg 로 저장한다."""
    from lxml import etree
    s = etree.tostring(svg, encoding="unicode", method="xml")
    # XML 파싱 중 소문자화된 viewbox 를 원래 이름 viewBox 로 되돌린다.
    s = s.replace('viewbox="', 'viewBox="', 1)
    if "xmlns=" not in s.split(">", 1)[0]:
        s = s.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    # 안전 점검: 스크립트·외부 참조·이미지·foreignObject 금지
    low = s.lower()
    for bad in ("<script", "javascript:", "onload=", "onerror=", "<foreignobject", "<image", "href="):
        if bad in low:
            raise ValueError("%s: 안전하지 않은 SVG 내용 %s" % (qid, bad))
    FIGS.mkdir(parents=True, exist_ok=True)
    (FIGS / (qid + ".svg")).write_text(s, encoding="utf-8")
    return "figs/octopus/" + qid + ".svg"


def container_to_html(container, state):
    """question-md 컨테이너(여러 p·표·그림)를 문단 `<br>` 구분 문자열로 변환한다.
    표는 {{표N}} 자리표시자로 두고 state['tables'] 에 structured 표를 모은다."""
    blocks = []  # (kind, html)  kind: 'text' | 'tbl'

    def add_text(t):
        t = clean_ws(t)
        if t:
            blocks.append(("text", t))

    if container.text:
        add_text(container.text)

    for ch in container:
        tag = ch.tag.lower() if isinstance(ch.tag, str) else ""
        if tag == "table":
            state["tables"].append(read_table(ch))
            blocks.append(("tbl", "{{표%d}}" % len(state["tables"])))
        elif tag == "svg":
            state["svg"].append(ch)
        elif tag == "div":
            svgs = ch.xpath(".//svg")
            tbls = ch.xpath(".//table")
            if svgs and not tbls:
                state["svg"].append(svgs[0])
            elif tbls:
                for sub in ch:
                    stag = sub.tag.lower() if isinstance(sub.tag, str) else ""
                    if stag == "table":
                        state["tables"].append(read_table(sub))
                        blocks.append(("tbl", "{{표%d}}" % len(state["tables"])))
                    else:
                        h = clean_ws(inline_html(sub, state))
                        if h:
                            blocks.append(("text", h))
                if (ch.text or "").strip():
                    add_text(ch.text)
            else:
                h = clean_ws(ch.text_content())
                if h:
                    blocks.append(("text", h))
        elif tag in ("script", "style"):
            pass
        else:
            h = inline_html(ch, state)
            h = re.sub(r"(<br>\s*)+", "<br>", h)
            h = re.sub(r"^\s*<br>\s*|\s*<br>\s*$", "", h).strip()
            h = clean_ws(h)
            if h:
                blocks.append(("text", h))
        if ch.tail:
            add_text(ch.tail)

    # 문단·표 자리표시자 모두 <br> 로 잇는다. 앱 rich() 가 <br> 만 줄바꿈으로 허용한다.
    return "<br>".join(val for _, val in blocks)


def parse_round(n, src_dir):
    path = src_dir / ("computer-literacy-2-2026-%d.html" % n)
    doc = LH.parse(str(path)).getroot()
    ol = doc.xpath('//ol[contains(@class,"mt-6")]')
    if not ol:
        raise ValueError("%s: 문제 목록(<ol>)을 찾지 못함" % path.name)
    lis = ol[0].xpath('./li[contains(@class,"rounded-2xl")]')
    if len(lis) != PER_ROUND:
        raise ValueError("%s: 문항 수 %d != %d" % (path.name, len(lis), PER_ROUND))
    title = clean_ws(doc.xpath("//h1")[0].text_content())
    qs = []
    for idx, li in enumerate(lis, 1):
        qid = "oc-%d" % ((n - 1) * PER_ROUND + idx)
        top = clean_ws(li.xpath("./div[1]/p[1]")[0].text_content())
        m = re.search(r"(\d+)", top)
        if not m or int(m.group(1)) != idx:
            raise ValueError("%s 문항번호 불일치 %r" % (qid, top))
        qtype = clean_ws(li.xpath("./div[1]/span[1]")[0].text_content())
        if qtype != "4지선다":
            raise ValueError("%s 유형 %r" % (qid, qtype))

        state = {"tables": [], "svg": []}
        stem_div = li.xpath('./div[@class="mt-3"]/div[contains(@class,"question-md")]')[0]
        stem = container_to_html(stem_div, state)
        fig = None
        if state["svg"]:
            if len(state["svg"]) != 1:
                raise ValueError("%s SVG %d개" % (qid, len(state["svg"])))
            fig = save_svg(state["svg"][0], qid)

        # 보기 4개
        opt_lis = li.xpath('./ul[contains(@class,"mt-4")]/li')
        if len(opt_lis) != 4:
            raise ValueError("%s 보기 %d개" % (qid, len(opt_lis)))
        opts = []
        for oli in opt_lis:
            od = oli.xpath('.//div[contains(@class,"mcq-option")]')[0]
            ost = {"tables": [], "svg": []}
            o = container_to_html(od, ost)
            if ost["tables"] or ost["svg"]:
                raise ValueError("%s 보기 안에 표/그림" % qid)
            opts.append(o.strip())
        if any(not o for o in opts):
            raise ValueError("%s 빈 보기" % qid)

        # 정답 (details 안 '정답' 라벨 다음 p: "N번")
        det = li.xpath("./details")[0]
        label = det.xpath('.//p[normalize-space(text())="정답"]')[0]
        ans_txt = clean_ws(label.getnext().text_content())
        am = re.match(r"^([1-4])번$", ans_txt)
        if not am:
            raise ValueError("%s 정답 형식 %r" % (qid, ans_txt))
        ans = int(am.group(1)) - 1

        # 해설 ('해설' 라벨 다음 div 안 question-md)
        hlabel = det.xpath('.//p[normalize-space(text())="해설"]')[0]
        hbox = hlabel.getnext()
        hdiv = hbox.xpath('.//div[contains(@class,"question-md")]')
        if not hdiv:
            raise ValueError("%s 해설 없음" % qid)
        hstate = {"tables": [], "svg": []}
        exp = container_to_html(hdiv[0], hstate)
        if hstate["tables"] or hstate["svg"]:
            raise ValueError("%s 해설 안에 표/그림" % qid)
        if not exp.strip():
            raise ValueError("%s 해설 빈 문자열" % qid)

        q = {
            "id": qid,
            "round": "r%d" % n,
            "area": "컴퓨터 일반" if idx <= 20 else "스프레드시트 일반",
            "type": "choice",
            "stem": stem,
            "opts": opts,
            "ans": ans,
            "exp": exp,
        }
        if state["tables"]:
            q["tables"] = state["tables"]
        if fig:
            q["fig"] = fig
        qs.append(q)
    return title, qs


def build_summary():
    rows = [
        ["1과목 컴퓨터 일반", "컴퓨터 구조·운영체제·Windows 10/11·네트워크·인터넷·보안·멀티미디어·프로그래밍 언어", "20문항", "50점"],
        ["2과목 스프레드시트 일반", "엑셀 화면·워크시트·셀 서식·수식과 함수·고급 필터·피벗 테이블·매크로·차트", "20문항", "50점"],
    ]
    links = [{"t": "2026년 %d회 문제와 해설 40문항" % n, "u": SITE.format(n)} for n in range(1, N_ROUNDS + 1)]
    links.append({"t": "문어CBT 컴활 2급 필기 기출 복원 전체 목록", "u": LIST_URL})
    return [
        {
            "id": "nums",
            "title": "문어 기출 한눈에",
            "sub": "2026년 1~13회 · 520문항",
            "defaultOpen": True,
            "sections": [
                {
                    "t": "출제 영역 안내",
                    "blocks": [
                        {"k": "table", "head": ["과목", "출제 영역", "회차당 문항", "배점"], "rows": rows},
                        {"k": "ul", "x": [
                            "2026년 1회~13회 기출 복원 — 회차마다 40문항(1과목 1~20번 · 2과목 21~40번), 모두 520문항",
                            "문제집에서 회차를 고를 수 있고, 실전 모의고사는 40분 타이머로 과목당 20문항씩 고르게 출제돼요",
                            "워크시트 표와 도해가 있는 문항은 발문에 표·그림을 그대로 표시해요",
                        ]},
                        {"k": "tip", "label": "학습 팁",
                         "x": "최근 회차부터 거꾸로 풀고, 틀린 문항은 오답노트에 모아 다시 풀어 보세요. 실제 기출 복원이라 시험 직전 실전 감각 잡기에 좋아요."},
                    ],
                },
                {
                    "t": "문어 탭 사용법",
                    "blocks": [
                        {"k": "p", "x": "문제집에서 회차를 고르고 즉시 채점 또는 실전 모의고사로 풀어요. 해설집에서 520문항 전체의 정답과 해설을 한 번에 펼쳐 볼 수 있어요."},
                        {"k": "ul", "x": [
                            "표가 있는 2과목 문항은 표를 옆으로 밀어 전체 열을 볼 수 있어요",
                            "문어 탭은 별도 요약 PDF 없이 원문 출처 카드로 안내를 대신해요",
                        ]},
                    ],
                },
                {
                    "t": "문어CBT 원문 출처",
                    "blocks": [
                        {"k": "p", "x": "문제·정답·해설 원문은 문어CBT(sqldpass.com)의 2026년 컴퓨터활용능력 2급 필기 기출 복원 글입니다. 회차별 원문 링크는 새 창에서 열려요."},
                        {"k": "links", "x": links},
                    ],
                },
            ],
        }
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SRC))
    args = ap.parse_args()
    src = pathlib.Path(args.src)
    if not src.exists():
        print("원본 HTML 폴더가 없어요:", src, file=sys.stderr)
        return 1

    all_q = []
    rounds = []
    for n in range(1, N_ROUNDS + 1):
        title, qs = parse_round(n, src)
        all_q.extend(qs)
        rounds.append({
            "id": "r%d" % n,
            "name": "%d회" % n,
            "sub": "2026년 기출 복원 · 40문항",
            "source": "문어CBT · " + SITE.format(n),
        })
        print("round", n, len(qs), title)

    ids = [q["id"] for q in all_q]
    assert len(ids) == len(set(ids)) == N_ROUNDS * PER_ROUND, "id 중복/개수 오류"
    for q in all_q:
        assert q["area"] in ("컴퓨터 일반", "스프레드시트 일반")
        assert q["type"] == "choice" and len(q["opts"]) == 4 and 0 <= q["ans"] < 4
        assert q["opts"] == [o.strip() for o in q["opts"]]
        assert q["stem"].strip() and len(q["exp"].strip()) >= 5
        if q.get("fig"):
            assert (ROOT / q["fig"]).exists(), q["fig"]
        for t in q.get("tables", []):
            assert len(t["head"]) == len(t["rows"][0]) and all(len(r) == len(t["head"]) for r in t["rows"])

    # 원본 확인용 백업 JSON (data/*.js 와 같은 내용)
    (HERE / "octopus_q.json").write_text(json.dumps(all_q, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    summ = build_summary()
    (HERE / "octopus_summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    payload = {"id": "octopus", "exam": EXAM, "rounds": rounds, "questions": all_q}
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    (ROOT / "data" / "octopus.js").write_text(
        "/* 컴활 2급 필기 문어 탭 520문항 — 문어CBT 2026년 1~13회 기출 복원 (회차당 40문항, tools/build_octopus.py) */\n"
        "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
        "window.VAR_INS_DATA.octopus = " + body + ";\n",
        encoding="utf-8",
    )
    (ROOT / "data" / "octopus_summary.js").write_text(
        "/* 컴활 2급 필기 문어 탭 안내 — 출제 영역 + 문어CBT 원문 출처 링크 (tools/build_octopus.py)\n"
        "   블록 타입: p(문단) · ul(목록) · table(표) · tip(초록 콜아웃) · links(출처 링크 카드) */\n"
        "window.VAR_INS_SUMMARY = window.VAR_INS_SUMMARY || {};\n"
        "window.VAR_INS_SUMMARY.octopus = " + json.dumps(summ, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )

    c = Counter(q["round"] for q in all_q)
    a = Counter(q["area"] for q in all_q)
    ntab = sum(1 for q in all_q if q.get("tables"))
    nsvg = sum(1 for q in all_q if q.get("fig"))
    print("wrote data/octopus.js", len(all_q), "questions", dict(c), dict(a))
    print("tables:", ntab, "questions /", sum(len(q["tables"]) for q in all_q if q.get("tables")), "tables; figs:", nsvg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
