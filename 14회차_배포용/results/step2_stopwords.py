"""14회차 2: 불용어 비교(직접 선정 vs 분석기 내장) → 적용, 워드클라우드 전후 비교"""
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from wordcloud import WordCloud
from kiwipiepy import Kiwi
from kiwipiepy.utils import Stopwords

BASE = Path(__file__).resolve().parent.parent
RES = BASE / "results"
GRAPH = RES / "graphs"
GRAPH.mkdir(exist_ok=True)
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"

df = pd.read_csv(RES / "feedback_tokens.csv", encoding="utf-8-sig")
kiwi = Kiwi()
POS = {"NNG": "명사", "NNP": "명사", "VV": "동사", "VA": "형용사"}

# Kiwi 토큰을 (어간, 품사)와 함께 다시 추출 — 내장 불용어는 (어간, 품사) 단위
def tok(text):
    if pd.isna(text) or not str(text).strip():
        return []
    out = []
    for t in kiwi.tokenize(str(text)):
        tag = t.tag.split("-")[0]
        if tag in POS:
            out.append((t.form + ("다" if tag in ("VV", "VA") else ""), t.form, tag))
    return out

toks = df["정제_의견"].map(tok)

# A. 직접 선정: 어느 의견에나 쓰이는 일반 표현 (개선·요구 파악에 정보가 적음)
CUSTOM = {
    "좋다": "칭찬('좋았다')과 요청('좋겠다') 모두에 쓰여 방향을 알 수 없음",
    "있다": "'~할 수 있다' 같은 보조 표현",
    "하다": "'~했으면 합니다' 같은 문장 끝 표현",
    "같다": "'~것 같다' 추측 표현",
    "되다": "'도움이 됐다·이해됐다' 앞말에 뜻이 있음",
    "교육": "모든 의견이 교육에 대한 것",
    "부분": "'~한 부분' 지시 표현",
    "생각": "'~해볼 생각' 계획 표현",
    "내용": "무엇의 내용인지 앞말에 뜻이 있음",
    "방법": "무엇의 방법인지 앞말에 뜻이 있음",
    "다음": "'다음에는' 시점 표현",
    "보다": "'써보다·해보다' 보조 표현",
    "비하다": "'~에 비해' 비교 표현",
}
# B. Kiwi 내장 불용어 (Mecab-ko는 내장 목록이 없어 같은 목록을 공유)
BUILTIN = Stopwords().stopwords

df["토큰_전"] = toks.map(lambda xs: " ".join(w for w, _, _ in xs))
df["토큰_후_직접"] = toks.map(lambda xs: " ".join(w for w, _, _ in xs if w not in CUSTOM))
df["토큰_후_내장"] = toks.map(lambda xs: " ".join(w for w, f, t in xs if (f, t) not in BUILTIN))


def docfreq(col):
    return Counter(w for s in df[col].fillna("") for w in set(s.split()))


before, after_c, after_b = docfreq("토큰_전"), docfreq("토큰_후_직접"), docfreq("토큰_후_내장")
top30 = [w for w, _ in before.most_common(30)]
cmp = pd.DataFrame([{"단어": w, "언급 응답 수": before[w],
                     "직접 선정 제거": "제거" if w not in after_c else "",
                     "Kiwi 내장 제거": "제거" if w not in after_b else ""} for w in top30])
print(cmp.to_string(index=False))
only_b = sorted({w for w in before if w not in after_b and w in after_c}, key=lambda w: -before[w])
print("내장 목록만 제거한 단어:", [(w, before[w]) for w in only_b[:15]])
cmp.to_csv(RES / "stopword_compare.csv", index=False, encoding="utf-8-sig")

# 적용: 직접 선정 목록
STOP = CUSTOM
(RES / "stopwords.txt").write_text("\n".join(f"{w}\t# {why}" for w, why in STOP.items()) + "\n", encoding="utf-8")
df["토큰_후"] = df["토큰_후_직접"]
keep = [c for c in df.columns if c not in ("토큰_후_직접", "토큰_후_내장", "Kiwi_단어", "Mecab_단어")]
df[keep].to_csv(RES / "training_tokens.csv", index=False, encoding="utf-8-sig")
after = after_c

# 순위 변화
rb = {w: i + 1 for i, (w, _) in enumerate(before.most_common())}
ra = {w: i + 1 for i, (w, _) in enumerate(after.most_common())}
rank = pd.DataFrame([{"단어": w, "언급 응답 수": before[w], "처리 전 순위": rb[w],
                      "처리 후 순위": ra.get(w, "제거")} for w in set(list(before)[:0]) | {w for w, _ in before.most_common(20)} | {w for w, _ in after.most_common(20)}])
rank["순위 상승"] = rank.apply(lambda r: r["처리 전 순위"] - r["처리 후 순위"] if r["처리 후 순위"] != "제거" else None, axis=1)
rank = rank.sort_values("처리 전 순위")
rank.to_csv(RES / "rank_change.csv", index=False, encoding="utf-8-sig")
print(rank.to_string(index=False))

# 워드클라우드 — 많이 언급될수록 오른쪽 위 · 크고 진한 삼성 블루(#1428A0), 적을수록 왼쪽 아래 · 작고 연하게
from PIL import Image, ImageDraw, ImageFont

BLUE, LIGHT = np.array([0x14, 0x28, 0xA0]), np.array([0xC7, 0xD2, 0xF0])
W, H, STEP, PAD = 1000, 700, 3, 4


def gradient_cloud(freq, n=110):
    items = freq.most_common(n)
    hi, lo = items[0][1], items[-1][1]
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    occ = np.zeros((H, W), bool)
    ys, xs = np.mgrid[0:H:STEP, 0:W:STEP]
    xs, ys = xs.ravel(), ys.ravel()
    rng = np.random.default_rng(7)
    diag = np.array([-W, H]) / np.hypot(W, H)          # 오른쪽 위 → 왼쪽 아래 방향
    perp = np.array([H, W]) / np.hypot(W, H)           # 대각선에 수직인 방향
    for i, (w, c) in enumerate(items):
        r = (c - lo) / (hi - lo) if hi > lo else 1
        font = ImageFont.truetype(FONT, int(15 + 90 * r ** 0.9), index=6 if r > 0.35 else 4)
        x0, y0, x1, y1 = draw.textbbox((0, 0), w, font=font)
        tw, th = x1 - x0 + PAD * 2, y1 - y0 + PAD * 2
        # 순위대로 대각선 위 목표 지점 (1위 = 오른쪽 위, 꼴찌 = 왼쪽 아래) + 옆으로 퍼뜨림
        t = i / (len(items) - 1)
        spread = (0.30 + 0.25 * np.sin(np.pi * t)) * np.hypot(W, H) / 2
        cx, cy = np.array([W, 0]) + diag * t * np.hypot(W, H) + perp * rng.uniform(-1, 1) * spread * (0.2 + t * (1 - t) * 3)
        cx, cy = np.clip(cx, tw / 2, W - tw / 2), np.clip(cy, th / 2, H - th / 2)
        order = np.argsort((xs + tw / 2 - cx) ** 2 + (ys + th / 2 - cy) ** 2)
        for k in order:
            x, y = xs[k], ys[k]
            if x + tw > W or y + th > H:
                continue
            if not occ[y:y + th, x:x + tw].any():
                col = tuple(int(v) for v in LIGHT + (BLUE - LIGHT) * r ** 0.7)
                draw.text((x + PAD - x0, y + PAD - y0), w, font=font, fill=col)
                occ[max(0, y - 2):y + th + 2, max(0, x - 2):x + tw + 2] = True
                break
    return img


font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
fig, axes = plt.subplots(1, 2, figsize=(18, 7.6), facecolor="#F4F6FB")
for ax, (title, sub, freq) in zip(axes, [("불용어 처리 전", "명사·동사·형용사 전체", before),
                                         ("불용어 처리 후", f"일반 표현 {len(STOP)}개 제외", after)]):
    ax.imshow(gradient_cloud(freq))
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#E3E8F4")
    ax.set_title(f"{title}\n", fontsize=20, fontweight="bold", color="#1428A0", loc="left", pad=4)
    ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=12, color="#6B7280")
    ax.text(1, 1.015, "많이 언급 ↗", transform=ax.transAxes, ha="right", fontsize=11, color="#1428A0", fontweight="bold")
    ax.text(0, -0.045, "↙ 적게 언급", transform=ax.transAxes, ha="left", fontsize=11, color="#9AA8D6")
fig.suptitle("교육 의견 워드클라우드 — 글자 크기·색 진하기 = 언급한 응답 수 (응답 600건)", fontsize=15, color="#374151", y=0.99)
plt.tight_layout(rect=(0.01, 0, 0.99, 0.95))
plt.savefig(GRAPH / "wordcloud_before_after.png", dpi=150, facecolor=fig.get_facecolor())
print("saved")
