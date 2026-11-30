"""13회차 프롬프트 0: 설문에 운영 정보 연결 + 전체 운영 규모 요약"""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE = Path(__file__).resolve().parent.parent
DATA, RES = BASE / "data", BASE / "results"
GRAPH = RES / "graphs"
GRAPH.mkdir(parents=True, exist_ok=True)

prog = pd.read_csv(DATA / "training_programs.csv", encoding="utf-8-sig")
fb = pd.read_csv(DATA / "training_feedback.csv", encoding="utf-8-sig")

# 1. 연결 (응답 한 건 = 한 행 유지)
merged = fb.merge(prog, on="교육회차ID", how="left", validate="many_to_one")
assert len(merged) == len(fb)
print("설문 응답:", len(fb), "| 연결 후:", len(merged),
      "| 운영정보 못 찾은 응답:", merged["교육명"].isna().sum())
merged.to_csv(RES / "feedback_with_program.csv", index=False, encoding="utf-8-sig")

# 2. 전체 운영 규모 (운영비·수강인원은 운영표에서 집계)
n_resp = len(fb)
total = {
    "교육 과정 수": prog["교육명"].nunique(),
    "운영 회차 수": len(prog),
    "총 교육시간(시간)": int(prog["교육시간"].sum()),
    "수강 연인원(명)": int(prog["실제수강인원"].sum()),
    "총 운영비(원)": int(prog["운영비"].sum()),
    "설문 응답 수(건)": n_resp,
    "자유의견 작성 수(건)": int(fb["자유의견"].fillna("").str.strip().ne("").sum()),
    "응답률(%)": round(n_resp / prog["실제수강인원"].sum() * 100, 1),
    "1인당 운영비(원)": round(prog["운영비"].sum() / prog["실제수강인원"].sum()),
}
summary = pd.DataFrame(total.items(), columns=["항목", "값"])
print(summary.to_string(index=False))
summary.to_csv(RES / "overview_summary.csv", index=False, encoding="utf-8-sig")

# 교육별 집계
resp = fb.groupby("교육회차ID").size().rename("응답수")
p = prog.join(resp, on="교육회차ID").fillna({"응답수": 0})
by = (p.groupby(["교육분야", "교육명"], as_index=False)
        .agg(회차수=("교육회차ID", "count"), 수강연인원=("실제수강인원", "sum"),
             운영비=("운영비", "sum"), 응답수=("응답수", "sum")))
by["응답률(%)"] = (by["응답수"] / by["수강연인원"] * 100).round(1)
by["1인당운영비"] = (by["운영비"] / by["수강연인원"]).round()
by = by.sort_values("수강연인원", ascending=False)
print(by.to_string(index=False))
by.to_csv(RES / "overview_by_course.csv", index=False, encoding="utf-8-sig")

# 그래프: 교육별 수강 연인원·운영비·응답률
fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.04,
                    subplot_titles=("수강 연인원(명)", "운영비(만원)", "응답률(%)"))
y = by["교육명"]
fig.add_bar(y=y, x=by["수강연인원"], orientation="h", marker_color="#4C78A8",
            customdata=by[["회차수"]], hovertemplate="%{y}<br>수강 연인원 %{x}명<br>회차 %{customdata[0]}회<extra></extra>", row=1, col=1)
fig.add_bar(y=y, x=by["운영비"] / 1e4, orientation="h", marker_color="#F58518",
            customdata=by[["1인당운영비"]], hovertemplate="%{y}<br>운영비 %{x:,.0f}만원<br>1인당 %{customdata[0]:,.0f}원<extra></extra>", row=1, col=2)
fig.add_bar(y=y, x=by["응답률(%)"], orientation="h", marker_color="#54A24B",
            customdata=by[["응답수", "수강연인원"]], hovertemplate="%{y}<br>응답률 %{x}%<br>%{customdata[0]}건 / %{customdata[1]}명<extra></extra>", row=1, col=3)
fig.add_vline(x=total["응답률(%)"], line_dash="dot", annotation_text=f"전체 {total['응답률(%)']}%", row=1, col=3)
fig.update_yaxes(autorange="reversed")
fig.update_layout(
    title=(f"올해 교육 운영 현황 — {total['운영 회차 수']}회차 · 수강 연인원 {total['수강 연인원(명)']:,}명 · "
           f"운영비 {total['총 운영비(원)']/1e4:,.0f}만원 · 응답 {n_resp}건(응답률 {total['응답률(%)']}%)"),
    showlegend=False, height=480, template="plotly_white", font_family="Apple SD Gothic Neo, sans-serif")
fig.write_html(GRAPH / "00_overview_by_course.html", include_plotlyjs="cdn")
print("saved")
