#!/usr/bin/env python3
"""컴활 2급 필기 8탭(피클·모모·클릭·버드·하크·Cue·뮤즈·문어) 통합 검증 — 로컬 HTTP 서버 + Playwright(390×844 · 360 · 다크).

검증: 8탭 · 피클 요약 11장 · 문제집(1·2·3·4회차/26상시1·2·3/2027 개정/전체) · 2026 상시 그림 문항 · 즉시 채점(정답·오답·AI 변형 버튼·오답 재출제)
      · 실전 모의고사 40분 타이머·과목별 성적·과락 · 해설집 · PDF 다운로드(HTTP 200·실제 다운로드)
      · 빈 탭(클릭) · 새 5개 탭(모모·버드·하크·뮤즈·Cue) · 문어 탭(문어CBT 2026 1~13회 520문항·워크시트 표·SVG 도해)
      · 360px 가로 넘침 없음 · 다크모드 · 콘솔 오류 0 · 404 0
스크린샷: downloads/study/comhwal2_quiz_screens/
사용: python3 tools/test_ui.py
"""
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCREENS = ROOT.parent / "comhwal2_quiz_screens"
FAIL = []
KEY = "AIzaSyTESTKEY_for_local_test_1234567890"
CALLS = {"n": 0}
LS = "comhwal2_quiz_v1"
TAB_IDS = ["pickle", "momo", "click", "bird", "hack", "cue", "muse", "octopus"]
TAB_NAMES = ["피클", "모모", "클릭", "버드", "하크", "Cue", "뮤즈", "문어"]
TAB_AV = ["피", "모", "클", "버", "하", "C", "뮤", "문"]


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name + ((" — " + str(extra)) if extra else ""))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def start_server(port):
    p = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                         cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/index.html" % port, timeout=0.5)
            return p
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


def no_overflow(page):
    return page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


def shot(page, name):
    SCREENS.mkdir(parents=True, exist_ok=True)
    path = SCREENS / name
    page.screenshot(path=str(path))
    print("  saved", path)


def select_tab(page, aid):
    loc = page.locator("#tabs .tab[data-aid=%s]" % aid)
    loc.scroll_into_view_if_needed()
    loc.click()
    page.wait_for_timeout(220)


def select_sub(page, sub):
    page.locator("[data-act=sub][data-sub=%s]" % sub).click()
    page.wait_for_timeout(220)


def sess(page, aid="pickle"):
    return page.evaluate("""(aid) => {
        const raw = localStorage.getItem('comhwal2_quiz_v1');
        if (!raw) return null;
        const s = JSON.parse(raw);
        const p = s.per && s.per[aid];
        if (!p || !p.session) return null;
        const st = p.session;
        return { i: st.i, n: st.questions.length, q: st.questions[st.i], mode: st.mode,
                 ids: st.questions.map(q => q.id), title: st.title,
                 answers: Object.keys(st.answers || {}).length,
                 areas: st.questions.map(q => q.area) };
    }""", aid)


def state(page):
    return page.evaluate("""() => JSON.parse(localStorage.getItem('comhwal2_quiz_v1'))""")


def chips(page, act):
    loc = page.locator("[data-act=%s]" % act)
    return [loc.nth(i).inner_text().replace("\n", " ").strip() for i in range(loc.count())]


def gemini_mock(route):
    CALLS["n"] += 1
    n = CALLS["n"]
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
        "type": "choice",
        "stem": "컴활 AI 변형 %d — Windows 11 설정 앱에서 프린터와 마우스를 관리하는 범주는?" % n,
        "options": ["Bluetooth 및 장치", "개인 정보 및 보안", "Windows 업데이트", "시간 및 언어"],
        "answer": 0,
        "explain": "컴활 모의 해설 %d — 프린터·스캐너·마우스 설정은 Bluetooth 및 장치 범주에서 관리합니다." % n,
    }, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def answer_all(page, correct_fn, submit_last=True, aid="pickle"):
    """모의고사 40문항 풀이. correct_fn(i) -> True면 정답, False면 오답 선택."""
    for i in range(40):
        a = page.evaluate("""(aid) => {
            const s = JSON.parse(localStorage.getItem('comhwal2_quiz_v1'));
            const st = s.per[aid].session;
            return { ans: st.questions[st.i].ans, n: st.questions.length };
        }""", aid)
        pick = a["ans"] if correct_fn(i) else (a["ans"] + 1) % 4
        page.locator(".opt").nth(pick).click()
        page.wait_for_timeout(12)
        if i < a["n"] - 1:
            page.locator("[data-act=next]").click()
            page.wait_for_timeout(12)
        else:
            page.locator("[data-act=submit]").click()
    page.wait_for_selector(".score-ring", timeout=10000)
    page.wait_for_timeout(250)


def main():
    port = free_port()
    srv = start_server(port)
    base = "http://127.0.0.1:%d/index.html" % port
    bad_http = []
    errors = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, locale="ko-KR", accept_downloads=True)
            page = ctx.new_page()
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.on("dialog", lambda d: d.accept())
            page.on("response", lambda r: bad_http.append((r.status, r.url)) if r.status >= 400 and r.url.startswith("http://127.0.0.1") else None)
            page.route("**/generativelanguage.googleapis.com/**", gemini_mock)

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            page.evaluate("() => localStorage.clear()")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")

            print("[0] 초기 로드 · 8탭 · 시험 정보")
            tabs = page.evaluate("""() => Array.from(document.querySelectorAll('#tabs .tab')).map(b => {
                const av = b.querySelector('.av');
                const avt = av ? av.textContent.trim() : '';
                const all = b.innerText.replace(/\\s+/g, ' ').trim();
                return { aid: b.getAttribute('data-aid'), name: all.replace(avt, '').trim(), av: avt };
            })""")
            check("탭 id 순서 피클·모모·클릭·버드·하크·Cue·뮤즈·문어", [t["aid"] for t in tabs] == TAB_IDS, tabs)
            check("탭 이름", [t["name"] for t in tabs] == TAB_NAMES, [t["name"] for t in tabs])
            check("초성 배지", [t["av"] for t in tabs] == TAB_AV, [t["av"] for t in tabs])
            tc = page.evaluate("""() => Array.from(document.querySelectorAll('#tabs .tab')).map(b => getComputedStyle(b).getPropertyValue('--a1').trim())""")
            check("문어 탭 인디고 포인트(#4338CA) · 기존 탭과 구분", tc[-1].upper() == "#4338CA" and len(set(tc)) == 8, tc)
            check("버전 태그 v1.4", "v1.4" in page.locator(".foot").last.inner_text(), page.locator(".foot").last.inner_text()[-30:])
            counts = page.evaluate("""() => { const D = window.VAR_INS_DATA;
                return [D.pickle.questions.length, D.momo.questions.length, D.click.questions.length,
                        D.bird.questions.length, D.hack.questions.length, D.cue.questions.length, D.muse.questions.length,
                        D.octopus.questions.length]; }""")
            check("문항 수 피클 299 · 모모 80 · 클릭 0 · 버드 80 · 하크 80 · Cue 80 · 뮤즈 80 · 문어 520 (합 1,219)",
                  counts == [299, 80, 0, 80, 80, 80, 80, 520], counts)
            ex = page.evaluate("() => window.VAR_INS_EXAM")
            check("시험 정보 — 컴활 2급 필기 · 2026-12-27 · 40문항/40분 · 60/과목40",
                  ex["name"] == "컴퓨터활용능력 2급 필기" and ex["date"] == "2026-12-27" and ex["items"] == 40
                  and ex["minutes"] == 40 and ex["pass"] == 60 and ex["perSubject"] == 40, ex)
            hdr = page.locator(".hdr-t h1").inner_text()
            sub = page.locator(".hdr-t p").inner_text()
            check("헤더 제목 '컴퓨터활용능력 2급 필기'", hdr == "컴퓨터활용능력 2급 필기", hdr)
            check("헤더 부제 299문항 · 12월 27일 시험 · 평균 60점 합격",
                  sub == "299문항 · 12월 27일 시험 · 평균 60점 합격", sub)
            check("헤더 D-day 배지 '12.27 시험'", "12.27 시험" in page.locator(".dday").inner_text(), page.locator(".dday").inner_text())
            check("초기 콘솔·페이지 오류 0건", not errors, errors[:3])

            print("\n[1] 서비스워커 — comhwal2-quiz-v5 · PDF 미포함")
            sw = page.evaluate("""async () => {
                if (!('serviceWorker' in navigator)) return null;
                try { await navigator.serviceWorker.ready; } catch (e) {}
                const names = await caches.keys();
                let urls = [];
                for (const n of names) { const c = await caches.open(n); urls = urls.concat((await c.keys()).map(r => r.url)); }
                return { names, urls };
            }""")
            check("캐시 comhwal2-quiz-v5", sw is not None and any("comhwal2-quiz-v5" in n for n in sw["names"]), sw and sw["names"])
            check("구 캐시 v4 정리됨", sw is not None and not any("comhwal2-quiz-v4" in n for n in sw["names"]), sw and sw["names"])
            check("data/pickle.js · pickle_summary.js precache", sw is not None and any(u.endswith("/data/pickle.js") for u in sw["urls"])
                  and any(u.endswith("/data/pickle_summary.js") for u in sw["urls"]))
            new_pre = ["momo.js", "momo_summary.js", "bird.js", "bird_summary.js", "hack.js", "hack_summary.js",
                       "cue.js", "cue_summary.js", "muse.js", "muse_summary.js"]
            missing_pre = [f for f in new_pre if not (sw is not None and any(u.endswith("/data/" + f) for u in sw["urls"]))]
            check("모모·버드·하크·뮤즈·Cue 데이터 10개 파일 precache", sw is not None and not missing_pre, missing_pre)
            check("캐시에 /pdfs/ 없음", sw is not None and not any("/pdfs/" in u for u in sw["urls"]))
            fig_pre = ["ch-202.jpg","ch-211.jpg","ch-214.jpg","ch-216.jpg","ch-241.jpg","ch-242.jpg","ch-245.jpg","ch-250.jpg","ch-252.jpg","ch-254.jpg","ch-281.jpg","ch-285.jpg","ch-286.jpg","ch-289.jpg","ch-291.jpg","ch-293.jpg","ch-294.jpg","ch-296.jpg","ch-298.jpg"]
            missing_fig = [f for f in fig_pre if not (sw is not None and any(u.endswith("/figs/pickle/" + f) for u in sw["urls"]))]
            check("2026 그림 19개 precache", sw is not None and not missing_fig, missing_fig)
            octo_pre = ["data/octopus.js", "data/octopus_summary.js", "figs/octopus/oc-31.svg"]
            missing_octo = [f for f in octo_pre if not (sw is not None and any(u.endswith("/" + f) for u in sw["urls"]))]
            check("문어 탭 데이터 2개 · SVG 도해 1개 precache", sw is not None and not missing_octo, missing_octo)

            print("\n[2] 피클 요약본 — 11장 40섹션")
            check("기본 하위 탭 = 요약본", page.locator(".hero h2").inner_text() == "피클 요약본", page.locator(".hero h2").inner_text())
            check("히어로 '11개 장 · 40개 핵심 카드'", "11개 장 · 40개 핵심 카드" in page.locator(".hero p").inner_text(),
                  page.locator(".hero p").inner_text())
            check("장 카드 11개", page.locator(".chap").count() == 11, page.locator(".chap").count())
            ctitles = page.evaluate("() => Array.from(document.querySelectorAll('.chap .ct b')).map(b => b.textContent.trim())")
            check("첫 장 ★ 시험 한눈에", page.locator(".chap .cn").first.inner_text().strip() == "★" and ctitles[0] == "시험 한눈에", ctitles[:2])
            check("컴퓨터 일반 ①~④ · 스프레드시트 일반 ①~③ 구분",
                  sum(1 for t in ctitles if t.startswith("컴퓨터 일반")) == 4
                  and sum(1 for t in ctitles if t.startswith("스프레드시트 일반")) == 3
                  and any("실기 필수 엑셀 함수" in t for t in ctitles)
                  and any("2027 개정 출제기준" in t for t in ctitles), ctitles)
            check("390×844 요약본 가로 넘침 없음", no_overflow(page))
            shot(page, "01_home_summary.png")
            page.locator(".chap .chh").first.click()
            page.wait_for_timeout(220)
            body = page.locator(".chap").first.inner_text()
            check("첫 장 펼침 — 2026년 vs 2027년 대조표 · 적용 시점",
                  "2026년 시험과 2027년 시험" in body and "적용 시점" in body and "Windows 10" in body and "Windows 11" in body)
            check("요약 표 렌더 (첫 장 표 3개)", page.locator(".chap").first.locator(".tbl table").count() == 3,
                  page.locator(".chap").first.locator(".tbl table").count())
            page.evaluate("""() => {
                const el = Array.from(document.querySelectorAll('.sect h4')).find(h => h.textContent.includes('2026년 시험과 2027년 시험'));
                if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 120);
            }""")
            page.wait_for_timeout(200)
            shot(page, "02_summary_2026_vs_2027.png")
            # AI 윤리 장 펼쳐 trap/tip 렌더 확인
            ch10 = page.locator(".chap").nth(10)
            ch10.locator(".chh").click()
            page.wait_for_timeout(200)
            check("2027 개정 장 — AI 윤리·Windows 11 섹션 8개 · tip/trap 렌더",
                  ch10.locator(".sect").count() == 8 and ch10.locator(".callout").count() >= 5,
                  (ch10.locator(".sect").count(), ch10.locator(".callout").count()))
            ch10.locator(".chh").click()
            page.evaluate("() => window.scrollTo(0,0)")

            print("\n[3] 문제집 설정 — 1회차·2회차·3회차·4회차·26상시1·2·3·2027 개정·전체")
            select_sub(page, "questions")
            check("제목 '피클 문제집'", "피클 문제집" in page.locator(".setup h3").inner_text(), page.locator(".setup h3").inner_text())
            rc = chips(page, "round")
            check("세트 칩 9개 — 1·2·3·4회차 40 · 26상시1·2·3 40 · 2027 개정 19 · 전체 299",
                  len(rc) == 9 and rc[0] == "1회차 40문항" and rc[1] == "2회차 40문항" and rc[2] == "3회차 40문항"
                  and rc[3] == "4회차 40문항" and rc[4] == "26상시1 40문항" and rc[5] == "26상시2 40문항"
                  and rc[6] == "26상시3 40문항" and rc[7] == "2027 개정 19문항" and rc[8] == "전체 299문항", rc)
            check("기본 선택 1회차", "on" in (page.locator("[data-act=round][data-val=r1]").get_attribute("class") or ""))
            check("기본 시작 버튼 40문항 풀기", "40문항 풀기" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            ac = chips(page, "area")
            check("파트 칩 — 전체 40 · 컴퓨터 일반 20 · 스프레드시트 일반 20",
                  len(ac) == 3 and ac[0].startswith("전체") and "40문항" in ac[0] and ac[1] == "컴퓨터 일반 20문항" and ac[2] == "스프레드시트 일반 20문항", ac)
            modes = page.locator(".modes").inner_text()
            check("풀이 모드 — 즉시 채점 / 실전 모의고사 40분 · 제출 후 채점", "즉시 채점" in modes and "40분 · 제출 후 채점" in modes, modes)
            check("390×844 문제집 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "03_quiz_setup.png")
            page.locator("[data-act=round][data-val=r2]").click()
            page.wait_for_timeout(150)
            ac2 = chips(page, "area")
            check("2회차 파트 칩 컴퓨터 일반 20 · 스프레드시트 일반 20", ac2[1] == "컴퓨터 일반 20문항" and ac2[2] == "스프레드시트 일반 20문항", ac2)
            page.locator("[data-act=round][data-val=r4]").click()
            page.wait_for_timeout(150)
            ac4 = chips(page, "area")
            check("3회차 칩 → 40문항 풀기 · 파트 컴퓨터 일반 20 · 스프레드시트 일반 20",
                  "40문항 풀기" in page.locator("[data-act=start]").inner_text() and ac4[1] == "컴퓨터 일반 20문항"
                  and ac4[2] == "스프레드시트 일반 20문항" and "2025 상시 5회" in page.locator(".setup .lb").first.inner_text(),
                  (page.locator("[data-act=start]").inner_text(), ac4, page.locator(".setup .lb").first.inner_text()))
            page.locator("[data-act=round][data-val=r5]").click()
            page.wait_for_timeout(150)
            ac5 = chips(page, "area")
            check("4회차 칩 → 40문항 풀기 · 파트 컴퓨터 일반 20 · 스프레드시트 일반 20 · 2025 상시 2회",
                  "40문항 풀기" in page.locator("[data-act=start]").inner_text() and ac5[1] == "컴퓨터 일반 20문항"
                  and ac5[2] == "스프레드시트 일반 20문항" and "2025 상시 2회" in page.locator(".setup .lb").first.inner_text(),
                  (page.locator("[data-act=start]").inner_text(), ac5, page.locator(".setup .lb").first.inner_text()))
            page.locator("[data-act=round][data-val=r6]").click()
            page.wait_for_timeout(150)
            ac6 = chips(page, "area")
            check("26상시1 칩 → 40문항 풀기 · 파트 컴퓨터 일반 20 · 스프레드시트 일반 20 · 2026 상시 1회",
                  "40문항 풀기" in page.locator("[data-act=start]").inner_text() and ac6[1] == "컴퓨터 일반 20문항"
                  and ac6[2] == "스프레드시트 일반 20문항" and "2026 상시 1회" in page.locator(".setup .lb").first.inner_text(),
                  (page.locator("[data-act=start]").inner_text(), ac6, page.locator(".setup .lb").first.inner_text()))
            page.locator("[data-act=round][data-val=r7]").click()
            page.wait_for_timeout(150)
            check("26상시2 칩 → 40문항 풀기 · 2026 상시 2회",
                  "40문항 풀기" in page.locator("[data-act=start]").inner_text()
                  and "2026 상시 2회" in page.locator(".setup .lb").first.inner_text(),
                  page.locator(".setup .lb").first.inner_text())
            page.locator("[data-act=round][data-val=r8]").click()
            page.wait_for_timeout(150)
            check("26상시3 칩 → 40문항 풀기 · 2026 상시 3회",
                  "40문항 풀기" in page.locator("[data-act=start]").inner_text()
                  and "2026 상시 3회" in page.locator(".setup .lb").first.inner_text(),
                  page.locator(".setup .lb").first.inner_text())
            check("390×844 회차 9칩 목록 넘침 없음", no_overflow(page))
            shot(page, "v13_round_list.png")
            shot(page, "18_round_list.png")
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(150)
            ac3 = chips(page, "area")
            check("전체 파트 칩 — 전체 299 · 컴퓨터 일반 159 · 스프레드시트 일반 140",
                  "299문항" in ac3[0] and ac3[1] == "컴퓨터 일반 159문항" and ac3[2] == "스프레드시트 일반 140문항" and "299문항 풀기" in page.locator("[data-act=start]").inner_text(), ac3)
            page.locator("[data-act=round][data-val=r3]").click()
            page.wait_for_timeout(150)
            check("2027 개정 칩 → 19문항 풀기 · 파트 컴퓨터 일반 19",
                  "19문항 풀기" in page.locator("[data-act=start]").inner_text() and chips(page, "area")[1] == "컴퓨터 일반 19문항",
                  (page.locator("[data-act=start]").inner_text(), chips(page, "area")))
            page.locator("[data-act=round][data-val=r4]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st3 = sess(page)
            check("3회차 첫 문항 ch-100 · 1 / 40 · 제목 '3회차 · 전 파트 · 즉시 채점'",
                  st3["q"]["id"] == "ch-100" and "1 / 40" in page.locator(".qt span").inner_text()
                  and st3["title"] == "3회차 · 전 파트 · 즉시 채점"
                  and st3["ids"] == ["ch-%d" % i for i in range(100, 140)],
                  (st3["q"]["id"], page.locator(".qt span").inner_text(), st3["title"]))
            check("3회차 첫 문항 발문·보기 4개 정상 표시",
                  len(st3["q"]["stem"]) > 10 and len(st3["q"]["opts"]) == 4 and all(o.strip() for o in st3["q"]["opts"]),
                  st3["q"]["stem"][:60])
            shot(page, "21_round3_quiz.png")
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)

            # 2026 상시 회차 — 문항 집합 · 표 그림 렌더
            nfig = page.evaluate("() => window.VAR_INS_DATA.pickle.questions.filter(q => q.fig).length")
            check("2026 상시 그림 문항 19개 (fig 필드)", nfig == 19, nfig)
            page.locator("[data-act=round][data-val=r6]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            st6 = sess(page)
            check("26상시1 첫 문항 ch-180 · 40문항 집합 ch-180~ch-219",
                  st6["q"]["id"] == "ch-180" and st6["n"] == 40 and st6["ids"] == ["ch-%d" % i for i in range(180, 220)],
                  (st6["q"]["id"], st6["n"]))
            for _k in range(22):
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(12)
            st6b = sess(page)
            check("26상시1 23번 문항 ch-202 (표 그림 문항)", st6b["q"]["id"] == "ch-202", st6b["q"]["id"])
            page.wait_for_function("() => { const i = document.querySelector('.qfig img'); return !!(i && i.complete && i.naturalWidth > 0); }", timeout=6000)
            fig = page.evaluate("() => { const i = document.querySelector('.qfig img'); return { src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight }; }")
            check("26상시1 23번 표 그림 렌더 — figs/pickle/ch-202.jpg 로드", fig["src"] == "figs/pickle/ch-202.jpg" and fig["w"] > 200 and fig["h"] > 150, fig)
            check("그림 문항 화면 가로 넘침 없음", no_overflow(page))
            page.locator(".qfig").scroll_into_view_if_needed()
            page.wait_for_timeout(150)
            shot(page, "v13_2026_fig_quiz.png")
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)

            print("\n[4] 즉시 채점(키 없음) — 정답·오답 피드백 · 보기 셔플 폴백")
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st = sess(page)
            check("첫 문항 ch-1 · 1 / 40 · 제목 '1회차 · 전 파트 · 즉시 채점'",
                  st["q"]["id"] == "ch-1" and "1 / 40" in page.locator(".qt span").inner_text()
                  and st["title"] == "1회차 · 전 파트 · 즉시 채점", (st["q"]["id"], page.locator(".qt span").inner_text(), st["title"]))
            check("1회차 문항 집합 ch-1~ch-40", st["ids"] == ["ch-%d" % i for i in range(1, 41)])
            # 정답
            page.locator(".opt").nth(st["q"]["ans"]).click()
            page.wait_for_timeout(220)
            check("정답 피드백 '정답이에요'", "정답이에요" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())
            check("해설 표시 + 함정 강조", len(page.locator(".fback .fb").inner_text()) > 20 and page.locator(".fback .fb b").count() >= 1)
            check("채점 뒤 'AI 변형' 버튼 표시", page.locator("[data-act=ai-same]").count() == 1)
            check("390×844 즉시 채점 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "04_instant_correct.png")
            # 키 없는 AI 변형 → 키 설정 시트
            page.locator("[data-act=ai-same]").click()
            page.wait_for_timeout(300)
            sheet = page.locator(".sheet").inner_text() if page.locator(".sheet").count() else ""
            check("키 없음 — AI 변형 누르면 Gemini 키 설정 시트 안내",
                  page.locator("#aiKeyInput").count() == 1 and "Gemini API 키" in sheet, sheet[:80])
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            check("키 없음 시트 후 새로고침 — 이어 풀기 카드",
                  page.locator(".resume").count() == 1, page.locator(".resume").count())
            # 오답 테스트: 새 세션
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st = sess(page)
            wrong_pick = (st["q"]["ans"] + 1) % 4
            page.locator(".opt").nth(wrong_pick).click()
            page.wait_for_timeout(220)
            check("오답 피드백 '정답은 2번'", "정답은 2번" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())
            check("오답 해설 + 함정 강조 + AI 변형 버튼",
                  "오답" in page.locator(".fback .fb").inner_text() or "함정" in page.locator(".fback .fb").inner_text(),
                  page.locator(".fback .fb").inner_text()[:60])
            check("오답 재출제 안내 문구", "3~4문제 뒤" in page.locator(".fback .fb").inner_text(), page.locator(".fback .fb").inner_text()[-30:])
            shot(page, "05_instant_wrong.png")
            # 3~4문제 뒤 같은 문제가 보기 셔플로 다시 나오는지
            found = None
            for k in range(5):
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(180)
                st2 = sess(page)
                if st2["q"].get("builtin"):
                    found = st2
                    break
                page.locator(".opt").nth(st2["q"]["ans"]).click()
                page.wait_for_timeout(80)
            check("키 없음 — 3~4문제 뒤 같은 문제가 보기 셔플(🔀 오답 재출제)로 재출제",
                  found is not None and found["q"]["id"].startswith("rt-") and found["q"]["baseId"] == "ch-1"
                  and found["n"] == 40 and page.locator(".qmeta .badge.warn").count() == 1,
                  None if not found else (found["q"]["id"], found["q"].get("baseId"), found["n"], page.locator(".qmeta").inner_text()))
            if found:
                page.locator(".opt").nth(found["q"]["ans"]).click()
                page.wait_for_timeout(150)
                check("재출제 문항 정답 처리", "정답이에요" in page.locator(".fback .fh").inner_text())
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)

            print("\n[5] AI 변형 · AI 오답 재출제 (Gemini 모킹)")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st = sess(page)
            page.locator(".opt").nth(st["q"]["ans"]).click()
            page.wait_for_timeout(200)
            before = CALLS["n"]
            page.locator("[data-act=ai-same]").click()
            page.wait_for_selector(".qcard .qmeta .badge.ac", timeout=10000)
            page.wait_for_timeout(250)
            st1 = sess(page)
            check("AI 변형 호출 1회", CALLS["n"] == before + 1, CALLS["n"] - before)
            check("AI 변형이 2번째 자리에 삽입 (41문항, 🤖 AI 변형 배지)",
                  st1["i"] == 1 and st1["q"].get("ai") is True and st1["n"] == 41 and "AI 변형" in page.locator(".qmeta").inner_text(),
                  (st1["i"], st1["q"].get("ai"), st1["n"], page.locator(".qmeta").inner_text()))
            check("진행 표시 2 / 41", "2 / 41" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            shot(page, "06_ai_variant.png")
            # AI 변형 오답 → aiBank 저장
            page.locator(".opt").nth((st1["q"]["ans"] + 1) % 4).click()
            page.wait_for_timeout(220)
            bank = state(page)["per"]["pickle"].get("aiBank", {})
            check("AI 변형 오답 → aiBank 저장", st1["q"]["id"] in bank, list(bank.keys())[:3])
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)
            select_sub(page, "questions")
            page.locator("[data-act=wrong]").click()
            page.wait_for_selector(".qtop")
            page.wait_for_timeout(200)
            wtxt = page.locator("#app").inner_text()
            check("오답노트에 AI 변형 오답 표시", "🤖 AI 변형" in wtxt and "오답노트" in wtxt, wtxt[:120])
            shot(page, "07_wrongnote_ai.png")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")

            # AI 오답 자동 재출제: 틀린 뒤 3~4문제 다음으로 넘기면 AI 변형이 끼어든다
            select_tab(page, "pickle")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st = sess(page)
            page.locator(".opt").nth((st["q"]["ans"] + 1) % 4).click()
            page.wait_for_timeout(200)
            before = CALLS["n"]
            ai_retry = None
            for k in range(5):
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(900 if k >= 2 else 120)
                st2 = sess(page)
                if st2 is None:
                    break
                if st2["q"].get("ai"):
                    ai_retry = st2
                    break
                if page.locator(".fback").count() == 0:
                    page.locator(".opt").nth(st2["q"]["ans"]).click()
                    page.wait_for_timeout(80)
            check("AI 오답 재출제 — 3~4문제 뒤 🤖 AI 변형 자동 출제 (호출 1회)",
                  ai_retry is not None and CALLS["n"] == before + 1 and ai_retry["n"] == 40
                  and "AI 변형" in page.locator(".qmeta").inner_text(),
                  (None if not ai_retry else (ai_retry["q"]["id"], ai_retry["n"], page.locator(".qmeta").inner_text()), CALLS["n"] - before))
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)

            print("\n[6] 실전 모의고사 — 40분 타이머 · 만점 결과")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            select_tab(page, "pickle")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            check("모의고사 안내 — 40분 타이머로 40문항", "40분 타이머로 40문항" in page.locator(".setup .cnt").inner_text(),
                  page.locator(".setup .cnt").inner_text())
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            timer0 = page.locator("#timer").inner_text()
            check("타이머 표시 40:00(또는 39:5x)", timer0.strip().startswith("40:") or timer0.strip().startswith("39:"), timer0)
            check("모의고사 진행 1 / 40 · '모의고사' 표시", "1 / 40" in page.locator(".qt span").inner_text()
                  and "모의고사" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            check("모의고사 첫 문항 ch-1", sess(page)["q"]["id"] == "ch-1")
            shot(page, "08_mock_quiz.png")
            answer_all(page, lambda i: True)
            check("만점 결과 100점", page.locator(".score-ring .sv b").inner_text() == "100", page.locator(".score-ring .sv b").inner_text())
            check("결과 제목 '합격 기준을 넘었어요!'", "합격 기준을 넘었어요!" in page.locator(".result h2").inner_text(), page.locator(".result h2").inner_text())
            check("합격 기준 배지 '평균 60점 · 과목당 40점 이상'", "평균 60점 · 과목당 40점 이상" in page.locator(".result").inner_text())
            prows = page.locator(".parts .prow")
            ptxt = [prows.nth(i).inner_text().replace("\n", " ") for i in range(prows.count())]
            check("과목별 성적 2과목 — 100점 통과 × 2",
                  prows.count() == 2 and all("100점" in t and "통과" in t for t in ptxt)
                  and "1과목 컴퓨터 일반" in ptxt[0] and "2과목 스프레드시트 일반" in ptxt[1], ptxt)
            check("390×844 결과 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "09_mock_result_pass.png")
            page.locator("[data-act=go-main]").last.click()
            page.wait_for_timeout(250)

            print("\n[7] 실전 모의고사 — 과락(평균 60점 이상이어도 과목 40점 미만)")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            # 1과목(1~20): 7문항만 정답(35점 → 과락), 2과목(21~40): 전부 정답(100점) → 평균 68점
            answer_all(page, lambda i: i < 7 or i >= 20)
            res_txt = page.locator(".result").inner_text()
            check("과락 결과 — 평균 68점", page.locator(".score-ring .sv b").inner_text() == "68", page.locator(".score-ring .sv b").inner_text())
            check("과락 제목 '과락 과목이 있어요'", "과락 과목이 있어요" in page.locator(".result h2").inner_text(), page.locator(".result h2").inner_text())
            check("과락 안내 '과락: 1과목 컴퓨터 일반 (과목 40점 미만)'", "과락: 1과목 컴퓨터 일반" in res_txt, res_txt[:200])
            pl = page.locator(".parts .prow")
            p0 = pl.nth(0).inner_text().replace("\n", " ")
            p1 = pl.nth(1).inner_text().replace("\n", " ")
            check("과목별 — 컴퓨터 일반 35점 과락 · 스프레드시트 일반 100점 통과",
                  "35점" in p0 and "과락" in p0 and "100점" in p1 and "통과" in p1, (p0, p1))
            shot(page, "10_mock_result_fail.png")
            page.locator("[data-act=go-main]").last.click()
            page.wait_for_timeout(250)

            print("\n[8] 전체(299문항) 모의고사 — 과목 20/20 균형 출제")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            st = sess(page)
            acount = {"컴퓨터 일반": st["areas"].count("컴퓨터 일반"), "스프레드시트 일반": st["areas"].count("스프레드시트 일반")}
            check("전체 모의고사 40문항 — 컴퓨터 일반 20 · 스프레드시트 일반 20",
                  st["n"] == 40 and acount == {"컴퓨터 일반": 20, "스프레드시트 일반": 20}, (st["n"], acount))
            check("전체 모의고사 제목 '전체 · 전 파트 · 모의고사'", st["title"] == "전체 · 전 파트 · 모의고사", st["title"])
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)

            print("\n[9] 해설집 — 회차별 40×7·19·전체 299 · 검색")
            select_sub(page, "explain")
            er = chips(page, "ex-round")
            check("해설집 세트 칩 9개 — 1·2·3·4회차 40 · 26상시1·2·3 40 · 2027 개정 19 · 전체 299",
                  len(er) == 9 and er[0] == "1회차 40문항" and er[1] == "2회차 40문항" and er[2] == "3회차 40문항"
                  and er[3] == "4회차 40문항" and er[4] == "26상시1 40문항" and er[5] == "26상시2 40문항"
                  and er[6] == "26상시3 40문항" and er[7] == "2027 개정 19문항" and er[8] == "전체 299문항", er)
            check("1회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(180)
            ex0 = page.locator(".ex").first
            check("첫 해설 펼침 — 정답 줄·해설·함정",
                  ex0.locator(".ansline").count() == 1 and "정답 2." in ex0.locator(".ansline").inner_text() and ex0.locator(".expbox b").count() >= 1,
                  ex0.locator(".ansline").inner_text())
            page.locator(".exh").first.scroll_into_view_if_needed()
            page.wait_for_timeout(120)
            shot(page, "11_explain.png")
            page.locator("#exSearch").fill("매크로")
            page.wait_for_timeout(250)
            shown = page.locator(".exlist .ex:visible").count()
            check("해설 검색 '매크로' 0 < 결과 < 40", 0 < shown < 40, shown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=ex-round][data-val=r2]").click()
            page.wait_for_timeout(180)
            check("2회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=r4]").click()
            page.wait_for_timeout(180)
            check("3회차 해설 40문항 (첫 문항 ch-100)", page.locator(".ex").count() == 40
                  and page.locator(".ex").first.get_attribute("data-qid") == "ch-100"
                  and page.locator(".ex").last.get_attribute("data-qid") == "ch-139",
                  (page.locator(".ex").count(), page.locator(".ex").first.get_attribute("data-qid")))
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(180)
            check("3회차 첫 해설 펼침 — 정답 줄·해설·함정", page.locator(".ex").first.locator(".ansline").count() == 1
                  and len(page.locator(".ex").first.locator(".expbox").inner_text()) > 20,
                  page.locator(".ex").first.locator(".ansline").inner_text())
            page.locator(".exh").first.scroll_into_view_if_needed()
            page.wait_for_timeout(120)
            shot(page, "19_round3_explain.png")
            page.locator("[data-act=ex-round][data-val=r5]").click()
            page.wait_for_timeout(180)
            check("4회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(180)
            page.locator(".exh").first.scroll_into_view_if_needed()
            page.wait_for_timeout(120)
            shot(page, "20_round4_explain.png")
            for rid_, first_id, last_id, nm in (("r6", "ch-180", "ch-219", "26상시1"), ("r7", "ch-220", "ch-259", "26상시2"), ("r8", "ch-260", "ch-299", "26상시3")):
                page.locator("[data-act=ex-round][data-val=%s]" % rid_).click()
                page.wait_for_timeout(180)
                check("%s 해설 40문항 (%s~%s)" % (nm, first_id, last_id), page.locator(".ex").count() == 40
                      and page.locator(".ex").first.get_attribute("data-qid") == first_id
                      and page.locator(".ex").last.get_attribute("data-qid") == last_id,
                      (page.locator(".ex").count(), page.locator(".ex").first.get_attribute("data-qid")))
            check("26상시3 해설 ch-298 — 수식 그림 .qfig img 존재",
                  page.locator('.ex[data-qid="ch-298"] .qfig img').count() == 1)
            page.locator("[data-act=ex-round][data-val=r6]").click()
            page.wait_for_timeout(180)
            check("26상시1 해설 ch-211 — 찾기 대화상자 그림 .qfig img 존재",
                  page.locator('.ex[data-qid="ch-211"] .qfig img').count() == 1)
            page.locator("[data-act=ex-round][data-val=r3]").click()
            page.wait_for_timeout(180)
            check("2027 개정 해설 19문항", page.locator(".ex").count() == 19, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(220)
            check("전체 해설 299문항", page.locator(".ex").count() == 299, page.locator(".ex").count())
            check("390×844 해설집 가로 넘침 없음", no_overflow(page))

            print("\n[10] 하단 PDF 자료 다운로드 (6개)")
            select_sub(page, "summary")
            check("PDF 영역 1개 · 제목 'PDF 자료 다운로드'",
                  page.locator("#pdfDownloads").count() == 1 and page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드")
            its = page.evaluate("""() => Array.from(document.querySelectorAll('#pdfDownloads .dl-item')).map(li => {
                const a = li.querySelector('a.dl-btn');
                return { text: li.innerText.replace(/\\s+/g, ' ').trim(), file: a.getAttribute('download'),
                         href: a.getAttribute('href'), type: a.getAttribute('type'), label: a.innerText.replace(/\\s+/g, ' ').trim() };
            })""")
            check("항목 6개 (요약 · 문제지 · 정답해설지 · 2026 상시 1·2·3)", len(its) == 6, [x["file"] for x in its])
            if len(its) == 6:
                x0, x1, x2 = its[0], its[1], its[2]
                x3, x4, x5 = its[3], its[4], its[5]
                check("요약 카드 — 컴활2급_핵심요약집.pdf · 10쪽 · 277 KB",
                      x0["file"] == "컴활2급_핵심요약집.pdf" and x0["href"] == "pdfs/pickle/comhwal2_summary.pdf"
                      and x0["type"] == "application/pdf" and "10쪽 · 277 KB" in x0["text"], x0)
                check("문제지 카드 — 컴활2급_기출유형_문제지.pdf · 11쪽 · 186 KB",
                      x1["file"] == "컴활2급_기출유형_문제지.pdf" and x1["href"] == "pdfs/pickle/comhwal2_questions.pdf"
                      and x1["type"] == "application/pdf" and "11쪽 · 186 KB" in x1["text"], x1)
                check("해설지 카드 — 컴활2급_기출유형_정답및해설지.pdf · 9쪽 · 255 KB",
                      x2["file"] == "컴활2급_기출유형_정답및해설지.pdf" and x2["href"] == "pdfs/pickle/comhwal2_answers.pdf"
                      and x2["type"] == "application/pdf" and "9쪽 · 255 KB" in x2["text"], x2)
                check("2026 상시1 카드 — 컴활2급_2026상시1회_기출문제.pdf · 5쪽 · 678 KB",
                      x3["file"] == "컴활2급_2026상시1회_기출문제.pdf" and x3["href"] == "pdfs/pickle/comhwal2_2026_sangsi01.pdf"
                      and x3["type"] == "application/pdf" and "5쪽 · 678 KB" in x3["text"], x3)
                check("2026 상시2 카드 — 컴활2급_2026상시2회_기출문제.pdf · 5쪽 · 705 KB",
                      x4["file"] == "컴활2급_2026상시2회_기출문제.pdf" and x4["href"] == "pdfs/pickle/comhwal2_2026_sangsi02.pdf"
                      and x4["type"] == "application/pdf" and "5쪽 · 705 KB" in x4["text"], x4)
                check("2026 상시3 카드 — 컴활2급_2026상시3회_기출문제.pdf · 7쪽 · 956 KB",
                      x5["file"] == "컴활2급_2026상시3회_기출문제.pdf" and x5["href"] == "pdfs/pickle/comhwal2_2026_sangsi03.pdf"
                      and x5["type"] == "application/pdf" and "7쪽 · 956 KB" in x5["text"], x5)
                for x in its:
                    url = urllib.parse.urljoin(base, x["href"])
                    resp = page.request.head(url)
                    check("PDF HEAD 200 · application/pdf — %s" % x["href"],
                          resp.status == 200 and (resp.headers.get("content-type") or "").startswith("application/pdf"),
                          (resp.status, resp.headers.get("content-type")))
            page.evaluate("""() => { const el = document.querySelector('#pdfDownloads');
                if (el) window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + window.scrollY - 150)); }""")
            page.wait_for_timeout(200)
            check("PDF 영역 화면에 보임 · 가로 넘침 없음", page.locator("#pdfDownloads").is_visible() and no_overflow(page))
            shot(page, "12_pdf_downloads.png")
            dl_checks = [(0, "컴활2급_핵심요약집.pdf", 10, "핵심요약집"),
                         (1, "컴활2급_기출유형_문제지.pdf", 11, "기출유형 문제지"),
                         (2, "컴활2급_기출유형_정답및해설지.pdf", 9, "정답 및 해설지"),
                         (3, "컴활2급_2026상시1회_기출문제.pdf", 5, "2026"),
                         (4, "컴활2급_2026상시2회_기출문제.pdf", 5, "2026"),
                         (5, "컴활2급_2026상시3회_기출문제.pdf", 7, "2026")]
            for idx, fname, pages_exp, label in dl_checks:
                with page.expect_download() as di:
                    page.locator("#pdfDownloads .dl-btn").nth(idx).click()
                dl = di.value
                saved = Path(tempfile.mkdtemp(prefix="comhwal2_pdf_")) / "x.pdf"
                dl.save_as(str(saved))
                data = saved.read_bytes()
                pages = None
                head_txt = ""
                try:
                    import pymupdf as fitz
                    doc = fitz.open(str(saved))
                    pages = len(doc)
                    head_txt = doc[0].get_text()
                    doc.close()
                except Exception as e:
                    print("   pdf read err", e)
                check("다운로드 — 한글 파일명(%s)" % fname, dl.suggested_filename == fname, dl.suggested_filename)
                check("다운로드 — %%PDF- · %d쪽 · 표지 '%s'" % (pages_exp, label),
                      data[:5] == b"%PDF-" and pages == pages_exp and label.replace(" ", "") in head_txt.replace(" ", "").replace("\n", ""),
                      (len(data), pages, head_txt[:30].replace("\n", " ")))
            for sub, label in (("questions", "문제집"), ("explain", "해설집")):
                select_sub(page, sub)
                check("%s 모드에서도 하단 PDF 영역 6개 유지" % label,
                      page.locator("#pdfDownloads .dl-item").count() == 6 and page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드")

            print("\n[11] 새 5개 탭 — 모모·버드·하크·뮤즈·Cue (요약·문제집·모의고사·해설집·PDF)")
            NEW_TABS = [
                ("momo", "모모", "mm", 8, 17, [
                    ("momo_summary.pdf", "컴활2급_모모_핵심요약본.pdf", 4),
                    ("momo_mock_2sets.pdf", "컴활2급_모모_모의기출_2회분.pdf", 6)]),
                ("bird", "버드", "bd", 4, 11, [
                    ("bird_summary_and_mock_2sets.pdf", "컴활2급_버드_단기합격_요약과_모의고사_2회.pdf", 16)]),
                ("hack", "하크", "hk", 3, 5, [
                    ("hack_summary.pdf", "컴활2급_하크_핵심요약.pdf", 2),
                    ("hack_mock_2sets.pdf", "컴활2급_하크_실전모의고사_2회.pdf", 16)]),
                ("muse", "뮤즈", "ms", 8, 21, [
                    ("muse_summary_and_mock_2sets.pdf", "컴활2급_뮤즈_요약본과_모의고사_2회차.pdf", 18)]),
                ("cue", "Cue", "cu", 7, 12, [
                    ("cue_summary.pdf", "컴활2급_Cue_이틀합격_압축요약.pdf", 6),
                    ("cue_questions.pdf", "컴활2급_Cue_실전연습_2회분_문제지.pdf", 8),
                    ("cue_answers.pdf", "컴활2급_Cue_정답및해설.pdf", 5)]),
            ]
            for aid, name, prefix, nch, nsec, pdfs in NEW_TABS:
                select_tab(page, aid)
                select_sub(page, "summary")
                check("%s 요약본 — 히어로 '%s 요약본' · %d개 장 · %d개 핵심 카드" % (name, name, nch, nsec),
                      page.locator(".hero h2").inner_text() == ("%s 요약본" % name)
                      and ("%d개 장 · %d개 핵심 카드" % (nch, nsec)) in page.locator(".hero p").inner_text(),
                      (page.locator(".hero h2").inner_text(), page.locator(".hero p").inner_text()))
                check("%s 요약본 — 장 카드 %d개 · 첫 장 ★" % (name, nch),
                      page.locator(".chap").count() == nch and page.locator(".chap .cn").first.inner_text().strip() == "★",
                      (page.locator(".chap").count(), page.locator(".chap .cn").first.inner_text()))
                check("%s 요약본 390×844 가로 넘침 없음" % name, no_overflow(page))
                shot(page, "%s_summary.png" % aid)
                page.locator(".chap .chh").first.click()
                page.wait_for_timeout(220)
                check("%s 요약 첫 장 펼침 — 섹션·표 렌더" % name,
                      page.locator(".chap").first.locator(".sect").count() >= 1
                      and page.locator(".chap").first.locator(".tbl table").count() >= 1,
                      (page.locator(".chap").first.locator(".sect").count(),
                       page.locator(".chap").first.locator(".tbl table").count()))
                page.locator(".chap .chh").first.click()
                page.wait_for_timeout(120)
                page.evaluate("() => window.scrollTo(0,0)")

                select_sub(page, "questions")
                check("%s 문제집 — 제목 '%s 문제집' · 세트 3칩 (1회차 40 · 2회차 40 · 전체 80)" % (name, name),
                      ("%s 문제집" % name) in page.locator(".setup h3").inner_text()
                      and chips(page, "round") == ["1회차 40문항", "2회차 40문항", "전체 80문항"], chips(page, "round"))
                ac = chips(page, "area")
                check("%s 문제집 — 파트 3칩 (전체 40 · 컴퓨터 일반 20 · 스프레드시트 일반 20)" % name,
                      len(ac) == 3 and "40문항" in ac[0] and ac[1] == "컴퓨터 일반 20문항" and ac[2] == "스프레드시트 일반 20문항", ac)
                shot(page, "%s_quiz_setup.png" % aid)
                page.locator("[data-act=mode][data-mode=instant]").click()
                page.wait_for_timeout(100)
                page.locator("[data-act=start]").click()
                page.wait_for_selector(".qcard")
                st = sess(page, aid)
                check("%s 즉시 채점 1번 문항 %s-1 · 1 / 40" % (name, prefix),
                      st is not None and st["q"]["id"] == ("%s-1" % prefix) and st["n"] == 40
                      and "1 / 40" in page.locator(".qt span").inner_text(), None if st is None else (st["q"]["id"], st["n"]))
                page.locator(".opt").nth(st["q"]["ans"]).click()
                page.wait_for_timeout(220)
                check("%s 정답 피드백 '정답이에요' + 해설" % name,
                      "정답이에요" in page.locator(".fback .fh").inner_text() and len(page.locator(".fback .fb").inner_text()) > 5,
                      page.locator(".fback .fh").inner_text())
                check("%s 즉시 채점 화면 가로 넘침 없음" % name, no_overflow(page))
                shot(page, "%s_quiz.png" % aid)
                page.locator("[data-act=quiz-close]").click()
                page.wait_for_timeout(200)

                # 실전 모의고사 — 40분 타이머 · 전부 정답 → 100점 합격
                select_sub(page, "questions")
                page.locator("[data-act=round][data-val=r1]").click()
                page.wait_for_timeout(120)
                page.locator("[data-act=mode][data-mode=mock]").click()
                page.wait_for_timeout(120)
                page.locator("[data-act=start]").click()
                page.wait_for_selector("#timer")
                t0 = page.locator("#timer").inner_text().strip()
                check("%s 모의고사 — 타이머 40:00 · 1 / 40 · '모의고사'" % name,
                      (t0.startswith("40:") or t0.startswith("39:")) and "1 / 40" in page.locator(".qt span").inner_text()
                      and "모의고사" in page.locator(".qt span").inner_text(), (t0, page.locator(".qt span").inner_text()))
                answer_all(page, lambda i: True, aid=aid)
                check("%s 모의고사 만점 — 100점 · 합격 기준 통과 · 과목별 2줄 100점 통과" % name,
                      page.locator(".score-ring .sv b").inner_text() == "100"
                      and "합격 기준을 넘었어요!" in page.locator(".result h2").inner_text()
                      and page.locator(".parts .prow").count() == 2
                      and all("100점" in page.locator(".parts .prow").nth(k).inner_text() and "통과" in page.locator(".parts .prow").nth(k).inner_text() for k in (0, 1)),
                      page.locator(".score-ring .sv b").inner_text())
                shot(page, "%s_mock_result.png" % aid)
                page.locator("[data-act=go-main]").last.click()
                page.wait_for_timeout(250)

                # 해설집
                select_sub(page, "explain")
                er = chips(page, "ex-round")
                check("%s 해설집 — 세트 3칩 · 1회차 40문항" % name,
                      er == ["1회차 40문항", "2회차 40문항", "전체 80문항"] and page.locator(".ex").count() == 40, er)
                page.locator(".ex").first.locator(".exh").click()
                page.wait_for_timeout(180)
                ex0 = page.locator(".ex").first
                no = ex0.locator(".ansline").inner_text()
                check("%s 해설집 첫 문항 펼침 — 정답 줄 · 해설" % name,
                      ex0.locator(".ansline").count() == 1 and no.startswith("정답 ") and len(ex0.locator(".expbox").inner_text()) > 5, no)
                page.locator("[data-act=ex-round][data-val=all]").click()
                page.wait_for_timeout(200)
                check("%s 해설집 전체 80문항" % name, page.locator(".ex").count() == 80, page.locator(".ex").count())

                # PDF 자료 다운로드
                select_sub(page, "summary")
                its = page.evaluate("""() => Array.from(document.querySelectorAll('#pdfDownloads .dl-item')).map(li => {
                    const a = li.querySelector('a.dl-btn');
                    return { file: a.getAttribute('download'), href: a.getAttribute('href'), type: a.getAttribute('type'),
                             text: li.innerText.replace(/\\s+/g, ' ').trim() };
                })""")
                check("%s PDF 영역 — 항목 %d개 · 제목 'PDF 자료 다운로드'" % (name, len(pdfs)),
                      page.locator("#pdfDownloads").count() == 1 and len(its) == len(pdfs)
                      and page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드", [x["file"] for x in its])
                for x, (fn, kf, pg_exp) in zip(its, pdfs):
                    check("%s PDF 카드 — %s · %s · %d쪽" % (name, fn, kf, pg_exp),
                          x["href"] == ("pdfs/%s/%s" % (aid, fn)) and x["file"] == kf and x["type"] == "application/pdf"
                          and ("%d쪽" % pg_exp) in x["text"], x)
                    resp = page.request.head(urllib.parse.urljoin(base, x["href"]))
                    check("%s PDF HEAD 200 · application/pdf — %s" % (name, x["href"]),
                          resp.status == 200 and (resp.headers.get("content-type") or "").startswith("application/pdf"),
                          (resp.status, resp.headers.get("content-type")))
                with page.expect_download() as di:
                    page.locator("#pdfDownloads .dl-btn").first.click()
                dl = di.value
                saved = Path(tempfile.mkdtemp(prefix="comhwal2_pdf_")) / "x.pdf"
                dl.save_as(str(saved))
                data = saved.read_bytes()
                pages_n = None
                try:
                    import pymupdf as fitz
                    doc = fitz.open(str(saved)); pages_n = len(doc); doc.close()
                except Exception as e:
                    print("   pdf read err", e)
                check("%s PDF 다운로드 — %s · %%PDF- · %d쪽" % (name, pdfs[0][1], pdfs[0][2]),
                      dl.suggested_filename == pdfs[0][1] and data[:5] == b"%PDF-" and pages_n == pdfs[0][2],
                      (dl.suggested_filename, pages_n))
                page.evaluate("""() => { const el = document.querySelector('#pdfDownloads');
                    if (el) window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + window.scrollY - 150)); }""")
                page.wait_for_timeout(180)
                check("%s PDF 영역 화면에 보임 · 가로 넘침 없음" % name,
                      page.locator("#pdfDownloads").is_visible() and no_overflow(page))
                shot(page, "%s_pdf.png" % aid)

            # 구 클릭 탭은 여전히 빈 상태 안내
            select_tab(page, "click")
            select_sub(page, "summary")
            t = page.locator(".empty").inner_text() if page.locator(".empty").count() else ""
            check("클릭 요약본 — 빈 상태 안내 · PDF 없음 · 넘침 없음",
                  "클릭 요약본이 아직 없어요" in t and page.locator("#pdfDownloads").count() == 0 and no_overflow(page), t[:40])
            shot(page, "13_empty_tab.png")
            select_sub(page, "questions")
            check("클릭 문제집 — 빈 상태 안내", "클릭 문제집이 아직 없어요" in page.locator(".empty").inner_text())
            select_sub(page, "explain")
            check("클릭 해설집 — 빈 상태 안내", "클릭 해설집이 아직 없어요" in page.locator(".empty").inner_text())

            print("\n[11-2] 문어 탭 — 문어CBT 2026년 1~13회 520문항 · 워크시트 표 · SVG 도해 · 모의고사")
            octo = page.evaluate("""() => { const d = window.VAR_INS_DATA.octopus; return {
                id: d.id, n: d.questions.length, rounds: d.rounds.map(r => r.name),
                ids0: d.questions[0].id, idsLast: d.questions[d.questions.length - 1].id,
                rcounts: d.rounds.map(r => d.questions.filter(q => q.round === r.id).length),
                tq: d.questions.filter(q => q.tables && q.tables.length).length,
                tt: d.questions.reduce((a, q) => a + ((q.tables || []).length), 0),
                figs: d.questions.filter(q => q.fig).map(q => q.id + ':' + q.fig),
                areas: [d.questions.filter(q => q.area === '컴퓨터 일반').length, d.questions.filter(q => q.area === '스프레드시트 일반').length],
                links: (window.VAR_INS_SUMMARY.octopus[0].sections || []).reduce((a, s) => a + s.blocks.reduce((b, x) => b + ((x.k === 'links') ? x.x.length : 0), 0), 0) }; }""")
            check("문어 데이터 520문항 · 회차별 40 × 13 · id oc-1~oc-520",
                  octo["id"] == "octopus" and octo["n"] == 520 and octo["rcounts"] == [40] * 13
                  and octo["ids0"] == "oc-1" and octo["idsLast"] == "oc-520", octo)
            check("문어 회차 이름 1회~13회", octo["rounds"] == ["%d회" % i for i in range(1, 14)], octo["rounds"])
            check("문어 과목 분포 컴퓨터 일반 260 · 스프레드시트 일반 260", octo["areas"] == [260, 260], octo["areas"])
            check("문어 워크시트 표 71문항 73개 · SVG 도해 1개(oc-31) · 출처 링크 14개",
                  octo["tq"] == 71 and octo["tt"] == 73 and octo["figs"] == ["oc-31:figs/octopus/oc-31.svg"]
                  and octo["links"] == 14, octo)

            select_tab(page, "octopus")
            select_sub(page, "summary")
            page.wait_for_timeout(200)
            check("문어 탭 활성 · 헤더 520문항 · 12월 27일 시험",
                  "on" in (page.locator("#tabs .tab[data-aid=octopus]").get_attribute("class") or "")
                  and page.locator(".hdr-t p").inner_text() == "520문항 · 12월 27일 시험 · 평균 60점 합격",
                  page.locator(".hdr-t p").inner_text())
            check("문어 요약본 — 히어로 '문어 요약본' · 1개 장 · 3개 핵심 카드",
                  page.locator(".hero h2").inner_text() == "문어 요약본"
                  and "1개 장 · 3개 핵심 카드" in page.locator(".hero p").inner_text(), page.locator(".hero p").inner_text())
            check("문어 요약본 — 기본 펼침 · 출제 영역 안내 표 1개 · 섹션 3개",
                  page.locator(".chap.open").count() == 1 and page.locator(".chap.open .sect").count() == 3
                  and page.locator(".chap.open .tbl table").count() == 1,
                  (page.locator(".chap.open").count(), page.locator(".chap.open .sect").count(), page.locator(".chap.open .tbl table").count()))
            stxt = page.locator(".chap.open").inner_text()
            check("문어 요약본 — 출제 영역 표(컴퓨터 일반 · 스프레드시트 일반 · 20문항 · 50점) · 사용법 안내",
                  all(k in stxt for k in ("출제 영역 안내", "1과목 컴퓨터 일반", "2과목 스프레드시트 일반", "20문항", "50점", "문어 탭 사용법")))
            slinks = page.evaluate("""() => Array.from(document.querySelectorAll('.srclink')).map(a => ({
                href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel'), text: a.innerText.replace(/\\s+/g, ' ').trim() }))""")
            check("문어 요약본 — 문어CBT 원문 링크 카드 14개 (13회 + 전체 목록) · 새 창",
                  len(slinks) == 14 and slinks[0]["href"] == "https://www.sqldpass.com/blog/past-exam/computer-literacy-2-2026-1"
                  and slinks[12]["href"] == "https://www.sqldpass.com/blog/past-exam/computer-literacy-2-2026-13"
                  and slinks[13]["href"] == "https://www.sqldpass.com/past-exams?cert=COMPUTER_LITERACY_2"
                  and all(x["target"] == "_blank" and "noopener" in (x["rel"] or "") for x in slinks)
                  and "1회" in slinks[0]["text"] and "전체 목록" in slinks[13]["text"], slinks[:2] + slinks[-1:])
            check("문어 요약본 — PDF 자료 다운로드 영역 없음(요약 PDF 없음)", page.locator("#pdfDownloads").count() == 0)
            check("문어 요약본 390×844 가로 넘침 없음", no_overflow(page))
            shot(page, "v14_octopus_summary.png")

            # 문제집 — 1~13회 칩
            select_sub(page, "questions")
            page.wait_for_timeout(200)
            check("문어 문제집 — 제목 '문어 문제집'", "문어 문제집" in page.locator(".setup h3").inner_text(), page.locator(".setup h3").inner_text())
            rc = chips(page, "round")
            check("문어 회차 칩 14개 — 1회~13회 40문항 · 전체 520문항",
                  len(rc) == 14 and rc[0] == "1회 40문항" and rc[1] == "2회 40문항" and rc[6] == "7회 40문항"
                  and rc[11] == "12회 40문항" and rc[12] == "13회 40문항" and rc[13] == "전체 520문항", rc)
            check("문어 기본 선택 1회 · 40문항 풀기", "on" in (page.locator("[data-act=round][data-val=r1]").get_attribute("class") or "")
                  and "40문항 풀기" in page.locator("[data-act=start]").inner_text())
            oac = chips(page, "area")
            check("문어 파트 칩 — 전체 40 · 컴퓨터 일반 20 · 스프레드시트 일반 20",
                  len(oac) == 3 and "40문항" in oac[0] and oac[1] == "컴퓨터 일반 20문항" and oac[2] == "스프레드시트 일반 20문항", oac)
            check("문어 문제집 390×844 가로 넘침 없음", no_overflow(page))
            shot(page, "v14_octopus_rounds.png")
            page.locator("[data-act=round][data-val=r13]").click()
            page.wait_for_timeout(150)
            check("13회 칩 → 40문항 풀기 · '13회 · 2026년 기출 복원 · 40문항'",
                  "40문항 풀기" in page.locator("[data-act=start]").inner_text()
                  and "13회 · 2026년 기출 복원" in page.locator(".setup .lb").first.inner_text(),
                  page.locator(".setup .lb").first.inner_text())
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            so = sess(page, "octopus")
            check("문어 즉시 채점 첫 문항 oc-1 · 1 / 40 · '1회 · 전 파트 · 즉시 채점'",
                  so is not None and so["q"]["id"] == "oc-1" and so["n"] == 40
                  and "1 / 40" in page.locator(".qt span").inner_text()
                  and so["title"] == "1회 · 전 파트 · 즉시 채점", None if so is None else (so["q"]["id"], so["title"]))
            check("문어 1회 문항 집합 oc-1~oc-40", so["ids"] == ["oc-%d" % i for i in range(1, 41)])
            # 표 문항 oc-23 까지 정답으로 이동(오답 시 재출제가 끼어들지 않게 정답만 고른다)
            for _k in range(22):
                ao = page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('comhwal2_quiz_v1'));
                    const st = s.per.octopus.session; return st.questions[st.i].ans; }""")
                page.locator(".opt").nth(ao).click()
                page.wait_for_timeout(15)
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(15)
            so23 = sess(page, "octopus")
            check("문어 23번 문항 oc-23 (워크시트 표 2개)", so23["q"]["id"] == "oc-23" and len(so23["q"]["tables"]) == 2,
                  (so23["q"]["id"], len(so23["q"].get("tables") or [])))
            tbl = page.evaluate("""() => Array.from(document.querySelectorAll('.qcard .qtbl table')).map(t => ({
                head: Array.from(t.querySelectorAll('thead th')).map(x => x.textContent),
                rows: Array.from(t.querySelectorAll('tbody tr')).map(r => Array.from(r.querySelectorAll('td')).map(c => c.textContent)) }))""")
            check("oc-23 워크시트 표 2개 렌더 — 조건 범위(영업 >=500 · <200) · 데이터(영업 600 … 520)",
                  len(tbl) == 2 and tbl[0]["head"] == ["부서", "판매액"]
                  and tbl[0]["rows"] == [["영업", ">=500"], ["", "<200"]]
                  and tbl[1]["head"] == ["부서", "판매액"] and len(tbl[1]["rows"]) == 6
                  and tbl[1]["rows"][0] == ["영업", "600"] and tbl[1]["rows"][5] == ["영업", "520"], tbl)
            stem_txt = page.locator(".qstem").inner_text()
            check("표 문항 발문 — 자리표시자 미노출 · 라벨 순서(조건 범위 → 데이터)",
                  "{{표" not in stem_txt and "{{표" not in page.locator(".qcard").inner_text()
                  and stem_txt.index("조건 범위") < stem_txt.index(">=500") < stem_txt.rindex("데이터")
                  and "<200" in stem_txt, stem_txt[:120])
            check("문어 표 문항 풀이 화면 390×844 가로 넘침 없음", no_overflow(page))
            shot(page, "v14_octopus_table_quiz.png")
            page.locator(".opt").nth(so23["q"]["ans"]).click()
            page.wait_for_timeout(250)
            check("문어 23번 정답 피드백 + 해설 표시",
                  "정답이에요" in page.locator(".fback .fh").inner_text() and len(page.locator(".fback .fb").inner_text()) > 20,
                  page.locator(".fback .fh").inner_text())
            # 24·25 정답 후 26번(표 문항)은 일부러 오답 → 오답노트 확인
            page.locator("[data-act=next]").click()
            page.wait_for_timeout(20)
            for _k in range(2):
                ao = page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('comhwal2_quiz_v1'));
                    const st = s.per.octopus.session; return st.questions[st.i].ans; }""")
                page.locator(".opt").nth(ao).click()
                page.wait_for_timeout(15)
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(15)
            so26 = sess(page, "octopus")
            check("문어 26번 문항 oc-26 (워크시트 표 1개)", so26["q"]["id"] == "oc-26" and len(so26["q"]["tables"]) == 1,
                  (so26["q"]["id"], len(so26["q"].get("tables") or [])))
            page.locator(".opt").nth((so26["q"]["ans"] + 1) % 4).click()
            page.wait_for_timeout(250)
            check("문어 26번 오답 피드백 '정답은 N번'", "정답은" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=wrong]").click()
            page.wait_for_selector(".qtop")
            page.wait_for_timeout(250)
            wcard = page.locator('.card[data-wid="oc-26"]')
            check("문어 오답노트 — oc-26 카드에 워크시트 표 렌더",
                  wcard.count() == 1 and wcard.locator(".qtbl table").count() == 1
                  and "한지민" in wcard.locator(".qtbl").inner_text() and "{{표" not in wcard.inner_text(),
                  (wcard.count(), wcard.locator(".qtbl").count()))
            wcard.locator("[data-act=wrong-open]").click()
            page.wait_for_timeout(300)
            exo = page.locator('.ex[data-qid="oc-26"]')
            check("오답노트 '해설 보기' → 해설집 oc-26 펼침 · 표 유지 · 정답 줄",
                  exo.count() == 1 and "open" in (exo.get_attribute("class") or "")
                  and exo.locator(".ebdy .qtbl table").count() == 1
                  and "정답 " in exo.locator(".ansline").inner_text(),
                  (exo.count(), exo.get_attribute("class"), exo.locator(".ebdy .qtbl table").count()))

            # 해설집 — 13회 칩 · 표 문항 펼침 · SVG 도해
            select_sub(page, "explain")
            page.wait_for_timeout(250)
            er = chips(page, "ex-round")
            check("문어 해설집 세트 칩 14개 — 1회~13회 40문항 · 전체 520문항",
                  len(er) == 14 and er[0] == "1회 40문항" and er[12] == "13회 40문항" and er[13] == "전체 520문항", er)
            page.locator("[data-act=ex-round][data-val=r1]").click()
            page.wait_for_timeout(250)
            check("문어 1회 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            ex23 = page.locator('.ex[data-qid="oc-23"]')
            check("해설집 oc-23 머리말 — 표 자리표시자 미노출", "{{표" not in ex23.locator(".exh").inner_text(), ex23.locator(".exh").inner_text()[:80])
            ex23.locator(".exh").click()
            page.wait_for_timeout(250)
            check("해설집 oc-23 펼침 — 발문·표 2개·보기·정답·해설",
                  ex23.locator(".ebdy .qtbl table").count() == 2 and ex23.locator(".ebdy .opt").count() == 4
                  and "정답 " in ex23.locator(".ansline").inner_text() and len(ex23.locator(".expbox").inner_text()) > 20,
                  (ex23.locator(".ebdy .qtbl table").count(), ex23.locator(".ansline").inner_text()))
            check("해설집 oc-23 표 내용 — 부서/판매액 · 영업 600",
                  "부서" in ex23.locator(".qtbl").first.inner_text() and "600" in ex23.locator(".qtbl").nth(1).inner_text())
            ex31 = page.locator('.ex[data-qid="oc-31"]')
            check("해설집 oc-31 — SVG 도해 figs/octopus/oc-31.svg 연결",
                  ex31.locator(".qfig img").count() == 1 and ex31.locator(".qfig img").get_attribute("src") == "figs/octopus/oc-31.svg")
            ex31.locator(".exh").click()
            page.wait_for_timeout(300)
            ex31.scroll_into_view_if_needed()
            page.wait_for_function("() => { const i = document.querySelector('.ex[data-qid=\"oc-31\"] .qfig img'); return !!(i && i.complete && i.naturalWidth > 0); }", timeout=6000)
            svginfo = page.evaluate("() => { const i = document.querySelector('.ex[data-qid=\"oc-31\"] .qfig img'); return { w: i.naturalWidth, h: i.naturalHeight }; }")
            check("oc-31 SVG 도해 로드 — 396×198", svginfo["w"] == 396 and svginfo["h"] == 198, svginfo)
            rsvg = page.request.get(base.replace("/index.html", "/figs/octopus/oc-31.svg"))
            check("figs/octopus/oc-31.svg HTTP 200 · image/svg+xml", rsvg.status == 200 and "svg" in (rsvg.headers.get("content-type") or ""), (rsvg.status, rsvg.headers.get("content-type")))
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(500)
            check("문어 해설집 전체 520문항", page.locator(".ex").count() == 520, page.locator(".ex").count())

            # 360px — 넓은 표(7열 oc-106)도 문서 넘침 없이 표 안에서만 가로 스크롤
            page.set_viewport_size({"width": 360, "height": 800})
            page.wait_for_timeout(200)
            page.locator("[data-act=ex-round][data-val=r3]").click()
            page.wait_for_timeout(300)
            ex106 = page.locator('.ex[data-qid="oc-106"]')
            ex106.locator(".exh").click()
            page.wait_for_timeout(300)
            wt = page.evaluate("""() => { const w = document.querySelector('.ex[data-qid="oc-106"] .qtbl'); if (!w) return null;
                return { client: w.clientWidth, scroll: w.scrollWidth, cols: w.querySelectorAll('thead th').length,
                         doc: document.documentElement.scrollWidth, win: window.innerWidth }; }""")
            check("360px 문어 7열 표(oc-106) — 문서 넘침 없음 · 표 래퍼 안에서 가로 스크롤",
                  wt is not None and wt["cols"] == 7 and wt["doc"] <= wt["win"] + 1 and wt["scroll"] > wt["client"], wt)
            check("360px 문어 해설집 넘침 없음", no_overflow(page))
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(200)

            # 실전 모의고사 — 만점 합격(1회) · 과락 + 결과 틀린 문항 표(2회)
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            sm1 = sess(page, "octopus")
            ac1 = {"컴퓨터 일반": sm1["areas"].count("컴퓨터 일반"), "스프레드시트 일반": sm1["areas"].count("스프레드시트 일반")}
            check("문어 1회 모의고사 — 40문항 · 과목 20/20 균형 · 타이머 40:00",
                  sm1["n"] == 40 and ac1 == {"컴퓨터 일반": 20, "스프레드시트 일반": 20}
                  and (page.locator("#timer").inner_text().strip().startswith("40:") or page.locator("#timer").inner_text().strip().startswith("39:")),
                  (sm1["n"], ac1, page.locator("#timer").inner_text()))
            answer_all(page, lambda i: True, aid="octopus")
            check("문어 1회 모의고사 만점 — 100점 · 합격 · 과목별 100점 통과",
                  page.locator(".score-ring .sv b").inner_text() == "100"
                  and "합격 기준을 넘었어요!" in page.locator(".result h2").inner_text()
                  and page.locator(".parts .prow").count() == 2
                  and all("100점" in page.locator(".parts .prow").nth(k).inner_text() and "통과" in page.locator(".parts .prow").nth(k).inner_text() for k in (0, 1)),
                  page.locator(".score-ring .sv b").inner_text())
            page.locator("[data-act=go-main]").last.click()
            page.wait_for_timeout(250)
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r2]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            # 1과목 20문항 정답 + 2과목 2문항 정답(22점) → 55점, 2과목 10점 과락
            answer_all(page, lambda i: i < 22, aid="octopus")
            rtxt = page.locator(".result").inner_text()
            check("문어 2회 모의고사 부분 채점 — 55점 · 과락 2과목 스프레드시트 일반",
                  page.locator(".score-ring .sv b").inner_text() == "55" and "과락 과목이 있어요" in page.locator(".result h2").inner_text()
                  and "과락: 2과목 스프레드시트 일반" in rtxt, rtxt[:160])
            wlq = page.evaluate("""() => ({ n: document.querySelectorAll('.wronglist .wq').length,
                tbl: document.querySelectorAll('.wronglist .wq .qtbl table').length,
                txt: Array.from(document.querySelectorAll('.wronglist .wq')).map(x => x.innerText.replace(/\\s+/g, ' ')).join(' ') })""")
            check("문어 결과 '틀린 문항' 목록에 워크시트 표 렌더(2개 이상)",
                  wlq["n"] == 18 and wlq["tbl"] >= 2 and "녹차" in wlq["txt"] and "{{표" not in wlq["txt"], wlq)
            page.locator("[data-act=go-main]").last.click()
            page.wait_for_timeout(250)

            select_tab(page, "pickle")
            select_sub(page, "summary")
            check("피클 복귀 — 요약본 정상", "피클 요약본" in page.locator(".hero h2").inner_text())
            check("새 5탭·문어 탭 검증 중 콘솔·페이지 오류 0건", not errors, errors[:3])

            print("\n[12] 360px 모바일 폭 — 가로 넘침 없음")
            page.set_viewport_size({"width": 360, "height": 800})
            page.wait_for_timeout(250)
            check("360px 요약본 넘침 없음", no_overflow(page))
            shot(page, "14_360_home.png")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(150)
            check("360px 문제집(전체 칩) 넘침 없음", no_overflow(page))
            select_sub(page, "explain")
            page.wait_for_timeout(150)
            check("360px 해설집(299문항) 넘침 없음", no_overflow(page))
            select_sub(page, "summary")
            page.locator(".chap .chh").first.click()
            page.wait_for_timeout(200)
            check("360px 요약 표 펼침 넘침 없음", no_overflow(page))
            page.locator(".chap .chh").first.click()
            page.evaluate("() => window.scrollTo(0,0)")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            page.locator(".opt").nth(0).click()
            page.wait_for_timeout(200)
            check("360px 즉시 채점 피드백(이전·AI 변형·다음 버튼) 넘침 없음", no_overflow(page))
            shot(page, "15_360_quiz.png")
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(200)
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(200)

            print("\n[13] 다크모드 가독성")
            dctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                       is_mobile=True, has_touch=True, locale="ko-KR",
                                       color_scheme="dark", accept_downloads=True)
            dpage = dctx.new_page()
            dpage.on("console", lambda m: errors.append("dark console: " + m.text) if m.type == "error" else None)
            dpage.on("pageerror", lambda e: errors.append("dark pageerror: " + str(e)))
            dpage.on("response", lambda r: bad_http.append((r.status, r.url)) if r.status >= 400 and r.url.startswith("http://127.0.0.1") else None)
            dpage.goto(base, wait_until="networkidle")
            dpage.wait_for_selector(".tabs .tab")
            dpage.evaluate("() => localStorage.clear()")
            dpage.reload(wait_until="networkidle")
            dpage.wait_for_selector(".tabs .tab")
            col = dpage.evaluate("""() => {
                const cs = getComputedStyle(document.body);
                const parse = c => c.match(/\\d+/g).slice(0, 3).map(Number);
                const lum = rgb => { const a = rgb.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
                    return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]; };
                const L1 = lum(parse(cs.backgroundColor)), L2 = lum(parse(cs.color));
                return { bg: cs.backgroundColor, fg: cs.color, media: matchMedia('(prefers-color-scheme: dark)').matches,
                         contrast: Math.round(((Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05)) * 10) / 10 };
            }""")
            check("다크모드 미디어쿼리 적용 · 본문 대비 4.5:1 이상", col["media"] and col["contrast"] >= 4.5, col)
            dpage.locator(".chap .chh").first.click()
            dpage.wait_for_timeout(200)
            check("다크모드 요약 표 펼침 가독 · 넘침 없음", no_overflow(dpage) and dpage.locator(".chap").first.locator(".tbl table").count() == 3)
            dpage.evaluate("() => window.scrollTo(0,0)")
            dpage.wait_for_timeout(150)
            shot(dpage, "16_dark_home.png")
            dpage.locator("[data-act=sub][data-sub=questions]").click()
            dpage.wait_for_timeout(200)
            dpage.locator("[data-act=mode][data-mode=instant]").click()
            dpage.wait_for_timeout(100)
            dpage.locator("[data-act=start]").click()
            dpage.wait_for_selector(".qcard")
            dpage.locator(".opt").nth(1).click()
            dpage.wait_for_timeout(220)
            check("다크모드 즉시 채점 피드백 · 넘침 없음", no_overflow(dpage) and dpage.locator(".fback").count() == 1)
            shot(dpage, "17_dark_quiz.png")
            dctx.close()

            print("\n[14] 마무리")
            check("전체 콘솔·페이지 오류 0건", not errors, errors[:5])
            check("로컬 404·4xx 응답 0건", not bad_http, bad_http[:5])
            ctx.close()
            browser.close()
    finally:
        srv.terminate()

    print("\n" + ("ALL PASS" if not FAIL else "FAILED %d" % len(FAIL)))
    for f in FAIL:
        print(" -", f)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
