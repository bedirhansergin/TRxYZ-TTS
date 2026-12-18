def focused_text():
    """Explicit user invocation only, no background screen polling."""
    from pywinauto.uia_defines import IUIA
    element=IUIA().iuia.GetFocusedElement()
    if element is None:return ""
    if getattr(element,"CurrentIsPassword",False):return ""
    try:
        from pywinauto.uia_element_info import UIAElementInfo
        from pywinauto.controls.uiawrapper import UIAWrapper
        wrapper=UIAWrapper(UIAElementInfo(element))
        value=wrapper.iface_value.CurrentValue
        if value:return value
    except Exception:pass
    return element.CurrentName or ""

def ocr_image(path,language="tur+eng"):
    import pytesseract
    from PIL import Image
    with Image.open(path) as image:
        return pytesseract.image_to_string(image,lang=language)
