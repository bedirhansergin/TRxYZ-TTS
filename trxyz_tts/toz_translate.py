"""Offline, pinned Töz-Çevir ONNX adapter. CPU only, no network or text logs."""
from pathlib import Path
from threading import RLock
import hashlib
ASSETS={"encoder_q8.onnx":"4441e1d09a42968d1402a5e317911b10e6e95981f248fc7e9bf3381ab34cec31","decoder_q8.onnx":"8aa2dd543a1601cd0701446b3eda497ef210a82b2d6f2c69cb3c672c4dce5030","tokenizer.model":"1c41bf316152821dbb7e547cd7da306433149005f5e49e235b36eb623a3e8cb1"}
class TozTranslator:
    def __init__(self,folder,threads=2):
        import onnxruntime as ort
        import sentencepiece as sp
        self.folder=Path(folder).resolve(strict=True)
        for name,h in ASSETS.items():
            with (self.folder/name).open("rb") as f:
                if hashlib.file_digest(f,"sha256").hexdigest()!=h:raise ValueError("Translation asset hash mismatch: "+name)
        options=ort.SessionOptions();options.intra_op_num_threads=threads;options.inter_op_num_threads=1
        self.enc=ort.InferenceSession(str(self.folder/"encoder_q8.onnx"),sess_options=options,providers=["CPUExecutionProvider"])
        self.dec=ort.InferenceSession(str(self.folder/"decoder_q8.onnx"),sess_options=options,providers=["CPUExecutionProvider"])
        self.tok=sp.SentencePieceProcessor(model_file=str(self.folder/"tokenizer.model"))
        self.lock=RLock()
    def translate(self,text,to="tr",beam=4):
        import numpy as np
        if to not in ("tr","en") or not 1<=beam<=4:raise ValueError("Unsupported direction or beam")
        if not text.strip():return ""
        tokens=self.tok.encode(text)
        if len(tokens)>254:raise ValueError("Split sentence before translation (254 token limit)")
        src=np.array([[self.tok.piece_to_id("<2"+to+">"),*tokens,self.tok.eos_id()]],dtype=np.int64)
        with self.lock:
            ck,cv=self.enc.run(None,{"src":src})
            past=np.zeros((6,1,8,0,64),np.float32);pk=pv=past
            seqs=[[]];scores=np.zeros(1,np.float64);parents=np.zeros(1,np.int64)
            token=np.array([[self.tok.bos_id()]],dtype=np.int64)
            finished=[]
            for pos in range(min(254,max(24,len(tokens)*3+12))):
                logits,pk,pv=self.dec.run(None,{"token":token,"pos":np.array([pos],np.int64),"past_k":pk,"past_v":pv,"beam_idx":parents,"cross_k":ck,"cross_v":cv})
                z=logits.astype(np.float64);z-=z.max(axis=1,keepdims=True);z-=np.log(np.exp(z).sum(axis=1,keepdims=True))
                z[:,[0,1,2,4,5]]=-np.inf
                total=z+scores[:,None];flat=total.ravel()
                count=min(beam*2,len(flat));ix=np.argpartition(flat,-count)[-count:];ix=ix[np.argsort(flat[ix])[::-1]]
                ns=[];sc=[];pa=[];nt=[]
                for i in ix:
                    parent,word=divmod(int(i),total.shape[1]);s=float(flat[i])
                    if not np.isfinite(s):continue
                    if word==self.tok.eos_id():
                        if seqs[parent]:finished.append((s/max(1,len(seqs[parent]))**.7,seqs[parent]))
                    elif len(ns)<beam:
                        ns.append(seqs[parent]+[word]);sc.append(s);pa.append(parent);nt.append([word])
                if not ns:break
                seqs=ns;scores=np.array(sc);parents=np.array(pa,np.int64);token=np.array(nt,np.int64)
                if len(finished)>=beam and pos>=len(tokens):break
            if not finished:raise RuntimeError("Translation did not terminate; no partial output spoken")
            result=self.tok.decode(max(finished,key=lambda x:x[0])[1]).strip()
            if not result:raise RuntimeError("Empty translation")
            return result
