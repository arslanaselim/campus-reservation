# Kampüs kaynak rezervasyonu

Öğrenciler ve araştırmacılar oda, laboratuvar ve cihazlar için uygun saatleri görebilir, ücret sorgulayabilir ve birden fazla kaynağı birlikte ayırabilir. Python ile yazılan [rezervasyon motoru](kampus/engine.py), Tkinter arayüzünden ve komut satırından gelen taleplere aynı kuralları uygular.

## Bir talep nasıl değerlendirilir?

- **Uygunluk kontrolü.** Sistem kullanıcının rolünü ve gerekli sertifikaları kontrol eder. İstenen saatleri bakım ve rezervasyon kayıtlarıyla karşılaştırır. İki kullanım arasında hazırlık süresi gerekiyorsa bu süreyi de hesaba katar.
- **Dinamik fiyatlandırma.** Ücret 15 dakikalık dilimler hâlinde hesaplanır. Aynı tür kaynakların iki saatlik doluluğu arttıkça fiyat kademeli yükselir. [Örnek senaryoda](examples/fiyat_paket_beklenen.jsonl) iki odadan biri dolunca diğerinin saatlik ücreti 4’ten 6’ya çıkar. Üçüncü oda eklenince 5’e düşer.
- **Paket rezervasyonu.** Sistem 2–4 talebi birlikte kontrol eder. Örneğin bir oda ve cihaz istenirse, cihaz için yetki yoksa oda da ayrılmaz ve bakiyeden ücret düşülmez.

## Bir oda boşaldığında

Bekleme listesinde güvenilirlik puanı yüksek olan kullanıcı öne geçer. Puanlar eşitse önce kayıt zamanı, ardından kayıt numarası belirleyicidir. İptal anında sistem her adayın uygunluğunu ve bakiyesini yeniden kontrol eder.

[Örnek senaryoda](examples/bekleme_komutlar.jsonl) 14.00–16.00 rezervasyonu iptal edilir. İlk sıradaki `u4` kullanıcısının bakiyesi sıfırdır. [İşlem kaydında](examples/bekleme_beklenen.jsonl) odanın ilk saatini `u2`, ikinci saatini ise `u3` alır.

## Çalıştırma

Python 3.11 veya üzeri gerekir. Masaüstü arayüzü için Tkinter da kurulu olmalıdır.

```sh
python -m kampus.gui examples/test_baslangic.json
```

Bekleme listesi örneğini komut satırında çalıştırmak için aşağıdaki komutu kullanın. Her çıktı satırı bir talebin sonucunu gösterir.

```sh
python -m kampus.cli examples/test_baslangic.json examples/bekleme_komutlar.jsonl
```

## Testler

Testler üç senaryodaki 47 komutun çıktısını kayıtlı sonuçlarla karşılaştırır.

```sh
python -m unittest discover -s tests
```
