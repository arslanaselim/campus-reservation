"""Sunum metinleri; iş kuralları engine.py içindedir."""
ACIKLAMA = {
    "BULUNAMADI": "Kullanıcı, kaynak veya rezervasyon bulunamadı.",
    "ZAMAN_ADIMI_HATASI": "Saatler 15 dakikalık adımlarda ve bitiş başlangıçtan sonra olmalı.",
    "GECMIS_ZAMAN": "Başlangıç simüle saatten önce olamaz.",
    "CALISMA_SAATI_DISI": "Aralık aynı gün içinde 08:00–22:00 arasında olmalı.",
    "SURE_SINIRI": "Süre en az 30 dakika ve rolün azami süresini aşmayacak kadar olmalı.",
    "ILERI_TARIH_SINIRI": "Bu kullanıcı için ileri tarih sınırı aşıldı.",
    "ROL_IZNI_YOK": "Kullanıcının rolü bu kaynağı kullanamıyor.",
    "SERTIFIKA_YOK": "Kaynak için gereken sertifika kullanıcıda yok.",
    "BAKIM": "Seçilen aralık kaynağın bakım penceresiyle çakışıyor.",
    "KESISME": "Bu kaynakta seçilen aralıkta başka bir rezervasyon var.",
    "HAZIRLIK_IHLALI": "İki kullanım arasında gereken hazırlık süresi yok.",
    "ARDISIK_KULLANIM": "Aynı kişinin aynı kaynaktaki kullanımları arasında 60 dakika gerekli.",
    "BAKIYE_YETERSIZ": "Kullanıcının Kaynak Puanı bakiyesi yetersiz.",
    "PAKET_BOYUTU": "Pakette 2 ile 4 arasında kalem bulunmalı.",
    "GUVENILIRLIK_DUSUK": "Güvenilirlik 50'nin altında; paket rezervasyon yapılamıyor.",
    "PAKET_RED": "Paket alınmadı. Her kalemin sonucunu kendi satırında inceleyin.",
    "PAKET_ICI_KESISME": "Aynı kaynaktaki paket kalemleri çakışma, hazırlık veya art arda kullanım sınırını ihlal ediyor.",
    "DURUM_HATASI": "Rezervasyonun mevcut durumu bu eyleme uygun değil.",
    "GIRIS_PENCERESI_DISI": "Giriş, başlangıçtan 10 dakika önce ile 15 dakika sonra arasında yapılabilir.",
    "BEKLEME_GEREKSIZ": "Aralık uygun; bekleme yerine rezervasyon yapılabilir.",
    "SAAT_GERI": "Simüle saat geriye alınamaz.",
    "ID_MEVCUT": "Bu kimlik zaten kullanılıyor.",
    "TANIMSIZ_DEGER": "Rol, tür veya izinli roller başlangıç dosyasında tanımlı değil.",
    "GECERSIZ_DEGER": "Bakiye kota aralığında, güvenilirlik 0–100 arasında tam sayı olmalı.",
    "GECERSIZ_GIRDI": "Girdi biçimi geçersiz; tarihleri ve sayı alanlarını denetleyin.",
    "BILINMEYEN_KOMUT": "Komut tanınmıyor.",
}

RENK = {"ONAYLI": "#dce9ff", "KULLANIMDA": "#c8f0e6", "TAMAMLANDI": "#e1e6ee",
        "IPTAL": "#ffe8d6", "GELMEDI": "#ffdfe3"}


def ozet(s):
    if s["durum"] == "RED":
        return f"{s['kod']} · {ACIKLAMA.get(s['kod'], 'İşlem reddedildi.')}"
    parcalar = ["TAMAM"]
    for alan, etiket in [("rezervasyon_id","Rezervasyon"),("paket_id","Paket"),
                         ("bekleme_id","Bekleme"),("yeni_durum","Durum"),
                         ("ucret","Ücret"),("toplam","Toplam"),("iade","İade"),
                         ("bakiye","Bakiye"),("guvenilirlik","Güvenilirlik"),("sira","Sıra")]:
        if alan in s:
            parcalar.append(f"{etiket}: {s[alan]}")
    if "rezervasyonlar" in s and s.get("paket_id"):
        parcalar.append(", ".join(s["rezervasyonlar"]))
    olaylar = s.get("olaylar", [])
    for olay in olaylar[:2]:
        parcalar.append(f"{olay['zaman'][11:]} {olay['tur']} {olay.get('rezervasyon','')}"
                        + (f" · {olay['ucret']} KP · bakiye {olay['bakiye']}" if 'ucret' in olay else ""))
    if len(olaylar)>2:
        parcalar.append(f"Toplam {len(olaylar)} olay; tamamı Son işlem olayları sekmesinde.")
    return " · ".join(parcalar)
