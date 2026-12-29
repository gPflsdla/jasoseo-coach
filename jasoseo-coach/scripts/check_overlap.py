"""여러 답변에서 겹치는 낱말, 문장 끝, 똑같은 구절 찾기.
사용법: python check_overlap.py 1.txt 2.txt 3.txt"""
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations

if len(sys.argv) < 3:
    sys.exit(__doc__)


def read_text(path):
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:  # 예전 메모장 형식
        return raw.decode("cp949")


ENDINGS = sorted(
    "으로서 으로써 에서는 에게는 까지도 하겠습니다 했습니다 합니다 입니다 이었습니다 였습니다 됩니다 되었습니다 됐습니다 "
    "하기 하고 하며 하는 하여 하면 하도록 했고 했지만 한 할 해 된 될 되어 되는 "
    "으로 에서 에게 까지 부터 처럼 보다 이라 라는 이나 은 는 이 가 을 를 의 에 로 와 과 도 만".split(),
    key=len, reverse=True)
SKIP = set("있습니다 없습니다 그리고 하지만 그래서 때문 저는 제가 이후 그 결과 통해 위해 대한 함께 먼저 모두 있는 없는 있도록 것입 것이 습니다 만들었습니다 않고 않은 않는 다른 처음 말로 같은 가장 매우 이런 그런".split())


def stem(word):
    for e in ENDINGS:
        if word.endswith(e) and len(word) - len(e) >= 2:
            return word[: -len(e)]
    return word


files = sys.argv[1:]
words, tokens, last = {}, {}, {}
for f in files:
    text = read_text(f).strip()
    if not text:
        sys.exit(f"{f}: 내용이 비어 있습니다.")
    tokens[f] = re.findall(r"[가-힣A-Za-z0-9]+", text)
    words[f] = Counter(s for s in map(stem, tokens[f]) if len(s) >= 2 and s not in SKIP)
    last[f] = [s for s in re.split(r"(?<=[.!?])\s+", text) if s][-1]

print("[두 답변 이상에 나온 낱말] 기관명과 문항의 말은 무시해도 됩니다")
where = defaultdict(dict)
for f in files:
    for w, n in words[f].items():
        where[w][f] = n
shared = [(w, d) for w, d in where.items() if len(d) >= 2]
for w, d in sorted(shared, key=lambda x: (-len(x[1]), -sum(x[1].values())))[:15]:
    print(f"- {w}: " + ", ".join(f"{f} {n}번" for f, n in d.items()))
if not shared:
    print("- 없음")

print("\n[한 답변에서 3번 이상 쓴 낱말]")
many = [f"- {f}: {w} {n}번" for f in files for w, n in words[f].items() if n >= 3]
print("\n".join(many) or "- 없음")

print("\n[다섯 어절 이상 똑같은 구절]")
found = False
for a, b in combinations(files, 2):
    grams = lambda t: {tuple(t[i : i + 5]) for i in range(len(t) - 4)}
    for g in sorted(grams(tokens[a]) & grams(tokens[b])):
        found = True
        print(f"- {a} / {b}: {' '.join(g)}")
if not found:
    print("- 없음")

print("\n[마지막 문장] 같은 다짐이 반복되는지 직접 비교하세요")
for f in files:
    print(f"- {f}: {last[f]}")
