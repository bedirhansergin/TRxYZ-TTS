"""Local experimental export of EMA's actual decoder weights, never redistributed."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import torch
import onnx
from ema_lightning.decoder import load_decoder
p=argparse.ArgumentParser()
p.add_argument("--weights",required=True)
p.add_argument("--feeds",required=True)
p.add_argument("--out",required=True)
p.add_argument("--reference",required=True)
a=p.parse_args()
model_path=Path(a.out);reference=Path(a.reference)
if model_path.exists() or reference.exists():p.error("Use new output paths")
torch.set_num_threads(4)
with np.load(a.feeds,allow_pickle=False) as data:z=np.ascontiguousarray(data["z"],dtype=np.float32)
if z.ndim!=3 or z.shape[:2]!=(1,64) or not 1<=z.shape[-1]<=120:raise ValueError("Unexpected decoder input")
decoder=load_decoder(a.weights,"cpu")
x=torch.from_numpy(z)
with torch.inference_mode():expected=decoder(x).detach().cpu().numpy()
model_path.parent.mkdir(parents=True,exist_ok=True)
torch.onnx.export(decoder,(x,),str(model_path),input_names=["z"],output_names=["audio"],opset_version=17,dynamo=False)
onnx.checker.check_model(str(model_path))
np.savez(reference,audio=expected)
print(json.dumps({"decoder_weights_sha256":hashlib.sha256(Path(a.weights).read_bytes()).hexdigest(),"input_shape":list(z.shape),"output_shape":list(expected.shape),"onnx_bytes":model_path.stat().st_size}))
