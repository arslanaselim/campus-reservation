"""Tkinter masaüstü adaptörü. Tüm iş kararları ortak modüle bırakılır."""
import argparse
from datetime import datetime, timedelta, time
import json
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.font import Font

from .engine import RezervasyonModulu, numara
from .messages import ACIKLAMA, RENK, ozet
from .models import KULLANILMIS, yaz

SAATLER = [f"{dakika//60:02}:{dakika%60:02}" for dakika in range(480, 1321, 15)]


class TalepSatiri:
    def __init__(self, parent, app, no):
        self.app = app
        self.frame = ttk.Frame(parent, padding=(0, 5))
        self.frame.pack(fill="x")
        self.kaynak = tk.StringVar()
        self.gun = tk.StringVar(value=app.gun.get())
        self.bas = tk.StringVar(value="10:00")
        self.son = tk.StringVar(value="11:00")
        ttk.Label(self.frame, text=f"{no:02}", style="Muted.TLabel").grid(row=0,column=0, rowspan=2, padx=(0,8))
        self.secim = ttk.Combobox(self.frame, textvariable=self.kaynak, state="readonly", width=14)
        self.secim.grid(row=0,column=1, columnspan=2,sticky="ew", pady=2)
        ttk.Combobox(self.frame, textvariable=self.gun, width=12,
                     values=app.gunler()).grid(row=0,column=3,columnspan=2, padx=(6,0),sticky="ew")
        ttk.Combobox(self.frame,textvariable=self.bas,values=SAATLER,width=8).grid(row=1,column=1, sticky="ew")
        ttk.Label(self.frame,text="→").grid(row=1,column=2,padx=4)
        ttk.Combobox(self.frame,textvariable=self.son,values=SAATLER,width=8).grid(row=1,column=3,sticky="ew")
        ttk.Button(self.frame,text="−",width=3,command=lambda:app.satir_sil(self)).grid(row=1,column=4,padx=(6,0))
        self.durum = ttk.Label(self.frame,text="Ücret için hesaplayın",style="Muted.TLabel",wraplength=340)
        self.durum.grid(row=2,column=1,columnspan=4,sticky="w",pady=(4,0))
        self.frame.columnconfigure(1,weight=1)
        self.frame.columnconfigure(3,weight=1)
        for v in [self.kaynak,self.gun,self.bas,self.son]:
            v.trace_add("write", lambda *_:app.form_degisti())
        self.yenile()

    def yenile(self):
        ids = list(self.app.modul.kaynaklar) if self.app.modul else []
        self.secim["values"] = ids
        if self.kaynak.get() not in ids:
            self.kaynak.set(ids[0] if ids else "")

    def veri(self):
        return dict(kaynak=self.kaynak.get(),baslangic=f"{self.gun.get()}T{self.bas.get()}",
                    bitis=f"{self.gun.get()}T{self.son.get()}")


class Uygulama:
    def __init__(self, root, baslangic=None):
        self.root = root
        self.modul = None
        self.kayitlar = []
        self.satirlar = []
        self.secili_r = None
        self._reddedilen = None
        self.gun = tk.StringVar(value="2027-03-08")
        self.uye = tk.StringVar()
        self.clock = tk.StringVar(value="Başlangıç dosyası seçin")
        self.root.title("Kampüs · Kaynak Rezervasyon Sistemi")
        self.root.geometry("1460x960")
        self.root.minsize(1180,820)
        self._stil()
        self._kur()
        if baslangic:
            self.yukle(baslangic)
        else:
            self.root.after(120,self.dosya_sec)

    def _stil(self):
        self.root.configure(bg="#eef2f7")
        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".",font=("DejaVu Sans",10), background="#f8fafc", foreground="#1d3049")
        s.configure("TFrame",background="#f8fafc")
        s.configure("TLabel",background="#f8fafc")
        s.configure("Muted.TLabel",foreground="#65748a",font=("DejaVu Sans",9))
        s.configure("Heading.TLabel",font=("DejaVu Sans",12,"bold"))
        s.configure("TButton",padding=(10,7),borderwidth=0)
        s.configure("Accent.TButton",background="#2359b8",foreground="white")
        s.map("Accent.TButton",background=[("active","#18488f")])
        s.configure("Treeview",rowheight=29,fieldbackground="white",background="white",borderwidth=0)
        s.configure("Treeview.Heading",font=("DejaVu Sans",9,"bold"),padding=6)
        s.map("Treeview",background=[("selected","#dce9ff")],foreground=[("selected","#17315b")])
        s.configure("TLabelframe",padding=8)

    def _kur(self):
        top = tk.Frame(self.root,bg="#132a46",padx=20,pady=13)
        top.pack(fill="x")
        tk.Label(top,text="KAMPÜS",font=("DejaVu Sans",18,"bold"),bg="#132a46",fg="white").pack(side="left")
        tk.Label(top,text="  /  Kaynak Rezervasyon Sistemi",font=("DejaVu Sans",11),bg="#132a46",fg="#c2d0e3").pack(side="left")
        tk.Label(top,textvariable=self.clock,font=("DejaVu Sans",11,"bold"),bg="#132a46",fg="#90dbc9").pack(side="right")
        tools = ttk.Frame(self.root,padding=(16,9))
        tools.pack(fill="x")
        ttk.Button(tools,text="Dosya aç",command=self.dosya_sec).pack(side="left")
        ttk.Button(tools,text="+ Üye",command=lambda:self.ekleme_penceresi("kullanici")).pack(side="left",padx=5)
        ttk.Button(tools,text="+ Kaynak",command=lambda:self.ekleme_penceresi("kaynak")).pack(side="left")
        ttk.Label(tools,text="Simüle saati ilerlet",style="Muted.TLabel").pack(side="left",padx=(22,8))
        self.hedef_gun = tk.StringVar(value=self.gun.get())
        self.hedef_saat = tk.StringVar(value="10:00")
        self.hedef_gun_widget = ttk.Combobox(tools,textvariable=self.hedef_gun,width=12)
        self.hedef_gun_widget.pack(side="left")
        ttk.Combobox(tools,textvariable=self.hedef_saat,values=SAATLER,width=7).pack(side="left",padx=5)
        ttk.Button(tools,text="İlerlet →",command=self.saati_ilerlet).pack(side="left")
        self.dosya_etiket = ttk.Label(tools,text="",style="Muted.TLabel")
        self.dosya_etiket.pack(side="right")

        main = ttk.Panedwindow(self.root,orient="horizontal")
        main.pack(fill="both",expand=True,padx=12,pady=(0,8))
        left = ttk.Frame(main,padding=8)
        right_shell = ttk.Frame(main,width=390)
        main.add(left,weight=3)
        main.add(right_shell,weight=1)
        # Hata açıklamaları uzasa da paket sonucu ve düğmeler erişilebilir kalır.
        self.talep_canvas = tk.Canvas(right_shell,highlightthickness=0,bg="#f8fafc",width=390)
        talep_scroll = ttk.Scrollbar(right_shell,orient="vertical",command=self.talep_canvas.yview)
        self.talep_canvas.configure(yscrollcommand=talep_scroll.set)
        self.talep_canvas.pack(side="left",fill="both",expand=True)
        talep_scroll.pack(side="right",fill="y")
        right = ttk.Frame(self.talep_canvas,padding=12)
        self._talep_window = self.talep_canvas.create_window(0,0,window=right,anchor="nw")
        right.bind("<Configure>",lambda e:self.talep_canvas.configure(scrollregion=self.talep_canvas.bbox("all")))
        self.talep_canvas.bind("<Configure>",lambda e:self.talep_canvas.itemconfigure(self._talep_window,width=e.width))
        lhead = ttk.Frame(left)
        lhead.pack(fill="x",pady=(0,8))
        ttk.Label(lhead,text="Kaynak takvimi",style="Heading.TLabel").pack(side="left")
        ttk.Button(lhead,text="‹",width=3,command=lambda:self.gun_kaydir(-1)).pack(side="left",padx=(18,4))
        self.gun_widget = ttk.Combobox(lhead,textvariable=self.gun,width=12)
        self.gun_widget.pack(side="left")
        self.gun_widget.bind("<<ComboboxSelected>>",lambda e:self.takvim_ciz())
        self.gun_widget.bind("<Return>",lambda e:self.takvim_ciz())
        ttk.Button(lhead,text="›",width=3,command=lambda:self.gun_kaydir(1)).pack(side="left",padx=4)
        ttk.Button(lhead,text="Simüle gün",command=self.bugun).pack(side="right")
        legend = ttk.Frame(left)
        legend.pack(fill="x",pady=(0,7))
        for ad, renk in [*RENK.items(),("BAKIM","#6f7d91"),("HAZIRLIK","#eee0b3")]:
            tk.Label(legend,text="  ",bg=renk).pack(side="left",padx=(0,3))
            ttk.Label(legend,text=ad,style="Muted.TLabel").pack(side="left",padx=(0,9))
        box = ttk.Frame(left)
        box.pack(fill="both",expand=True)
        self.canvas = tk.Canvas(box,bg="white",highlightthickness=0,height=265)
        vs = ttk.Scrollbar(box,orient="vertical",command=self.canvas.yview)
        hs = ttk.Scrollbar(box,orient="horizontal",command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
        self.canvas.grid(row=0,column=0,sticky="nsew")
        vs.grid(row=0,column=1,sticky="ns")
        hs.grid(row=1,column=0,sticky="ew")
        box.rowconfigure(0,weight=1)
        box.columnconfigure(0,weight=1)
        self.canvas.bind("<Configure>",lambda e:self.takvim_ciz())
        self.detay = ttk.Label(left,text="Bir rezervasyona tıklayın; ayrıntılar ve eylemler burada görünür.",wraplength=860)
        self.detay.pack(fill="x",pady=(9,4))
        action = ttk.Frame(left)
        action.pack(fill="x",pady=(0,8))
        for komut, ad in [("giris","Giriş"),("cikis","Çıkış"),("iptal","İptal")]:
            ttk.Button(action,text=ad,command=lambda k=komut:self.rez_eylem(k)).pack(side="left",padx=(0,6))
        self.eylem_sonuc = ttk.Label(left,text="",wraplength=870,style="Muted.TLabel")
        self.eylem_sonuc.pack(fill="x",pady=(0,5))

        tabs = self.tabs = ttk.Notebook(left)
        tabs.pack(fill="both",expand=True)
        panel = ttk.Frame(tabs,padding=9)
        log = ttk.Frame(tabs,padding=9)
        tabs.add(panel,text="  Kullanıcı paneli  ")
        tabs.add(log,text="  Olay günlüğü / JSON  ")
        self.olay_panel = ttk.Frame(tabs,padding=9)
        tabs.add(self.olay_panel,text="  Son işlem olayları  ")
        self.son_olay_liste = self._tree(self.olay_panel,[("zaman","Zaman",135),
            ("tur","Olay",160),("rezervasyon","Rez.",55),("kullanici","Üye",65),
            ("ucret","KP",40),("bakiye","Bakiye",60),("guvenilirlik","Güven",55)],height=5)
        self.uye_bilgi = ttk.Label(panel,text="",style="Heading.TLabel")
        self.uye_bilgi.pack(anchor="w",pady=(0,6))
        ttk.Button(panel,text="Kullanıcıyı sorgula",command=lambda:self.sorgula("kullanici",self.uye.get())).pack(anchor="w",pady=(0,5))
        uye_tabs = ttk.Notebook(panel)
        uye_tabs.pack(fill="both",expand=True)
        rez_panel,bek_panel = ttk.Frame(uye_tabs),ttk.Frame(uye_tabs)
        uye_tabs.add(rez_panel,text="Rezervasyonlar")
        uye_tabs.add(bek_panel,text="Bekleme kayıtları")
        self.rez_liste = self._tree(rez_panel,[('id','No',45),('kaynak','Kaynak',80),('bas','Başlangıç',140),
                              ('son','Bitiş',100),('durum','Durum',105),('ucret','KP',40)],height=4)
        self.rez_liste.bind("<<TreeviewSelect>>",self.panel_sec)
        self.bekleme_liste = self._tree(bek_panel,[("id","No",45),("kaynak","Kaynak",90),
                    ("bas","Başlangıç",140),("son","Bitiş",140),("kayit","Kayıt saati",140)],height=4)
        self.bekleme_bilgi = ttk.Label(panel,text="Bekleme kaydı yok.",wraplength=860,style="Muted.TLabel")
        self.bekleme_bilgi.pack(anchor="w",pady=6)
        lp = ttk.Panedwindow(log,orient="horizontal")
        lp.pack(fill="both",expand=True)
        lf, rf = ttk.Frame(lp), ttk.Frame(lp)
        lp.add(lf,weight=1)
        lp.add(rf,weight=2)
        self.log_liste = self._tree(lf,[('no','#',35),('ad','İşlem',105),('durum','Sonuç',85)],height=5)
        self.log_liste.bind("<<TreeviewSelect>>",self.log_sec)
        self.log_json = tk.Text(rf,height=8,width=35,wrap="word",font=("DejaVu Sans Mono",9),
                                bg="#11243b",fg="#d8e5f5",borderwidth=0,padx=10,pady=8)
        self.log_json.pack(fill="both",expand=True,padx=(8,0))
        self.log_json.configure(state="disabled")

        ttk.Label(right,text="Yeni talep",style="Heading.TLabel").pack(anchor="w")
        ttk.Label(right,text="Tek kaynak veya aynı anda birden çok kaynak",style="Muted.TLabel").pack(anchor="w",pady=(3,12))
        ttk.Label(right,text="Kullanıcı").pack(anchor="w")
        self.uye_secim = ttk.Combobox(right,textvariable=self.uye,state="readonly")
        self.uye_secim.pack(fill="x",pady=(4,3))
        self.uye_secim.bind("<<ComboboxSelected>>",lambda e:(self.form_degisti(),self.panel_yenile()))
        self.uye_adi = ttk.Label(right,text="",style="Muted.TLabel",wraplength=360)
        self.uye_adi.pack(anchor="w",pady=(0,8))
        ttk.Separator(right).pack(fill="x",pady=6)
        self.satir_alani = ttk.Frame(right)
        self.satir_alani.pack(fill="x")
        ttk.Button(right,text="+ Paket kalemi ekle",command=self.satir_ekle).pack(fill="x",pady=(8,5))
        ttk.Button(right,text="Ücreti hesapla",command=self.fiyatla).pack(fill="x",pady=3)
        self.gonder_btn = ttk.Button(right,text="Rezervasyon oluştur",style="Accent.TButton",command=self.gonder)
        self.gonder_btn.pack(fill="x",pady=4)
        self.bekle_btn = ttk.Button(right,text="Aynı talep için bekleme aç",command=self.beklemeye_al)
        self.talep_sonuc = ttk.Label(right,text="Başlangıç dosyası seçerek başlayın.",wraplength=355)
        self.talep_sonuc.pack(fill="x",pady=(10,4))
        ttk.Label(right,text="KP: Kaynak Puanı\nTüm işlemler üstteki simüle saate göre yürütülür.",
                  style="Muted.TLabel",wraplength=355).pack(side="bottom",anchor="w",pady=8)
        self.footer = ttk.Label(self.root,text="Bellekte çalışan simülasyon · Başlangıç dosyası değiştirilmez",padding=(16,6),style="Muted.TLabel")
        self.footer.pack(fill="x")

    @staticmethod
    def _tree(parent, kolonlar, height):
        frame = ttk.Frame(parent)
        frame.pack(fill="both",expand=True)
        t = ttk.Treeview(frame,columns=[c[0] for c in kolonlar],show="headings",height=height,selectmode="browse")
        for id, ad, w in kolonlar:
            t.heading(id,text=ad)
            t.column(id,width=w,minwidth=35)
        sb = ttk.Scrollbar(frame,orient="vertical",command=t.yview)
        t.configure(yscrollcommand=sb.set)
        t.pack(side="left",fill="both",expand=True)
        sb.pack(side="right",fill="y")
        return t

    def gunler(self):
        bas = self.modul.saat.date() if self.modul else datetime(2027,3,8).date()
        return [(bas + timedelta(days=i)).isoformat() for i in range(32)]

    def dosya_sec(self):
        yol = filedialog.askopenfilename(title="Başlangıç JSON dosyasını seçin",filetypes=[("JSON","*.json")])
        if yol:
            self.yukle(yol)

    def yukle(self,yol):
        try:
            with open(yol,encoding="utf-8-sig") as f:
                yeni = RezervasyonModulu(json.load(f))
        except (OSError,ValueError,KeyError,TypeError) as e:
            messagebox.showerror("Dosya yüklenemedi",str(e))
            return False
        self.modul = yeni
        self.kayitlar.clear()
        self.log_liste.delete(*self.log_liste.get_children())
        self.log_json.configure(state="normal")
        self.log_json.delete("1.0","end")
        self.log_json.configure(state="disabled")
        self.secili_r = None
        self._reddedilen = None
        self.son_olay_liste.delete(*self.son_olay_liste.get_children())
        self.tabs.select(0)
        for s in self.satirlar:
            s.frame.destroy()
        self.satirlar.clear()
        self.gun.set(self.modul.saat.date().isoformat())
        self.hedef_gun.set(self.gun.get())
        self.hedef_saat.set(self.modul.saat.strftime("%H:%M"))
        self.uye.set(next(iter(self.modul.kullanicilar),""))
        self.dosya_etiket.configure(text=Path(yol).name)
        self.eylem_sonuc.configure(text="")
        self.talep_sonuc.configure(text="Dosya yüklendi. Talep bilgilerini seçin.")
        self.satir_ekle()
        self.yenile()
        return True

    def form_degisti(self):
        self._reddedilen = None
        self.bekle_btn.pack_forget()
        self.talep_sonuc.configure(text="Talep değişti; ücreti yeniden hesaplayın.")
        for s in self.satirlar:
            s.durum.configure(text="Ücret için yeniden hesaplayın")

    def satir_ekle(self):
        if not self.modul:
            return
        # Kalem sayısı iş kuralıyla engellenmez: sınırın reddini de modül verir.
        self.satirlar.append(TalepSatiri(self.satir_alani,self,len(self.satirlar)+1))
        self.gonder_btn.configure(text="Paket oluştur" if len(self.satirlar)>1 else "Rezervasyon oluştur")
        self.form_degisti()

    def satir_sil(self,satir):
        self.satirlar.remove(satir)
        satir.frame.destroy()
        self.gonder_btn.configure(text="Paket oluştur" if len(self.satirlar)!=1 else "Rezervasyon oluştur")
        self.form_degisti()

    def _dispatch(self,komut):
        if not self.modul:
            self.talep_sonuc.configure(text="Önce bir başlangıç dosyası seçin.")
            return None
        s = self.modul.execute(komut)
        if s["durum"]=="TAMAM" and komut["komut"] not in {"fiyat","sorgu"}:
            self.form_degisti()
        self.kayitlar.append((komut,s))
        self.log_liste.insert("","end",iid=str(len(self.kayitlar)-1),values=(s["no"],s["komut"],s.get("kod",s["durum"])))
        self.log_liste.see(str(len(self.kayitlar)-1))
        self.yenile()
        self.son_olay_liste.delete(*self.son_olay_liste.get_children())
        for i,o in enumerate(s.get("olaylar",[])):
            self.son_olay_liste.insert("","end",iid=str(i),values=(o["zaman"].replace("T"," "),
                o["tur"],o.get("rezervasyon",""),o.get("kullanici",""),o.get("ucret",""),
                o.get("bakiye",""),o.get("guvenilirlik","")))
        if s.get("olaylar"):
            self.tabs.select(self.olay_panel)
        return s

    def fiyatla(self):
        if not self.modul:
            self.talep_sonuc.configure(text="Önce bir başlangıç dosyası seçin.")
            return
        toplam = 0
        for satir in self.satirlar:
            s = self._dispatch(dict(komut="fiyat",kullanici=self.uye.get(),**satir.veri()))
            if s:
                satir.durum.configure(text=f"{s['ucret']} KP" if s["durum"] == "TAMAM" else ozet(s))
                toplam += s.get("ucret",0)
        self.talep_sonuc.configure(text=f"Geçerli kalemlerin toplamı: {toplam} KP.\nKesin kabul ve paket kontrolleri gönderimde yapılır.")

    def gonder(self):
        if not self.modul:
            return
        self.fiyatla()  # Gönderimden önce ortak fiyat fonksiyonuyla görünür teklif.
        if len(self.satirlar) == 1:
            k = dict(komut="rezervasyon",kullanici=self.uye.get(),**self.satirlar[0].veri())
        else:
            k = dict(komut="paket",kullanici=self.uye.get(),kalemler=[s.veri() for s in self.satirlar])
        s = self._dispatch(k)
        self.talep_sonuc.configure(text=ozet(s))
        if s["durum"] == "TAMAM":
            ids = s.get("rezervasyonlar", [s.get("rezervasyon_id")])
            ucretler = s.get("ucretler", [s.get("ucret")])
            for satir, rid, ucret in zip(self.satirlar, ids, ucretler):
                satir.durum.configure(text=f"TAMAM · {rid} · {ucret} KP")
        for kalem in s.get("kalemler",[]):
            self.satirlar[kalem["sira"]].durum.configure(text=ozet(kalem))
        if s.get("kod") in {"KESISME","HAZIRLIK_IHLALI"} and len(self.satirlar)==1:
            self._reddedilen = {**k,"komut":"bekleme"}
            self.bekle_btn.pack(before=self.talep_sonuc,fill="x",pady=5)
        else:
            self.bekle_btn.pack_forget()
        self.root.update_idletasks()
        self.talep_canvas.yview_moveto(1)
        return s

    def beklemeye_al(self):
        if self._reddedilen:
            s = self._dispatch(dict(self._reddedilen))
            self.talep_sonuc.configure(text=ozet(s))
            self.bekle_btn.pack_forget()
            self._reddedilen = None
            return s

    def saati_ilerlet(self):
        s = self._dispatch(dict(komut="saat",zaman=f"{self.hedef_gun.get()}T{self.hedef_saat.get()}"))
        if s:
            self.eylem_sonuc.configure(text=ozet(s))
            self.form_degisti()
        return s

    def rez_eylem(self,komut):
        if self.secili_r:
            s = self._dispatch(dict(komut=komut,rezervasyon=self.secili_r))
            self.eylem_sonuc.configure(text=ozet(s))
            return s
        self.eylem_sonuc.configure(text="Takvimden veya kullanıcı listesinden bir rezervasyon seçin.")

    def sorgula(self,tur,id):
        k = dict(komut="sorgu",tur=tur,id=id)
        if tur=="kaynak":
            k["gun"] = self.gun.get()
        s = self._dispatch(k)
        if s:
            self.eylem_sonuc.configure(text=ozet(s)+" · Ayrıntılar olay günlüğünde.")
        return s

    def yenile(self):
        if not self.modul:
            return
        self.clock.set(f"SİMÜLE SAAT   {yaz(self.modul.saat).replace('T','  ')}")
        self.uye_secim["values"] = list(self.modul.kullanicilar)
        self.gun_widget["values"] = self.hedef_gun_widget["values"] = self.gunler()
        for s in self.satirlar:
            s.yenile()
        self.panel_yenile()
        self.takvim_ciz()
        self.rez_detay()

    def panel_yenile(self):
        if not self.modul:
            return
        self.rez_liste.delete(*self.rez_liste.get_children())
        self.bekleme_liste.delete(*self.bekleme_liste.get_children())
        u = self.modul.kullanicilar.get(self.uye.get())
        if not u:
            self.uye_adi.configure(text="Üye ekleyin")
            self.uye_bilgi.configure(text="Kullanıcı seçilmedi")
            self.bekleme_bilgi.configure(text="Bekleme kaydı yok.")
            return
        self.uye_adi.configure(text=f"{u.ad} · {u.rol}\nSertifikalar: {', '.join(u.sertifikalar) or 'yok'}")
        self.uye_bilgi.configure(text=f"{u.ad}   ·   {u.bakiye} KP   ·   Güvenilirlik {u.guvenilirlik}/100")
        for r in sorted((r for r in self.modul.rezervasyonlar.values() if r.kullanici==u.id),key=lambda r:(r.baslangic,numara(r))):
            self.rez_liste.insert("","end",iid=r.id,values=(r.id,r.kaynak,yaz(r.baslangic).replace('T',' '),
                                  r.bitis.strftime("%H:%M"),r.durum,r.ucret),tags=(r.durum,))
        for durum,renk in RENK.items():
            self.rez_liste.tag_configure(durum,background=renk)
        kayit = [b for b in self.modul.beklemeler.values() if b.kullanici==u.id]
        for b in sorted(kayit,key=lambda b:(b.baslangic,numara(b))):
            self.bekleme_liste.insert("","end",iid=b.id,values=(b.id,b.kaynak,
                yaz(b.baslangic).replace("T"," "),yaz(b.bitis).replace("T"," "),
                yaz(b.kayit_saati).replace("T"," ")))
        self.bekleme_bilgi.configure(text=f"{len(kayit)} bekleme kaydı · Bekleme kayıtları sekmesinde." if kayit else "Bekleme kaydı yok.")

    def panel_sec(self,_=None):
        if self.rez_liste.selection():
            self.secili_r = self.rez_liste.selection()[0]
            self.rez_detay()

    def rez_detay(self):
        r = self.modul.rezervasyonlar.get(self.secili_r) if self.modul else None
        if r:
            self.detay.configure(text=f"{r.id} · {self.modul.kullanicilar[r.kullanici].ad} ({r.kullanici}) · {r.kaynak} · "
                f"{yaz(r.baslangic).replace('T',' ')} → {r.bitis:%H:%M} · {r.ucret} KP · {r.durum} · Paket: {r.paket or 'yok'}")
        else:
            self.detay.configure(text="Takvimden bir rezervasyon seçin; ayrıntılar ve eylemler burada görünür.")

    def log_sec(self,_=None):
        if self.log_liste.selection():
            k,s = self.kayitlar[int(self.log_liste.selection()[0])]
            self.log_json.configure(state="normal")
            self.log_json.delete("1.0","end")
            self.log_json.insert("1.0",json.dumps({"komut":k,"sonuc":s},ensure_ascii=False,indent=2))
            self.log_json.configure(state="disabled")

    def gun_kaydir(self,n):
        try:
            self.gun.set((datetime.strptime(self.gun.get(),"%Y-%m-%d").date()+timedelta(days=n)).isoformat())
            self.takvim_ciz()
        except ValueError:
            self.eylem_sonuc.configure(text="Gün biçimi YYYY-AA-GG olmalı.")

    def bugun(self):
        if self.modul:
            self.gun.set(self.modul.saat.date().isoformat())
            self.takvim_ciz()

    def takvim_ciz(self):
        c = self.canvas
        c.delete("all")
        if not self.modul:
            return
        try:
            gun = datetime.strptime(self.gun.get(),"%Y-%m-%d")
        except ValueError:
            c.create_text(20,30,anchor="w",text="Geçerli gün seçin: YYYY-AA-GG",fill="#9c2339")
            return
        bas = gun.replace(hour=8)
        etiket_fontu = Font(root=self.root,font=("DejaVu Sans",8))
        w = max(910,c.winfo_width()-10)
        label_w, sag = 140, w-14
        def x(t):
            dakika = max(0,min(840,(t-bas).total_seconds()/60))
            return label_w+(sag-label_w)*dakika/840
        for i in range(57):
            xx = label_w+(sag-label_w)*i/56
            if i%4==0:
                c.create_text(xx,18,text=f"{8+i//4:02}:00",font=("DejaVu Sans",8),fill="#4b617b")
        y = 38
        for kaynak in self.modul.kaynaklar.values():
            kayitlar = sorted((r for r in self.modul.rezervasyonlar.values()
                               if r.kaynak==kaynak.id and r.baslangic.date()==gun.date()),
                               key=lambda r:(r.baslangic,numara(r)))
            h = self.modul.turler[kaynak.tur].hazirlik_dk
            # Görsel aralık bölüştürme: eski ve yeni kayıtlar ayrı alt satırlara.
            sonlar, yerlestir = [], []
            for r in kayitlar:
                sag_an = max(r.baslangic+timedelta(minutes=1),r.bitis)
                if r.durum in KULLANILMIS:
                    sag_an += timedelta(minutes=h)
                lane = next((i for i,s in enumerate(sonlar) if s<=r.baslangic),len(sonlar))
                if lane==len(sonlar):
                    sonlar.append(sag_an)
                else:
                    sonlar[lane] = sag_an
                yerlestir.append((r,lane))
            yukseklik = max(58, len(sonlar)*32+16)
            c.create_rectangle(0,y,w,y+yukseklik,fill="#fbfcfe",outline="#dce3ed")
            tag_k = f"kaynak_{kaynak.id}"
            c.create_text(12,y+18,anchor="w",text=kaynak.id,font=("DejaVu Sans",10,"bold"),fill="#2359b8",tags=(tag_k,))
            c.create_text(12,y+36,anchor="w",text=kaynak.ad[:20],font=("DejaVu Sans",8),fill="#6d7b8e")
            c.tag_bind(tag_k,"<Button-1>",lambda e,id=kaynak.id:self.sorgula("kaynak",id))
            for i in range(57):
                xx = label_w+(sag-label_w)*i/56
                c.create_line(xx,y,xx,y+yukseklik,fill="#dbe3ec" if i%4==0 else "#edf1f6",dash=() if i%4==0 else (1,4))
            for b in self.modul.bakimlar:
                if b.kaynak==kaynak.id and b.baslangic<gun+timedelta(days=1) and b.bitis>gun:
                    c.create_rectangle(x(b.baslangic),y+4,x(b.bitis),y+yukseklik-4,fill="#6f7d91",outline="",stipple="gray50")
                    c.create_text((x(b.baslangic)+x(b.bitis))/2,y+22,text="BAKIM",fill="#233a56",font=("DejaVu Sans",8,"bold"))
            for r,lane in yerlestir:
                yy = y+8+lane*32
                if r.durum in KULLANILMIS and h:
                    c.create_rectangle(x(r.bitis),yy,x(r.bitis+timedelta(minutes=h)),yy+25,fill="#eee0b3",outline="#d4bd70",stipple="gray50")
                tag = f"rez_{r.id}"
                c.create_rectangle(x(r.baslangic),yy,max(x(r.baslangic)+3,x(r.bitis)),yy+25,
                                   fill=RENK[r.durum],outline="#557cb8" if r.id==self.secili_r else "#aebdd1",tags=(tag,))
                etiket = f"{r.id} · {r.kullanici}"
                genislik = x(r.bitis)-x(r.baslangic)-12
                while etiket and etiket_fontu.measure(etiket)>genislik:
                    etiket = etiket[:-1]
                if etiket:
                    c.create_text(x(r.baslangic)+5,yy+12,anchor="w",text=etiket,
                                   font=("DejaVu Sans",8),fill="#19395c",tags=(tag,))
                c.tag_bind(tag,"<Button-1>",lambda e,id=r.id:self.takvim_sec(id))
                c.tag_bind(tag,"<Enter>",lambda e:c.configure(cursor="hand2"))
                c.tag_bind(tag,"<Leave>",lambda e:c.configure(cursor=""))
            y += yukseklik
        if self.modul.saat.date()==gun.date() and time(8)<=self.modul.saat.time()<=time(22):
            xx = x(self.modul.saat)
            c.create_line(xx,32,xx,y,fill="#c73254",width=2)
            c.create_polygon(xx-4,30,xx+4,30,xx,36,fill="#c73254",outline="")
        c.configure(scrollregion=(0,0,w,y+4))

    def takvim_sec(self,id):
        self.secili_r = id
        self.rez_detay()
        self.takvim_ciz()

    def ekleme_penceresi(self,tur):
        if not self.modul:
            return
        return EklemePenceresi(self,tur)


class EklemePenceresi:
    def __init__(self,app,tur):
        self.app,self.tur = app,tur
        self.win = tk.Toplevel(app.root)
        self.win.title("Yeni üye" if tur=="kullanici" else "Yeni kaynak")
        self.win.geometry("480x550")
        self.win.transient(app.root)
        f = ttk.Frame(self.win,padding=20)
        f.pack(fill="both",expand=True)
        self.deger = {}
        alanlar = [("id","Kimlik"),("ad","Ad")]
        alanlar += [("rol","Rol"),("bakiye","Bakiye (KP)"),("guvenilirlik","Güvenilirlik")]
        if tur=="kaynak":
            alanlar = [("id","Kimlik"),("ad","Ad"),("tur","Kaynak türü")]
        for key,label in alanlar:
            ttk.Label(f,text=label).pack(anchor="w",pady=(7,3))
            v = tk.StringVar()
            self.deger[key] = v
            values = list(app.modul.roller) if key=="rol" else list(app.modul.turler) if key=="tur" else None
            widget = ttk.Combobox(f,textvariable=v,values=values,state="readonly") if values is not None else ttk.Entry(f,textvariable=v)
            widget.pack(fill="x")
            if values:
                v.set(values[0])
        if tur=="kullanici":
            def varsayilan(*_):
                self.deger["bakiye"].set(str(app.modul.roller[self.deger["rol"].get()].haftalik_kota))
            self.deger["rol"].trace_add("write",varsayilan)
            varsayilan()
            self.deger["guvenilirlik"].set("80")
            secimler = sorted({t.sertifika for t in app.modul.turler.values() if t.sertifika}
                              | {s for u in app.modul.kullanicilar.values() for s in u.sertifikalar})
            etiket = "Sertifikalar (çoklu seçim)"
        else:
            secimler,etiket = list(app.modul.roller),"İzinli roller (çoklu seçim)"
        ttk.Label(f,text=etiket).pack(anchor="w",pady=(12,4))
        self.secim = tk.Listbox(f,selectmode="multiple",height=4,exportselection=False,
                               font=("DejaVu Sans",10),borderwidth=0,highlightthickness=1)
        self.secim.pack(fill="x")
        for s in secimler:
            self.secim.insert("end",s)
        if tur=="kaynak":
            self.secim.selection_set(0,"end")
        ttk.Button(f,text="Ekle",style="Accent.TButton",command=self.gonder).pack(fill="x",pady=(15,8))
        self.sonuc = ttk.Label(f,text="",wraplength=425)
        self.sonuc.pack(anchor="w")

    def gonder(self):
        k = {key:v.get() for key,v in self.deger.items()}
        if self.tur=="kullanici":
            # Dönüştürülemeyen değer de modüle gider ve GECERSIZ_DEGER alır.
            for key in ["bakiye","guvenilirlik"]:
                try:
                    k[key] = int(k[key])
                except ValueError:
                    if key=="bakiye":
                        try:
                            k[key] = float(k[key])
                        except ValueError:
                            pass
            k["sertifikalar"] = [self.secim.get(i) for i in self.secim.curselection()]
        else:
            k["izinli_roller"] = [self.secim.get(i) for i in self.secim.curselection()]
        s = self.app._dispatch(dict(komut=f"{self.tur}_ekle",**k))
        self.sonuc.configure(text=ozet(s))
        if s["durum"]=="TAMAM":
            if self.tur=="kullanici":
                self.app.uye.set(k["id"])
                self.app.form_degisti()
                self.app.panel_yenile()
            self.app.talep_sonuc.configure(text=f"Eklendi: {k['id']} · {k['ad']}")
            self.win.destroy()
        return s


def main():
    p = argparse.ArgumentParser(description="Kampüs masaüstü uygulaması")
    p.add_argument("baslangic",nargs="?")
    args = p.parse_args()
    root = tk.Tk()
    Uygulama(root,args.baslangic)
    root.mainloop()


if __name__=="__main__":
    main()
