"""İlçe sınırlarını (geoBoundaries ADM2) il sınırlarıyla (ADM1) ve ilçe tablomuzla eşleştirip prototip/harita.js üretir.

Kullanım: python -I _harita.py
Kaynak: geoBoundaries, ODbL 1.0 (sayfada kaynak gösterilmeli).
"""
import csv
import json
import pathlib
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")
kok = pathlib.Path(__file__).resolve().parent
sinir = kok / "sinir"
cikti = kok.parent / "prototip" / "harita.js"

F = {"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "â": "a", "î": "i", "û": "u"}


def fold(s):
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return "".join(F.get(c, c) for c in s)


def kayit(s):
    return re.sub(r"[^a-z]", "", fold(s))


adm1 = json.load(open(sinir / "geoBoundaries-TUR-ADM1_simplified.geojson", encoding="utf-8"))["features"]
adm2 = json.load(open(sinir / "geoBoundaries-TUR-ADM2_simplified.geojson", encoding="utf-8"))["features"]

iller = sorted({r["il"] for r in csv.DictReader(open(kok / "iller-grid.csv", encoding="utf-8-sig"))})
il_by_key = {kayit(i): i for i in iller}
il_by_key[kayit("İçel")] = "Mersin"

rows = list(csv.DictReader(open(kok / "ilceler-ciceklenme.csv", encoding="utf-8-sig")))
tablo = defaultdict(dict)  # il -> kayit(ilçe) -> ilçe adı
for r in rows:
    tablo[r["il"]][kayit(r["ilce"])] = r["ilce"]


def poligonlar(g):
    return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]


def halkada(pt, halka):
    x, y = pt
    ic = False
    j = len(halka) - 1
    for i in range(len(halka)):
        xi, yi = halka[i][0], halka[i][1]
        xj, yj = halka[j][0], halka[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            ic = not ic
        j = i
    return ic


def icinde(pt, g):
    for poly in poligonlar(g):
        if halkada(pt, poly[0]) and not any(halkada(pt, h) for h in poly[1:]):
            return True
    return False


def temsil_noktasi(g):
    """Çokgenin kesinlikle içinde kalan bir nokta: ağırlık merkezi yüksekliğinde en uzun kesit parçasının ortası."""
    en_iyi = None
    for poly in poligonlar(g):
        halka = poly[0]
        ys = [p[1] for p in halka]
        y = (min(ys) + max(ys)) / 2
        xs = []
        for i in range(len(halka) - 1):
            (x1, y1), (x2, y2) = halka[i][:2], halka[i + 1][:2]
            if (y1 > y) != (y2 > y):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for a, b in zip(xs[0::2], xs[1::2]):
            if en_iyi is None or b - a > en_iyi[0]:
                en_iyi = (b - a, ((a + b) / 2, y))
    return en_iyi[1]


def bbox(g):
    xs, ys = [], []
    for poly in poligonlar(g):
        for p in poly[0]:
            xs.append(p[0]); ys.append(p[1])
    return min(xs), min(ys), max(xs), max(ys)


il_poly = []
for f in adm1:
    ad = f["properties"]["shapeName"]
    il = il_by_key.get(kayit(ad))
    il_poly.append((il, ad, bbox(f["geometry"]), f["geometry"]))
bilinmeyen_il = [ad for il, ad, _, _ in il_poly if il is None]


def il_bul(pt):
    for il, _, (x0, y0, x1, y1), g in il_poly:
        if x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 and icinde(pt, g):
            return il
    return None


def yuvarla(g):
    def r(p):
        return [round(p[0], 3), round(p[1], 3)]

    def halka(h):
        out = []
        for p in h:
            q = r(p)
            if not out or q != out[-1]:
                out.append(q)
        return out if len(out) >= 4 else None

    polys = []
    for poly in poligonlar(g):
        hs = [halka(h) for h in poly]
        if hs[0] is None:
            continue
        polys.append([h for h in hs if h is not None])
    if not polys:
        return None
    if len(polys) == 1:
        return {"type": "Polygon", "coordinates": polys[0]}
    return {"type": "MultiPolygon", "coordinates": polys}


# Kaynak PDF'te ilçe adı yazım farkıyla geçiyor ya da sınır dosyasında yabancı/ resmî olmayan ad var.
# Anahtar: (il, sınır dosyasındaki ad), değer: tablodaki yazım. Hepsi tahmindir; DURUM.md'de belirtilir.
TAKMA_AD = {
    ("Kırıkkale", "Karakeçeli"): "Karakeçili",
    ("Kastamonu", "Azdavay"): "Azdavaç",
    ("Kastamonu", "İhsangazi"): "İhsaniye",
    ("İstanbul", "Eyüpsultan"): "Eyüp",
    ("Ankara", "Çamlıdere"): "Çamlıder",
    ("Samsun", "19 Mayıs"): "Ondokuzmayıs",
    ("Bursa", "Mustafakemalpaşa"): "Kemalpaşa",
    ("Ankara", "Kahramankazan"): "Kazan",
    ("Çanakkale", "Imbros"): "Gökçeada",
    ("İstanbul", "Prince Islands"): "Adalar",
}
MERKEZ = re.compile(r"merkez")
ozellikler = []
istatistik = defaultdict(int)
eslesmeyen, il_bulunamayan = [], []
kullanilan = defaultdict(set)
for f in adm2:
    ad = f["properties"]["shapeName"]
    g = f["geometry"]
    il = il_bul(temsil_noktasi(g))
    if il is None:
        il_bulunamayan.append(ad)
        istatistik["il_yok"] += 1
        ilce = None
    else:
        k = kayit(ad)
        ilce = tablo[il].get(k)
        yol = "ad"
        if ilce is None and (il, ad) in TAKMA_AD:
            ilce = tablo[il].get(kayit(TAKMA_AD[(il, ad)]))
            yol = "takma_ad"
        if ilce is None and "merkez" in fold(ad):
            # "Gediz Merkez" gibi adlarda önce merkez sözcüğü atılıp ilçe adı aranır
            soyut = kayit(re.sub(r"(?i)merkez\w*", "", ad))
            if soyut and soyut != kayit(il) and soyut in tablo[il]:
                ilce = tablo[il][soyut]
                yol = "ad_merkezsiz"
        if ilce is None and "merkez" in fold(ad):
            ilce = tablo[il].get("merkez")
            yol = "merkez"
        if ilce is None and k.startswith(kayit(il)) and k != kayit(il):
            # "Edirne merkez" gibi il adıyla başlayan adlar
            ilce = tablo[il].get("merkez")
            yol = "ilmerkez"
        if ilce is None and k == kayit(il):
            ilce = tablo[il].get("merkez")
            yol = "ilad"
        if ilce is not None:
            istatistik[yol] += 1
            kullanilan[il].add(ilce)
        else:
            istatistik["eslesmedi"] += 1
            eslesmeyen.append((il, ad))
    gg = yuvarla(g)
    if gg is None:
        continue
    ozellikler.append({"type": "Feature", "properties": {"il": il, "ad": ad, "ilce": ilce}, "geometry": gg})

il_ozellik = []
for il, ad, _, g in il_poly:
    gg = yuvarla(g)
    if il and gg:
        il_ozellik.append({"type": "Feature", "properties": {"il": il}, "geometry": gg})

tablo_poligonsuz = []
for il, d in tablo.items():
    for k, ad in d.items():
        if ad not in kullanilan[il]:
            tablo_poligonsuz.append((il, ad))

with open(cikti, "w", encoding="utf-8") as fh:
    fh.write("window.ILCE_GEO=" + json.dumps({"type": "FeatureCollection", "features": ozellikler}, ensure_ascii=False, separators=(",", ":")) + ";\n")
    fh.write("window.IL_GEO=" + json.dumps({"type": "FeatureCollection", "features": il_ozellik}, ensure_ascii=False, separators=(",", ":")) + ";\n")

print("ADM2 çokgen:", len(adm2), "yazılan:", len(ozellikler), "il çizgisi:", len(il_ozellik), "bilinmeyen ADM1 adı:", bilinmeyen_il)
print("eşleşme yolları:", dict(istatistik))
print("ilçesi tabloda olmayan çokgen:", len(eslesmeyen), eslesmeyen[:40])
print("il bulunamayan çokgen:", il_bulunamayan[:10])
print("çokgeni olmayan tablo satırı:", len(tablo_poligonsuz), tablo_poligonsuz[:40])
print("harita.js boyutu:", cikti.stat().st_size)
