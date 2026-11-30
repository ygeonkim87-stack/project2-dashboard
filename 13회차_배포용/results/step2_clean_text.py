"""13회차: 자유의견 정제 → 정제_의견 (원문 '자유의견' 보관)"""
from pathlib import Path
import re
import pandas as pd

RES = Path(__file__).resolve().parent
df = pd.read_csv(RES / "feedback_with_program.csv", encoding="utf-8-sig")

# 데이터에서 확인한 끊어진 단어만 고침 (뜻은 바꾸지 않음)
SPLIT_FIX = {r"실\s+습": "실습", r"프로\s+그램": "프로그램"}

def clean(x):
    if pd.isna(x):
        return x
    s = re.sub(r"<br\s*/?>|</p>\s*<p>", " ", str(x))   # 줄바꿈 역할 태그 → 공백
    s = re.sub(r"<[^>]+>", "", s)                       # 나머지 태그 제거
    s = re.sub(r"\s+", " ", s).strip()                 # 줄바꿈·연속 공백 정리
    for p, r in SPLIT_FIX.items():
        s = re.sub(p, r, s)
    return s or pd.NA

df["정제_의견"] = df["자유의견"].map(clean)
changed = df["자유의견"].fillna("").ne(df["정제_의견"].fillna(""))
log = df.loc[changed, ["응답ID", "교육명", "자유의견", "정제_의견"]]
log.to_csv(RES / "clean_changes.csv", index=False, encoding="utf-8-sig")
df.to_csv(RES / "feedback_cleaned.csv", index=False, encoding="utf-8-sig")

raw = df["자유의견"].fillna("")
cln = df["정제_의견"].fillna("")
cmp = pd.DataFrame({
    "기준": ["원문(자유의견)", "정제_의견"],
    "'실습' 포함 응답수": [raw.str.contains("실습").sum(), cln.str.contains("실습").sum()],
})
cmp.to_csv(RES / "silseup_count_compare.csv", index=False, encoding="utf-8-sig")
print("정제로 바뀐 응답:", changed.sum())
for k, pat in {"HTML 태그": r"<[^>]+>", "줄바꿈": r"\n", "연속 공백": r" {2,}",
               "실 습": r"실\s+습", "프로 그램": r"프로\s+그램"}.items():
    print(f"{k}: 원문 {raw.str.contains(pat).sum()} → 정제 {cln.str.contains(pat).sum()}")
print(cmp.to_string(index=False))
print("새로 잡힌 '실습' 응답 교육:", df[~raw.str.contains("실습") & cln.str.contains("실습")]["교육명"].value_counts().to_dict())
