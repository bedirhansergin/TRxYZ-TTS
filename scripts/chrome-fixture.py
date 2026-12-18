"""Run isolated real Chrome, with a synthetic reading fixture, never user tabs."""
from pathlib import Path
import argparse,json
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument("--out",required=True);a=p.parse_args()
html="""<!doctype html><html lang="tr"><meta charset="utf-8"><title>TRxYZ Test</title><body><main>
<h1>Mevcut Durum: Arkaplan Siyah</h1>
<p id="short">OCR ve TV için ses seviyesi %30.</p>
<p id="long">Chrome üzerinden erişilebilir bir metni okuyoruz. Bugün 11 Aralık 2026. Bağlantılar, sayılar ve tablolar düzgün okunmalıdır. Bu uzun metin bir seslendirme denemesidir.</p>
<a href="#table">Ayarlar</a><table id="table"><tr><th>Özellik</th><th>Durum</th></tr><tr><td>VRAM</td><td>8 GB</td></tr></table>
</main><script>
window.reads=[];
document.addEventListener('keydown', e=>{if(e.ctrlKey&&e.key==='Enter'){e.preventDefault();window.reads.push(getSelection().toString()||document.querySelector('main').innerText);}});
</script></body></html>"""
with sync_playwright() as p:
    browser=p.chromium.launch(channel="chrome",headless=True)
    try:
        page=browser.new_page()
        page.set_content(html)
        for selector in ["#short","#long","main"]:
            page.locator(selector).evaluate("(el)=>{const r=document.createRange();r.selectNodeContents(el);const s=getSelection();s.removeAllRanges();s.addRange(r);}")
            page.keyboard.press("Control+Enter")
        reads=page.evaluate("window.reads")
        assert len(reads)==3 and reads[0].startswith("OCR") and "VRAM" in reads[2]
        result={"browser":"Google Chrome","version":browser.version,"headless":True,"actual_key_events":len(reads),"reads":reads}
        Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps({k:v for k,v in result.items() if k!="reads"},indent=2))
    finally:browser.close()
