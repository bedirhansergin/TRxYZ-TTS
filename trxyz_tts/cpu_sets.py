"""Read CPU set topology via documented Windows API; no system affinity changes."""
import ctypes
import struct
def topology():
    from ctypes import wintypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    fn=kernel.GetSystemCpuSetInformation
    fn.argtypes=[ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),wintypes.HANDLE,wintypes.ULONG]
    fn.restype=wintypes.BOOL
    size=wintypes.DWORD()
    fn(None,0,ctypes.byref(size),None,0)
    if not size.value:raise ctypes.WinError(ctypes.get_last_error())
    buf=ctypes.create_string_buffer(size.value)
    if not fn(buf,size.value,ctypes.byref(size),None,0):raise ctypes.WinError(ctypes.get_last_error())
    data=buf.raw;offset=0;rows=[]
    while offset+8<=size.value:
        length,kind=struct.unpack_from("<II",data,offset)
        if length<8 or offset+length>size.value:raise ValueError("Invalid CPU set record")
        if kind==0 and length>=32:
            i,g,logical,core,llc,numa,eff,flags=struct.unpack_from("<IH6B",data,offset+8)
            rows.append(dict(id=i,group=g,logical=logical,core=core,efficiency=eff,parked=bool(flags&1)))
        offset+=length
    return rows
