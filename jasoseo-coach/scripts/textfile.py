"""글 파일을 읽어 똑같은 모양의 한글로 바꾼다. 다른 스크립트가 함께 쓴다."""
import sys
import unicodedata


def decode(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", "replace")
    else:
        for enc in ("utf-8-sig", "cp949"):  # cp949는 예전 메모장 형식
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                pass
        else:
            text = raw.decode("utf-8", "replace")
    # 맥에서 저장한 글은 자음과 모음이 나뉘어 있어 글자 수가 두 배로 나온다
    return unicodedata.normalize("NFC", text).replace("\r\n", "\n")


def load(path):
    try:
        with open(path, "rb") as f:
            return decode(f.read())
    except OSError:
        sys.exit(f"{path}: 파일을 열 수 없습니다.")
