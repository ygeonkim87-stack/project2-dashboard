"""14회차 추가실습: 교육별 워드클라우드 → 원문 탐색 + '좋다' 용법 + 사전경험별 언급률 (오프라인 HTML)"""
from pathlib import Path
import json
import re
import pandas as pd
import plotly
from kiwipiepy import Kiwi

RES = Path(__file__).resolve().parent
df = pd.read_csv(RES / "training_tokens.csv", encoding="utf-8-sig")
df = df[df["정제_의견"].notna()].reset_index(drop=True)
STOP = [l.split("\t")[0] for l in (RES / "stopwords.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
kiwi = Kiwi()
POS = {"NNG", "NNP", "VV", "VA"}

# 응답마다 기본형 → 원문 위치(하이라이트용)
recs = []
for r in df.itertuples():
    spans = {}
    for t in kiwi.tokenize(r.정제_의견):
        tag = t.tag.split("-")[0]
        if tag in POS:
            lem = t.form + ("다" if tag in ("VV", "VA") else "")
            spans.setdefault(lem, []).append([t.start, t.len])
    # 문장 경계 → 문장별 기본형 목록 (연관어는 '같은 문장' 기준)
    bounds = [m.end() for m in re.finditer(r"[.!?](\s+|$)", r.정제_의견)] or [len(r.정제_의견)]
    if bounds[-1] < len(r.정제_의견): bounds.append(len(r.정제_의견))
    ss = [[] for _ in bounds]
    for lem, sp in spans.items():
        for st, _ in sp:
            k = next(i for i, b in enumerate(bounds) if st < b)
            if lem not in ss[k]: ss[k].append(lem)
    recs.append(dict(id=r.응답ID, c=r.교육명, e=r.사전경험수준, j=r.직무군, s=int(r.전반만족도), u=int(r.업무활용기대도),
                     t=r.정제_의견, sp=spans, sb=bounds, ss=ss))

# ---------- 2. '좋다' 용법 (업무 자동화) ----------
T2 = "업무 자동화"
def sents(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
use_rows = []
for r in df[(df["교육명"] == T2) & df["토큰_전"].fillna("").str.split().map(lambda t: "좋다" in t)].itertuples():
    ss = [s for s in sents(r.정제_의견) if "좋" in s]
    pos = [s for s in ss if re.search(r"좋았|좋은|좋네|좋습니다", s)]
    req = [s for s in ss if re.search(r"좋겠|면 좋|좋을", s)]
    cat = ("두 용법 모두" if pos and req else "긍정 경험에만 사용" if pos else
           "개선을 바라는 데만 사용" if req else "판단 어려움")
    use_rows.append(dict(응답ID=r.응답ID, 용법=cat, 문장=" / ".join(ss), 원문=r.정제_의견))
use = pd.DataFrame(use_rows)
use.to_csv(RES / "good_usage_automation.csv", index=False, encoding="utf-8-sig")
CATS = ["긍정 경험에만 사용", "개선을 바라는 데만 사용", "두 용법 모두", "판단 어려움"]
usage = [dict(cat=c, n=int((use["용법"] == c).sum()),
              ex=use[use["용법"] == c][["응답ID", "문장"]].head(3).values.tolist()) for c in CATS]
print(use["용법"].value_counts())

# ---------- 3. 엑셀: 사전경험 없음 vs 업무 활용 경험 ----------
T3, G = "엑셀 보고서 작성", ["없음", "업무 활용 경험"]
ex = df[(df["교육명"] == T3) & df["토큰_후"].fillna("").str.strip().ne("")]
grp = {g: ex[ex["사전경험수준"] == g] for g in G}
den = {g: len(v) for g, v in grp.items()}
cand = []
for w in {w for t in ex["토큰_후"] for w in t.split()}:
    n = {g: int(v["토큰_후"].str.split().map(lambda t: w in t).sum()) for g, v in grp.items()}
    if max(n.values()) >= 3:
        cand.append(dict(단어=w, 없음_건수=n[G[0]], 경험_건수=n[G[1]],
                         없음_언급률=round(n[G[0]] / den[G[0]] * 100, 1), 경험_언급률=round(n[G[1]] / den[G[1]] * 100, 1)))
cand = pd.DataFrame(cand)
cand["차이(경험-없음)"] = cand["경험_언급률"] - cand["없음_언급률"]
cand = cand.sort_values("차이(경험-없음)", key=abs, ascending=False)
cand.to_csv(RES / "excel_experience_word_gap.csv", index=False, encoding="utf-8-sig")
# 원문을 읽고 교육 기획에 해석할 만한 단어 선택
PICK = {"쉽다": "'저는 쉬운 편이었다' — 수준이 낮게 느껴짐",
        "심화": "대용량 표·여러 파일 등 심화 과정 요청",
        "기초": "'기초 설명을 줄여 달라'(경험) vs '기초 자료'(없음)",
        "배우다": "'새로 배운 부분이 적었다', '처음 배우는 분들에게는'",
        "갱신": "반복 보고서 자동 갱신 실습 요청",
        "넘어가다": "'질문하려는 사이 다음 화면으로 넘어갔다' — 진도가 빠름",
        "질문": "질문할 시간·기회 부족",
        "자료": "사전·복습용 자료 요청",
        "설명": "'함수 설명이 빨라' 등 설명 속도",
        "어렵다": "따라가기 어려웠음"}
dumb = cand[cand["단어"].isin(PICK)].copy()
dumb["해석"] = dumb["단어"].map(PICK)
dumb = dumb.sort_values("차이(경험-없음)")
print(dumb.to_string(index=False))
def first(g, w):
    s = grp[g][grp[g]["토큰_후"].str.split().map(lambda t: w in t)]
    return [[r.응답ID, r.정제_의견] for r in s.head(3).itertuples()]
gap = dict(course=T3, groups=G, den=den, rows=dumb.to_dict("records"),
           focus="심화", ev=first(G[1], "심화"), ev2=first(G[0], "넘어가다"))

payload = dict(recs=recs, stop=STOP, courses=sorted(df["교육명"].unique()), usage=usage, usage_course=T2,
               usage_total=len(use), gap=gap)
PLOTLY = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text(encoding="utf-8")

HTML = r"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>교육 의견 키워드 탐색</title>
<style>
:root{--bg:#f4f6fb;--card:#fff;--text:#1b1f2a;--muted:#5f6675;--line:#e2e7f2;--blue:#1428A0;--blue2:#5B7BD8;--soft:#eef2fc;--mark:#ffe9a8;--orange:#E8730C}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#12141b;--card:#1b1e27;--text:#e7e9ef;--muted:#a1a7b5;--line:#2c3140;--blue:#8fa6ff;--blue2:#6f86d9;--soft:#222842;--mark:#5c4a00;--orange:#ffa35c}}
:root[data-theme="dark"]{--bg:#12141b;--card:#1b1e27;--text:#e7e9ef;--muted:#a1a7b5;--line:#2c3140;--blue:#8fa6ff;--blue2:#6f86d9;--soft:#222842;--mark:#5c4a00;--orange:#ffa35c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;line-height:1.55}
main{max-width:1180px;margin:0 auto;padding:26px 16px 60px}h1{font-size:1.5rem;margin:0}
.sub{color:var(--muted);font-size:.9rem;margin:4px 0 18px}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px}
.sh{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin-bottom:10px}.sh h2{font-size:1.1rem;margin:0}
.tag{font-size:.75rem;font-weight:700;color:var(--blue);background:var(--soft);padding:2px 9px;border-radius:999px}
.ctrl{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin-bottom:12px}
label{display:flex;flex-direction:column;font-size:.75rem;color:var(--muted);gap:3px}
select,button,input{font:inherit;font-size:.9rem;color:var(--text);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:6px 10px}
.seg button{border-radius:0;margin-left:-1px}.seg button:first-child{border-radius:8px 0 0 8px}.seg button:last-child{border-radius:0 8px 8px 0}
.seg button[aria-pressed=true]{background:var(--blue);color:#fff;border-color:var(--blue)}
.grid{display:grid;grid-template-columns:1.45fr 1fr;gap:14px}@media(max-width:900px){.grid{grid-template-columns:1fr}}
#cloud{width:100%;display:block;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:var(--card)}
#net{width:100%;display:block}.vwrap{position:relative}.netbox{border:1px solid var(--line);border-radius:12px;padding:10px}
.subh{font-weight:700;color:var(--blue);font-size:.95rem}
.tip{position:absolute;pointer-events:none;display:none;max-width:290px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:.8rem;line-height:1.5;box-shadow:0 6px 18px rgba(20,40,160,.14);z-index:5}
.tip .tm,.tm{color:var(--muted);font-size:.75rem}.hw{color:var(--blue)}
.legend{display:flex;justify-content:flex-end;gap:16px;flex-wrap:wrap;font-size:.8rem;font-weight:700;margin-bottom:4px}.legend small{font-weight:400}
.list{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chip{border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:.82rem;cursor:pointer;background:var(--bg)}
.chip b{color:var(--blue);font-variant-numeric:tabular-nums}.chip.on{background:var(--blue);color:#fff;border-color:var(--blue)}.chip.on b{color:#fff}
.det h3{margin:0 0 2px;font-size:1.25rem;color:var(--blue)}.det .n{font-size:.88rem;color:var(--muted);margin-bottom:8px}
.quotes{max-height:470px;overflow:auto;border:1px solid var(--line);border-radius:10px}
.q{padding:9px 12px;border-bottom:1px solid var(--line);font-size:.88rem}.q .m{font-size:.75rem;color:var(--muted)}
mark{background:var(--mark);color:inherit;border-radius:3px;padding:0 1px}
.note{font-size:.8rem;color:var(--muted);margin-top:8px}
.insight{background:var(--soft);border-radius:10px;padding:10px 14px;font-size:.9rem;margin-top:10px}.insight b{color:var(--blue)}
.ev{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;margin-top:10px}
.evc{border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:.85rem}.evc h4{margin:0 0 6px;font-size:.85rem}
.evc p{margin:4px 0}.evc .id{color:var(--muted);font-size:.75rem}
.chart{width:100%;min-height:330px}
</style></head><body><main>
<h1>교육 의견 키워드 탐색</h1>
<p class="sub">사내 교육 8개 과정 · 의견 588건 · 교육용 가상 데이터 · 글자 크기 = 그 단어를 언급한 응답 수 · 불용어: <span id="stopl"></span></p>

<section>
 <div class="sh"><h2>1. 교육별 워드클라우드에서 원문 읽기</h2><span class="tag">공통</span></div>
 <div class="ctrl">
  <label>교육<select id="course"></select></label>
  <label>토큰<span class="seg" id="mode"><button data-m="after" aria-pressed="true">불용어 처리 후</button><button data-m="before" aria-pressed="false">처리 전</button></span></label>
  <label>단어 찾기<input id="find" list="wl" placeholder="예: 실습"><datalist id="wl"></datalist></label>
  <button id="clear">선택 해제</button>
 </div>
 <div class="legend" id="legend"></div>
 <div class="vwrap"><svg id="cloud" viewBox="0 0 1000 700" role="img" aria-label="빈도 구간으로 묶은 워드클라우드"></svg><div class="tip" id="tip"></div></div>
 <div class="note">글자 크기 = 언급 응답 수 · 오른쪽 위일수록 많이 언급 · 점선에 마우스를 올리면 구간 기준이 보입니다 · 단어를 누르면 연관이 강할수록 진한 파랑, 연관 없으면 회색</div>
 <div class="grid" style="margin-top:14px">
  <div class="vwrap netbox"><div class="subh" id="netH">연관어 3단계 네트워크</div><svg id="net" viewBox="-1.32 -1.22 2.64 2.44" role="img" aria-label="선택 단어 연관어 네트워크"></svg><div class="tip" id="tip2"></div>
   <div class="note">같은 문장에 함께 쓰인 단어 · 1단계 6개 → 2단계 각 2개 → 3단계 각 1개 · 선에 마우스를 올리면 의미와 예문 · 원을 누르면 그 단어로 이동</div></div>
  <div class="det"><h3 id="wTitle">—</h3><div class="n" id="wN"></div><div class="quotes" id="quotes"></div></div>
 </div>
 <div class="list" id="chips"></div>
</section>

<section>
 <div class="sh"><h2>2. ‘좋다’는 칭찬일까, 요청일까?</h2><span class="tag">선택 2</span><span class="note" id="uTarget" style="margin:0"></span></div>
 <div id="cUse" class="chart"></div>
 <div class="ev" id="uEv"></div>
 <div class="insight" id="uIns"></div>
</section>

<section>
 <div class="sh"><h2>3. 같은 단어를 어느 집단이 더 많이 언급했을까?</h2><span class="tag">선택 3</span><span class="note" id="gTarget" style="margin:0"></span></div>
 <div id="cGap" class="chart" style="min-height:460px"></div>
 <div class="ev" id="gEv"></div>
 <div class="insight" id="gIns"></div>
</section>
</main>
<script>__PLOTLY__</script>
<script>
const D=__DATA__;
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const STOP=new Set(D.stop);
document.getElementById('stopl').textContent=D.stop.join(', ');
const W=1000,H=700,T=[0,.36,.62,1],BANDS=[[0,10,'많이 언급','상위 10'],[10,35,'보통','11~35위'],[35,90,'적게 언급','36위~']];
const BLUE=[20,40,160],LIGHT=[199,210,240],ALO=[170,186,236],GRAY='#d3d8e2',TC=['#1428A0','#5B7BD8','#A9B8E8'],ORANGE='#E8730C';
const FF='"Apple SD Gothic Neo","Malgun Gothic",sans-serif';
const NS='http://www.w3.org/2000/svg';
const mix=(a,b,q)=>`rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*q))})`;
const proj=(x,y)=>((W-x)/W+y/H)/2;
const cache={};
function data(){
 const key=st.course+'|'+st.mode;if(cache[key])return cache[key];
 const keep=w=>!(st.mode==='after'&&STOP.has(w));
 const rs=D.recs.filter(r=>r.c===st.course),cnt=new Map(),sents=[];
 rs.forEach(r=>{const u=new Set();r.ss.forEach((ls,k)=>{const s=new Set(ls.filter(keep));
   sents.push({set:s,text:r.t.slice(k?r.sb[k-1]:0,r.sb[k]).trim()});s.forEach(w=>u.add(w))});
  u.forEach(w=>cnt.set(w,(cnt.get(w)||0)+1))});
 const list=[...cnt.entries()].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
 const rank=new Map(list.map(([w],i)=>[w,i]));
 return cache[key]={rs,cnt,sents,list,rank,boxes:layout(list)};
}
const tierOf=(d,w)=>{const i=d.rank.get(w);return i==null?2:i<10?0:i<35?1:2};
function layout(list){
 const items=list.slice(0,90),hi=items[0][1],lo=items[items.length-1][1];
 const ctx=document.createElement('canvas').getContext('2d'),C=4,GW=W/C,GH=Math.ceil(H/C),occ=new Uint8Array(GW*GH);
 const free=(x,y,w,h)=>{for(let j=Math.floor(y/C);j<Math.ceil((y+h)/C);j++)for(let i=Math.floor(x/C);i<Math.ceil((x+w)/C);i++)if(occ[j*GW+i])return false;return true};
 const take=(x,y,w,h)=>{for(let j=Math.max(0,Math.floor(y/C)-1);j<Math.min(GH,Math.ceil((y+h)/C)+1);j++)for(let i=Math.max(0,Math.floor(x/C)-1);i<Math.min(GW,Math.ceil((x+w)/C)+1);i++)occ[j*GW+i]=1};
 const pts=[];for(let y=0;y<H;y+=6)for(let x=0;x<W;x+=6)pts.push([x,y]);
 let seed=7;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
 const out=[];
 BANDS.forEach(([s0,s1],bi)=>{const seg=items.slice(s0,s1);
  seg.forEach(([w,n],k)=>{
   const r=hi>lo?(n-lo)/(hi-lo):1,fs=Math.round(15+70*Math.pow(r,.9)),wt=bi===0?800:600;
   ctx.font=`${wt} ${fs}px ${FF}`;const tw=Math.ceil(ctx.measureText(w).width)+8,th=Math.ceil(fs*1.2)+4;
   const tt=T[bi]+(T[bi+1]-T[bi])*(k+.5)/seg.length;
   const cx=W*(1-tt)+(rnd()*.7-.35)*W*.5,cy=H*tt+(rnd()*.7-.35)*H*.5;
   const order=pts.map((p,i)=>[(p[0]+tw/2-cx)**2+(p[1]+th/2-cy)**2,i]).sort((a,b)=>a[0]-b[0]);
   for(const [,i] of order){const [x,y]=pts[i];if(x+tw>W||y+th>H)continue;
    const pc=[proj(x,y),proj(x+tw,y),proj(x,y+th),proj(x+tw,y+th)];
    if(Math.min(...pc)<T[bi]+.005||Math.max(...pc)>T[bi+1]-.005)continue;
    if(free(x,y,tw,th)){take(x,y,tw,th);out.push({w,n,r,fs,wt,x,y,tw,th,band:bi});break}}
  })});
 return out;
}
function bandPoly(t0,t1){
 const c=[[0,0],[W,0],[W,H],[0,H]],P=c.filter(([x,y])=>{const p=proj(x,y);return p>=t0-1e-9&&p<=t1+1e-9});
 [t0,t1].forEach(t=>{for(let i=0;i<4;i++){const [x1,y1]=c[i],[x2,y2]=c[(i+1)%4],p1=proj(x1,y1)-t,p2=proj(x2,y2)-t;
  if(p1*p2<0){const f=p1/(p1-p2);P.push([x1+(x2-x1)*f,y1+(y2-y1)*f])}}});
 const mx=P.reduce((a,p)=>a+p[0],0)/P.length,my=P.reduce((a,p)=>a+p[1],0)/P.length;
 return P.sort((a,b)=>Math.atan2(a[1]-my,a[0]-mx)-Math.atan2(b[1]-my,b[0]-mx)).map(p=>p.join(',')).join(' ');
}
function linePts(t){const s=2*t;return s<=1?[[W*(1-s),0],[W,H*s]]:[[0,H*(s-1)],[W*(2-s),H]]}
function assoc(d,w){const co=new Map();d.sents.forEach(s=>{if(s.set.has(w))s.set.forEach(x=>{if(x!==w)co.set(x,(co.get(x)||0)+1)})});
 const m=new Map();co.forEach((n,x)=>m.set(x,{n,s:n/Math.sqrt(d.cnt.get(w)*d.cnt.get(x))}));return m}
function showTip(el,box,ev,html){const r=box.getBoundingClientRect();el.innerHTML=html;el.style.display='block';
 let x=ev.clientX-r.left+14,y=ev.clientY-r.top+14;if(x+290>r.width)x=ev.clientX-r.left-294;el.style.left=Math.max(0,x)+'px';el.style.top=y+'px'}
const hideTip=el=>el.style.display='none';
function crayon(b){
 let seed=11;const rnd=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
 const cx=b.x+b.tw/2,cy=b.y+b.th/2,rx=b.tw/2+20,ry=b.th/2+15;let out='';
 for(let k=0;k<3;k++){const st0=rnd()*6.28,ph=rnd()*6.28,pts=[];
  for(let i=0;i<=70;i++){const t=st0+i/70*6.28*1.1,wob=1+.05*Math.sin(t*3+ph)+(rnd()-.5)*.03;
   pts.push(`${(cx+rx*wob*Math.cos(t)+k*1.5).toFixed(1)},${(cy+ry*wob*Math.sin(t)-k).toFixed(1)}`)}
  out+=`<polyline points="${pts.join(' ')}" fill="none" stroke="#d62828" stroke-width="${5+k}" stroke-linecap="round" stroke-linejoin="round" opacity="${.55+.12*k}" stroke-dasharray="${40+rnd()*30} ${2+rnd()*3}" filter="url(#crayon)"/>`}
 return out;
}
function drawCloud(){
 const d=data(),svg=document.getElementById('cloud'),tip=document.getElementById('tip'),bx=svg.parentNode;
 const items=d.list.slice(0,90);
 document.getElementById('legend').innerHTML=BANDS.map(([s0,s1,lab,rk],i)=>{const a=items[s0],b=items[Math.min(s1,items.length)-1];
  return a?`<span style="color:${TC[i]}">● ${lab} <small>(${rk} · ${a[1]}~${b[1]}건)</small></span>`:''}).reverse().join('');
 const A=st.word?assoc(d,st.word):null,amax=A&&A.size?Math.max(...[...A.values()].map(v=>v.s)):1;
 let h=`<defs><filter id="crayon" x="-10%" y="-30%" width="120%" height="160%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3.5" result="d"/><feComponentTransfer in="n" result="g"><feFuncA type="discrete" tableValues="1 1 0.35 1"/></feComponentTransfer><feComposite in="d" in2="g" operator="in"/></filter></defs>`;
 h+=`<rect width="${W}" height="${H}" fill="var(--card)"/>`;
 [0.07,0.035,0].forEach((a,i)=>{if(a)h+=`<polygon points="${bandPoly(T[i],T[i+1])}" fill="#1428A0" opacity="${a}"/>`});
 d.boxes.forEach(b=>{let fill;
  if(!A)fill=mix(LIGHT,BLUE,Math.pow(b.r,.7));
  else if(b.w===st.word)fill=ORANGE;
  else if(A.has(b.w))fill=mix(ALO,BLUE,Math.pow(A.get(b.w).s/amax,.6));
  else fill=GRAY;
  h+=`<text class="cw" data-w="${esc(b.w)}" x="${b.x+4}" y="${b.y+b.th/2+1}" dominant-baseline="central" font-size="${b.fs}" font-weight="${b.wt}" fill="${fill}" style="font-family:${FF.replace(/"/g,"'")};cursor:pointer">${esc(b.w)}</text>`});
 [1,2].forEach(i=>{const [p,q]=linePts(T[i]);
  h+=`<g class="bl" data-i="${i}"><line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="#9AA8D6" stroke-width="1.6" stroke-dasharray="7 7"/><line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="transparent" stroke-width="22" style="cursor:help"/></g>`});
 const sel=d.boxes.find(b=>b.w===st.word);if(sel)h+=crayon(sel);
 svg.innerHTML=h;
 svg.querySelectorAll('.cw').forEach(t=>{const b=d.boxes.find(x=>x.w===t.dataset.w);
  t.onclick=()=>select(b.w);
  t.onmousemove=ev=>{const a=A&&A.get(b.w);showTip(tip,bx,ev,`<b>${esc(b.w)}</b> · 응답 ${b.n}건 · ${BANDS[b.band][2]} 구간`+
   (A&&b.w!==st.word?`<br><span class="tm">${a?`‘${esc(st.word)}’와 같은 문장 ${a.n}번 · 연관 ${a.s>=.7?'강함':a.s>=.45?'보통':'약함'} (${a.s.toFixed(2)})`:`‘${esc(st.word)}’와 같은 문장에 나온 적 없음`}</span>`:'')+'<br><span class="tm">누르면 연관어·원문 보기</span>')};
  t.onmouseleave=()=>hideTip(tip)});
 svg.querySelectorAll('.bl').forEach(g=>{const i=+g.dataset.i,up=BANDS[i-1],dn=BANDS[i],a=items[up[0]],b=items[Math.min(up[1],items.length)-1],c=items[dn[0]],e=items[Math.min(dn[1],items.length)-1];
  const ln=g.firstChild;
  g.onmousemove=ev=>{ln.setAttribute('stroke','#1428A0');ln.setAttribute('stroke-width','3');
   showTip(tip,bx,ev,`<b>구간 경계</b><br>↗ 위쪽: <b style="color:${TC[i-1]}">${up[2]}</b> (${up[3]} · ${a[1]}~${b[1]}건)<br>↙ 아래쪽: <b style="color:${TC[i]}">${dn[2]}</b> (${dn[3]} · ${c?c[1]:'-'}~${e?e[1]:'-'}건)<br><span class="tm">언급 응답 수 순위로 나눈 선</span>`)};
  g.onmouseleave=()=>{ln.setAttribute('stroke','#9AA8D6');ln.setAttribute('stroke-width','1.6');hideTip(tip)}});
}
function drawNet(){
 const d=data(),svg=document.getElementById('net'),tip=document.getElementById('tip2'),bx=svg.parentNode,w0=st.word;
 document.getElementById('netH').innerHTML=w0?`‘<b>${esc(w0)}</b>’ 연관어 3단계 네트워크`:'연관어 3단계 네트워크';
 if(!w0||!d.cnt.has(w0)){svg.innerHTML=`<text x="0" y="0" text-anchor="middle" font-size=".07" fill="var(--muted)">워드클라우드에서 단어를 누르세요</text>`;return}
 const LV=new Map([[w0,0]]),par=new Map(),E=[];
 [[1,6],[2,2],[3,1]].forEach(([lv,k])=>{[...LV].filter(([,l])=>l===lv-1).forEach(([w])=>{
  const m=assoc(d,w);[...m].filter(([x,v])=>v.n>=2&&!LV.has(x)).sort((a,b)=>b[1].s-a[1].s).slice(0,k).forEach(([x,v])=>{LV.set(x,lv);par.set(x,w);E.push({a:w,b:x,n:v.n,s:v.s,lv})})})});
 const R={0:0,1:.42,2:.78,3:1.08},ang=new Map([[w0,0]]);
 const l1=[...LV].filter(([,l])=>l===1).map(([w])=>w);l1.forEach((w,i)=>ang.set(w,Math.PI/2-2*Math.PI*i/Math.max(1,l1.length)));
 [[2,.42],[3,0]].forEach(([lv,sp])=>[...LV].filter(([,l])=>l===lv-1).forEach(([p])=>{const ks=[...LV].filter(([x,l])=>l===lv&&par.get(x)===p).map(([x])=>x);
  ks.forEach((x,j)=>ang.set(x,ang.get(p)+(j-(ks.length-1)/2)*sp))}));
 const pos=w=>[R[LV.get(w)]*Math.cos(ang.get(w)),-R[LV.get(w)]*Math.sin(ang.get(w))];
 const EC={1:'#E8730C',2:'#F2A766',3:'#F7CFA6'};
 let h='';[.42,.78,1.08].forEach(r=>h+=`<circle r="${r}" fill="none" stroke="var(--line)" stroke-width=".004" stroke-dasharray=".01 .02"/>`);
 E.forEach((e,i)=>{const [x1,y1]=pos(e.a),[x2,y2]=pos(e.b),sw=.006+e.n*.0028;
  h+=`<g class="ed" data-i="${i}" style="cursor:help"><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${EC[e.lv]}" stroke-width="${sw}" stroke-linecap="round" opacity=".85"/><line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="transparent" stroke-width=".07"/></g>`});
 [...LV].forEach(([w,l])=>{const [x,y]=pos(w),n=d.cnt.get(w),t=tierOf(d,w),r={0:.11,1:.085,2:.07,3:.06}[l]+n*.0012;
  h+=`<g class="nd" data-w="${esc(w)}" style="cursor:pointer"><circle cx="${x}" cy="${y}" r="${r}" fill="${l===0?ORANGE:TC[t]}" stroke="var(--card)" stroke-width=".012"/><text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" font-size="${{0:.075,1:.052,2:.044,3:.04}[l]}" font-weight="700" fill="${l===0||t<2?'#fff':'#042C53'}" style="pointer-events:none;font-family:${FF.replace(/"/g,"'")}">${esc(w)}</text></g>`});
 svg.innerHTML=h;
 const stem=w=>w.endsWith('다')&&w.length>1?w.slice(0,-1):w;
 svg.querySelectorAll('.ed').forEach(g=>{const e=E[+g.dataset.i],ln=g.firstChild,sw=ln.getAttribute('stroke-width');
  const ex=(d.sents.find(s=>s.set.has(e.a)&&s.set.has(e.b))||{}).text||'';
  let hx=esc(ex);[e.a,e.b].forEach(w=>{hx=hx.split(esc(stem(w))).join(`<b class="hw">${esc(stem(w))}</b>`)});
  g.onmousemove=ev=>{ln.setAttribute('stroke','#1428A0');ln.setAttribute('opacity','1');ln.setAttribute('stroke-width',+sw+.012);
   showTip(tip,bx,ev,`<b>${esc(e.a)} ↔ ${esc(e.b)}</b><br><span class="tm">같은 문장에 ${e.n}번 함께 · 연관 ${e.s>=.7?'강함':e.s>=.45?'보통':'약함'} (${e.s.toFixed(2)}) · ${e.lv}단계</span><br>“${hx}”`)};
  g.onmouseleave=()=>{ln.setAttribute('stroke',EC[e.lv]);ln.setAttribute('opacity','.85');ln.setAttribute('stroke-width',sw);hideTip(tip)}});
 svg.querySelectorAll('.nd').forEach(g=>{g.onclick=()=>select(g.dataset.w);
  g.onmousemove=ev=>showTip(tip,bx,ev,`<b>${esc(g.dataset.w)}</b> · 응답 ${d.cnt.get(g.dataset.w)}건 · ${LV.get(g.dataset.w)}단계<br><span class="tm">누르면 이 단어 중심으로 보기</span>`);
  g.onmouseleave=()=>hideTip(tip)});
}
function hl(r,w){const sp=(r.sp[w]||[]).slice().sort((a,b)=>a[0]-b[0]);let out='',p=0;
 sp.forEach(([s,l])=>{if(s<p)return;out+=esc(r.t.slice(p,s))+'<mark>'+esc(r.t.slice(s,s+l))+'</mark>';p=s+l});return out+esc(r.t.slice(p))}
function showWord(){
 const d=data(),w=st.word;
 document.getElementById('wTitle').textContent=w||'단어를 선택하세요';
 if(!w){document.getElementById('wN').innerHTML=`<b>${st.course}</b> 의견 ${d.rs.length}건 · 워드클라우드나 아래 목록에서 단어를 누르면 원문이 나옵니다`;document.getElementById('quotes').innerHTML='';return}
 const hitR=d.rs.filter(r=>r.sp[w]);
 document.getElementById('wN').innerHTML=`<b>${st.course}</b> 의견 ${d.rs.length}건 중 <b>${hitR.length}건</b>(${(hitR.length/d.rs.length*100).toFixed(1)}%)이 언급`+(st.mode==='after'&&STOP.has(w)?' · 불용어로 처리 후 그림에는 없음':'');
 document.getElementById('quotes').innerHTML=hitR.map(r=>`<div class="q"><div class="m">${r.id} · ${r.j} · 경험 ${r.e} · 만족 ${r.s} · 활용 ${r.u}</div>${hl(r,w)}</div>`).join('')||'<div class="q">언급한 응답이 없습니다.</div>';
}
function chips(){const d=data();document.getElementById('wl').innerHTML=d.list.map(([w])=>`<option value="${esc(w)}">`).join('');
 document.getElementById('chips').innerHTML='<span class="tm" style="align-self:center">상위 40개</span>'+d.list.slice(0,40).map(([w,n])=>`<span class="chip${w===st.word?' on':''}" data-w="${esc(w)}">${esc(w)} <b>${n}</b></span>`).join('');
 document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>select(c.dataset.w))}
function select(w){st.word=st.word===w?null:w;drawAll()}
function drawAll(){drawCloud();drawNet();showWord();chips()}
const st={course:'업무 자동화',mode:'after',word:null};
const selC=document.getElementById('course');
selC.innerHTML=D.courses.map(c=>`<option${c===st.course?' selected':''}>${c}</option>`).join('');
selC.onchange=()=>{st.course=selC.value;st.word=null;drawAll()};
document.querySelectorAll('#mode button').forEach(b=>b.onclick=()=>{st.mode=b.dataset.m;
 document.querySelectorAll('#mode button').forEach(x=>x.setAttribute('aria-pressed',x===b));st.word=null;drawAll()});
document.getElementById('find').onchange=e=>{const w=e.target.value.trim();if(w&&data().cnt.has(w)){st.word=w;drawAll()}};
document.getElementById('clear').onclick=()=>{st.word=null;drawAll()};
drawAll();

const cfg={displaylogo:false,responsive:true};
const lay=x=>Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:'Apple SD Gothic Neo, Malgun Gothic, sans-serif',color:css('--text')},margin:{l:10,r:30,t:40,b:40}},x);

/* 2. 좋다 */
(function(){
 const U=D.usage,tot=D.usage_total;
 document.getElementById('uTarget').textContent=`대상 교육: ${D.usage_course} · ‘좋다’ 포함 응답 ${tot}건 (응답당 1건)`;
 const col={'긍정 경험에만 사용':'#1428A0','개선을 바라는 데만 사용':'#E8730C','두 용법 모두':'#7B61D9','판단 어려움':'#9aa3b5'};
 Plotly.newPlot('cUse',[{type:'bar',orientation:'h',y:U.map(u=>u.cat),x:U.map(u=>u.n),marker:{color:U.map(u=>col[u.cat])},
  text:U.map(u=>`${u.n}건 (${(u.n/tot*100).toFixed(0)}%)`),textposition:'outside',cliponaxis:false,
  hovertemplate:'%{y}: %{x}건<extra></extra>'}],
  lay({title:{text:`${D.usage_course} — ‘좋다’의 용법 (응답 ${tot}건)`,font:{size:14}},yaxis:{autorange:'reversed',automargin:true},
   xaxis:{title:'응답 수',gridcolor:css('--line'),range:[0,Math.max(...U.map(u=>u.n))*1.25]},height:330}),cfg);
 document.getElementById('uEv').innerHTML=U.filter(u=>u.n).map(u=>`<div class="evc"><h4 style="color:${col[u.cat]}">${u.cat} · ${u.n}건</h4>`+
  u.ex.map(([id,s])=>`<p>“${esc(s).replace(/(좋[가-힣]*)/g,'<mark>$1</mark>')}”<br><span class="id">${id}</span></p>`).join('')+'</div>').join('');
 const p=U[0].n,q=U[1].n+U[2].n;
 document.getElementById('uIns').innerHTML=`‘좋다’ ${tot}건 중 <b>${p}건은 칭찬</b>(“구성이 좋았어요”), <b>${q}건은 요청</b>(“설치를 확인해 주셨으면 좋겠습니다”)에 쓰였습니다. 큰 글자 하나에 두 뜻이 섞여 있어 불용어로 뺐고, 요청은 ‘설치·확인·공유’ 같은 다른 단어로 읽는 편이 정확합니다.`;
})();

/* 3. 사전경험별 언급률 */
(function(){
 const G=D.gap,[a,b]=G.groups,rows=G.rows;
 document.getElementById('gTarget').textContent=`대상 교육: ${G.course} · 분모 = 분석 가능한 의견 수 (${a} ${G.den[a]}건, ${b} ${G.den[b]}건)`;
 const y=rows.map(r=>r.단어);
 const ln={type:'scatter',mode:'lines',x:[],y:[],line:{color:css('--line'),width:6},hoverinfo:'skip',showlegend:false};
 rows.forEach(r=>{ln.x.push(r.없음_언급률,r.경험_언급률,null);ln.y.push(r.단어,r.단어,null)});
 const pt=(k,kc,name,color)=>({type:'scatter',mode:'markers+text',name:`${name} (n=${G.den[name]})`,x:rows.map(r=>r[k]),y,
  marker:{size:15,color,line:{color:'#fff',width:1.5}},text:rows.map(r=>`${r[kc]}건`),textposition:k.startsWith('없음')?'middle left':'middle right',
  textfont:{size:11,color},customdata:rows.map(r=>[r[kc],G.den[name],r.해석]),
  hovertemplate:`%{y} · ${name}<br>%{x:.1f}% (%{customdata[0]}건 / %{customdata[1]}건)<br>%{customdata[2]}<extra></extra>`});
 Plotly.newPlot('cGap',[ln,pt('없음_언급률','없음_건수',a,'#E8730C'),pt('경험_언급률','경험_건수',b,'#1428A0')],
  lay({title:{text:`${G.course} — 사전경험 ‘${a}’ vs ‘${b}’ 단어별 언급률`,font:{size:14}},height:460,
   xaxis:{title:'언급률 (그 단어를 언급한 응답 ÷ 집단 의견 수, %)',ticksuffix:'%',gridcolor:css('--line'),range:[-6,52]},
   yaxis:{automargin:true},legend:{orientation:'h',y:-.18},
   shapes:[{type:'rect',xref:'paper',x0:0,x1:1,yref:'y',y0:y.indexOf(G.focus)-.45,y1:y.indexOf(G.focus)+.45,fillcolor:'rgba(20,40,160,.07)',line:{width:0},layer:'below'}]}),cfg);
 const box=(t,ev,c)=>`<div class="evc"><h4 style="color:${c}">${t}</h4>`+ev.map(([id,s])=>`<p>“${esc(s)}”<br><span class="id">${id}</span></p>`).join('')+'</div>';
 const f=rows.find(r=>r.단어===G.focus);
 document.getElementById('gEv').innerHTML=box(`‘${G.focus}’ — ${b} ${f.경험_건수}건 · ${a} ${f.없음_건수}건`,G.ev,'#1428A0')+box(`‘넘어가다’ — ${a}에서만 언급`,G.ev2,'#E8730C');
 document.getElementById('gIns').innerHTML=`<b>업무 활용 경험자</b>는 ‘쉽다·심화·기초·갱신’을 더 많이 썼습니다. 원문을 보면 “기초 설명을 줄이고”, “대용량 표를 다루는 심화 과정” 요청입니다. 반대로 <b>경험이 없는 수강자</b>는 ‘넘어가다·질문·자료·설명’이 많아 진도가 빠르고 따라갈 자료가 필요했습니다. 같은 교육 안에서 요구가 정반대라 <b>수준별 분반</b>을 검토할 근거가 됩니다.`;
})();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>location.reload());
</script></body></html>"""
out = HTML.replace("__PLOTLY__", PLOTLY).replace("__DATA__", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/"))
(RES / "training_keywords.html").write_text(out, encoding="utf-8")
print("saved", round(len(out.encode()) / 1e6, 2), "MB")
