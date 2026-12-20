"""Alan nesneleri. Zamanlar saat dilimsiz simülasyon zamanıdır."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


def zaman(metin: str) -> datetime:
    # strptime esnek olabildiği için gidiş-dönüşle tam biçimi doğrula.
    deger = datetime.strptime(metin, "%Y-%m-%dT%H:%M")
    if deger.strftime("%Y-%m-%dT%H:%M") != metin:
        raise ValueError("Beklenen zaman biçimi YYYY-AA-GGTSS:DD")
    return deger


def yaz(tarih: datetime) -> str:
    return tarih.strftime("%Y-%m-%dT%H:%M")


@dataclass(frozen=True)
class KaynakTuru:
    hazirlik_dk: int
    temel_ucret: Decimal
    enerji_yogun: bool
    sertifika: str | None


@dataclass(frozen=True)
class Rol:
    haftalik_kota: int
    ileri_gun: int
    azami_sure_dk: int


@dataclass(frozen=True)
class Kaynak:
    id: str
    ad: str
    tur: str
    izinli_roller: tuple[str, ...]


@dataclass
class Kullanici:
    id: str
    ad: str
    rol: str
    sertifikalar: list[str]
    bakiye: int | float
    guvenilirlik: int


@dataclass(frozen=True)
class Aralik:
    kaynak: str
    baslangic: datetime
    bitis: datetime


@dataclass
class Rezervasyon:
    id: str
    kullanici: str
    kaynak: str
    baslangic: datetime
    bitis: datetime
    ucret: int
    durum: str = "ONAYLI"
    paket: str | None = None


@dataclass(frozen=True)
class Bekleme:
    id: str
    kullanici: str
    kaynak: str
    baslangic: datetime
    bitis: datetime
    kayit_saati: datetime


AKTIF = frozenset({"ONAYLI", "KULLANIMDA"})
KULLANILMIS = AKTIF | {"TAMAMLANDI"}


def kesisir(b: datetime, e: datetime, b2: datetime, e2: datetime) -> bool:
    return b < e2 and e > b2


def bosluk(b: datetime, e: datetime, b2: datetime, e2: datetime) -> float:
    """Aralıklar arası dakika; kesişmede sıfır veya negatif."""
    return max((b - e2).total_seconds(), (b2 - e).total_seconds()) / 60
