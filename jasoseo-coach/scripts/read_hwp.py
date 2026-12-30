"""한글 파일(.hwp, .hwpx)에서 글자만 꺼내기. 사용법: python read_hwp.py 공고문.hwp
.hwp는 olefile이 필요합니다: pip install olefile"""
import html
import re
import struct
import sys
import zipfile
import zlib


def read_hwpx(path):
    out = []
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if re.search(r"section\d+\.xml$", n)]
        for name in sorted(names, key=lambda n: int(re.search(r"(\d+)\.xml$", n)[1])):
            xml = z.read(name).decode("utf-8")
            xml = re.sub(r"</(?:\w+:)?p>|<(?:\w+:)?lineBreak\s*/>", "\n", xml)
            xml = re.sub(r"<(?:\w+:)?tab\b[^>]*/>", " ", xml)
            out.append(html.unescape(re.sub(r"<[^>]+>", "", xml)))
    return "\n".join(out)


def para_text(raw):
    codes = struct.unpack(f"<{len(raw) // 2}H", raw[: len(raw) // 2 * 2])
    out, i = [], 0
    while i < len(codes):
        c = codes[i]
        if c >= 32:
            out.append(c)
            i += 1
        elif c in (10, 13):
            out.append(10)
            i += 1
        elif c == 0 or 24 <= c <= 31:
            out.append(32)
            i += 1
        else:  # 표, 그림 같은 개체 표시는 8칸을 차지한다
            out.append(32)
            i += 8
    return struct.pack(f"<{len(out)}H", *out).decode("utf-16-le", "replace").strip()


def read_hwp(path):
    try:
        import olefile
    except ImportError:
        sys.exit("olefile 설치가 필요합니다: pip install olefile")

    if not olefile.isOleFile(path):
        sys.exit("한글 파일이 아니거나 손상되었습니다. 다시 받거나 PDF로 저장해 주세요.")
    out = []
    with olefile.OleFileIO(path) as ole:
        flags = ole.openstream("FileHeader").read()[36]
        if flags & 2:
            sys.exit("암호가 걸린 파일이라 읽을 수 없습니다. PDF로 저장해 주세요.")
        if flags & 4:
            sys.exit("배포용 문서라 읽을 수 없습니다. PDF로 저장해 주세요.")
        sections = [e for e in ole.listdir() if e[0] == "BodyText"]
        for entry in sorted(sections, key=lambda e: int(e[1][7:])):
            data = ole.openstream(entry).read()
            if flags & 1:
                data = zlib.decompress(data, -15)
            pos = 0
            while pos + 4 <= len(data):
                head = struct.unpack_from("<I", data, pos)[0]
                pos += 4
                size = head >> 20
                if size == 0xFFF:
                    size = struct.unpack_from("<I", data, pos)[0]
                    pos += 4
                if head & 0x3FF == 67:  # 문단 글자
                    out.append(para_text(data[pos : pos + size]))
                pos += size
    return "\n".join(out)


if len(sys.argv) != 2:
    sys.exit(__doc__)
sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
text = read_hwpx(path) if zipfile.is_zipfile(path) else read_hwp(path)
print(re.sub(r"\n\s*\n+", "\n", text).strip())
