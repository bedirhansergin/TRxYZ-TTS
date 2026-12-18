"""Coordinate transforms for explicit OCR crop, no desktop-wide DPI changes."""
def physical_crop(rect,logical_size,physical_size,origin=(0,0)):
    lw,lh=logical_size;pw,ph=physical_size
    if min(lw,lh,pw,ph)<=0:raise ValueError("Invalid screen dimensions")
    x0,y0,x1,y1=rect;ox,oy=origin
    left=max(0,min(pw,round((x0-ox)*pw/lw)))
    top=max(0,min(ph,round((y0-oy)*ph/lh)))
    right=max(0,min(pw,round((x1-ox)*pw/lw)))
    bottom=max(0,min(ph,round((y1-oy)*ph/lh)))
    if right<=left or bottom<=top:raise ValueError("Empty crop")
    return left,top,right,bottom
