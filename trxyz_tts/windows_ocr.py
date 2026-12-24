"""Native Windows OCR via an in-memory BGRA bitmap. No screenshot capture."""
import asyncio
from pathlib import Path

from .ocr_text import reread

try:
    from . import line_ocr
except ImportError:  # numpy or Pillow is not installed
    line_ocr = None


async def read_lines(image, engine):
    from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.storage.streams import Buffer
    image = image.convert("RGBA")
    data = image.tobytes("raw", "BGRA")
    buf = Buffer(len(data))
    buf.length = len(data)
    memoryview(buf)[:] = data
    bitmap = SoftwareBitmap.create_copy_from_buffer(buf, BitmapPixelFormat.BGRA8, *image.size, BitmapAlphaMode.IGNORE)
    try:
        result = await engine.recognize_async(bitmap)
    finally:
        bitmap.close()
    lines = []
    for line in result.lines:
        words = [{"text": w.text, "rect": (w.bounding_rect.x, w.bounding_rect.y, w.bounding_rect.x + w.bounding_rect.width,
                                           w.bounding_rect.y + w.bounding_rect.height)} for w in line.words]
        if words:
            boxes = [w["rect"] for w in words]
            lines.append({"text": line.text, "words": words,
                          "rect": (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))})
    return lines


async def recognize(path, language="tr", careful=True):
    """`careful` reads the text area again, enlarged, and merges the readings word by word.
    Doubtful lines get a second opinion from PP-OCRv5 when its model files are installed."""
    from PIL import Image
    from winrt.windows.globalization import Language
    from winrt.windows.media.ocr import OcrEngine
    p = Path(path).resolve(strict=True)
    engine = OcrEngine.try_create_from_language(Language(language))
    if engine is None:
        raise RuntimeError("OCR language not installed: " + language)
    with Image.open(p) as image:
        if max(image.size) > OcrEngine.max_image_dimension:
            raise ValueError("Image exceeds native limit")
        image = image.convert("RGB")
    lines = await read_lines(image, engine)
    if careful and lines:
        heights = sorted(l["rect"][3] - l["rect"][1] for l in lines)
        expert = (lambda im, ls: line_ocr.second_opinion(im, ls, language == "tr")) if line_ocr and line_ocr.ready() else None
        again = await reread(image, [l["rect"] for l in lines], heights[len(heights) // 2], lambda part: read_lines(part, engine), lines, expert)
        lines = again or lines
    return {"text": " ".join(l["text"] for l in lines), "lines": [l["text"] for l in lines], "language": language}


def read_image(path, language="tr", careful=True):
    return asyncio.run(recognize(path, language, careful))
