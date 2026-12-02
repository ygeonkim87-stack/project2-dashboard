"""14회차 시안: (1) 빈도 구간별로 묶은 워드클라우드 (2) 선택 단어 연관어 네트워크 — 예시 PNG"""
from pathlib import Path
from collections import Counter
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon
from PIL import Image, ImageDraw, ImageFont
from kiwipiepy import Kiwi

RES = Path(__file__).resolve().parent
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
COURSE, WORD = "업무 자동화", "설치"
STOP = {l.split("\t")[0] for l in (RES / "stopwords.txt").read_text(encoding="utf-8").splitlines() if l.strip()}
df = pd.read_csv(RES / "training_tokens.csv", encoding="utf-8-sig")
a = df[(df["교육명"] == COURSE) & df["정제_의견"].notna()]
kiwi = Kiwi()
POS = {"NNG", "NNP", "VV", "VA"}

# 문장 단위 토큰 (연관어는 '같은 문장'에서 함께 쓰인 단어)
sent_sets, resp_sets = [], []
for t in a["정제_의견"]:
    rs = set()
    for s in re.split(r"(?<=[.!?])\s+", t):
        ss = set()
        for k in kiwi.tokenize(s):
            tag = k.tag.split("-")[0]
            if tag in POS:
                w = k.form + ("다" if tag in ("VV", "VA") else "")
                if w not in STOP:
                    ss.add(w)
        sent_sets.append(ss); rs |= ss
    resp_sets.append(rs)
cnt = Counter(w for s in resp_sets for w in s)
items = cnt.most_common(90)

# 선택 단어와의 연관도 (같은 문장 수 / √(두 단어 응답 수)) — 0이면 연관 없음
co_sel = Counter(x for st in sent_sets if WORD in st for x in st if x != WORD)
ASSOC = {x: n / np.sqrt(cnt[WORD] * cnt[x]) for x, n in co_sel.items()}
AMAX = max(ASSOC.values())
GRAY = (214, 218, 226)

# ---------- (1) 빈도 구간: 상위 10 / 11~35위 / 36위~ ----------
BANDS = [(0, 10, "많이 언급"), (10, 35, "보통"), (35, 90, "적게 언급")]
BLUE, LIGHT = np.array([20, 40, 160]), np.array([199, 210, 240])
W, H = 1000, 700
# 대각선(오른쪽 위→왼쪽 아래)을 세 띠로 나눔: 경계 t=0.30, 0.62
T = [0, 0.36, 0.62, 1.0]
def band_poly(t0, t1):
    f = lambda t: [(W * (1 - t) * 2, 0), (0, H * t * 2)]  # x/W + y/H = 2(1-?) 형태의 대각선
    def line(t):  # x/W + (1 - y/H) ... 오른쪽 위 꼭짓점에서 거리 t인 선
        s = 2 * t
        return [(W * (1 - min(s, 1)) , 0) if s <= 1 else (0, H * (s - 1)), (W, H * min(s, 1)) if s <= 1 else (W * (s - 1), H)]
    p0, p1 = line(t0), line(t1)
    pts = [p0[0], p0[1]]
    if t0 < .5 < t1:
        pass
    corners = [(W, H), (0, 0)]
    poly = [p0[0], p1[0], p1[1], p0[1]]
    if t0 < 0.5 <= t1: poly = [p0[0], (0, 0), p1[0], p1[1], (W, H), p0[1]]
    return poly

img = Image.new("RGB", (W, H), "white")
dr = ImageDraw.Draw(img)
occ = np.zeros((H, W), bool)
ys, xs = np.mgrid[0:H:3, 0:W:3]; xs, ys = xs.ravel(), ys.ravel()
proj = ((W - xs) / W + ys / H) / 2      # 0 = 오른쪽 위, 1 = 왼쪽 아래
hi, lo = items[0][1], items[-1][1]
rng = np.random.default_rng(3)
placed = []
for bi, (s0, s1, _) in enumerate(BANDS):
    seg = items[s0:s1]
    inband = (proj >= T[bi] + 0.015) & (proj <= T[bi + 1] - 0.015)
    for k, (w, c) in enumerate(seg):
        r = (c - lo) / (hi - lo)
        font = ImageFont.truetype(FONT, int(15 + 70 * r ** 0.9), index=6 if bi == 0 else 4)
        x0, y0, x1, y1 = dr.textbbox((0, 0), w, font=font)
        tw, th = x1 - x0 + 8, y1 - y0 + 8
        tt = T[bi] + (T[bi + 1] - T[bi]) * (k + .5) / len(seg)
        cx = W * (1 - tt) + rng.uniform(-.35, .35) * W * .5
        cy = H * tt + rng.uniform(-.35, .35) * H * .5
        cand = np.where(inband & (proj + 0 <= 1))[0]
        order = cand[np.argsort((xs[cand] + tw / 2 - cx) ** 2 + (ys[cand] + th / 2 - cy) ** 2)]
        for i in order:
            x, y = xs[i], ys[i]
            if x + tw > W or y + th > H: continue
            pcs = [((W - px) / W + py / H) / 2 for px, py in ((x, y), (x + tw, y), (x, y + th), (x + tw, y + th))]
            if min(pcs) < T[bi] + .005 or max(pcs) > T[bi + 1] - .005: continue
            if not occ[y:y + th, x:x + tw].any():
                if w == WORD:
                    col = (232, 115, 12); SEL_BOX = (x, y, tw, th)
                elif w in ASSOC:   # 연관 강할수록 진한 삼성 블루
                    q = (ASSOC[w] / AMAX) ** 0.6
                    col = tuple(int(v) for v in np.array([170, 186, 236]) + (BLUE - np.array([170, 186, 236])) * q)
                else:
                    col = GRAY
                dr.text((x + 4 - x0, y + 4 - y0), w, font=font, fill=col)
                occ[max(0, y - 2):y + th + 2, max(0, x - 2):x + tw + 2] = True
                break

# 선택 단어에 빨간 크레파스 동그라미 (손으로 그린 듯: 반지름 흔들림 + 여러 겹 + 끊김 질감)
def crayon_circle(base, box, color=(214, 40, 40), seed=11):
    x, y, w, h = box
    cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2 + 22, h / 2 + 16
    rg = np.random.default_rng(seed)
    over = Image.new("RGBA", base.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    for k in range(4):                                  # 4겹 덧칠
        start = rg.uniform(0, 2 * np.pi)
        ts = np.linspace(start, start + 2 * np.pi * 1.12, 260)   # 한 바퀴 조금 넘게 (끝이 겹치게)
        wob = 1 + 0.05 * np.sin(ts * 3 + rg.uniform(0, 6)) + rg.normal(0, .012, ts.size).cumsum() * .15
        px = cx + rx * wob * np.cos(ts) + rg.normal(0, 1.2, ts.size) + k * 1.5
        py = cy + ry * wob * np.sin(ts) + rg.normal(0, 1.2, ts.size) - k
        for i in range(ts.size - 1):
            if rg.random() < 0.06:                       # 크레파스 끊김
                continue
            a = int(rg.uniform(150, 235))
            od.line([(px[i], py[i]), (px[i + 1], py[i + 1])], fill=color + (a,), width=int(rg.integers(5, 9)))
    # 종이 질감: 선 위 일부를 흰 점으로 긁기
    arr = np.array(over)
    m = (arr[..., 3] > 0) & (rg.random(arr.shape[:2]) < 0.18)
    arr[m, 3] = (arr[m, 3] * 0.35).astype(np.uint8)
    out = base.convert("RGBA"); out.alpha_composite(Image.fromarray(arr))
    return out.convert("RGB")

cloud = crayon_circle(img, SEL_BOX)

# ---------- (2) 연관어 네트워크 ----------
co = Counter(x for s in sent_sets if WORD in s for x in s if x != WORD)
nb = []
for x, n in co.items():
    if n >= 2:
        nb.append((x, n, n / np.sqrt(cnt[WORD] * cnt[x])))   # 같은 문장 수 / √(두 단어 응답 수)
nb = sorted(nb, key=lambda z: -z[2])[:10]
print(WORD, cnt[WORD], [(x, n, round(s, 2)) for x, n, s in nb])
rank = {w: i for i, (w, _) in enumerate(cnt.most_common())}
def tier(w):
    i = rank.get(w, 999); return 0 if i < 10 else 1 if i < 35 else 2
TC = ["#1428A0", "#5B7BD8", "#A9B8E8"]

font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
fig = plt.figure(figsize=(19, 8), facecolor="#F4F6FB")
ax1 = fig.add_axes([0.02, 0.06, 0.52, 0.8]); ax2 = fig.add_axes([0.57, 0.06, 0.41, 0.8])
pyy, pxx = np.mgrid[0:H, 0:W]
pp = ((W - pxx) / W + pyy / H) / 2
shade = np.ones((H, W, 3))
for bi, alpha in enumerate([.07, .035, 0]):
    m = (pp >= T[bi]) & (pp < T[bi + 1])
    shade[m] = 1 - alpha * (1 - np.array([20, 40, 160]) / 255)
arr = np.asarray(cloud).astype(float) / 255
ax1.imshow(np.minimum(arr, shade))
for t in T[1:3]:
    s2 = 2 * t
    p0, p1 = ((W * (1 - s2), 0), (W, H * s2)) if s2 <= 1 else ((0, H * (s2 - 1)), (W * (2 - s2), H))
    ax1.plot([p0[0], p1[0]], [p0[1], p1[1]], ls=(0, (5, 5)), color="#9AA8D6", lw=1.2)
for bi, (_, _, lab) in enumerate(BANDS):
    rng_lab = f"{items[BANDS[bi][0]][1]}~{items[min(BANDS[bi][1], len(items)) - 1][1]}건"
    ax1.text(1 - bi * 0.30, 1.012, f"● {lab} ({['상위 10', '11~35위', '36위~'][bi]} · {rng_lab})", transform=ax1.transAxes,
             ha="right", fontsize=10.5, color=TC[bi], fontweight="bold")
ax1.set_xlim(0, W); ax1.set_ylim(H, 0); ax1.set_xticks([]); ax1.set_yticks([])
for sp in ax1.spines.values(): sp.set_color("#E3E8F4")
ax1.set_title(f"① ‘{WORD}’ 선택 시 — 연관 강할수록 진한 파랑, 연관 없으면 회색\n", loc="left", fontsize=16, fontweight="bold", color="#1428A0")

# 3단계 연관어 네트워크: 1단계 6개 → 각 2개 → 각 1개 (이미 나온 단어 제외)
def assoc(w, exclude, k):
    co = Counter(x for st in sent_sets if w in st for x in st if x != w)
    sc = [(x, n, n / np.sqrt(cnt[w] * cnt[x])) for x, n in co.items() if n >= 2 and x not in exclude]
    return sorted(sc, key=lambda z: -z[2])[:k]
LV = {WORD: 0}; parent = {}; edges = []
for lvl, k in ((1, 6), (2, 2), (3, 1)):
    for w in [x for x, l in LV.items() if l == lvl - 1]:
        for x, n, s in assoc(w, set(LV), k):
            LV[x] = lvl; parent[x] = w; edges.append((w, x, n, lvl))
print({l: [w for w, v in LV.items() if v == l] for l in range(4)})
# 동심원 배치: 자식은 부모 각도 근처에
ang = {WORD: 0.0}; R = {0: 0, 1: 0.42, 2: 0.78, 3: 1.08}
l1 = [w for w, l in LV.items() if l == 1]
for i, w in enumerate(l1):
    ang[w] = np.pi / 2 - 2 * np.pi * i / len(l1)
for lvl, spread in ((2, 0.42), (3, 0.0)):
    for par in [w for w, l in LV.items() if l == lvl - 1]:
        kids = [x for x in LV if parent.get(x) == par and LV[x] == lvl]
        for j, x in enumerate(kids):
            ang[x] = ang[par] + (j - (len(kids) - 1) / 2) * spread
pos = {w: (R[LV[w]] * np.cos(ang[w]), R[LV[w]] * np.sin(ang[w])) for w in LV}
ax2.set_xlim(-1.3, 1.3); ax2.set_ylim(-1.25, 1.25); ax2.set_aspect("equal"); ax2.axis("off")
for r in (0.42, 0.78, 1.08):
    ax2.add_patch(plt.Circle((0, 0), r, fill=False, ls=(0, (2, 4)), color="#D5DCEF", lw=1))
for lv, r in ((1, .42), (2, .78), (3, 1.08)):
    ax2.text(r * np.cos(np.radians(-58)), r * np.sin(np.radians(-58)), f"{lv}단계", fontsize=8.5, color="#9AA8D6")
EC = {1: "#E8730C", 2: "#F2A766", 3: "#F7CFA6"}
for a, b, n, lvl in edges:
    ax2.plot(*zip(pos[a], pos[b]), color=EC[lvl], lw=1 + n * .7, alpha=.85, zorder=2, solid_capstyle="round")
    mx, my = [(u + v) / 2 for u, v in zip(pos[a], pos[b])]
    ax2.text(mx, my, f"{n}", fontsize=8, color="#B4570A", ha="center", va="center",
             bbox=dict(boxstyle="round,pad=.12", fc="white", ec="none"), zorder=3)
NS = {0: 1500, 1: 1050, 2: 760, 3: 560}
for w, (x, y) in pos.items():
    l = LV[w]
    c = "#E8730C" if l == 0 else TC[tier(w)]
    ax2.scatter([x], [y], s=NS[l] + cnt[w] * 25, color=c, zorder=4, edgecolor="white", lw=2, alpha=1 if l < 3 else .9)
    ax2.text(x, y, w, ha="center", va="center", zorder=5, fontsize={0: 15, 1: 11.5, 2: 10, 3: 9}[l], fontweight="bold",
             color="white" if (l == 0 or tier(w) < 2) else "#1B1F2A")
ax2.set_title(f"② ‘{WORD}’를 누르면 — 연관어 3단계 네트워크 (같은 문장 기준)", loc="left", fontsize=16, fontweight="bold", color="#1428A0")
ax2.text(-1.28, -1.24, "1단계: 설치와 함께 쓰인 6개 → 2단계: 각 단어의 연관어 2개 → 3단계: 그 단어의 연관어 1개 (앞에서 나온 단어 제외)\n선 숫자 = 같은 문장에 함께 나온 횟수 · 바깥으로 갈수록 연한 선 · 원 색 = 왼쪽 빈도 구간",
         fontsize=9.5, color="#6B7280", va="bottom")
fig.suptitle("워드클라우드 구체화 시안 — 빈도 구간 묶기 + 선택 단어 연관어 네트워크", fontsize=14, color="#374151", y=.985)
out = RES / "graphs" / "preview_band_network.png"
plt.savefig(out, dpi=140, facecolor=fig.get_facecolor())
print("saved", out)

# ---------- 인터랙티브 시안용 데이터: 선마다 의미(함께 나온 횟수 + 예문) ----------
import json
sent_txt = [s for t in df[(df["교육명"] == COURSE) & df["정제_의견"].notna()]["정제_의견"] for s in re.split(r"(?<=[.!?])\s+", t)]
def example(p, q):
    for st, tx in zip(sent_sets, sent_txt):
        if p in st and q in st:
            return tx
net = dict(word=WORD,
           nodes=[dict(w=w, lv=LV[w], n=cnt[w], tier=tier(w), x=round(pos[w][0], 3), y=round(pos[w][1], 3)) for w in LV],
           edges=[dict(a=a_, b=b_, n=n, lv=lv, ex=example(a_, b_),
                       s=round(n / np.sqrt(cnt[a_] * cnt[b_]), 2)) for a_, b_, n, lv in edges])
(RES / "preview_network.json").write_text(json.dumps(net, ensure_ascii=False), encoding="utf-8")
print(json.dumps(net, ensure_ascii=False))
