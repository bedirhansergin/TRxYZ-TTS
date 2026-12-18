"""Explicit local-only adapters. No auto-download, shell, external endpoint or text logging."""
import subprocess,json
from pathlib import Path
from .quality import word_error_rate
def whisper_check(exe,model,wav,expected):
    exe,model,wav=map(lambda p:Path(p).resolve(strict=True),(exe,model,wav))
    r=subprocess.run([str(exe),"-m",str(model),"-f",str(wav),"-l","tr","-nt","-np"],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=120,check=True)
    transcript=r.stdout.strip()
    if not transcript:raise RuntimeError("Empty ASR result")
    return {"transcript":transcript,"wer":word_error_rate(expected,transcript),"warning":"ASR word error is not a phonetic score"}
def translate_local(text,model_dir):
    from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
    import torch
    root=Path(model_dir).resolve(strict=True)
    tok=AutoTokenizer.from_pretrained(root,local_files_only=True,trust_remote_code=False)
    model=AutoModelForSeq2SeqLM.from_pretrained(root,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    with torch.inference_mode():
        batch=tok(text,return_tensors="pt",truncation=False)
        if batch["input_ids"].shape[1]>512:raise ValueError("Translate smaller segments")
        out=model.generate(**batch,max_new_tokens=512)
    return tok.decode(out[0],skip_special_tokens=True)
