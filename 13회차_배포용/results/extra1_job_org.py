"""13회차 추가실습 1 (심화): 교육 × 직무군·소속조직 비교, 다른 요인 분리, 직무별 의견 주제"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.graph_objects as go

RES = Path(__file__).resolve().parent
df = pd.read_csv(RES / "feedback_cleaned.csv", encoding="utf-8-sig")
df["t"] = df["정제_의견"].fillna("")
S, U = "전반만족도", "업무활용기대도"
THEMES = json.loads((RES / "themes.json").read_text(encoding="utf-8"))

# ---------- 1. 셀 표 + 2. 요인 분리 ----------
def expected(cell, rest, m):
    """나머지 응답자의 (사전경험 × 수강방식)별 평균을 이 집단의 구성 비율로 가중 → 구성이 같다면 기대되는 점수"""
    tot = 0.0
    for (e, mode), k in cell.groupby(["사전경험수준", "수강방식"]).size().items():
        r = rest[(rest["사전경험수준"] == e) & (rest["수강방식"] == mode)]
        if len(r) < 3:
            r = rest[rest["사전경험수준"] == e]
        if len(r) == 0:
            r = rest
        tot += k * r[m].mean()
    return tot / len(cell)

rows = []
for dim in ["직무군", "소속조직"]:
    for (c, g), cell in df.groupby(["교육명", dim]):
        rest = df[(df["교육명"] == c) & (df[dim] != g)]
        row = dict(기준=dim, 교육명=c, 집단=g, 응답수=len(cell))
        for m, k in ((S, "만족"), (U, "활용")):
            mu, sd = cell[m].mean(), cell[m].std(ddof=1)
            se = sd / np.sqrt(len(cell)) if len(cell) > 1 else np.nan
            ex = expected(cell, rest, m)
            row.update({f"{k}": round(mu, 2), f"{k}_나머지": round(rest[m].mean(), 2),
                        f"{k}_차이": round(mu - rest[m].mean(), 2),
                        f"{k}_95%하한": round(mu - 1.96 * se, 2), f"{k}_95%상한": round(mu + 1.96 * se, 2),
                        f"{k}_구성반영기대": round(ex, 2),
                        f"{k}_구성설명분": round(ex - rest[m].mean(), 2),
                        f"{k}_남는차이": round(mu - ex, 2)})
        row["업무활용경험_비율"] = round((cell["사전경험수준"] == "업무 활용 경험").mean() * 100)
        row["온라인_비율"] = round((cell["수강방식"] == "실시간 온라인").mean() * 100)
        row["외부강사_비율"] = round((cell["강사구분"] == "외부강사").mean() * 100)
        rows.append(row)
cells = pd.DataFrame(rows)

def judge(r):
    if r["응답수"] < 8:
        return "참고(응답 8건 미만)"
    low = min(r["만족_차이"], r["활용_차이"])
    if low > -0.4:
        return ""
    k = "만족" if r["만족_차이"] <= r["활용_차이"] else "활용"
    left = r[f"{k}_남는차이"]
    sig = r[f"{k}_95%상한"] < r[f"{k}_나머지"]
    if left > -0.2:
        return "구성 차이로 대부분 설명"
    return "직무·조직 고유 차이 가능" + (" (신뢰구간도 낮음)" if sig else " (신뢰구간 겹침)")
cells["판단"] = cells.apply(judge, axis=1)
cells.to_csv(RES / "extra1_cells.csv", index=False, encoding="utf-8-sig")

flag = cells[(cells["응답수"] >= 5) & ((cells["만족_차이"] <= -0.4) | (cells["활용_차이"] <= -0.4))]
show = ["기준", "교육명", "집단", "응답수", "만족", "만족_나머지", "만족_남는차이", "활용", "활용_나머지", "활용_남는차이",
        "업무활용경험_비율", "온라인_비율", "판단"]
pd.set_option("display.width", 250)
print(flag.sort_values(["기준", "활용_차이"])[show].to_string(index=False))

# ---------- 3. 직무별 의견 주제 ----------
tj = []
for g, a in df.groupby("직무군"):
    w = a[a["t"] != ""]
    for k, p in THEMES.items():
        m = w["t"].str.contains(p)
        tj.append(dict(직무군=g, 주제=k, 언급=int(m.sum()), 의견수=len(w), 비율=round(m.mean() * 100, 1)))
tj = pd.DataFrame(tj)
allr = {k: df["t"].str.contains(p).sum() / (df["t"] != "").sum() * 100 for k, p in THEMES.items()}
tj["전체비율"] = tj["주제"].map(allr).round(1)
tj["배율"] = (tj["비율"] / tj["전체비율"]).round(2)
tj.to_csv(RES / "extra1_theme_by_job.csv", index=False, encoding="utf-8-sig")
print(tj[(tj["배율"] >= 1.5) & (tj["언급"] >= 5)].sort_values("배율", ascending=False).to_string(index=False))

# ---------- 그래프 ----------
fig = go.Figure()
btn = []
combos = [(d, m) for d in ["직무군", "소속조직"] for m in ("만족", "활용")]
for i, (dim, k) in enumerate(combos):
    sub = cells[cells["기준"] == dim]
    zt = sub.pivot(index="교육명", columns="집단", values=f"{k}_차이")
    nt = sub.pivot(index="교육명", columns="집단", values="응답수").reindex_like(zt)
    vt = sub.pivot(index="교육명", columns="집단", values=k).reindex_like(zt)
    txt = [[f"{v:.2f}<br>n={int(n)}" if n == n else "" for v, n in zip(vr, nr)] for vr, nr in zip(vt.values, nt.values)]
    fig.add_heatmap(z=zt.values, x=list(zt.columns), y=list(zt.index), text=txt, texttemplate="%{text}",
                    colorscale="RdBu", zmid=0, zmin=-1.2, zmax=1.2, visible=(i == 0),
                    customdata=nt.values, colorbar=dict(title="나머지 대비<br>차이"),
                    hovertemplate="%{y} · %{x}<br>평균 %{text}<br>같은 교육 나머지 대비 %{z:+.2f}<extra></extra>")
    nm = "전반만족도" if k == "만족" else "업무활용기대도"
    btn.append(dict(label=f"{dim} · {nm}", method="update",
                    args=[{"visible": [j == i for j in range(len(combos))]},
                          {"title": f"교육 × {dim}: {nm} (색 = 같은 교육 나머지 응답자 대비 차이)"}]))
fig.update_layout(updatemenus=[dict(buttons=btn, x=1, xanchor="right", y=1.12)],
                  title="교육 × 직무군: 전반만족도 (색 = 같은 교육 나머지 응답자 대비 차이)",
                  height=560, template="plotly_white", font_family="Apple SD Gothic Neo, sans-serif",
                  yaxis=dict(autorange="reversed"))
f2 = go.Figure(go.Heatmap(
    z=tj.pivot(index="주제", columns="직무군", values="배율").values,
    x=sorted(tj["직무군"].unique()), y=list(tj.pivot(index="주제", columns="직무군", values="배율").index),
    text=tj.pivot(index="주제", columns="직무군", values="언급").values, texttemplate="%{text}건",
    colorscale="Oranges", zmin=0, zmax=3,
    hovertemplate="%{x} · %{y}<br>%{text}건 · 전체 대비 %{z:.2f}배<extra></extra>", colorbar=dict(title="전체 대비 배율")))
f2.update_layout(title="직무군별 반복 의견 (숫자 = 언급 건수, 색 = 전체 평균 대비 배율)", height=480,
                 template="plotly_white", font_family="Apple SD Gothic Neo, sans-serif")
with open(RES / "graphs" / "04_extra1_job_org.html", "w", encoding="utf-8") as f:
    f.write(fig.to_html(include_plotlyjs="cdn"))
    f.write(f2.to_html(include_plotlyjs=False, full_html=False))
print("saved")
