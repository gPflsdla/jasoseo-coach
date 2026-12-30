"""공고 첨부파일을 한꺼번에 읽기 (hwp, hwpx, pdf, docx, xlsx, txt, zip).
사용법: python read_attachments.py 파일_또는_폴더 [더 많은 파일...] [-o 결과폴더]
파일마다 글자를 뽑아 결과폴더에 .txt로 저장하고, 자소서 규정으로 보이는 줄을 모아 보여준다.
필요한 것: pip install olefile pypdf python-docx openpyxl"""
import re
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

from textfile import decode

HERE = Path(__file__).resolve().parent
KINDS = {".hwp", ".hwpx", ".pdf", ".docx", ".xlsx", ".xlsm", ".txt", ".md", ".csv", ".zip"}
RULES = re.compile(
    r"블라인드|탈락|불합격|감점|부적격|결격|과락|표절|불성실|성실성|동일.{0,6}(반복|내용|문장)|명칭|기재\s*금지|작성\s*금지|"
    r"\d[\d,]*\s*(자|byte|바이트)\s*(이내|이하|이상|내외)|글자\s*수|공백|생성형|챗\s*GPT|ChatGPT|(?<![A-Za-z])AI(?![A-Za-z])|"
    r"자기소개서|제출\s*서류|파일명|마감", re.I)
MAX_FILES, MAX_BYTES = 200, 300 * 1024 * 1024


def read_pdf(path):
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("암호가 걸린 PDF입니다")
    pages = [p.extract_text() or "" for p in reader.pages]
    blank = [i + 1 for i, t in enumerate(pages) if len(t.strip()) < 10]
    text = "\n".join(f"[{i + 1}쪽]\n{t}" for i, t in enumerate(pages))
    return text, f"글자가 없는 쪽: {blank} (스캔이나 그림일 수 있으니 화면으로 확인)" if blank else ""


def read_docx(path):
    import docx
    from docx.table import Table

    out = []
    for block in docx.Document(str(path)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                cells = []
                for c in row.cells:
                    t = " ".join(c.text.split())
                    if not cells or cells[-1] != t:  # 합친 칸은 한 번만
                        cells.append(t)
                out.append(" | ".join(cells))
        else:
            out.append(block.text)
    return "\n".join(out)


def read_xlsx(path):
    import openpyxl

    out = []
    for ws in openpyxl.load_workbook(str(path), read_only=True, data_only=True):
        out.append(f"[시트: {ws.title}]")
        for row in ws.iter_rows(values_only=True):
            cells = [str(c) for c in row if c is not None]
            if cells:
                out.append(" | ".join(cells))
    return "\n".join(out)


def extract(path):
    """(글자, 주의할 점)을 돌려준다."""
    ext = path.suffix.lower()
    if ext in (".hwp", ".hwpx"):
        r = subprocess.run([sys.executable, str(HERE / "read_hwp.py"), str(path)], capture_output=True)
        if r.returncode:
            raise ValueError(decode(r.stderr).strip().splitlines()[-1])
        return decode(r.stdout), ""
    if ext == ".pdf":
        return read_pdf(path)
    if ext == ".docx":
        return read_docx(path), ""
    if ext in (".xlsx", ".xlsm"):
        return read_xlsx(path), ""
    return decode(path.read_bytes()), ""


def unzip(path, folder, state):
    """압축 안의 파일을 새 이름으로 꺼낸다. 원래 경로는 쓰지 않는다."""
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            name = info.filename
            if not info.flag_bits & 0x800:  # 예전 한글 윈도우 압축
                try:
                    name = name.encode("cp437").decode("cp949")
                except UnicodeError:
                    pass
            if info.is_dir():
                continue
            state["n"] += 1
            state["bytes"] += info.file_size
            if state["n"] > MAX_FILES or state["bytes"] > MAX_BYTES:
                raise ValueError("압축 안의 파일이 너무 많거나 큽니다")
            target = Path(folder) / f"{state['n']}{Path(name).suffix.lower()}"
            target.write_bytes(z.read(info))
            yield name, target


def walk(label, path, folder, state, depth=0):
    if path.suffix.lower() == ".zip":
        if depth > 2:
            raise ValueError("압축이 너무 여러 겹입니다")
        for name, inner in unzip(path, folder, state):
            yield from walk(f"{label} > {name}", inner, folder, state, depth + 1)
    else:
        yield label, path


def main():
    args = sys.argv[1:]
    out = Path("첨부파일_글자")
    if "-o" in args:
        i = args.index("-o")
        if i + 1 >= len(args):
            sys.exit(__doc__)
        out = Path(args[i + 1])
        del args[i : i + 2]
    if not args:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    found = []
    for a in map(Path, args):
        if a.is_dir():
            found += sorted(p for p in a.rglob("*") if p.is_file() and not p.name.startswith((".", "~$")) and out.resolve() not in p.resolve().parents)
        elif a.is_file():
            found.append(a)
        else:
            print(f"✗ {a}: 파일이 없습니다")
    out.mkdir(parents=True, exist_ok=True)
    rules, ok, bad, n = [], 0, 0, 0
    with tempfile.TemporaryDirectory() as tmp:
        state = {"n": 0, "bytes": 0}
        for top in found:
            try:
                items = list(walk(top.name, top, tmp, state))
            except Exception as e:
                print(f"✗ {top.name}: {e}")
                bad += 1
                continue
            for label, path in items:
                n += 1
                label = unicodedata.normalize("NFC", label)
                if path.suffix.lower() not in KINDS:
                    print(f"✗ {label}: 이 도구로 못 읽는 형식 (그림이면 화면으로 확인)")
                    bad += 1
                    continue
                try:
                    text, note = extract(path)
                    text = unicodedata.normalize("NFC", text)
                except ModuleNotFoundError as e:
                    print(f"✗ {label}: {e.name} 설치 필요")
                    bad += 1
                    continue
                except Exception as e:
                    print(f"✗ {label}: {e or type(e).__name__}")
                    bad += 1
                    continue
                if not text.strip():
                    print(f"✗ {label}: 글자가 없습니다. 화면으로 확인하세요")
                    bad += 1
                    continue
                safe = re.sub(r"[^\w가-힣.-]+", "_", label)[-100:]
                (out / f"{n:02d}_{safe}.txt").write_text(text, encoding="utf-8")
                print(f"✓ {label}: {len(text)}자" + (f"\n  ! {note}" if note else ""))
                ok += 1
                for no, line in enumerate(text.splitlines(), 1):
                    line = " ".join(line.split())
                    if len(line) > 3 and RULES.search(line):
                        rules.append((label, no, line[:200]))
    print(f"\n읽음 {ok}개, 못 읽음 {bad}개. 전체 글자는 '{out}' 폴더에 있습니다.")
    print("\n[자소서 규정으로 보이는 줄] 찾기용이다. 앞뒤 내용은 저장된 파일에서 확인한다.")
    last = None
    for label, no, line in rules:
        if label != last:
            print(f"\n## {label}")
            last = label
        print(f"{no}: {line}")
    if not rules:
        print("없음")


main()
