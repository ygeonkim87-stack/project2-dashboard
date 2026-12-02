"""14회차 1: Kiwi · Mecab-ko로 명사·동사·형용사 추출 + 자주 언급된 단어 10개 비교"""
from pathlib import Path
from collections import Counter
import pandas as pd
from kiwipiepy import Kiwi
from mecab import MeCab

BASE = Path(__file__).resolve().parent.parent
RES = BASE / "results"
df = pd.read_csv(BASE / "data" / "training_feedback_cleaned.csv", encoding="utf-8-sig")
kiwi, mecab = Kiwi(), MeCab()
POS = {"NNG": "명사", "NNP": "명사", "VV": "동사", "VA": "형용사"}


def base(form, tag):  # 동사·형용사는 어간 + '다' = 기본형
    return (form + "다" if POS[tag] != "명사" else form), POS[tag]


def kiwi_ext(text):
    out = []
    for t in kiwi.tokenize(str(text)):
        tag = t.tag.split("-")[0]  # VA-I / VV-I(불규칙 활용)도 포함
        if tag in POS:
            out.append(base(t.form, tag))
    return out


def mecab_ext(text):
    out = []
    for m in mecab.parse(str(text)):
        f = m.feature
        if f.type == "Inflect" and f.expression:  # 어려웠어요 → 어렵/VA + 었 + 어요
            for part in f.expression.split("+"):
                form, tag = part.split("/")[:2]
                if tag in POS:
                    out.append(base(form, tag))
        elif f.pos in POS:
            out.append(base(m.surface, f.pos))
    return out


EXT = {"Kiwi": kiwi_ext, "Mecab": mecab_ext}
txt = df["정제_의견"].fillna("")
for name, fn in EXT.items():
    df[f"{name}_추출"] = txt.map(lambda t: fn(t) if t.strip() else [])
    df[f"{name}_단어"] = df[f"{name}_추출"].map(lambda xs: " ".join(w for w, _ in xs))
df.drop(columns=[f"{n}_추출" for n in EXT]).to_csv(RES / "feedback_tokens.csv", index=False, encoding="utf-8-sig")

# 예시 한 건
ex = df.iloc[0]
print("원문:", ex["정제_의견"])
for n in EXT:
    print(f"{n}:", ", ".join(f"{w}({p})" for w, p in ex[f"{n}_추출"]))


def sample(word, fn):
    for _, r in df[txt != ""].iterrows():
        for s in kiwi.split_into_sents(r["정제_의견"]):
            if any(w == word for w, _ in fn(s.text)):
                return f'{r["응답ID"]}: {s.text}'


tops, counts = {}, {}
for n, fn in EXT.items():
    total, docs, pos = Counter(), Counter(), {}
    for xs in df[f"{n}_추출"]:
        total.update(w for w, _ in xs)
        docs.update({w for w, _ in xs})
        for w, p in xs:
            pos.setdefault(w, p)
    counts[n] = (docs, total)
    t = pd.DataFrame([{"순위": i + 1, "단어": w, "품사": pos[w], "언급 응답 수": c, "총 등장 횟수": total[w]}
                      for i, (w, c) in enumerate(docs.most_common(10))])
    t["예문"] = t["단어"].map(lambda w: sample(w, fn))
    t.insert(0, "분석기", n)
    tops[n] = t
top = pd.concat(tops.values(), ignore_index=True)
top.to_csv(RES / "top10_words.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 250, "display.max_colwidth", 80)
print(top.to_string(index=False))

# 두 분석기 차이: 언급 응답 수 차이가 큰 단어
dk, dm = counts["Kiwi"][0], counts["Mecab"][0]
diff = pd.DataFrame([{"단어": w, "Kiwi": dk.get(w, 0), "Mecab": dm.get(w, 0)} for w in set(dk) | set(dm)])
diff["차이"] = diff["Kiwi"] - diff["Mecab"]
diff = diff[diff[["Kiwi", "Mecab"]].max(axis=1) >= 20].sort_values("차이", key=abs, ascending=False)
diff.to_csv(RES / "kiwi_vs_mecab_diff.csv", index=False, encoding="utf-8-sig")
print(diff.head(15).to_string(index=False))
same = sum(set(a) == set(b) for a, b in zip(df["Kiwi_단어"].str.split(), df["Mecab_단어"].str.split()))
print("응답별 추출 단어 집합이 완전히 같은 비율:", round(same / len(df) * 100, 1), "%")
print("어렵다 언급 응답:", dk.get("어렵다"), dm.get("어렵다"))
