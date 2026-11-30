"""13회차: 전반만족도 x 업무활용기대도 조합별 응답수 히트맵 (교육 선택 드롭다운)"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

RES = Path(__file__).resolve().parent
df = pd.read_csv(RES / "feedback_with_program.csv", encoding="utf-8-sig")
S, U = "전반만족도", "업무활용기대도"
pts = list(range(1, 6))

def grid(sub):
    return pd.crosstab(sub[U], sub[S]).reindex(index=pts, columns=pts, fill_value=0)

names = ["전체"] + sorted(df["교육명"].unique())
fig = go.Figure()
rows = []
for i, n in enumerate(names):
    sub = df if n == "전체" else df[df["교육명"] == n]
    g = grid(sub)
    fig.add_heatmap(z=g.values, x=[f"{p}점" for p in pts], y=[f"{p}점" for p in pts],
                    text=g.values, texttemplate="%{text}", colorscale="Blues", visible=(i == 0),
                    hovertemplate="만족 %{x} · 활용기대 %{y}<br>%{z}건<extra></extra>",
                    colorbar=dict(title="응답수"))
    gap = sub[(sub[U] >= 4) & (sub[S] <= 3)]
    rows.append({"교육명": n, "응답수": len(sub),
                 "활용4+·만족3-(건)": len(gap), "비율(%)": round(len(gap) / len(sub) * 100, 1),
                 "그중 만족2점(건)": int((gap[S] == 2).sum())})
    if n != "전체":
        print(n); print(g.iloc[::-1])

zone = pd.DataFrame(rows).sort_values("비율(%)", ascending=False)
print(zone.to_string(index=False))
zone.to_csv(RES / "heatmap_gap_zone.csv", index=False, encoding="utf-8-sig")

btn = [dict(label=n, method="update",
            args=[{"visible": [j == i for j in range(len(names))]},
                  {"title": f"만족도 × 활용기대 응답수 — {n} ({rows[i]['응답수']}건)"}])
       for i, n in enumerate(names)]
fig.add_shape(type="rect", x0=-0.5, x1=2.5, y0=2.5, y1=4.5, line=dict(color="#E45756", width=3, dash="dash"))
fig.add_annotation(x=1, y=4.5, text="활용기대↑ 만족↓ 구간", showarrow=False, yshift=12, font_color="#E45756")
fig.update_layout(updatemenus=[dict(buttons=btn, x=1, xanchor="right", y=1.15)],
                  title=f"만족도 × 활용기대 응답수 — 전체 ({len(df)}건)",
                  xaxis_title="전반만족도", yaxis_title="업무활용기대도",
                  width=720, height=600, template="plotly_white",
                  font_family="Apple SD Gothic Neo, sans-serif")
fig.write_html(RES / "graphs" / "02_score_heatmap.html", include_plotlyjs="cdn")
print("saved")
