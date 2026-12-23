import tkinter as tk
from tkinter import filedialog,messagebox
from queue import Queue,Empty
from threading import Thread,Event
from .pronunciation import read_rules,save_rules,user_dictionary
from .queue import SpeechQueue
from .playback import playback

def launch(registry,persistent_audio=False,assist=None):
    root=tk.Tk()
    root.title("Eriora")
    root.configure(bg="black")
    root.option_add("*Background","black")
    root.option_add("*Foreground","white")
    root.option_add("*insertBackground","white")
    root.option_add("*Font",("Segoe UI",14))
    root.option_add("*highlightColor","white")
    root.option_add("*highlightThickness",2)
    root.geometry("820x680")
    errors=Queue()
    notices=Queue()
    assist_results=Queue()
    assisting=Event()
    assist_epoch=0
    warming=Event()
    if persistent_audio:
        from .audio_sink import PersistentPlayback
        player=PersistentPlayback(registry)
    else:player=None
    q=SpeechQueue(player or (lambda job,ready:playback(registry,job,ready)),lambda e:errors.put(str(e)))
    def pause_reading():
        q.pause()
        if player:player.pause(True)
    def resume_reading():
        if player:player.pause(False)
        q.resume()
    def stop_reading():
        nonlocal assist_epoch
        assist_epoch+=1
        q.stop()
        if player:player.stop()
    status=tk.StringVar(value="Hazır")
    text=tk.Text(root,height=7,wrap="word",takefocus=True)
    tk.Label(root,text="Okunacak metin • Ctrl+Enter hemen okur, Escape durdurur").pack(anchor="w")
    text.pack(fill="both",expand=True,padx=8,pady=4)
    def move_focus(event):
        target=text.tk_focusPrev() if event.state & 1 else text.tk_focusNext()
        target.focus_set()
        return "break"
    text.bind("<Tab>",move_focus)
    text.bind("<Shift-Tab>",move_focus)
    mode=tk.StringVar(value="tr")
    tk.Label(root,text="Dil:").pack(anchor="w")
    for val,label in [("tr","Türkçe"),("auto","Otomatik"),("en","İngilizce")]:
        tk.Radiobutton(root,text=label,value=val,variable=mode,selectcolor="black",activeforeground="white",activebackground="black").pack(anchor="w")
    profile=tk.StringVar(value="normal")
    options=tk.Frame(root)
    options.pack(fill="x")
    for key,title in (("normal","Sade"),("detail","Ayrıntılı"),("technical","Teknik")):
        tk.Radiobutton(options,text=title,variable=profile,value=key,selectcolor="black").pack(side="left")
    def diagnose():
        from .language import explain
        from .turkish import spoken_tr
        from time import perf_counter
        raw=text.get("1.0","end-1c")
        start=perf_counter()
        lang,reason=explain(raw,mode.get())
        try:
            value=spoken_tr(raw,profile=profile.get()) if lang=="tr" else raw
            elapsed=(perf_counter()-start)*1000
            messagebox.showinfo("Eriora • Tanılama",f"{lang} — {reason}\nMetin hazırlama {elapsed:.2f} ms\n{value[:300]}")
        except Exception as exc:
            messagebox.showerror("Tanılama",str(exc))
    tk.Button(options,text="Tanılama",command=diagnose).pack(side="left")
    buttons=tk.Frame(root);buttons.pack(fill="x")
    def speak():
        nonlocal assist_epoch
        assist_epoch+=1
        q.submit(text.get("1.0","end-1c"),mode.get(),profile=profile.get());status.set("Sıraya eklendi")
    def preload():
        if warming.is_set():return
        warming.set();status.set("Motor hazırlanıyor")
        def work():
            try:
                engine=registry.engine("", "tr")
                prepare=getattr(engine,"prewarm",None) or getattr(engine,"warmup",None)
                if prepare is None:raise RuntimeError("Motor ön yüklemeyi desteklemiyor")
                prepare();notices.put("Motor hazır")
            except Exception as exc:errors.put(str(exc))
            finally:warming.clear()
        Thread(target=work,daemon=True).start()
    tk.Button(buttons,text="Motoru hazırla",command=preload).pack(side="left",padx=3)
    for label,cmd in [("Sıraya ekle",speak),("Duraklat",pause_reading),("Devam",resume_reading),("Durdur",stop_reading)]:
        tk.Button(buttons,text=label,command=cmd,activebackground="#333333",activeforeground="white").pack(side="left",padx=3)
    if assist:
        localrow=tk.Frame(root);localrow.pack(fill="x")
        def run_assist(action,payload):
            if assisting.is_set():return
            assisting.set();status.set("Yerel işlem hazırlanıyor")
            epoch=assist_epoch
            source_at_request=text.get("1.0","end-1c")
            def work():
                try:
                    result=assist.request(action,**payload)
                    if action=="warmup":notices.put("Çeviri motoru hazır")
                    else:assist_results.put((epoch,source_at_request,result.get("translation") if action=="translate" else result.get("text")))
                except Exception as exc:errors.put(str(exc))
                finally:assisting.clear()
            Thread(target=work,daemon=True).start()
        def translate_read():
            source=text.get("1.0","end-1c")
            if source.strip():run_assist("translate",{"text":source,"to":"tr"})
        def image_read():
            filename=filedialog.askopenfilename(filetypes=[("Görseller","*.png *.jpg *.jpeg *.bmp")])
            if filename:run_assist("ocr",{"path":filename})
        if assist.bundle:
            tk.Button(localrow,text="Türkçeye çevir ve oku",command=translate_read).pack(side="left",padx=3)
            tk.Button(localrow,text="Çeviriyi hazırla",command=lambda:run_assist("warmup",{})).pack(side="left",padx=3)
        tk.Button(localrow,text="Görseldeki metni oku",command=image_read).pack(side="left",padx=3)
    entries=tk.Frame(root);entries.pack(fill="x")
    key=tk.StringVar();value=tk.StringVar()
    tk.Label(entries,text="Kelime").grid(row=0,column=0)
    tk.Entry(entries,textvariable=key).grid(row=0,column=1,sticky="ew")
    tk.Label(entries,text="Telaffuz").grid(row=1,column=0)
    tk.Entry(entries,textvariable=value).grid(row=1,column=1,sticky="ew")
    entries.columnconfigure(1,weight=1)
    def edit(remove=False):
        try:
            p=user_dictionary();rules=read_rules(p) if p.exists() else {}
            if remove:rules.pop(key.get().strip(),None)
            else:rules[key.get().strip()]=value.get().strip()
            save_rules(rules,p);status.set("Sözlük kaydedildi")
        except Exception as e:messagebox.showerror("Sözlük",str(e))
    def load():
        filename=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if filename:
            try:
                p=user_dictionary();rules=read_rules(p) if p.exists() else {}
                rules.update(read_rules(filename));save_rules(rules,p);status.set("Sözlük içe aktarıldı")
            except Exception as e:messagebox.showerror("Sözlük",str(e))
    row=tk.Frame(root);row.pack(fill="x")
    for label,cmd in [("Kaydet",edit),("Kaldır",lambda:edit(True)),("Dinle",lambda:q.submit(value.get(),"tr")),("İçe aktar",load)]:
        tk.Button(row,text=label,command=cmd).pack(side="left",padx=3)
    tk.Label(root,textvariable=status,wraplength=700).pack(anchor="w")
    def poll():
        try:
            epoch,original,result=assist_results.get_nowait()
            if result and epoch==assist_epoch and original==text.get("1.0","end-1c"):
                text.delete("1.0","end");text.insert("1.0",result)
                stop_reading();q.submit(result,"tr",replace=True)
                status.set("Yerel işlem tamamlandı")
            elif result:status.set("Eski yerel sonuç iptal edildi")
        except Empty:pass
        try:status.set(notices.get_nowait())
        except Empty:pass
        try:status.set("Hata: "+errors.get_nowait())
        except Empty:pass
        root.after(200,poll)
    def close():
        q.close()
        if player:player.close()
        if assist:assist.close()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    root.bind("<Escape>",lambda e:stop_reading())
    def read_latest(event=None):
        stop_reading()
        q.submit(text.get("1.0","end-1c"),mode.get(),replace=True,profile=profile.get())
        status.set("En son okuma sıraya eklendi")
        return "break"
    root.bind("<Control-Return>",read_latest)
    text.focus_set();poll();root.mainloop()
