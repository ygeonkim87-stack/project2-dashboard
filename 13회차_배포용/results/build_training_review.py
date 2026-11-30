"""13회차: 내년도 교육 운영 검토 대시보드 (오프라인 단일 HTML)"""
from pathlib import Path
import json
import plotly
import pandas as pd

RES = Path(__file__).resolve().parent
DATA = RES.parent / "data"
prog = pd.read_csv(DATA / "training_programs.csv", encoding="utf-8-sig")
fb = pd.read_csv(RES / "feedback_cleaned.csv", encoding="utf-8-sig")

PLOTLY = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text(encoding="utf-8")

cols = ["응답ID", "교육회차ID", "교육분야", "교육명", "수강방식", "강사구분", "소속조직", "직무군",
        "근속연수구간", "사전경험수준", "전반만족도", "업무활용기대도", "자유의견", "정제_의견"]
rows = fb[cols].astype(object).where(fb[cols].notna(), None).values.tolist()
pcols = ["교육회차ID", "교육명", "교육일", "강사구분", "수강방식", "교육시간", "실제수강인원", "운영비"]
prows = prog[pcols].astype(object).values.tolist()

THEMES = json.loads((RES / "themes.json").read_text(encoding="utf-8"))

# 고정 영역 수치
tot = dict(sessions=len(prog), courses=int(prog["교육명"].nunique()), people=int(prog["실제수강인원"].sum()),
           cost=int(prog["운영비"].sum()), resp=len(fb), hours=int(prog["교육시간"].sum()),
           comments=int(fb["정제_의견"].notna().sum()))

CANDS = [
    dict(id=1, pick=True, course="엑셀 보고서 작성", group="사전경험 '업무 활용 경험' (29명)",
         title="수준별 분반: 경험자 실무·심화반 신설",
         action="경험자는 여러 파일 취합·자동 갱신 등 심화 과제로, 초보자 반은 따라 할 시간을 늘림",
         evidence=["경험자 만족 3.34 · 활용기대 3.17 (교육 평균 3.57 · 3.72)",
                   "경험자 29명 중 24명이 '쉬움·반복·심화 요청' 언급",
                   "경험 없음·기초 경험 43명 중 25명은 '따라 할 시간 부족' 언급"],
         check=["수강 전 수준 진단 방법 (사전 설문·간단 테스트)", "분반 시 회차·운영비 증가분",
                "근속 1~3년 미만의 낮은 만족이 사전경험 때문인지 확인"],
         filt=dict(course="엑셀 보고서 작성", gkey="사전경험수준", gval="업무 활용 경험", q="")),
    dict(id=2, pick=True, course="업무 자동화", group="전체 (활용기대 4점↑·만족 3점↓ 29명 중심)",
         title="교육 전 설치·실행 환경 사전 점검",
         action="수강 안내에 설치 가이드를 넣고, 교육 전 접속·실행 테스트 시간을 운영",
         evidence=["만족 3.48 (최저) vs 활용기대 4.09 (최고)",
                   "설치·접속·권한 문제 언급 21건 — 그중 20건이 '활용기대↑·만족↓' 29건 안에 있음",
                   "언급자 만족 2.48 vs 미언급자 3.98",
                   "HR·교육 직무 7명 중 6명이 같은 문제 (직무 차이가 아니라 환경 문제)"],
         check=["언급 21건 중 16건이 1·2회차(AU-01·02)지만 4회차에도 4건 → 회사 PC 권한·설치 정책을 IT와 확인",
                "응답률 46.7%로 최저 — 미응답자 의견 공백", "1인당 운영비 약 5만원으로 최고"],
         filt=dict(course="업무 자동화", gkey="", gval="", q="", theme="설치·접속·권한 문제")),
    dict(id=3, pick=True, course="기획서 작성", group="재무·회계, 생산·품질 직무",
         title="직무별 예제 추가 (월 결산·인원 현황 등)",
         action="마케팅 중심 예제에 관리·생산 직무 예제를 더해 선택해 실습",
         evidence=["'예제가 내 업무와 달라 연결 어려움' 13건 — 이들 활용기대 2.54 (나머지 3.97)",
                   "13건 중 생산·품질 6 · 재무·회계 5 · HR·교육 2",
                   "사전경험·수강방식 구성을 맞춰도 생산·품질 활용기대가 0.51점 낮음 (추가실습)"],
         check=["재무·회계는 응답 6건뿐 — 원문 재확인",
                "직무별로 실제 쓰는 문서(인수인계·생산 실적·결산) 수요 확인",
                "예제 제작 부담과 강사 협의 필요"],
         filt=dict(course="기획서 작성", gkey="", gval="", q="", theme="직무에 맞지 않는 사례")),
    dict(id=4, pick=False, course="전체 교육 공통", group="—",
         title="교육 후 질문 채널 운영",
         action="교육 후 질문을 남길 채널과 답변 기한 안내",
         evidence=["질문 관련 언급 108건 (가장 많음)", "언급자 만족 3.68 vs 미언급 3.84 (차이 0.16)"],
         check=["특정 교육·집단에 몰리지 않은 공통 요구 → 운영 공통 개선으로 따로 검토"],
         reason="언급은 가장 많지만 점수 차이가 작고 대상이 넓음",
         filt=dict(course="", gkey="", gval="", q="질문")),
    dict(id=5, pick=False, course="전체 교육 공통", group="—",
         title="교육 시간대 다양화",
         action="업무 집중 시간을 피한 시간대 회차 추가",
         evidence=["'업무 몰리는 시간과 겹침' 50건", "언급자 만족 3.68 vs 미언급 3.82 (차이 0.14)"],
         check=["부서별 업무 피크 시간 확인 필요 — 설문만으로 판단 어려움"],
         reason="점수 차이가 작고 설문 밖 정보가 필요",
         filt=dict(course="", gkey="", gval="", q="시간대")),
]

# 추가실습 1: 교육 × 직무·조직 (extra1_job_org.py 결과)
cells = pd.read_csv(RES / "extra1_cells.csv", encoding="utf-8-sig")
tj = pd.read_csv(RES / "extra1_theme_by_job.csv", encoding="utf-8-sig")
ccols = ["기준", "교육명", "집단", "응답수", "만족", "만족_나머지", "만족_차이", "만족_남는차이",
         "활용", "활용_나머지", "활용_차이", "활용_남는차이", "업무활용경험_비율", "온라인_비율", "판단"]
FOCUS = [  # 요인 분리 후 해석 (원문 확인)
    ("기획서 작성", "직무군", "생산·품질", "직무 고유", "구성을 맞춰도 활용기대 −0.51. 16명 중 6명이 '예제가 생산·현장 업무와 다름'"),
    ("기획서 작성", "직무군", "재무·회계", "직무 고유(참고)", "응답 6건이지만 5건이 같은 요구(결산 예제). 활용기대 2.67"),
    ("협업과 피드백", "직무군", "생산·품질", "직무 고유", "구성을 맞춰도 활용기대 −0.58. '쉬움·심화', '관리자·실무자 대화 구분' 요청"),
    ("업무 자동화", "직무군", "IT·데이터", "직무 고유", "경험자 70%를 감안해도 활용기대 −0.53. 예외 처리 등 심화 요청"),
    ("업무 자동화", "직무군", "HR·교육", "환경 문제", "만족 2.71이지만 7명 중 6명이 설치·접속·권한 문제 — 직무보다 환경"),
    ("엑셀 보고서 작성", "직무군", "IT·데이터", "구성 차이", "업무 활용 경험자 69% — 경험 구성을 맞추면 차이 대부분 사라짐"),
    ("엑셀 보고서 작성", "소속조직", "디지털사업본부", "구성 차이", "업무 활용 경험자 60% — 조직보다 사전경험 차이"),
]
focus = []
for c, k, g, kind, note in FOCUS:
    r = cells[(cells["교육명"] == c) & (cells["기준"] == k) & (cells["집단"] == g)].iloc[0]
    q = fb[(fb["교육명"] == c) & (fb[k] == g) & fb["정제_의견"].notna()].sort_values(["업무활용기대도", "전반만족도"]).iloc[0]
    focus.append(dict(course=c, key=k, grp=g, kind=kind, note=note, n=int(r["응답수"]),
                      s=float(r["만족"]), u=float(r["활용"]), sr=float(r["만족_나머지"]), ur=float(r["활용_나머지"]),
                      qid=q["응답ID"], qs=int(q["전반만족도"]), qu=int(q["업무활용기대도"]), qt=q["정제_의견"]))
QUESTIONS = [
    dict(q="기획서 작성에 생산·품질·재무·회계용 예제를 넣으면 활용기대가 올라갈까?",
         known="예제가 업무와 다르다는 의견 13건, 이들 활용기대 2.54 (나머지 3.97). 생산·품질은 구성을 맞춰도 −0.51",
         unknown="해당 직무가 실제 자주 쓰는 문서 종류, 내년 수강 예정 인원의 직무 구성, 예제를 바꾼 뒤의 실제 활용 여부"),
    dict(q="업무 자동화의 설치·접속·권한 문제는 운영 준비로 해결되는가, 회사 PC 정책 문제인가?",
         known="언급 21건 (만족 2.48 vs 3.98), 1·2회차 16건 → 4회차에도 4건, HR·교육 7명 중 6명",
         unknown="회사 PC 권한·보안 정책, 회차별 사전 안내 여부, 응답하지 않은 53%의 경험"),
]

payload = dict(rows=rows, cols=cols, prog=prows, pcols=pcols, themes=THEMES, tot=tot, cands=CANDS,
               cells=cells[ccols].to_dict('records'), tj=tj.to_dict('records'), focus=focus, questions=QUESTIONS)

HTML = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>내년도 교육 운영 검토</title>
<style>
:root{--bg:#f5f6f4;--card:#fff;--text:#1f2328;--muted:#5f6670;--line:#e2e4e0;--accent:#2f6fde;--chip:#eef3fc;
 --fix:#6b5bd2;--fixbg:#f1effc;--live:#13866f;--livebg:#e7f5f1;--warn:#c4472c;--s:#4C78A8;--u:#F58518;--mark:#fff1a8}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171a;--card:#1e2125;--text:#e8eaed;--muted:#a0a6ad;--line:#30343a;
 --accent:#7aa7ff;--chip:#252b36;--fix:#a99cf0;--fixbg:#25223a;--live:#4fc8ad;--livebg:#17302b;--warn:#ff8a70;--mark:#5a4d00}}
:root[data-theme="dark"]{--bg:#15171a;--card:#1e2125;--text:#e8eaed;--muted:#a0a6ad;--line:#30343a;--accent:#7aa7ff;--chip:#252b36;
 --fix:#a99cf0;--fixbg:#25223a;--live:#4fc8ad;--livebg:#17302b;--warn:#ff8a70;--mark:#5a4d00}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.55}
main{max-width:1180px;margin:0 auto;padding:28px 16px 60px}
h1{font-size:1.55rem;margin:0}
.sub{color:var(--muted);margin:4px 0 20px;font-size:.92rem}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin-bottom:18px}
section.fixed{border-top:4px solid var(--fix)}
section.live{border-top:4px solid var(--live)}
.sh{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin-bottom:10px}
.sh h2{font-size:1.12rem;margin:0}
.badge{font-size:.74rem;font-weight:700;padding:2px 9px;border-radius:999px}
.badge.fix{color:var(--fix);background:var(--fixbg)}
.badge.live{color:var(--live);background:var(--livebg)}
.scope{font-size:.8rem;color:var(--muted)}
.insight{background:var(--chip);border-radius:10px;padding:10px 14px;font-size:.9rem;margin:10px 0 4px}
.insight b{color:var(--accent)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:8px 0}
.kpi{border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.kpi .l{font-size:.8rem;color:var(--muted)}
.kpi .v{font-size:1.5rem;font-weight:700;font-variant-numeric:tabular-nums}
.kpi .n{font-size:.78rem;color:var(--muted)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.chart{width:100%;min-height:340px}
@media(max-width:820px){.grid2{grid-template-columns:1fr}}
.filters{position:sticky;top:0;z-index:20;background:var(--card);border:1px solid var(--line);border-left:4px solid var(--live);
 border-radius:12px;padding:12px 14px;margin-bottom:18px;display:flex;flex-wrap:wrap;gap:10px 14px;align-items:end;box-shadow:0 4px 14px rgba(0,0,0,.06)}
.filters label{display:flex;flex-direction:column;font-size:.75rem;color:var(--muted);gap:3px}
select,input,button{font:inherit;font-size:.9rem;color:var(--text);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:6px 9px}
input[type=search]{min-width:190px}
button{cursor:pointer}button:hover{border-color:var(--accent)}
.ftitle{font-weight:700;color:var(--live);font-size:.85rem;width:100%}
.state{font-size:.82rem;color:var(--muted);margin-left:auto}
table{width:100%;border-collapse:collapse;font-size:.88rem;font-variant-numeric:tabular-nums}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-size:.78rem;color:var(--muted);font-weight:600}
td.num,th.num{text-align:right}
tr.sel td{background:var(--chip)}
tr.click{cursor:pointer}tr.click:hover td{background:var(--chip)}
.lo{color:var(--warn);font-weight:700}
.quotes{max-height:520px;overflow:auto;border:1px solid var(--line);border-radius:10px}
.q{padding:10px 12px;border-bottom:1px solid var(--line);font-size:.88rem}
.q .m{font-size:.76rem;color:var(--muted);margin-bottom:3px}
.q .raw{font-size:.78rem;color:var(--muted);margin-top:4px;white-space:pre-wrap;display:none}
.showraw .q .raw{display:block}
mark{background:var(--mark);color:inherit;padding:0 1px}
.sc{display:inline-block;font-weight:700;border-radius:5px;padding:0 5px;margin-right:3px;font-size:.75rem}
.sc.s{background:rgba(76,120,168,.16);color:var(--s)}.sc.u{background:rgba(245,133,24,.16);color:var(--u)}
.funnel{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:6px 0 14px;font-size:.88rem}
.funnel .st{border:1px solid var(--line);border-radius:10px;padding:8px 12px}
.funnel .st b{font-size:1.2rem}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
@media(max-width:900px){.cards{grid-template-columns:1fr}}
.cand{border:1px solid var(--line);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:6px}
.cand.pick{border-color:var(--fix)}
.cand .rk{font-size:.78rem;font-weight:700;color:var(--fix)}
.cand h3{font-size:1rem;margin:0}
.cand .t{font-size:.8rem;color:var(--muted)}
.cand h4{font-size:.78rem;margin:6px 0 0;color:var(--muted)}
.cand ul{margin:0;padding-left:18px;font-size:.86rem}
.cand button{margin-top:auto;align-self:flex-start;font-size:.82rem}
.hold{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
@media(max-width:700px){.hold{grid-template-columns:1fr}}
.hold .cand{opacity:.85;border-style:dashed}
.note{font-size:.78rem;color:var(--muted);margin-top:8px}
.tabs3{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 8px}
.kind{font-size:.75rem;font-weight:700;border-radius:999px;padding:1px 8px;white-space:nowrap}.kind.a{background:rgba(196,71,44,.14);color:var(--warn)}.kind.b{background:var(--chip);color:var(--accent)}.kind.c{background:var(--fixbg);color:var(--fix)}
.qbox{border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-bottom:8px;font-size:.86rem}.qbox b{display:block;margin-bottom:4px}
.tabs3 button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);font-weight:700}
</style></head><body><main>
<h1>내년도 교육 운영 검토</h1>
<p class="sub">2026년 1~11월 사내 교육 8개 과정 · 32회차 · 설문 응답 600건 · 교육용 가상 데이터
 &nbsp;|&nbsp; <span class="badge fix">고정</span> 전체 기준 &nbsp;<span class="badge live">필터 적용</span> 아래 필터에 따라 바뀜</p>

<section class="fixed" id="s1">
 <div class="sh"><h2>1. 전체 운영 현황</h2><span class="badge fix">고정</span><span class="scope">기준: 2026.1~11월 전체 32회차 · 운영표 기준 집계</span></div>
 <div class="kpis" id="kpis"></div>
 <div id="c1" class="chart" style="min-height:300px"></div>
 <div class="insight" id="i1"></div>
</section>

<div class="filters" id="filters">
 <div class="ftitle">탐색 필터 — 2·3 영역에 적용</div>
 <label>교육<select id="fCourse"></select></label>
 <label>집단 기준<select id="fKey"><option value="">전체 응답자</option></select></label>
 <label>집단<select id="fVal" disabled><option value="">—</option></select></label>
 <label>의견 검색<input type="search" id="fQ" placeholder="예: 실습, 설치, 심화"></label>
 <button id="reset">초기화</button>
 <span class="state" id="state"></span>
</div>

<section class="live" id="s2">
 <div class="sh"><h2>2. 교육별 평가</h2><span class="badge live">필터 적용</span><span class="scope" id="scope2"></span></div>
 <div class="kpis" id="kpis2"></div>
 <div class="grid2"><div id="c2" class="chart"></div><div id="c3" class="chart"></div></div>
 <div class="insight" id="i2"></div>
</section>

<section class="live" id="s3">
 <div class="sh"><h2>3. 집단별 차이와 요구</h2><span class="badge live">필터 적용</span><span class="scope" id="scope3"></span></div>
 <div class="tabs3" id="cmpTabs"></div>
 <div class="grid2">
  <div id="c4" class="chart"></div>
  <div><table id="themeT"></table><div class="note">반복 의견은 정해 둔 키워드로 센 수입니다. 행을 누르면 해당 원문만 봅니다.</div></div>
 </div>
 <div class="insight" id="i3"></div>
 <div class="sh" style="margin-top:14px"><h2 style="font-size:1rem">근거 원문</h2><span class="scope" id="qcount"></span>
  <label style="font-size:.8rem;color:var(--muted);margin-left:auto"><input type="checkbox" id="rawT"> 정제 전 원문도 보기</label></div>
 <div class="quotes" id="quotes"></div>
</section>

<section class="fixed" id="s5">
 <div class="sh"><h2>추가 분석 · 직무·조직별로 다르게 느끼는 교육</h2><span class="badge fix">고정</span><span class="scope">기준: 응답 600건 전체 · 칸을 누르면 위 필터에 연결</span></div>
 <div class="tabs3" id="hmTabs"></div>
 <div id="c5" class="chart" style="min-height:430px"></div>
 <div class="insight">색은 <b>같은 교육을 들은 나머지 응답자 대비 차이</b>입니다(빨강일수록 낮음). 낮은 칸이 정말 직무 때문인지 보려고 <b>사전경험·수강방식 구성을 같게 맞춘 기대 점수</b>와 비교했습니다. 구성으로 설명되면 '구성 차이', 맞춘 뒤에도 0.2점 넘게 낮으면 '직무 고유'로 봅니다.</div>
 <table id="focusT" style="margin-top:12px"></table>
 <div class="grid2" style="margin-top:14px">
  <div id="c6" class="chart" style="min-height:360px"></div>
  <div><h3 style="font-size:.95rem;margin:4px 0 8px">내년도 기획 전 확인할 질문</h3><div id="qs"></div></div>
 </div>
 <p class="note">응답 8건 미만 칸은 참고용입니다. '기대 점수'는 같은 교육 나머지 응답자의 사전경험×수강방식별 평균을 이 집단 구성 비율로 가중한 값입니다.</p>
</section>

<section class="fixed" id="s4">
 <div class="sh"><h2>4. 내년도 개선 후보</h2><span class="badge fix">고정</span><span class="scope">기준: 응답 600건 전체 · 분석 결과로 정리</span></div>
 <div class="funnel"><div class="st">개선 후보 <b>5</b>개</div>→
  <div class="st">선정 기준: ① 점수 차이가 큼 ② 대상 교육·집단이 분명 ③ 원문 근거 확인</div>→<div class="st">먼저 검토 <b>3</b>개</div></div>
 <div class="cards" id="pick"></div>
 <div class="hold" id="hold"></div>
 <div class="insight">세 후보 모두 <b>평균 점수만으로 유지·폐지를 정하지 않고</b>, 점수 차이가 큰 집단의 원문을 근거로 했습니다. 카드의 <b>근거 원문 보기</b>를 누르면 필터가 맞춰져 2·3 영역에서 바로 확인할 수 있습니다.</div>
</section>
<p class="note">업무활용기대도는 교육 직후의 기대이며 실제 업무 성과가 아닙니다. 조건별(조직·직무 등) 응답률은 수강인원 정보가 없어 구할 수 없습니다.</p>
</main>
<script>__PLOTLY__</script>
<script>
const D=__DATA__;
const C=D.cols, R=D.rows.map(r=>Object.fromEntries(C.map((c,i)=>[c,r[i]])));
const P=D.prog.map(r=>Object.fromEntries(D.pcols.map((c,i)=>[c,r[i]])));
const S='전반만족도',U='업무활용기대도';
const KEYS=['사전경험수준','근속연수구간','직무군','소속조직','수강방식','강사구분'];
const ORD={'사전경험수준':['없음','기초 경험','업무 활용 경험'],'근속연수구간':['1년 미만','1~3년 미만','3~7년 미만','7년 이상']};
const courses=[...new Set(R.map(r=>r.교육명))].sort();
const THEME=Object.fromEntries(Object.entries(D.themes).map(([k,p])=>[k,new RegExp(p)]));
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const fmt=n=>n.toLocaleString('ko-KR');
const mean=(a,k)=>a.length?a.reduce((s,r)=>s+r[k],0)/a.length:NaN;
const f2=x=>isNaN(x)?'—':x.toFixed(2);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const vals=k=>ORD[k]||[...new Set(R.map(r=>r[k]))].sort();
function layout(extra){return Object.assign({margin:{l:10,r:10,t:40,b:40},paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',
 font:{family:'Apple SD Gothic Neo, Malgun Gothic, sans-serif',color:css('--text'),size:12},
 legend:{orientation:'h',y:-0.15},xaxis:{gridcolor:css('--line'),automargin:true},yaxis:{gridcolor:css('--line'),automargin:true}},extra)}
const cfg={displaylogo:false,responsive:true,modeBarButtonsToRemove:['lasso2d','select2d']};

/* ---------- 1. 고정 ---------- */
(function(){
 const t=D.tot, rate=t.resp/t.people*100;
 const k=[['교육 회차 수',t.sessions+'회',`${t.courses}개 과정 × 4회 · 총 ${t.hours}시간`],
  ['수강 연인원',fmt(t.people)+'명','중복 수강 포함 (고유 인원 아님)'],
  ['운영비',fmt(Math.round(t.cost/1e4))+'만원',`1인당 ${fmt(Math.round(t.cost/t.people))}원`],
  ['응답률',rate.toFixed(1)+'%',`응답 ${t.resp}건 ÷ 연인원 ${fmt(t.people)}명`]];
 document.getElementById('kpis').innerHTML=k.map(([l,v,n])=>`<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="n">${n}</div></div>`).join('');
 const by={};P.forEach(p=>{const b=by[p.교육명]??={n:0,cost:0,resp:0};b.n+=p.실제수강인원;b.cost+=p.운영비});
 R.forEach(r=>by[r.교육명].resp++);
 const names=Object.keys(by).sort((a,b)=>by[b].resp/by[b].n-by[a].resp/by[a].n);
 const rr=names.map(n=>by[n].resp/by[n].n*100), pc=names.map(n=>by[n].cost/by[n].n);
 Plotly.newPlot('c1',[
  {type:'bar',x:names,y:rr,name:'응답률(%)',marker:{color:names.map((n,i)=>rr[i]<50?css('--warn'):'#54A24B')},
   customdata:names.map(n=>[by[n].resp,by[n].n]),hovertemplate:'%{x}<br>응답률 %{y:.1f}%<br>%{customdata[0]}건 / %{customdata[1]}명<extra></extra>',
   text:rr.map(v=>v.toFixed(1)+'%'),textposition:'outside'},
  {type:'scatter',mode:'lines+markers',x:names,y:pc,name:'1인당 운영비(원)',yaxis:'y2',line:{color:'#F58518'},
   hovertemplate:'%{x}<br>1인당 %{y:,.0f}원<extra></extra>'}],
  layout({title:{text:'교육별 응답률(막대)과 1인당 운영비(선) — 응답률 높은 순',font:{size:13}},
   yaxis:{title:'응답률(%)',range:[0,85],gridcolor:css('--line')},yaxis2:{overlaying:'y',side:'right',title:'1인당 운영비(원)',showgrid:false,range:[0,60000]},
   shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:rate,y1:rate,line:{dash:'dot',color:css('--muted')}}],
   annotations:[{xref:'paper',x:0,y:rate,text:'전체 '+rate.toFixed(1)+'%',showarrow:false,yshift:9,xanchor:'left',font:{size:11,color:css('--muted')}}]}),cfg);
 document.getElementById('i1').innerHTML=`응답률은 전체 <b>${rate.toFixed(1)}%</b>입니다. <b>업무 자동화</b>는 1인당 운영비가 가장 높은데(약 5만원) 응답률은 46.7%로 가장 낮아, 이 교육의 점수는 응답하지 않은 53%를 고려해 해석해야 합니다.`;
})();

/* ---------- 필터 ---------- */
const st={course:'',gkey:'',gval:'',q:'',theme:'',cmp:'사전경험수준'};
const fC=document.getElementById('fCourse'),fK=document.getElementById('fKey'),fV=document.getElementById('fVal'),fQ=document.getElementById('fQ');
fC.innerHTML='<option value="">전체 교육</option>'+courses.map(c=>`<option>${c}</option>`).join('');
fK.innerHTML+=KEYS.map(k=>`<option>${k}</option>`).join('');
function fillVal(){fV.disabled=!st.gkey;fV.innerHTML=st.gkey?'<option value="">전체</option>'+vals(st.gkey).map(v=>`<option>${v}</option>`).join(''):'<option value="">—</option>';fV.value=st.gval}
fC.onchange=()=>{st.course=fC.value;render()};
fK.onchange=()=>{st.gkey=fK.value;st.gval='';fillVal();render()};
fV.onchange=()=>{st.gval=fV.value;render()};
let tm;fQ.oninput=()=>{clearTimeout(tm);tm=setTimeout(()=>{st.q=fQ.value.trim();st.theme='';render()},200)};
document.getElementById('reset').onclick=()=>setF({course:'',gkey:'',gval:'',q:''});
document.getElementById('rawT').onchange=e=>document.getElementById('quotes').classList.toggle('showraw',e.target.checked);
function setF(f){Object.assign(st,{theme:''},f);fC.value=st.course;fK.value=st.gkey;fillVal();fQ.value=st.q;render()}
const inGroup=r=>!st.gkey||!st.gval||r[st.gkey]===st.gval;
const txt=r=>r.정제_의견||'';
const qmatch=r=>(!st.q||txt(r).includes(st.q))&&(!st.theme||THEME[st.theme].test(txt(r)));

/* ---------- 2·3 ---------- */
function render(){
 const grp=R.filter(inGroup);                 // 집단 필터만
 const sub=grp.filter(r=>!st.course||r.교육명===st.course); // 교육+집단
 const gl=st.gkey&&st.gval?`${st.gkey}: ${st.gval}`:'전체 응답자';
 const cl=st.course||'전체 교육';
 document.getElementById('state').textContent=`${cl} · ${gl}${st.q?` · "${st.q}"`:''}`;
 document.getElementById('scope2').textContent=`${cl} · ${gl} · 응답 ${sub.length}건`;
 const gap=sub.filter(r=>r[U]>=4&&r[S]<=3);
 const allS=mean(R,S),allU=mean(R,U);
 document.getElementById('kpis2').innerHTML=[
  ['응답 수',fmt(sub.length)+'건',`자유의견 ${sub.filter(r=>r.정제_의견).length}건`],
  ['전반만족도 평균',f2(mean(sub,S)),`전체 ${f2(allS)}`],
  ['업무활용기대도 평균',f2(mean(sub,U)),`전체 ${f2(allU)}`],
  ['활용기대↑·만족↓ 비율',sub.length?(gap.length/sub.length*100).toFixed(1)+'%':'—',`활용 4점↑ & 만족 3점↓ ${gap.length}건 (전체 23.3%)`]
 ].map(([l,v,n])=>`<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="n">${n}</div></div>`).join('');

 // c2 교육별 평균 (집단 필터 반영)
 const by=courses.map(c=>{const a=grp.filter(r=>r.교육명===c);return {c,n:a.length,s:mean(a,S),u:mean(a,U)}}).filter(o=>o.n)
  .sort((a,b)=>(b.u-b.s)-(a.u-a.s));
 const lab=by.map(o=>`${o.c} (n=${o.n})`);
 const op=by.map(o=>!st.course||o.c===st.course?1:.3);
 Plotly.react('c2',[
  {type:'bar',orientation:'h',y:lab,x:by.map(o=>o.s),name:'전반만족도',marker:{color:'#4C78A8',opacity:op},hovertemplate:'%{y}<br>만족 %{x:.2f}<extra></extra>'},
  {type:'bar',orientation:'h',y:lab,x:by.map(o=>o.u),name:'업무활용기대도',marker:{color:'#F58518',opacity:op},
   customdata:by.map(o=>o.u-o.s),hovertemplate:'%{y}<br>활용기대 %{x:.2f}<br>차이 %{customdata:+.2f}<extra></extra>'}],
  layout({title:{text:`교육별 평균 (${gl}) — 활용기대−만족 차이 큰 순`,font:{size:13}},barmode:'group',
   xaxis:{range:[1,5],gridcolor:css('--line')},yaxis:{autorange:'reversed',automargin:true},height:380,margin:{l:10,r:10,t:40,b:30}}),cfg);

 // c3 히트맵
 const z=[1,2,3,4,5].map(u=>[1,2,3,4,5].map(s=>sub.filter(r=>r[U]===u&&r[S]===s).length));
 Plotly.react('c3',[{type:'heatmap',z,x:['1점','2점','3점','4점','5점'],y:['1점','2점','3점','4점','5점'],colorscale:'Blues',reversescale:true,
   text:z,texttemplate:'%{text}',hovertemplate:'만족 %{x} · 활용 %{y}<br>%{z}건<extra></extra>',showscale:false}],
  layout({title:{text:`점수 조합별 응답수 (${cl})`,font:{size:13}},xaxis:{title:'전반만족도'},yaxis:{title:'업무활용기대도'},height:380,
   shapes:[{type:'rect',x0:-.5,x1:2.5,y0:2.5,y1:4.5,line:{color:css('--warn'),width:2,dash:'dash'}}],
   annotations:[{x:1,y:4.5,text:'활용기대↑ 만족↓',showarrow:false,yshift:10,font:{color:css('--warn'),size:11}}],margin:{l:10,r:10,t:40,b:40}}),cfg);
 const top=by.slice().sort((a,b)=>(b.u-b.s)-(a.u-a.s))[0];
 document.getElementById('i2').innerHTML=st.course
  ?`<b>${cl}</b>(${gl}): 만족 <b>${f2(mean(sub,S))}</b> · 활용기대 <b>${f2(mean(sub,U))}</b>, 활용기대↑·만족↓ 구간이 <b>${sub.length?(gap.length/sub.length*100).toFixed(1):0}%</b>입니다.${sub.length<20?' 응답이 20건 미만이라 차이를 단정하기 어렵습니다.':''}`
  :`${gl} 기준으로 활용기대와 만족의 차이가 가장 큰 교육은 <b>${top?top.c:'—'}</b>(${top?(top.u-top.s>=0?'+':'')+(top.u-top.s).toFixed(2):''})입니다. 업무에 쓰고 싶지만 수업 만족이 낮은 교육은 진행 방식 개선 여지가 큽니다.`;

 // 3. 집단 비교
 document.getElementById('scope3').textContent=`${cl} · ${gl}${st.q?` · 검색 "${st.q}"`:''}`;
 document.getElementById('cmpTabs').innerHTML='<span class="scope" style="align-self:center">비교 기준</span>'+KEYS.map(k=>`<button aria-pressed="${k===st.cmp}" data-k="${k}">${k}</button>`).join('');
 document.querySelectorAll('#cmpTabs button').forEach(b=>b.onclick=()=>{st.cmp=b.dataset.k;render()});
 const base=R.filter(r=>!st.course||r.교육명===st.course).filter(r=>!st.gkey||!st.gval||st.gkey===st.cmp||r[st.gkey]===st.gval);
 const gs=vals(st.cmp).map(v=>{const a=base.filter(r=>r[st.cmp]===v);return {v,n:a.length,s:mean(a,S),u:mean(a,U)}}).filter(o=>o.n);
 const gx=gs.map(o=>`${o.v}<br>(n=${o.n})`);
 const hi=gs.map(o=>st.gkey===st.cmp&&st.gval&&o.v!==st.gval?.35:1);
 Plotly.react('c4',[
  {type:'bar',x:gx,y:gs.map(o=>o.s),name:'전반만족도',marker:{color:'#4C78A8',opacity:hi},text:gs.map(o=>f2(o.s)),textposition:'outside',hovertemplate:'%{x}<br>만족 %{y:.2f}<extra></extra>'},
  {type:'bar',x:gx,y:gs.map(o=>o.u),name:'업무활용기대도',marker:{color:'#F58518',opacity:hi},text:gs.map(o=>f2(o.u)),textposition:'outside',hovertemplate:'%{x}<br>활용 %{y:.2f}<extra></extra>'}],
  layout({title:{text:`${st.cmp}별 평균 (${cl})`,font:{size:13}},barmode:'group',yaxis:{range:[1,5.2],gridcolor:css('--line')},height:380,margin:{l:10,r:10,t:40,b:60}}),cfg);
 const ok=gs.filter(o=>o.n>=10);
 let i3='';
 if(ok.length>1){
  const lo=ok.reduce((a,b)=>(a.s+a.u)<(b.s+b.u)?a:b),hiG=ok.reduce((a,b)=>(a.s+a.u)>(b.s+b.u)?a:b);
  i3=`${cl}에서 ${st.cmp}별로 보면 <b>${lo.v}</b>(n=${lo.n})가 만족 ${f2(lo.s)} · 활용 ${f2(lo.u)}로 가장 낮고, <b>${hiG.v}</b>(n=${hiG.n})가 ${f2(hiG.s)} · ${f2(hiG.u)}로 가장 높습니다.`;
 } else i3=`응답 10건 이상인 집단이 부족해 비교가 어렵습니다.`;
 if(gs.some(o=>o.n<10)) i3+=' 응답 10건 미만 집단은 참고용으로만 봅니다.';

 // 반복 의견
 const tb=sub.filter(r=>!st.q||txt(r).includes(st.q));
 const th=Object.keys(THEME).map(k=>{const a=tb.filter(r=>THEME[k].test(txt(r)));return {k,n:a.length,s:mean(a,S),u:mean(a,U)}}).sort((a,b)=>b.n-a.n);
 const subS=mean(tb,S);
 document.getElementById('themeT').innerHTML='<tr><th>반복 의견</th><th class="num">언급</th><th class="num">비율</th><th class="num">만족</th><th class="num">활용</th></tr>'+
  th.map(o=>`<tr class="click${o.k===st.theme?' sel':''}" data-k="${o.k}"><td>${o.k}</td><td class="num">${o.n}</td><td class="num">${tb.length?(o.n/tb.length*100).toFixed(0):0}%</td>
   <td class="num${o.n>=5&&o.s<subS-.3?' lo':''}">${f2(o.s)}</td><td class="num">${f2(o.u)}</td></tr>`).join('')+
  `<tr><td class="scope">대상 응답 (만족 평균)</td><td class="num">${tb.length}</td><td></td><td class="num">${f2(subS)}</td><td class="num">${f2(mean(tb,U))}</td></tr>`;
 document.querySelectorAll('#themeT tr.click').forEach(tr=>tr.onclick=()=>{st.theme=st.theme===tr.dataset.k?'':tr.dataset.k;render()});
 const big=th.filter(o=>o.n>=5).sort((a,b)=>a.s-b.s)[0];
 if(th[0]&&th[0].n) i3+=` 가장 많이 반복된 의견은 <b>${th[0].k}</b>(${th[0].n}건)${big&&big.s<subS-.3?`, 만족이 특히 낮은 의견은 <b>${big.k}</b>(만족 ${f2(big.s)})`:''}입니다.`;
 document.getElementById('i3').innerHTML=i3;

 // 원문
 const qs=sub.filter(r=>r.정제_의견&&qmatch(r));
 document.getElementById('qcount').textContent=`${qs.length}건${st.theme?` · 의견 "${st.theme}"`:''}${qs.length>80?' (처음 80건 표시)':''}`;
 const hl=s=>{let h=esc(s);if(st.q)h=h.split(esc(st.q)).join(`<mark>${esc(st.q)}</mark>`);
  if(st.theme)h=h.replace(new RegExp(D.themes[st.theme],'g'),m=>`<mark>${m}</mark>`);return h};
 document.getElementById('quotes').innerHTML=qs.length?qs.slice(0,80).map(r=>`<div class="q"><div class="m"><span class="sc s">만족 ${r[S]}</span><span class="sc u">활용 ${r[U]}</span>
  ${r.교육명} · ${r.교육회차ID} · ${r.수강방식} · ${r.직무군} · ${r.근속연수구간} · 경험 ${r.사전경험수준}</div>${hl(r.정제_의견)}
  ${r.자유의견!==r.정제_의견?`<div class="raw">원문: ${esc(r.자유의견)}</div>`:''}</div>`).join(''):'<div class="q">조건에 맞는 의견이 없습니다.</div>';
}

/* ---------- 추가 분석 (고정) ---------- */
(function(){
 const hs={dim:'직무군',m:'활용'};
 const draw=()=>{
  document.getElementById('hmTabs').innerHTML='<span class="scope" style="align-self:center">보기</span>'+
   [['직무군','활용'],['직무군','만족'],['소속조직','활용'],['소속조직','만족']].map(([d,m])=>
   `<button aria-pressed="${d===hs.dim&&m===hs.m}" data-d="${d}" data-m="${m}">${d} · ${m==='활용'?'업무활용기대도':'전반만족도'}</button>`).join('');
  document.querySelectorAll('#hmTabs button').forEach(b=>b.onclick=()=>{hs.dim=b.dataset.d;hs.m=b.dataset.m;draw()});
  const cs=D.cells.filter(c=>c.기준===hs.dim), xs=[...new Set(cs.map(c=>c.집단))].sort(), ys=courses;
  const get=(y,x)=>cs.find(c=>c.교육명===y&&c.집단===x);
  const z=ys.map(y=>xs.map(x=>{const c=get(y,x);return c?c[hs.m+'_차이']:null}));
  const tx=ys.map(y=>xs.map(x=>{const c=get(y,x);return c?`${c[hs.m].toFixed(2)}<br>n=${c.응답수}${c.응답수<8?'*':''}`:''}));
  const cd=ys.map(y=>xs.map(x=>{const c=get(y,x);return c?[c[hs.m+'_남는차이'],c.판단||'—']:['','']}));
  Plotly.react('c5',[{type:'heatmap',z,x:xs,y:ys,text:tx,texttemplate:'%{text}',customdata:cd,colorscale:'RdBu',reversescale:true,zmid:0,zmin:-1.2,zmax:1.2,
   colorbar:{title:{text:'나머지 대비'}},xgap:2,ygap:2,
   hovertemplate:'%{y} · %{x}<br>평균 %{text}<br>나머지 대비 %{z:+.2f}<br>구성 맞춘 뒤 남는 차이 %{customdata[0]:+.2f}<br>%{customdata[1]}<extra>누르면 원문 보기</extra>'}],
   layout({title:{text:`교육 × ${hs.dim}: ${hs.m==='활용'?'업무활용기대도':'전반만족도'} (* 응답 8건 미만)`,font:{size:13}},height:430,
    yaxis:{autorange:'reversed',automargin:true},xaxis:{side:'top',automargin:true},margin:{l:10,r:10,t:70,b:10}}),cfg);
 };
 draw();
 document.getElementById('c5').on('plotly_click',e=>{const p=e.points[0];
  setF({course:p.y,gkey:hs.dim,gval:p.x,q:''});document.getElementById('s3').scrollIntoView({behavior:'smooth'})});
 const kc={'직무 고유':'a','직무 고유(참고)':'a','환경 문제':'c','구성 차이':'b'};
 document.getElementById('focusT').innerHTML='<tr><th>교육 · 집단</th><th class="num">n</th><th class="num">만족 (나머지)</th><th class="num">활용 (나머지)</th><th>판단</th><th>해석과 대표 원문</th></tr>'+
  D.focus.map((f,i)=>`<tr class="click" data-i="${i}"><td><b>${f.course}</b><br><span class="scope">${f.key}: ${f.grp}</span></td><td class="num">${f.n}</td>
   <td class="num${f.s<f.sr-.4?' lo':''}">${f.s.toFixed(2)} (${f.sr.toFixed(2)})</td><td class="num${f.u<f.ur-.4?' lo':''}">${f.u.toFixed(2)} (${f.ur.toFixed(2)})</td>
   <td><span class="kind ${kc[f.kind]}">${f.kind}</span></td>
   <td>${f.note}<div class="scope" style="margin-top:3px">“${esc(f.qt)}” — ${f.qid} (만족 ${f.qs}·활용 ${f.qu})</div></td></tr>`).join('');
 document.querySelectorAll('#focusT tr.click').forEach(tr=>tr.onclick=()=>{const f=D.focus[tr.dataset.i];
  setF({course:f.course,gkey:f.key,gval:f.grp,q:''});document.getElementById('s3').scrollIntoView({behavior:'smooth'})});
 const jobs=[...new Set(D.tj.map(r=>r.직무군))].sort(), th=Object.keys(D.themes);
 const g=(j,t)=>D.tj.find(r=>r.직무군===j&&r.주제===t);
 Plotly.newPlot('c6',[{type:'heatmap',x:jobs,y:th,z:th.map(t=>jobs.map(j=>g(j,t).배율)),text:th.map(t=>jobs.map(j=>g(j,t).언급)),
  texttemplate:'%{text}',colorscale:'Oranges',zmin:0,zmax:3,xgap:2,ygap:2,colorbar:{title:{text:'전체 대비 배율'}},
  hovertemplate:'%{x} · %{y}<br>%{text}건 · 전체 평균의 %{z:.2f}배<extra></extra>'}],
  layout({title:{text:'직무군별 반복 의견 (숫자=건수, 진할수록 그 직무에서 많이 언급)',font:{size:13}},height:360,
   yaxis:{autorange:'reversed',automargin:true},xaxis:{automargin:true},margin:{l:10,r:10,t:40,b:10}}),cfg);
 document.getElementById('c6').on('plotly_click',e=>{const p=e.points[0];
  setF({course:'',gkey:'직무군',gval:p.x,q:'',theme:p.y});document.getElementById('s3').scrollIntoView({behavior:'smooth'})});
 document.getElementById('qs').innerHTML=D.questions.map((q,i)=>`<div class="qbox"><b>Q${i+1}. ${q.q}</b>
  <div><span class="kind b">자료로 알 수 있는 점</span> ${q.known}</div><div style="margin-top:4px"><span class="kind a">아직 모르는 점</span> ${q.unknown}</div></div>`).join('');
})();

/* ---------- 4. 고정 ---------- */
(function(){
 const card=(c,i)=>`<div class="cand${c.pick?' pick':''}"><div class="rk">${c.pick?`선정 ${i+1}`:'보류'} · 후보 ${c.id}</div><h3>${c.title}</h3>
  <div class="t">대상: <b>${c.course}</b> · 집단: ${c.group}</div>
  <h4>개선 내용</h4><ul><li>${c.action}</li></ul>
  <h4>근거</h4><ul>${c.evidence.map(e=>`<li>${e}</li>`).join('')}</ul>
  ${c.reason?`<h4>보류 이유</h4><ul><li>${c.reason}</li></ul>`:''}
  <h4>실행 전 확인</h4><ul>${c.check.map(e=>`<li>${e}</li>`).join('')}</ul>
  <button data-i="${c.id}">근거 원문 보기 ↑</button></div>`;
 document.getElementById('pick').innerHTML=D.cands.filter(c=>c.pick).map(card).join('');
 document.getElementById('hold').innerHTML=D.cands.filter(c=>!c.pick).map(card).join('');
 document.querySelectorAll('.cand button').forEach(b=>b.onclick=()=>{const c=D.cands.find(x=>x.id==b.dataset.i);setF(c.filt);document.getElementById('s2').scrollIntoView({behavior:'smooth'})});
})();
render();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>location.reload());
</script></body></html>"""

out = HTML.replace("__PLOTLY__", PLOTLY).replace("__DATA__", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
(RES / "training_review.html").write_text(out, encoding="utf-8")
print("saved", round(len(out.encode()) / 1e6, 2), "MB")
