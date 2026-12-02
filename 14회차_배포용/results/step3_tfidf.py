"""14회차 3: 불용어 처리 후 토큰으로 전체 의견 TF-IDF → 두 교육 대표 키워드 비교"""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

RES = Path(__file__).resolve().parent
df = pd.read_csv(RES / "training_tokens.csv", encoding="utf-8-sig")
df["toks"] = df["토큰_후"].fillna("").str.split()
docs = df[df["toks"].str.len() > 0].reset_index(drop=True)

# 응답 1건 = 문서 1개, 600건 전체에서 한 번에 계산
vocab = sorted({w for t in docs["toks"] for w in t})
idx = {w: i for i, w in enumerate(vocab)}
tf = np.zeros((len(docs), len(vocab)))
for d, toks in enumerate(docs["toks"]):
    for w in toks:
        tf[d, idx[w]] += 1
tf = tf / tf.sum(1, keepdims=True)                       # 응답 안에서의 비중
dfreq = (tf > 0).sum(0)
idf = np.log((1 + len(docs)) / (1 + dfreq)) + 1           # 흔한 단어일수록 낮음 (smooth idf)
X = tf * idf
X = X / np.linalg.norm(X, axis=1, keepdims=True)          # 응답 길이 영향 제거
idf_s = pd.Series(idf, index=vocab)

COURSES = ["엑셀 보고서 작성", "데이터 시각화"]
rows = []
for c in COURSES:
    m = (docs["교육명"] == c).values
    score = pd.Series(X[m].mean(0), index=vocab)
    resp = pd.Series((tf[m] > 0).sum(0), index=vocab)
    t = pd.DataFrame({"교육명": c, "단어": vocab, "TF-IDF": score.values, "언급 응답 수": resp.values,
                      "응답 비율(%)": (resp / m.sum() * 100).round(1).values,
                      "전체 언급 응답 수": dfreq, "IDF": idf_s.round(2).values})
    t = t[t["언급 응답 수"] > 0].sort_values("TF-IDF", ascending=False)
    t["순위"] = range(1, len(t) + 1)
    rows.append(t)
allt = pd.concat(rows)
allt["TF-IDF"] = allt["TF-IDF"].round(4)
allt.to_csv(RES / "tfidf_two_courses.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 250)
for t in rows:
    print(t.head(10).to_string(index=False))

# 순위 비교
a, b = (t.set_index("단어") for t in rows)
words = sorted(set(a.head(15).index) | set(b.head(15).index))
cmp = pd.DataFrame({"단어": words,
                    "엑셀 순위": [a["순위"].get(w, np.nan) for w in words],
                    "시각화 순위": [b["순위"].get(w, np.nan) for w in words],
                    "엑셀 응답 수": [a["언급 응답 수"].get(w, 0) for w in words],
                    "시각화 응답 수": [b["언급 응답 수"].get(w, 0) for w in words],
                    "전체 응답 수": [dfreq[idx[w]] for w in words]})
cmp["순위 차이"] = cmp["시각화 순위"].fillna(999) - cmp["엑셀 순위"].fillna(999)
cmp = cmp.sort_values("순위 차이", key=abs, ascending=False)
cmp.to_csv(RES / "tfidf_rank_compare.csv", index=False, encoding="utf-8-sig")
print(cmp.to_string(index=False))

# 예문
def ex(course, word, k=2):
    s = docs[(docs["교육명"] == course) & docs["toks"].map(lambda t: word in t)]
    return [f'{r.응답ID}: {r.정제_의견}' for r in s.head(k).itertuples()]
for w in ["함수", "피벗", "피벗테이블", "그래프", "색", "축", "속도", "질문", "시간", "따르다"]:
    for c in COURSES:
        e = ex(c, w, 1)
        if e:
            print(c, w, "|", e[0][:120])

# 그래프: 두 교육 상위 10개 나란히
fig = make_subplots(rows=1, cols=2, subplot_titles=[f"{c} — TF-IDF 상위 10" for c in COURSES], horizontal_spacing=0.15)
for i, (t, colr) in enumerate(zip(rows, ["#1428A0", "#5B7BD8"]), 1):
    h = t.head(10)
    fig.add_bar(y=h["단어"], x=h["TF-IDF"], orientation="h", marker_color=colr,
                customdata=h[["언급 응답 수", "응답 비율(%)", "전체 언급 응답 수"]],
                hovertemplate="%{y}<br>TF-IDF %{x:.4f}<br>이 교육 %{customdata[0]}건(%{customdata[1]}%)<br>전체 %{customdata[2]}건<extra></extra>",
                showlegend=False, row=1, col=i)
fig.update_yaxes(autorange="reversed")
fig.update_layout(height=470, template="plotly_white", font_family="Apple SD Gothic Neo, sans-serif",
                  title="교육별 대표 키워드 (TF-IDF = 이 교육에서 자주 + 다른 의견에서는 드문 단어일수록 높음)")
fig.write_html(RES / "graphs" / "tfidf_two_courses.html", include_plotlyjs="cdn")
print("saved")
