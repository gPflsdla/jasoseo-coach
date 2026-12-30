"""자소서 글자 수 세기. 사용법: python count_chars.py 답변.txt [제한글자수]"""
import re
import sys

from textfile import load

if len(sys.argv) < 2:
    sys.exit(__doc__)

text = load(sys.argv[1]).replace("\r\n", "\n").strip()


def size(k):
    return sum(k if ord(c) > 127 else 1 for c in text)


with_space = len(text.replace("\n", ""))
print("공백 포함:", with_space)
print("공백 포함 + 줄바꿈:", len(text))
print("공백 제외:", len("".join(text.split())))
print("바이트(한글 2):", size(2))
print("바이트(한글 3):", size(3))
if len(sys.argv) > 2:
    digits = re.sub(r"\D", "", sys.argv[2])
    limit = int(digits or 0)
    if not limit:
        sys.exit("제한 글자 수는 500처럼 숫자로 적어주세요.")
    print(f"공백 포함 + 줄바꿈 기준 {limit}자의 {len(text) / limit:.0%}, 남은 글자 {limit - len(text)}")
