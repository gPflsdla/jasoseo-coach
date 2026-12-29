"""자소서 글자 수 세기. 사용법: python count_chars.py 답변.txt [제한글자수]"""
import sys

if len(sys.argv) < 2:
    sys.exit(__doc__)


def read_text(path):
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:  # 예전 메모장 형식
        return raw.decode("cp949")

text = read_text(sys.argv[1]).replace("\r\n", "\n").strip()


def size(k):
    return sum(k if ord(c) > 127 else 1 for c in text)


with_space = len(text.replace("\n", ""))
print("공백 포함:", with_space)
print("공백 포함 + 줄바꿈:", len(text))
print("공백 제외:", len("".join(text.split())))
print("바이트(한글 2):", size(2))
print("바이트(한글 3):", size(3))
if len(sys.argv) > 2:
    limit = int(sys.argv[2])
    print(f"공백 포함 + 줄바꿈 기준 {limit}자의 {len(text) / limit:.0%}, 남은 글자 {limit - len(text)}")
