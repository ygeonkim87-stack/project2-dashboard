"""13회차 1-1: 교육별 전반만족도 vs 업무활용기대도"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

RES = Path(__file__).resolve().parent
GRAPH = RES / "graphs"
df = pd.read_csv(RES / "feedback_with_program.csv", encoding="utf-8-sig")
S, U = "전반만족도", "업무활용기대도"

t = (df.groupby(["교육분야", "교육명"], as_index=False)
       .agg(응답수=(S, "size"), 만족도평균=(S, "mean"), 활용기대평균=(U, "mean"),
            만족_4점이상비율=(S, lambda s: (s >= 4).mean() * 100),
            활용_4점이상비율=(U, lambda s: (s >= 4).mean() * 100)))
t["차이(활용-만족)"] = t["활용기대평균"] - t["만족도평균"]
t = t.round(2).sort_values("차이(활용-만족)", ascending=False)
tot = pd.DataFrame([{"교육분야": "전체", "교육명": "전체", "응답수": len(df),
                     "만족도평균": round(df[S].mean(), 2), "활용기대평균": round(df[U].mean(), 2),
                     "만족_4점이상비율": round((df[S] >= 4).mean() * 100, 2),
                     "활용_4점이상비율": round((df[U] >= 4).mean() * 100, 2),
                     "차이(활용-만족)": round(df[U].mean() - df[S].mean(), 2)}])
out = pd.concat([t, tot], ignore_index=True)
print(out.to_string(index=False))
out.to_csv(RES / "score_by_course.csv", index=False, encoding="utf-8-sig")

# 점수 분포(교육별, 1~5점 비율)
dist = []
for col in (S, U):
    d = pd.crosstab(df["교육명"], df[col], normalize="index") * 100
    d = d.reindex(columns=range(1, 6), fill_value=0)
    dist.append(d)
    print(col); print(d.round(1))

# 그래프: (좌) 평균 비교 막대, (우) 산점도
order = t["교육명"].tolist()
fig = make_subplots(rows=1, cols=2, column_widths=[0.55, 0.45], horizontal_spacing=0.1,
                    subplot_titles=("교육별 평균 점수 (차이 큰 순)", "만족도 vs 활용기대 (원 크기 = 응답수)"))
cd = t[["응답수", "차이(활용-만족)"]]
fig.add_bar(y=order, x=t["만족도평균"], name="전반만족도", orientation="h", marker_color="#4C78A8",
            customdata=cd, hovertemplate="%{y}<br>만족도 %{x:.2f}<br>응답 %{customdata[0]}건<extra></extra>", row=1, col=1)
fig.add_bar(y=order, x=t["활용기대평균"], name="업무활용기대도", orientation="h", marker_color="#F58518",
            customdata=cd, hovertemplate="%{y}<br>활용기대 %{x:.2f}<br>차이 %{customdata[1]:+.2f}<extra></extra>", row=1, col=1)
fig.add_scatter(x=t["만족도평균"], y=t["활용기대평균"], mode="markers+text", text=t["교육명"],
                textposition="top center", marker=dict(size=t["응답수"] / 3, color="#54A24B", opacity=.7),
                customdata=cd, showlegend=False,
                hovertemplate="%{text}<br>만족 %{x:.2f} / 활용 %{y:.2f}<br>응답 %{customdata[0]}건<extra></extra>", row=1, col=2)
lo, hi = 3.0, 4.6
fig.add_scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(dash="dot", color="gray"),
                hoverinfo="skip", showlegend=False, row=1, col=2)
fig.update_xaxes(range=[1, 5], row=1, col=1)
fig.update_xaxes(title="전반만족도 평균", range=[lo, hi], row=1, col=2)
fig.update_yaxes(autorange="reversed", row=1, col=1)
fig.update_yaxes(title="업무활용기대도 평균", range=[lo, hi], row=1, col=2)
fig.update_layout(barmode="group", height=520, template="plotly_white",
                  title="교육별 전반만족도와 업무활용기대도 — 점선 위쪽은 '활용기대 > 만족'",
                  font_family="Apple SD Gothic Neo, sans-serif", legend=dict(orientation="h", y=-0.12))

# 분포 그래프: 드롭다운으로 교육 선택
f2 = go.Figure()
names = ["전체"] + order
for i, n in enumerate(names):
    sub = df if n == "전체" else df[df["교육명"] == n]
    for col, c in ((S, "#4C78A8"), (U, "#F58518")):
        v = sub[col].value_counts(normalize=True).reindex(range(1, 6), fill_value=0) * 100
        f2.add_bar(x=[f"{k}점" for k in range(1, 6)], y=v, name=col, marker_color=c, visible=(i == 0),
                   hovertemplate=f"{col} %{{x}}: %{{y:.1f}}%<extra></extra>")
btn = [dict(label=n, method="update",
            args=[{"visible": [j // 2 == i for j in range(len(names) * 2)]},
                  {"title": f"1~5점 분포 — {n} (응답 {len(df) if n == '전체' else (df['교육명'] == n).sum()}건)"}])
       for i, n in enumerate(names)]
f2.update_layout(updatemenus=[dict(buttons=btn, x=1, xanchor="right", y=1.15)], barmode="group",
                 title=f"1~5점 분포 — 전체 (응답 {len(df)}건)", yaxis_title="응답 비율(%)",
                 template="plotly_white", height=440, font_family="Apple SD Gothic Neo, sans-serif")

with open(GRAPH / "01_score_by_course.html", "w", encoding="utf-8") as f:
    f.write(fig.to_html(include_plotlyjs="cdn", full_html=True))
    f.write(f2.to_html(include_plotlyjs=False, full_html=False))
print("saved")
