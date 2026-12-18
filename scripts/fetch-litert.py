"""Explicit download, fixed revision and per-file verification. No execution."""
import sys
import urllib.request
import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.litert import REVISION,BLOBS,WEIGHTS,verify_asset
folder=Path(sys.argv[1]).resolve()
folder.mkdir(parents=True,exist_ok=True)
base="https://huggingface.co/litert-community/EMA-Lightning-LiteRT/resolve/"+REVISION+"/"
def fetch(name):
    dest=folder/name
    if dest.exists():
        verify_asset(dest)
        return name+" already verified"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        p=Path(tmp)/name
        with urllib.request.urlopen(base+name,timeout=25) as src,p.open("wb") as out:
            while True:
                b=src.read(1024*1024)
                if not b:break
                out.write(b)
        verify_asset(p)
        p.replace(dest)
    return name+" verified"
with ThreadPoolExecutor(max_workers=4) as executor:
    for result in executor.map(fetch,(*BLOBS,*WEIGHTS)):
        print(result,flush=True)
