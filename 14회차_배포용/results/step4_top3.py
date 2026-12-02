"""14회차 4: 교육별 TF-IDF 평균 상위 3개 + 1위 키워드 근거 문장"""
from pathlib import Path
import re
from collections import Counter
import numpy as np
import pandas as pd

RES = Path(__file__).resolve().parent
df = pd.read_csv(RES / "training_tokens.csv", encoding="utf-8-sig")
df["toks"] = df["토큰_후"].fillna("").str.split()
docs = df[df["toks"].str.len() > 0].reset_index(drop=True)
vocab = sorted({w for t in docs["toks"] for w in t}); idx = {w: i for i, w in enumerate(vocab)}
tf = np.zeros((len(docs), len(vocab)))
for d, t in enumerate(docs["toks"]):
    for w in t: tf[d, idx[w]] += 1
tf /= tf.sum(1, keepdims=True)
idf = np.log((1 + len(docs)) / (1 + (tf > 0).sum(0))) + 1
X = tf * idf; X /= np.linalg.norm(X, axis=1, keepdims=True)   # step3와 같은 방식

rows = []
for c, g in docs.groupby("교육명"):
    m = docs.index.isin(g.index)
    s = pd.Series(X[m].mean(0), index=vocab).sort_values(ascending=False).head(3)
    for r, (w, v) in enumerate(s.items(), 1):
        rows.append(dict(교육명=c, 순위=r, 키워드=w, 평균TFIDF=round(v, 4),
                         언급응답수=int((tf[m, idx[w]] > 0).sum()), 응답수=int(m.sum())))
top = pd.DataFrame(rows)
top.to_csv(RES / "tfidf_top3_by_course.csv", index=False, encoding="utf-8-sig")
print(top.to_string(index=False))

# 1위 키워드가 들어간 문장 중 가장 흔한 문장 + 다른 문장 예시
for _, r in top[top["순위"] == 1].iterrows():
    sub = docs[(docs["교육명"] == r["교육명"]) & docs["toks"].map(lambda t: r["키워드"] in t)]
    sents = Counter()
    ids = {}
    for x in sub.itertuples():
        for s in re.split(r"(?<=[.!?])\s+", x.정제_의견):
            if r["키워드"][:-1 if r["키워드"].endswith("다") else None] in s:
                sents[s] += 1; ids.setdefault(s, x.응답ID)
    print("\n==", r["교육명"], r["키워드"], len(sub))
    for s, n in sents.most_common(4): print(f"  {n}건 | {ids[s]} | {s}")
