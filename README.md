# Kampüs kaynak rezervasyonu

Oda ve laboratuvar taleplerini uygunluk, kota ve bakiye kurallarına göre değerlendirir. Bir rezervasyon iptal edildiğinde bekleme listesini yeniden işler. Paket içindeki tek bir kaynak bile uygun değilse diğerlerini ayırmaz.

## Masaüstü

Python 3.11 veya üzeri ve Tkinter gerekir. Aşağıdaki komut uygulamayı örnek kullanıcı ve kaynaklarla açar.

```sh
python -m kampus.gui examples/test_baslangic.json
```

## Komut satırı

Aynı [rezervasyon motorunu](kampus/engine.py) bir JSON başlangıç dosyası ve satır başına bir komut içeren JSONL dosyasıyla çalıştırabilirsiniz.

```sh
python -m kampus.cli examples/test_baslangic.json examples/bekleme_komutlar.jsonl
```

Her çıktı satırı tek bir komutun sonucudur. [Bekleme listesi örneğinde](examples/bekleme_beklenen.jsonl) taleplerin hangi sırayla karşılandığını görebilirsiniz.

## Testler

Üç senaryodaki 47 komutun çıktısını kayıtlı sonuçlarla karşılaştırır.

```sh
python -m unittest discover -s tests
```
