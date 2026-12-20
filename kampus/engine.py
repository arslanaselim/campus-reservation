"""K1-K11: tek doğruluk kaynağı; GUI, terminal veya gerçek saat bağımlılığı yok."""
from copy import deepcopy
from datetime import datetime, timedelta, time
from decimal import Decimal, ROUND_HALF_UP

from .models import (AKTIF, KULLANILMIS, Aralik, Bekleme, Kaynak, KaynakTuru,
                     Kullanici, Rezervasyon, Rol, bosluk, kesisir, yaz, zaman)


def tamam(**alanlar):
    return {"durum": "TAMAM", **alanlar}


def red(kod, **alanlar):
    return {"durum": "RED", "kod": kod, **alanlar}


def numara(kayit):
    return int(kayit.id[1:])


class RezervasyonModulu:
    def __init__(self, veri: dict):
        veri = deepcopy(veri)  # Çağıranın sözlüğünü değiştirme.
        self.saat = zaman(veri["saat"])
        self.turler = {k: KaynakTuru(**{**v, "temel_ucret": Decimal(str(v["temel_ucret"]))})
                       for k, v in veri["kaynak_turleri"].items()}
        self.roller = {k: Rol(**v) for k, v in veri["roller"].items()}
        self.kaynaklar: dict[str, Kaynak] = {}
        self.kullanicilar: dict[str, Kullanici] = {}
        self.rezervasyonlar: dict[str, Rezervasyon] = {}
        self.beklemeler: dict[str, Bekleme] = {}
        self.bakimlar = [Aralik(v["kaynak"], zaman(v["baslangic"]), zaman(v["bitis"]))
                        for v in veri["bakim_pencereleri"]]
        self._r = self._p = self._b = self._no = 0
        for k in veri["kaynaklar"]:
            sonuc = self.kaynak_ekle(**k)
            if sonuc["durum"] == "RED":
                raise ValueError(f"Başlangıç kaynağı {k.get('id')}: {sonuc['kod']}")
        for u in veri["kullanicilar"]:
            sonuc = self.kullanici_ekle(**u)
            if sonuc["durum"] == "RED":
                raise ValueError(f"Başlangıç kullanıcısı {u.get('id')}: {sonuc['kod']}")
        for b in self.bakimlar:
            if b.kaynak not in self.kaynaklar or b.bitis <= b.baslangic:
                raise ValueError("Geçersiz bakım penceresi")
        for t in self.turler.values():
            if t.hazirlik_dk < 0 or t.temel_ucret < 0:
                raise ValueError("Negatif tür parametresi")
        for rol in self.roller.values():
            if rol.haftalik_kota < 0 or rol.ileri_gun < 0 or rol.azami_sure_dk < 0:
                raise ValueError("Geçersiz rol parametresi")

    def execute(self, komut: dict) -> dict:
        """İki adaptörün ortak komut giriş noktası; her çağrıda tam bir sonuç."""
        self._no += 1
        ad = komut.get("komut", "") if isinstance(komut, dict) else ""
        isleyiciler = {
            "rezervasyon": self.rezervasyon, "fiyat": self.fiyat, "paket": self.paket,
            "bekleme": self.bekleme, "saat": self.saat_ilerlet, "iptal": self.iptal,
            "giris": self.giris, "cikis": self.cikis, "sorgu": self.sorgu,
            "kullanici_ekle": self.kullanici_ekle, "kaynak_ekle": self.kaynak_ekle,
        }
        if not isinstance(ad, str):
            sonuc = red("GECERSIZ_GIRDI")
        elif ad not in isleyiciler:
            sonuc = red("BILINMEYEN_KOMUT")
        else:
            try:
                sonuc = isleyiciler[ad](**{k: v for k, v in komut.items() if k != "komut"})
            except (KeyError, TypeError, ValueError, OverflowError):
                # Şartname dışı bozuk girdi; geçerli girdinin iş hata kodları aşağıdadır.
                sonuc = red("GECERSIZ_GIRDI")
        return {"no": self._no, "komut": ad, **sonuc}

    def kullanici_ekle(self, id, ad, rol, sertifikalar, bakiye, guvenilirlik):
        if id in self.kullanicilar:
            return red("ID_MEVCUT")
        if rol not in self.roller:
            return red("TANIMSIZ_DEGER")
        if (type(bakiye) not in (int, float) or not 0 <= bakiye <= self.roller[rol].haftalik_kota
                or type(guvenilirlik) is not int or not 0 <= guvenilirlik <= 100):
            return red("GECERSIZ_DEGER")
        self.kullanicilar[id] = Kullanici(id, ad, rol, list(sertifikalar), bakiye, guvenilirlik)
        return tamam()

    def kaynak_ekle(self, id, ad, tur, izinli_roller):
        if id in self.kaynaklar:
            return red("ID_MEVCUT")
        if tur not in self.turler or any(r not in self.roller for r in izinli_roller):
            return red("TANIMSIZ_DEGER")
        self.kaynaklar[id] = Kaynak(id, ad, tur, tuple(izinli_roller))
        return tamam()

    def _dogrula(self, kullanici, kaynak, baslangic, bitis, *,
                 bakiye_kontrol=True, cakisma_kontrol=True):
        """K10 sırası bütün kayıtlar üzerinde korunur; kayıt sırasına bağlı değildir."""
        if kullanici not in self.kullanicilar or kaynak not in self.kaynaklar:
            return "BULUNAMADI", None
        try:
            b, e = zaman(baslangic), zaman(bitis)
        except (ValueError, TypeError):
            return "ZAMAN_ADIMI_HATASI", None
        if b.minute % 15 or e.minute % 15 or e <= b:
            return "ZAMAN_ADIMI_HATASI", None
        if b < self.saat:
            return "GECMIS_ZAMAN", None
        if b.date() != e.date() or b.time() < time(8) or e.time() > time(22):
            return "CALISMA_SAATI_DISI", None
        u, k = self.kullanicilar[kullanici], self.kaynaklar[kaynak]
        rol, tur = self.roller[u.rol], self.turler[k.tur]
        sure = (e - b).total_seconds() / 60
        if not 30 <= sure <= rol.azami_sure_dk:
            return "SURE_SINIRI", None
        ileri = 1 if u.guvenilirlik < 50 else rol.ileri_gun
        if b > self.saat + timedelta(days=ileri):
            return "ILERI_TARIH_SINIRI", None
        if u.rol not in k.izinli_roller:
            return "ROL_IZNI_YOK", None
        if tur.sertifika is not None and tur.sertifika not in u.sertifikalar:
            return "SERTIFIKA_YOK", None
        if any(x.kaynak == kaynak and kesisir(b, e, x.baslangic, x.bitis)
               for x in self.bakimlar):
            return "BAKIM", None
        digerleri = [r for r in self.rezervasyonlar.values() if r.kaynak == kaynak]
        if cakisma_kontrol:
            if any(r.durum in AKTIF and kesisir(b, e, r.baslangic, r.bitis) for r in digerleri):
                return "KESISME", None
            if any(r.durum in KULLANILMIS
                   and not kesisir(b, e, r.baslangic, r.bitis)
                   and bosluk(b, e, r.baslangic, r.bitis) < tur.hazirlik_dk for r in digerleri):
                return "HAZIRLIK_IHLALI", None
        if any(r.durum in KULLANILMIS and r.kullanici == kullanici
               and bosluk(b, e, r.baslangic, r.bitis) < 60 for r in digerleri):
            return "ARDISIK_KULLANIM", None
        ucret = self._ucret(kaynak, b, e)
        if bakiye_kontrol and ucret > u.bakiye:
            return "BAKIYE_YETERSIZ", None
        return None, ucret

    def _ucret(self, kaynak, b, e):
        tur_adi = self.kaynaklar[kaynak].tur
        tur = self.turler[tur_adi]
        adet = sum(k.tur == tur_adi for k in self.kaynaklar.values())
        toplam = Decimal(0)
        dilim = b
        bantlar = {}
        while dilim < e:
            saat = 8 + ((dilim.hour - 8) // 2) * 2
            if saat not in bantlar:
                bant_b = datetime.combine(b.date(), time(saat))
                bant_e = bant_b + timedelta(hours=2)
                dakika = sum(int((min(r.bitis, bant_e) - max(r.baslangic, bant_b)).total_seconds() // 60)
                             for r in self.rezervasyonlar.values()
                             if r.durum in AKTIF and self.kaynaklar[r.kaynak].tur == tur_adi
                             and kesisir(bant_b, bant_e, r.baslangic, r.bitis))
                # floor(4 * doluluk) tamsayı bölmeyle tam hesaplanır.
                bantlar[saat] = Decimal(1) + Decimal("0.25") * (4 * dakika // (adet * 120))
            pik = Decimal("1.5") if tur.enerji_yogun and 10 <= dilim.hour < 16 else Decimal(1)
            toplam += tur.temel_ucret * Decimal("0.25") * bantlar[saat] * pik
            dilim += timedelta(minutes=15)
        # Python round() yarım değerlerde çift sayıya yuvarlar; K5 bunu istemez.
        return int(toplam.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def fiyat(self, kullanici, kaynak, baslangic, bitis):
        kod, ucret = self._dogrula(kullanici, kaynak, baslangic, bitis, bakiye_kontrol=False)
        return red(kod) if kod else tamam(ucret=ucret)

    def _olustur(self, kullanici, kaynak, baslangic, bitis, ucret, paket=None):
        self._r += 1
        r = Rezervasyon(f"r{self._r}", kullanici, kaynak, zaman(baslangic), zaman(bitis), ucret,
                        paket=paket)
        self.rezervasyonlar[r.id] = r
        self.kullanicilar[kullanici].bakiye -= ucret
        return r

    def rezervasyon(self, kullanici, kaynak, baslangic, bitis):
        kod, ucret = self._dogrula(kullanici, kaynak, baslangic, bitis)
        if kod:
            return red(kod)
        r = self._olustur(kullanici, kaynak, baslangic, bitis, ucret)
        return tamam(rezervasyon_id=r.id, ucret=ucret, bakiye=self.kullanicilar[kullanici].bakiye)

    def paket(self, kullanici, kalemler):
        if kullanici not in self.kullanicilar:
            return red("BULUNAMADI")
        if not 2 <= len(kalemler) <= 4:
            return red("PAKET_BOYUTU", kalemler=[])
        if self.kullanicilar[kullanici].guvenilirlik < 50:
            return red("GUVENILIRLIK_DUSUK", kalemler=[])
        sonuclar, ucretler = [], []
        # Henüz hiçbir kalemi eklemiyoruz: bütün fiyatlar aynı anlık görüntüde.
        for i, k in enumerate(kalemler):
            kod, ucret = self._dogrula(kullanici, **k, bakiye_kontrol=False)
            sonuclar.append({"sira": i, **(red(kod) if kod else tamam())})
            ucretler.append(ucret)
        if any(s["durum"] == "RED" for s in sonuclar):
            return red("PAKET_RED", kalemler=sonuclar)
        for i, k in enumerate(kalemler):
            for diger in kalemler[i + 1:]:
                if k["kaynak"] == diger["kaynak"]:
                    b, e = zaman(k["baslangic"]), zaman(k["bitis"])
                    b2, e2 = zaman(diger["baslangic"]), zaman(diger["bitis"])
                    h = self.turler[self.kaynaklar[k["kaynak"]].tur].hazirlik_dk
                    if kesisir(b, e, b2, e2) or bosluk(b, e, b2, e2) < max(h, 60):
                        return red("PAKET_ICI_KESISME", kalemler=sonuclar)
        toplam = sum(ucretler)
        if toplam > self.kullanicilar[kullanici].bakiye:
            return red("BAKIYE_YETERSIZ", kalemler=sonuclar)
        self._p += 1
        pid = f"p{self._p}"
        ids = [self._olustur(kullanici, **k, ucret=f, paket=pid).id
               for k, f in zip(kalemler, ucretler)]
        return tamam(paket_id=pid, rezervasyonlar=ids, ucretler=ucretler,
                     toplam=toplam, bakiye=self.kullanicilar[kullanici].bakiye)

    def _sirali_bekleme(self, kaynak):
        return sorted((b for b in self.beklemeler.values() if b.kaynak == kaynak),
                      key=lambda b: (-self.kullanicilar[b.kullanici].guvenilirlik,
                                     b.kayit_saati, numara(b)))

    def bekleme(self, kullanici, kaynak, baslangic, bitis):
        alanlar = dict(kullanici=kullanici, kaynak=kaynak, baslangic=baslangic, bitis=bitis)
        kod, _ = self._dogrula(**alanlar, bakiye_kontrol=False)
        if kod not in {"KESISME", "HAZIRLIK_IHLALI"}:
            return red(kod or "BEKLEME_GEREKSIZ")
        # K9: çatışmanın gizlediği başka bir hata varsa bekleme kabul edilmez.
        diger_kod, _ = self._dogrula(**alanlar, bakiye_kontrol=False, cakisma_kontrol=False)
        if diger_kod:
            return red(diger_kod)
        self._b += 1
        b = Bekleme(f"b{self._b}", kullanici, kaynak, zaman(baslangic), zaman(bitis), self.saat)
        self.beklemeler[b.id] = b
        return tamam(bekleme_id=b.id, sira=self._sirali_bekleme(kaynak).index(b) + 1)

    def _eskileri_sil(self):
        self.beklemeler = {id: b for id, b in self.beklemeler.items() if b.baslangic >= self.saat}

    def _ata(self, kaynak):
        self._eskileri_sil()
        olaylar = []
        for b in self._sirali_bekleme(kaynak):
            alanlar = dict(kullanici=b.kullanici, kaynak=b.kaynak,
                           baslangic=yaz(b.baslangic), bitis=yaz(b.bitis))
            kod, ucret = self._dogrula(**alanlar)
            if kod:
                continue
            r = self._olustur(**alanlar, ucret=ucret)
            del self.beklemeler[b.id]
            olaylar.append({"zaman": yaz(self.saat), "tur": "OTOMATIK_ATAMA", "bekleme": b.id,
                            "rezervasyon": r.id, "kullanici": b.kullanici, "ucret": ucret,
                            "bakiye": self.kullanicilar[b.kullanici].bakiye})
        return olaylar

    def _durum_kontrol(self, rezervasyon, beklenen):
        r = self.rezervasyonlar.get(rezervasyon)
        if r is None:
            return None, red("BULUNAMADI")
        if r.durum != beklenen:
            return None, red("DURUM_HATASI")
        return r, None

    def giris(self, rezervasyon):
        r, hata = self._durum_kontrol(rezervasyon, "ONAYLI")
        if hata:
            return hata
        if not r.baslangic - timedelta(minutes=10) <= self.saat <= r.baslangic + timedelta(minutes=15):
            return red("GIRIS_PENCERESI_DISI")
        r.durum = "KULLANIMDA"
        return tamam(yeni_durum=r.durum)

    def cikis(self, rezervasyon):
        r, hata = self._durum_kontrol(rezervasyon, "KULLANIMDA")
        if hata:
            return hata
        r.durum, r.bitis = "TAMAMLANDI", self.saat
        return tamam(yeni_durum=r.durum, guvenilirlik=self.kullanicilar[r.kullanici].guvenilirlik,
                     olaylar=self._ata(r.kaynak))

    def iptal(self, rezervasyon):
        r, hata = self._durum_kontrol(rezervasyon, "ONAYLI")
        if hata:
            return hata
        u = self.kullanicilar[r.kullanici]
        kalan = r.baslangic - self.saat
        iade = r.ucret if kalan >= timedelta(hours=24) else (
            r.ucret // 2 if kalan >= timedelta(hours=2) else 0)
        iade = min(iade, self.roller[u.rol].haftalik_kota - u.bakiye)
        u.bakiye += iade
        if kalan < timedelta(hours=2):
            u.guvenilirlik = max(0, u.guvenilirlik - 5)
        r.durum = "IPTAL"
        # Atama aynı kullanıcıya da ücret yansıtabilir; sonuç nihai bakiyeyi taşır.
        olaylar = self._ata(r.kaynak)
        return tamam(iade=iade, bakiye=u.bakiye, guvenilirlik=u.guvenilirlik,
                     olaylar=olaylar)

    @staticmethod
    def _sonraki_pazartesi(an):
        gun = an.date() + timedelta(days=7 - an.weekday())
        return datetime.combine(gun, time())

    def saat_ilerlet(self, zaman):
        from .models import zaman as oku
        hedef = oku(zaman)
        if hedef < self.saat:
            return red("SAAT_GERI")
        olaylar = []
        while self.saat < hedef:
            pazartesi = self._sonraki_pazartesi(self.saat)
            zamanlar = [pazartesi]
            for r in self.rezervasyonlar.values():
                if r.durum == "KULLANIMDA":
                    zamanlar.append(r.bitis)
                elif r.durum == "ONAYLI":
                    zamanlar.append(r.baslangic + timedelta(minutes=15))
            sonraki = min(t for t in zamanlar if t > self.saat)
            if sonraki > hedef:
                break
            self.saat = sonraki
            if self.saat == pazartesi:
                for u in self.kullanicilar.values():
                    u.bakiye = self.roller[u.rol].haftalik_kota
                olaylar.append({"zaman": yaz(self.saat), "tur": "HAFTALIK_SIFIRLAMA"})
            # Aynı andaki bütün tamamlanmalar, sonra bütün gelmemeler, sonra atamalar.
            sirali = sorted(self.rezervasyonlar.values(), key=numara)
            for r in sirali:
                if r.durum == "KULLANIMDA" and r.bitis == self.saat:
                    r.durum = "TAMAMLANDI"
                    u = self.kullanicilar[r.kullanici]
                    u.guvenilirlik = min(100, u.guvenilirlik + 2)
                    olaylar.append({"zaman": yaz(self.saat), "tur": r.durum,
                                    "rezervasyon": r.id, "kullanici": u.id,
                                    "guvenilirlik": u.guvenilirlik})
            bosalan = []
            for r in sirali:
                if r.durum == "ONAYLI" and r.baslangic + timedelta(minutes=15) == self.saat:
                    r.durum = "GELMEDI"
                    u = self.kullanicilar[r.kullanici]
                    u.guvenilirlik = max(0, u.guvenilirlik - 15)
                    olaylar.append({"zaman": yaz(self.saat), "tur": r.durum,
                                    "rezervasyon": r.id, "kullanici": u.id,
                                    "guvenilirlik": u.guvenilirlik})
                    if r.kaynak not in bosalan:
                        bosalan.append(r.kaynak)
            for kaynak in bosalan:
                olaylar.extend(self._ata(kaynak))
            self._eskileri_sil()
        self.saat = hedef
        self._eskileri_sil()
        return tamam(olaylar=olaylar)

    def sorgu(self, tur, id, gun=None):
        if tur == "kullanici":
            if id not in self.kullanicilar:
                return red("BULUNAMADI")
            u = self.kullanicilar[id]
            kayitlar = sorted((r for r in self.rezervasyonlar.values() if r.kullanici == id),
                              key=lambda r: (r.baslangic, numara(r)))
            return tamam(bakiye=u.bakiye, guvenilirlik=u.guvenilirlik,
                         rezervasyonlar=[{"id": r.id, "kaynak": r.kaynak,
                             "baslangic": yaz(r.baslangic), "bitis": yaz(r.bitis),
                             "durum": r.durum, "ucret": r.ucret} for r in kayitlar])
        if tur == "kaynak":
            if id not in self.kaynaklar:
                return red("BULUNAMADI")
            tarih = datetime.strptime(gun, "%Y-%m-%d")
            son = tarih + timedelta(days=1)
            doluluk = [{"baslangic": yaz(r.baslangic), "bitis": yaz(r.bitis),
                        "tur": "REZERVASYON", "rezervasyon": r.id}
                       for r in self.rezervasyonlar.values() if r.kaynak == id
                       and r.durum in AKTIF and kesisir(tarih, son, r.baslangic, r.bitis)]
            doluluk += [{"baslangic": yaz(b.baslangic), "bitis": yaz(b.bitis), "tur": "BAKIM"}
                        for b in self.bakimlar if b.kaynak == id
                        and kesisir(tarih, son, b.baslangic, b.bitis)]
            doluluk.sort(key=lambda x: (x["baslangic"], x.get("rezervasyon", "")))
            return tamam(doluluk=doluluk)
        return red("TANIMSIZ_DEGER")
