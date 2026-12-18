"""Pinned optional models and official binary; verify bytes before use."""
from pathlib import Path
import hashlib,urllib.request,concurrent.futures,zipfile
ROOT=Path(__file__).resolve().parents[1]/"models"/"local-ai"
HF="https://huggingface.co/"
T=HF+"TozAI/Toz-Cevir-1/resolve/6476d3e0b4b189891fcc07a262ec2d6473c69ae2/"
W=HF+"ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/"
FILES=[
("toz/encoder_q8.onnx",T+"onnx/encoder_q8.onnx","4441e1d09a42968d1402a5e317911b10e6e95981f248fc7e9bf3381ab34cec31",52533066),
("toz/decoder_q8.onnx",T+"onnx/decoder_q8.onnx","8aa2dd543a1601cd0701446b3eda497ef210a82b2d6f2c69cb3c672c4dce5030",55974004),
("toz/tokenizer.model",T+"tokenizer.model","1c41bf316152821dbb7e547cd7da306433149005f5e49e235b36eb623a3e8cb1",830090),
("whisper/ggml-base-q5_1.bin",W+"ggml-base-q5_1.bin","422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898",59707625),
("whisper/whisper-bin-x64.zip","https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-bin-x64.zip","ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b",9168428)
]
def valid(p,h,n):return p.is_file() and p.stat().st_size==n and hashlib.file_digest(p.open("rb"),"sha256").hexdigest()==h
def fetch(item):
    name,url,h,n=item;p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True)
    if not valid(p,h,n):
        tmp=p.with_suffix(p.suffix+".part")
        with urllib.request.urlopen(url,timeout=30) as r,tmp.open("wb") as f:
            while b:=r.read(1024*1024):f.write(b)
        if not valid(tmp,h,n):raise ValueError("Hash mismatch: "+name)
        tmp.replace(p)
    print(name+" verified",flush=True)
if __name__=="__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:list(ex.map(fetch,FILES))
    p=ROOT/"whisper"
    with zipfile.ZipFile(p/"whisper-bin-x64.zip") as z:
        for member in z.infolist():
            dest=(p/"bin"/member.filename).resolve()
            if not dest.is_relative_to((p/"bin").resolve()):raise ValueError("Unsafe archive")
        z.extractall(p/"bin")
    print("READY",flush=True)
