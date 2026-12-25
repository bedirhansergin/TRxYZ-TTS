"""The whole paragraph around a clicked line in Chromium pages and apps.

Chromium ends a UI Automation "paragraph" at every line break, so a comment or message written
on several lines was read as one line. Here the block that holds the line is put together again:
single line breaks stay inside the paragraph, an empty line or another block ends it.
"""
import re

TEXT,LINK,GROUP,ITEM,CELL,IMAGE,LIST,DOCUMENT=50020,50005,50026,50007,50029,50006,50008,50030
_EMPTY_LINE=re.compile(r'\n[^\S\n]*\n[\s]*')
_MARKER=re.compile(r'\s*[•◦▪‣○●■□]\s*')
_MONO=re.compile(r'(?i)mono|consol|courier|menlo|cascadia|source code|fira code')
MAX_CHILDREN=400

def canon(value):
    return re.sub(r'[\W_]+','',value or '').casefold()

def join_lines(text):
    """One flowing text. A new line that starts a new thought gets a stop, a wrapped one does not."""
    out=''
    for line in (re.sub(r'\s+',' ',v).strip() for v in re.split(r'\n+',text.replace('\ufffc',' '))):
        if not line:continue
        if out:
            stop=out[-1].isalnum() and not line[:1].islower()
            out+=('. ' if stop else ' ')
        out+=line
    return out

def sections(pieces):
    """Parts of a block between empty lines or other blocks: (text, numbers of the pieces in it)."""
    out=[];text='';owner=[]
    def close():
        start=0
        for gap in [*_EMPTY_LINE.finditer(text),None]:
            stop=gap.start() if gap else len(text)
            if text[start:stop].strip():
                out.append((text[start:stop],{owner[i] for i in range(start,stop) if not text[i].isspace()}))
            if gap:start=gap.end()
    for number,piece in enumerate([*pieces,None]):
        if piece is None:
            close();text='';owner=[];continue
        piece=piece.replace('\r\n','\n').replace('\r','\n').replace('\u00a0',' ').replace('\u200b','')
        text+=piece;owner+=[number]*len(piece)
    return out

def _unmarked(text,line=''):
    mark=_MARKER.match(text)
    return text[mark.end():] if mark and mark.group().strip() and not line.strip().startswith(mark.group().strip()) else text

def pick(pieces,line):
    """The section of the block that holds the clicked line. None in pieces is another block in between.
    Returns '' when the line is missing or stands in more than one section: never guess."""
    wanted=canon(line)
    found=[text for text,_ in sections(pieces) if wanted and wanted in canon(text)]
    return join_lines(_unmarked(found[0],line)) if len(found)==1 else ''

def pick_piece(pieces,number):
    """The only section that the given piece belongs to, or '' when it reaches into several."""
    found=[text for text,owners in sections(pieces) if number in owners]
    return join_lines(_unmarked(found[0])) if len(found)==1 else ''

def same_row(a,b):
    """Two boxes (left, top, right, bottom) that stand on one line of text."""
    if not a or not b or a[3]<=a[1] or b[3]<=b[1]:return False
    return min(a[3],b[3])-max(a[1],b[1])>.6*min(a[3]-a[1],b[3]-b[1])

def pieces_of(children):
    """children: (role, name, box, inner) with inner() giving the text of a nameless inline element."""
    texts=[box for role,name,box,_ in children if role in (TEXT,LINK) and name.strip()]
    out=[]
    for role,name,box,inner in children:
        if role==TEXT:out.append(name or inner())
        elif role==LINK:out.append(name or inner())
        elif role==IMAGE:out.append(' ')
        elif role==GROUP and any(same_row(box,t) for t in texts):out.append(name or inner())
        else:out.append(None)
    return out

def _holds(box,x,y):
    return box[0]<=x<box[2] and box[1]<=y<box[3]

class _Tree:
    def __init__(self):
        import uiautomation as auto
        self.api=auto.uiautomation._AutomationClient.instance().IUIAutomation
        self.request=self.api.CreateCacheRequest()
        for name in ('Name','ControlType','BoundingRectangle'):
            self.request.AddProperty(getattr(auto.PropertyId,name+'Property'))
        self.request.TreeScope=3                       # the element and its children
        self.request.TreeFilter=self.api.RawViewCondition
    def fresh(self,element):return element.BuildUpdatedCache(self.request)
    def parent(self,element):
        up=self.api.RawViewWalker.GetParentElementBuildCache(element,self.request)
        return up or None
    @staticmethod
    def box(element):
        r=element.CachedBoundingRectangle
        return (r.left,r.top,r.right,r.bottom)
    def children(self,element):
        found=element.GetCachedChildren()
        if not found:return []
        count=found.Length
        if count>MAX_CHILDREN:return None
        return [found.GetElement(i) for i in range(count)]
    def text_inside(self,element,depth=0):
        kids=self.children(self.fresh(element)) if depth<4 else None
        return ''.join((k.CachedName or '') if k.CachedControlType==TEXT else self.text_inside(k,depth+1) for k in kids or [])
    def described(self,element):
        kids=self.children(element)
        if kids is None:return None
        return [(k.CachedControlType,k.CachedName or '',self.box(k),lambda k=k:self.text_inside(k)) for k in kids]
    def under(self,element,x,y):
        """The answer is often the container of several blocks: go down to the one under the pointer."""
        for _ in range(8):
            inside=[k for k in self.children(element) or [] if k.CachedControlType in (GROUP,ITEM,CELL,LIST) and _holds(self.box(k),x,y)]
            if not inside:break
            element=self.fresh(inside[-1])
        return element
    def block(self,element):
        """The nearest container that is a block of its own, and its children."""
        for _ in range(6):
            role=element.CachedControlType
            if role in (TEXT,LINK):
                element=self.parent(element)
                if element is None:return None
                continue
            if role not in (GROUP,ITEM,CELL):return None
            if role==GROUP:
                up=self.parent(element)
                around=self.described(up) if up is not None and up.CachedControlType in (GROUP,ITEM,CELL) else None
                mine=self.box(element)
                if around and any(r==TEXT and n.strip() and same_row(mine,b) for r,n,b,_ in around):
                    element=up;continue
            kids=self.described(element)
            return (element,kids) if kids else None
        return None

def _mono(text_range):
    try:
        font=text_range.GetAttributeValue(40005)
        return isinstance(font,str) and bool(_MONO.search(font))
    except Exception:return False

def program_code(control,x,y):
    for _ in range(4):
        pattern=control.GetPattern(10014) if control else None
        if pattern:return _mono(pattern.RangeFromPoint(x,y))
        control=control.GetParentControl() if control else None
    return False

def whole_paragraph(control,line,x,y,text_range=None):
    """The paragraph that the line at the pointer belongs to, or '' when there is nothing to add."""
    if _mono(text_range):return ''   # program code is read line by line
    tree=_Tree();start=tree.fresh(control.Element)
    if start.CachedControlType in (GROUP,ITEM,CELL,DOCUMENT):start=tree.under(start,x,y)
    found=tree.block(start)
    if not found:return ''
    text=pick(pieces_of(found[1]),line)
    return text if len(canon(text))>len(canon(line)) else ''

def nearest_text(control,x,y):
    """Blank space inside a paragraph (after its last word, between two lines): its text and the closest point on it.
    An empty text means: ask again at that point.
    Only for a block made of running text, so blank space between unrelated things stays blank."""
    tree=_Tree();element=tree.fresh(control.Element)
    if element.CachedControlType not in (GROUP,ITEM,CELL,DOCUMENT):return None
    element=tree.under(element,x,y)
    if element.CachedControlType not in (GROUP,ITEM,CELL) or not _holds(tree.box(element),x,y):return None
    kids=tree.described(element)
    if not kids or any(piece is None for piece in pieces_of(kids)):return None
    best=None
    for number,(role,name,box,_) in enumerate(kids):
        if role not in (TEXT,LINK) or not name.strip() or _MARKER.fullmatch(name) or box[2]-box[0]<4 or box[3]-box[1]<4:continue
        px=min(max(x,box[0]+2),box[2]-3);py=min(max(y,box[1]+3),box[3]-4)
        away=(abs(py-y)*3+abs(px-x),px,py,number,box[0]+4)
        if best is None or away<best:best=away
    if best is None:return None
    text=pick_piece(pieces_of(kids),best[3])
    # A text with empty lines inside has several parts: the start of the row at the pointer tells which.
    return (text,int(best[1] if text else best[4]),int(best[2]))
