"""Native Windows OCR via an in-memory BGRA bitmap. No screenshot capture."""
import asyncio
from pathlib import Path
async def recognize(path,language="tr"):
    p=Path(path).resolve(strict=True)
    from PIL import Image
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.globalization import Language
    from winrt.windows.storage.streams import Buffer
    from winrt.windows.graphics.imaging import SoftwareBitmap,BitmapPixelFormat,BitmapAlphaMode
    engine=OcrEngine.try_create_from_language(Language(language))
    if engine is None:raise RuntimeError("OCR language not installed: "+language)
    with Image.open(p) as image:
        if max(image.size)>OcrEngine.max_image_dimension:raise ValueError("Image exceeds native limit")
        image=image.convert("RGBA");w,h=image.size
        data=image.tobytes("raw","BGRA")
    buf=Buffer(len(data));buf.length=len(data);memoryview(buf)[:]=data
    bitmap=SoftwareBitmap.create_copy_from_buffer(buf,BitmapPixelFormat.BGRA8,w,h,BitmapAlphaMode.IGNORE)
    try:
        result=await engine.recognize_async(bitmap)
        return {"text":result.text,"lines":[line.text for line in result.lines],"language":language}
    finally:bitmap.close()
def read_image(path,language="tr"):
    return asyncio.run(recognize(path,language))
