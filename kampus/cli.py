"""JSONL (JSON Lines: her satırda tek JSON nesnesi) dosya adaptörü."""
import argparse
import json
import sys

from .engine import RezervasyonModulu


def main(argv=None):
    p = argparse.ArgumentParser(description="Kampüs Kaynak Rezervasyon Sistemi")
    p.add_argument("baslangic", help="Başlangıç JSON dosyası")
    p.add_argument("komutlar", help="Komut JSONL dosyası")
    args = p.parse_args(argv)
    try:
        with open(args.baslangic, encoding="utf-8-sig") as dosya:
            modul = RezervasyonModulu(json.load(dosya))
        with open(args.komutlar, encoding="utf-8-sig") as dosya:
            for satir in dosya:
                if not satir.strip():
                    continue
                try:
                    komut = json.loads(satir)
                except json.JSONDecodeError:
                    # Bir bozuk satır sonraki satırların işlenmesini durdurmaz.
                    modul._no += 1
                    sonuc = {"no": modul._no, "komut": "", "durum": "RED", "kod": "GECERSIZ_JSON"}
                else:
                    sonuc = modul.execute(komut)
                print(json.dumps(sonuc, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as hata:
        print(f"Dosya/başlangıç hatası: {hata}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
