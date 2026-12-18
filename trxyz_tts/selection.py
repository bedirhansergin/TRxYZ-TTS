"""Bounded UIA read-only access. Password controls are never read."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Reading:
    text:str
    source:str

def _uia():
    from pywinauto.uia_defines import IUIA
    return IUIA().iuia

def read_element(el,allow_document=False):
    from pywinauto.uia_element_info import UIAElementInfo
    from pywinauto.controls.uiawrapper import UIAWrapper
    if el is None or el.CurrentIsPassword:return Reading("","protected")
    # Check nearby ancestors too, fail closed if provider cannot report privacy.
    try:
        walker=_uia().ControlViewWalker;parent=el
        for _ in range(8):
            parent=walker.GetParentElement(parent)
            if not parent:break
            if parent.CurrentIsPassword:return Reading("","protected")
    except Exception:return Reading("","unavailable")
    wrapper=UIAWrapper(UIAElementInfo(el))
    try:
        ranges=wrapper.iface_text.GetSelection()
        result=[ranges.GetElement(i).GetText(8192) for i in range(min(ranges.Length,16))]
        if any(s.strip() for s in result):return Reading("\n".join(result)[:8192],"selection")
    except Exception:pass
    if allow_document:
        try:
            value=wrapper.iface_value.CurrentValue
            if value and value.strip():return Reading(value[:8192],"value")
        except Exception:pass
        try:
            value=wrapper.iface_text.DocumentRange.GetText(8192)
            if value and value.strip():return Reading(value,"document")
        except Exception:pass
        return Reading((el.CurrentName or "")[:8192],"name")
    return Reading("","no-selection")

def selected_text():
    return read_element(_uia().GetFocusedElement(),allow_document=True).text

def summarize_controls(rows,limit=20):
    labels=[]
    roles={"Button":"Düğme","Hyperlink":"Bağlantı","Edit":"Metin alanı","CheckBox":"Onay kutusu","Text":"Metin","Window":"Pencere","Table":"Tablo"}
    for row in rows:
        if row.get("password") or not row.get("visible",True):continue
        role=row.get("role","");name=row.get("name","").strip()
        if role in roles and name:
            v=f"{role}: {name}"
            if v not in labels:labels.append(v)
        if len(labels)>=limit:break
    return "\n".join(labels)

def read_handle(handle,allow_document=True):
    if not isinstance(handle,int) or handle<=0:raise ValueError("Invalid handle")
    el=_uia().ElementFromHandle(handle)
    result=read_element(el,allow_document)
    if result.source=="value":
        exact=_native_edit_selection(handle,el,result.text)
        if exact:return Reading(exact,"native-edit-selection")
    return result

def _native_edit_selection(handle,element,snapshot):
    """Standard Win32 Edit only. EM_GETSEL packed result, no remote pointers."""
    import ctypes
    from ctypes import wintypes
    u=ctypes.WinDLL("user32",use_last_error=True)
    u.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    name=ctypes.create_unicode_buffer(64)
    if not u.GetClassNameW(handle,name,64) or name.value.casefold()!="edit":return ""
    if element.CurrentIsPassword:return ""
    u.GetWindowLongW.argtypes=[wintypes.HWND,ctypes.c_int]
    if u.GetWindowLongW(handle,-16)&0x20:return ""  # ES_PASSWORD
    fn=u.SendMessageTimeoutW
    fn.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM,wintypes.UINT,wintypes.UINT,ctypes.POINTER(ctypes.c_size_t)]
    fn.restype=wintypes.LPARAM
    def positions():
        packed=ctypes.c_size_t()
        if not fn(handle,0x00B0,0,0,0x0002,150,ctypes.byref(packed)):return None
        value=packed.value&0xffffffff
        if value==0xffffffff:return None
        return value&0xffff,(value>>16)&0xffff
    a=positions()
    if a is None or a[0]>=a[1]:return ""
    # Reject a selection that changed during the snapshot, or truncation.
    again=read_element(element,True)
    if again.source!="value" or again.text!=snapshot or positions()!=a:return ""
    raw=snapshot.encode("utf-16-le")
    if a[1]*2>len(raw):return ""
    try:return raw[a[0]*2:a[1]*2].decode("utf-16-le",errors="strict")
    except UnicodeDecodeError:return ""
