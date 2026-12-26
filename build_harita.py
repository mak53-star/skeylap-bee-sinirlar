"""prototip/harita.js sınır verisini app'in çizeceği SVG yollarına çevirir (sadeleştirerek).

Kullanım (mobil/ içinde): python build_harita.py   -> src/harita.json
Sınırlar: geoBoundaries (ODbL 1.0).
"""
import json
import math
import pathlib

kok = pathlib.Path(__file__).resolve().parent
ham = (kok.parent / "prototip" / "harita.js").read_text(encoding="utf-8")
veri = json.loads((kok / "src" / "veri.json").read_text(encoding="utf-8"))


def oku(ad):
    bas = ham.index("window.%s=" % ad) + len("window.%s=" % ad)
    return json.JSONDecoder().raw_decode(ham, bas)[0]["features"]


def anahtar(s):
    s = s.replace("İ", "i").replace("I", "ı").lower()
    s = s.translate(str.maketrans("ışğüöçâîû", "isguocaiu"))
    return "".join(c for c in s if "a" <= c <= "z")


IL_ADI = {anahtar(i["il"]): i["il"] for i in veri}
IL_ADI[anahtar("İçel")] = IL_ADI[anahtar("Mersin")]


def halkalar(geo):
    cokgenler = [geo["coordinates"]] if geo["type"] == "Polygon" else geo["coordinates"]
    return [h for c in cokgenler for h in c]


iller, ilceler = oku("IL_GEO"), oku("ILCE_GEO")
noktalar = [p for f in iller for h in halkalar(f["geometry"]) for p in h]
minx = min(p[0] for p in noktalar)
maxx = max(p[0] for p in noktalar)
miny = min(p[1] for p in noktalar)
maxy = max(p[1] for p in noktalar)
EN = math.cos(math.radians(39))
OLCEK = 1000 / ((maxx - minx) * EN)


def izdusum(p):
    return ((p[0] - minx) * EN * OLCEK, (maxy - p[1]) * OLCEK)


def sadelestir(n, tol):
    """Douglas-Peucker"""
    if len(n) < 3:
        return n
    tut = [False] * len(n)
    tut[0] = tut[-1] = True
    yigin = [(0, len(n) - 1)]
    while yigin:
        a, b = yigin.pop()
        (x1, y1), (x2, y2) = n[a], n[b]
        dx, dy = x2 - x1, y2 - y1
        boy = math.hypot(dx, dy)
        en_uzak, k = tol, None
        for i in range(a + 1, b):
            x, y = n[i]
            d = abs(dy * (x - x1) - dx * (y - y1)) / boy if boy else math.hypot(x - x1, y - y1)
            if d > en_uzak:
                en_uzak, k = d, i
        if k is not None:
            tut[k] = True
            yigin += [(a, k), (k, b)]
    return [p for p, t in zip(n, tut) if t]


def yol(geo, tol):
    parcalar, hepsi = [], []
    for h in halkalar(geo):
        n = [izdusum(p) for p in h]
        s = sadelestir(n, tol)
        if len(s) < 4:  # çok küçük halka: sadeleştirmeden bırak
            s = n
        hepsi += s
        parcalar.append("M" + "L".join("%.1f %.1f" % p for p in s) + "Z")
    return "".join(parcalar), hepsi


def kutu(n, pay):
    xs, ys = [p[0] for p in n], [p[1] for p in n]
    g, y = max(xs) - min(xs), max(ys) - min(ys)
    m = max(g, y) * pay
    return [round(min(xs) - m, 1), round(min(ys) - m, 1), round(g + 2 * m, 1), round(y + 2 * m, 1)]


cikti = {"iller": [], "ilceler": {}}
tum = []
for f in iller:
    il = IL_ADI[anahtar(f["properties"].get("il") or f["properties"].get("ad"))]
    d, n = yol(f["geometry"], 0.8)
    tum += n
    cikti["iller"].append({"il": il, "d": d})
cikti["kutu"] = kutu(tum, 0.005)

il_noktalari = {}
for f in ilceler:
    il = IL_ADI[anahtar(f["properties"]["il"])]
    d, n = yol(f["geometry"], 0.25)
    il_noktalari.setdefault(il, []).extend(n)
    cikti["ilceler"].setdefault(il, {"parcalar": []})["parcalar"].append(
        {"ad": f["properties"]["ad"], "ilce": f["properties"].get("ilce"), "d": d})
for il, n in il_noktalari.items():
    cikti["ilceler"][il]["kutu"] = kutu(n, 0.02)

assert len({i["il"] for i in cikti["iller"]}) == 81, "il sayısı"
assert len(cikti["ilceler"]) == 81, "ilçe haritası olan il sayısı"
hedef = kok / "src" / "harita.json"
hedef.write_text(json.dumps(cikti, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
print("harita.json:", hedef.stat().st_size // 1024, "KB,", len(ilceler), "ilçe şekli")
