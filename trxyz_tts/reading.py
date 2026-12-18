"""Safe text position helpers for paragraph and clicked-word reading."""
import re
def word_tail(text,offset,from_word=True):
    if not isinstance(offset,int) or not 0<=offset<=len(text):raise ValueError("Invalid offset")
    if not text.strip():return ""
    # The text range is supplied by the provider, never inferred from another window.
    start=text.rfind("\n",0,offset)+1
    end=text.find("\n",offset)
    if end<0:end=len(text)
    if not from_word:return text[start:end].strip()
    # A clicked whitespace belongs to the next word, not the previous one.
    while offset>start and offset<len(text) and not text[offset].isspace() and not text[offset-1].isspace():offset-=1
    return text[offset:end].strip()

# Browser adapter is explicit: evaluate only in an authorized page. Coordinates
# are CSS viewport coordinates, not screen/DPI coordinates.
DOM_READ_AT_POINT=r"""({x,y,mode})=>{
 const hit=document.elementFromPoint(x,y);
 if(!hit || hit.closest('input,textarea,[contenteditable]:not([contenteditable="false"]),[aria-hidden="true"],[inert]'))return {text:"",source:"protected"};
 const caret=document.caretRangeFromPoint(x,y);
 if(!caret || caret.startContainer.nodeType!==Node.TEXT_NODE)return {text:"",source:"unavailable"};
 const node=caret.startContainer;
 const parent=node.parentElement;
 if(!parent || !hit.contains(parent)&&!parent.contains(hit))return {text:"",source:"unavailable"};
 const block=parent.closest('p,li,td,th,h1,h2,h3,h4,h5,h6,blockquote,pre,[role="paragraph"],[role="heading"]');
 if(!block || block.closest('[aria-hidden="true"],[inert]') || block.querySelector('input,textarea,[contenteditable]:not([contenteditable="false"])'))return {text:"",source:"unavailable"};
 const walker=document.createTreeWalker(block,NodeFilter.SHOW_TEXT,{
   acceptNode(n){const e=n.parentElement;
    if(!e||e.closest('script,style,[hidden],[aria-hidden="true"],[inert]'))return NodeFilter.FILTER_REJECT;
    const s=getComputedStyle(e);
    if(s.visibility!=="visible"||!e.getClientRects().length)return NodeFilter.FILTER_REJECT;
    return NodeFilter.FILTER_ACCEPT;}
 });
 let parts=[],offset=null,n;
 while(n=walker.nextNode()){
   if(n===node)offset=parts.join("").length+caret.startOffset;
   parts.push(n.data);
   if(parts.length>1000)return {text:"",source:"limit"};
 }
 let full=parts.join("");
 if(offset===null||full.length>8192)return {text:"",source:"unavailable"};
 if(mode==="paragraph")return {text:full.trim(),source:"dom-paragraph"};
 if(mode!=="word-tail")return {text:"",source:"unsupported"};
 // Intl.Segmenter preserves Unicode and Turkish apostrophe boundaries better
 // than code-unit scanning. A caret may land at the end of a word.
 const seg=new Intl.Segmenter("tr",{granularity:"word"});
 let start=offset;
 for(const item of seg.segment(full)){
   if(item.isWordLike && offset>=item.index && offset<item.index+item.segment.length){start=item.index;break;}
 }
 // Include the base name when the caret is inside an apostrophe suffix.
 while(start>0 && !/\s/u.test(full[start-1]) && start<full.length && !/\s/u.test(full[start]))start--;
 return {text:full.slice(start).trim(),source:"dom-word-tail"};
}"""
