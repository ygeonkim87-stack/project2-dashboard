"""13회차: 엑셀 보고서 작성 — 조건별 두 점수 평균·응답수"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

RES = Path(__file__).resolve().parent
COURSE = "엑셀 보고서 작성"
df = pd.read_csv(RES / "feedback_with_program.csv", encoding="utf-8-sig")
s = df[df["교육명"] == COURSE]
S, U = "전반만족도", "업무활용기대도"
conds = ["사전경험수준", "근속연수구간", "직무군", "소속조직"]
orders = {"사전경험수준": ["없음", "기초 경험", "업무 활용 경험"],
          "근속연수구간": ["1년 미만", "1~3년 미만", "3~7년 미만", "7년 이상"]}

tabs = []
for c in conds:
    g = (s.groupby(c).agg(응답수=(S, "size"), 만족도평균=(S, "mean"), 활용기대평균=(U, "mean"))
           .round(2).reset_index().rename(columns={c: "집단"}))
    if c in orders:
        g = g.set_index("집단").reindex(orders[c]).reset_index()
    g.insert(0, "조건", c)
    tabs.append(g)
table = pd.concat(tabs, ignore_index=True)
table.loc[len(table)] = ["전체", COURSE, len(s), round(s[S].mean(), 2), round(s[U].mean(), 2)]
print(table.to_string(index=False))
table.to_csv(RES / "excel_score_by_group.csv", index=False, encoding="utf-8-sig")

# 그래프 1: 조건 선택 드롭다운 (막대 위에 n 표시)
fig = go.Figure()
for i, g in enumerate(tabs):
    lab = [f"{a}<br>(n={n})" for a, n in zip(g["집단"], g["응답수"])]
    for col, nm, colr in (("만족도평균", "전반만족도", "#4C78A8"), ("활용기대평균", "업무활용기대도", "#F58518")):
        fig.add_bar(x=lab, y=g[col], name=nm, marker_color=colr, visible=(i == 0),
                    text=g[col].map("{:.2f}".format), textposition="outside",
                    hovertemplate=f"%{{x}}<br>{nm} %{{y:.2f}}<extra></extra>")
fig.add_hline(y=s[S].mean(), line_dash="dot", line_color="#4C78A8", annotation_text=f"전체 만족 {s[S].mean():.2f}")
fig.add_hline(y=s[U].mean(), line_dash="dot", line_color="#F58518", annotation_text=f"전체 활용 {s[U].mean():.2f}",
              annotation_position="bottom right")
btn = [dict(label=c, method="update",
            args=[{"visible": [j // 2 == i for j in range(len(conds) * 2)]},
                  {"title": f"{COURSE} — {c}별 두 점수 평균"}]) for i, c in enumerate(conds)]
fig.update_layout(updatemenus=[dict(buttons=btn, x=1, xanchor="right", y=1.18)], barmode="group",
                  title=f"{COURSE} — 사전경험수준별 두 점수 평균", yaxis=dict(range=[1, 5], title="평균(1~5점)"),
                  template="plotly_white", height=500, font_family="Apple SD Gothic Neo, sans-serif",
                  legend=dict(orientation="h", y=-0.2))

# 그래프 2: 사전경험수준별 점수 분포 (눈에 띄는 차이)
f2 = go.Figure()
lv = orders["사전경험수준"]
colors = {"없음": "#9ECAE9", "기초 경험": "#4C78A8", "업무 활용 경험": "#E45756"}
for col_i, col in enumerate((S, U)):
    for l in lv:
        v = s[s["사전경험수준"] == l][col].value_counts(normalize=True).reindex(range(1, 6), fill_value=0) * 100
        f2.add_bar(x=[f"{k}점" for k in range(1, 6)], y=v, name=l, marker_color=colors[l], visible=(col_i == 0),
                   hovertemplate=f"{l} %{{x}}: %{{y:.1f}}%<extra></extra>")
b2 = [dict(label=c, method="update", args=[{"visible": [j // 3 == i for j in range(6)]},
                                           {"title": f"{COURSE} — 사전경험수준별 {c} 분포"}]) for i, c in enumerate((S, U))]
f2.update_layout(updatemenus=[dict(buttons=b2, x=1, xanchor="right", y=1.18)], barmode="group",
                 title=f"{COURSE} — 사전경험수준별 {S} 분포", yaxis_title="응답 비율(%)",
                 template="plotly_white", height=440, font_family="Apple SD Gothic Neo, sans-serif")

with open(RES / "graphs" / "03_excel_by_group.html", "w", encoding="utf-8") as f:
    f.write(fig.to_html(include_plotlyjs="cdn"))
    f.write(f2.to_html(include_plotlyjs=False, full_html=False))
print("saved")
