"""Download the optional picture description model (3 GB) for trxyz_tts/picture.py on Windows.

Qwen3-VL 4B by Qwen (Apache-2.0) from Hugging Face and the llama.cpp Vulkan runtime (MIT) from GitHub.
Runs only when you start it: python scripts/get_vision.py [target folder]
"""
import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

MODEL = "https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/1cd86afb9a95c410a6038ab3b40d8b578c892266/"
FILES = {
    "llama.zip": ("https://github.com/ggml-org/llama.cpp/releases/download/b13683/llama-b13683-bin-win-vulkan-x64.zip",
                  "1ead5466700663b7229ec90b5634e68352a88eb206726462352778610ce95f3a"),
    "mmproj.gguf": (MODEL + "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf", "30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d"),
    "model.gguf": (MODEL + "Qwen3VL-4B-Instruct-Q4_K_M.gguf", "66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a"),
}


def fetch(url, target, digest):
    """Write to a temporary name first, so an interrupted or altered download is never used."""
    part = target.with_name(target.name + ".part")
    seen = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as answer, open(part, "wb") as out:
        while block := answer.read(1 << 20):
            seen.update(block)
            out.write(block)
    if seen.hexdigest() != digest:
        part.unlink()
        raise SystemExit(f"{target.name}: checksum mismatch, nothing kept")
    part.replace(target)


def unpack(archive, folder):
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not (folder / name).resolve().is_relative_to(folder.resolve()):
                raise SystemExit(f"Unexpected path in archive: {name}")
        z.extractall(folder)


def main():
    target = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "trxyz_tts" / "models" / "gorsel")
    target.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in FILES.items():
        if name != "llama.zip" and (target / name).is_file():
            print(name, "is already there")
            continue
        print("Downloading", name)
        fetch(url, target / name, digest)
    unpack(target / "llama.zip", target / "llama")
    (target / "llama.zip").unlink()
    print("Ready:", target)


if __name__ == "__main__":
    main()
