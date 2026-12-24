"""Download the optional PP-OCRv5 models (13 MB, Apache-2.0) from PaddlePaddle's Hugging Face pages.

Runs only when you start it: python scripts/get_ppocr.py [target folder]
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/PaddlePaddle/"
FILES = {
    "rec.onnx": ("latin_PP-OCRv5_mobile_rec_onnx", "inference.onnx", "7888113072263cb471b93f66dd5e2ad70548dc526fa1ace760d0d973dd121498"),
    "det.onnx": ("PP-OCRv5_mobile_det_onnx", "inference.onnx", "a431985659dc921974177a95adcfbb90fd9e51989a5e04d70d0b75f597b6e61d"),
}


def alphabet(yml):
    """The characters listed under character_dict, one per line, without a YAML dependency."""
    out, inside = [], False
    for line in yml.split("\n"):
        if line.strip() == "character_dict:":
            inside = True
        elif inside and line.startswith("  - "):
            item = line[4:]
            if len(item) > 2 and item[0] == item[-1] == "'":
                item = item[1:-1].replace("''", "'")
            elif len(item) > 2 and item[0] == item[-1] == '"':
                item = item[1:-1].replace('\\"', '"').replace("\\\\", "\\")
            out.append(item)
        elif inside and line.strip():
            break
    if len(out) != 836 or any(len(c) != 1 for c in out):
        raise ValueError("Unexpected character list")
    return out


def fetch(repo, name):
    with urllib.request.urlopen(f"{BASE}{repo}/resolve/main/{name}", timeout=60) as answer:
        return answer.read()


def main():
    target = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "trxyz_tts" / "models" / "ppocr")
    target.mkdir(parents=True, exist_ok=True)
    for name, (repo, remote, digest) in FILES.items():
        data = fetch(repo, remote)
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"{name}: checksum mismatch, nothing written")
        (target / name).write_bytes(data)
    letters = alphabet(fetch(FILES["rec.onnx"][0], "inference.yml").decode("utf-8"))
    (target / "chars.txt").write_bytes("\n".join(letters).encode("utf-8"))
    print("Ready:", target)


if __name__ == "__main__":
    main()
