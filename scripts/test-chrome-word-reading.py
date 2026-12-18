"""Real isolated Chrome DOM range tests; no user tabs, no global hooks."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.reading import DOM_READ_AT_POINT
from playwright.sync_api import sync_playwright
html="""<!doctype html><meta charset="utf-8"><style>body{background:black;color:white;font:24px Segoe UI;margin:20px} p{line-height:1.5}</style>
<p id="a">Merhaba, <b>bugün</b> yeni ayarlar hazır.</p>
<p id="b">İstanbul'un güzel sokakları var.</p>
<p id="c">İlk cümle. <span>İkinci cümle</span> tamamlandı.</p>
<p id="d">Görünen <span style="display:none">GİZLİ</span>metin devam ediyor.</p>
<p id="e"><input type="password" value="synthetic-secret"></p>"""
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome",headless=True)
    try:
        page=b.new_page(viewport={"width":1280,"height":720},device_scale_factor=1.5)
        page.set_content(html)
        def point(selector,word):
            return page.locator(selector).evaluate('''(el,w)=>{const t=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let n;while(n=t.nextNode()){let i=n.data.indexOf(w);if(i>=0){let r=document.createRange();r.setStart(n,i+1);r.setEnd(n,i+2);let q=r.getBoundingClientRect();return {x:q.left+q.width/2,y:q.top+q.height/2}}}throw Error("word missing")}''',word)
        rows=[]
        for selector,word,expected in [("#a","bugün","bugün yeni ayarlar hazır."),("#b","İstanbul","İstanbul'un güzel sokakları var."),("#c","İkinci","İkinci cümle tamamlandı."),("#d","metin","metin devam ediyor.")]:
            xy=point(selector,word);start=time.perf_counter()
            r=page.evaluate(DOM_READ_AT_POINT,{**xy,"mode":"word-tail"})
            assert r["text"]==expected,(selector,r)
            rows.append({"selector":selector,"ok":True,"ms":(time.perf_counter()-start)*1000})
        xy=point("#a","bugün")
        paragraph=page.evaluate(DOM_READ_AT_POINT,{**xy,"mode":"paragraph"})["text"]
        assert paragraph=="Merhaba, bugün yeni ayarlar hazır."
        tail=page.evaluate(DOM_READ_AT_POINT,{**xy,"mode":"word-tail"})["text"]
        Path("models/local-ai/word-reading-fixture.json").write_text(json.dumps({"tail":tail,"paragraph":paragraph},ensure_ascii=True),encoding="utf-8")
        q=page.locator("input").bounding_box()
        assert not page.evaluate(DOM_READ_AT_POINT,{"x":q["x"]+5,"y":q["y"]+5,"mode":"word-tail"})["text"]
        print(json.dumps({"chrome":b.version,"device_scale_factor":1.5,"word_tail":rows,"paragraph":True,"password_blocked":True,"user_tabs_read":False},indent=2))
    finally:b.close()
