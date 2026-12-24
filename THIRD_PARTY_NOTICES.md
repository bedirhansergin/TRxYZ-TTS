# Third-party notices

Original Eriora code is licensed under Apache-2.0. Independent dependencies and model artifacts retain their own licenses. See [model license inventory](docs/model-licenses.json) for recorded versions, sources and unresolved data rights.

EMA Lightning is an independent project by canberk7. LiteRT and ONNX experiments are optional. No model weights, training datasets, personal recordings or external host code are intended for redistribution. The inventory is not a legal clearance of training data.
[December 2026 component review and model boundaries (Türkçe)](docs/BILESENLER.md)

## PP-OCRv5 and PP-OCRv6 (optional, not distributed here)

`scripts/get_ppocr.py` downloads `latin_PP-OCRv5_mobile_rec_onnx` `PP-OCRv5_mobile_det_onnx` and `PP-OCRv6_small_rec_onnx` by PaddlePaddle from Hugging Face. License: Apache-2.0. `trxyz_tts/line_ocr.py` is original code.

## Qwen3-VL and llama.cpp (optional, not distributed here)

`scripts/get_vision.py` downloads `Qwen3-VL-4B-Instruct-GGUF` by Qwen from Hugging Face (Apache-2.0) and the Windows Vulkan build b13683 of llama.cpp from GitHub (MIT). `trxyz_tts/picture.py` is original code.
