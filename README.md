# Skeylap Bee: il ve ilçe sınır verisi

Skeylap Bee uygulamasındaki haritanın kullandığı sadeleştirilmiş Türkiye il ve ilçe sınırları.

*Simplified province and district boundaries of Turkey, as used by the map in the Skeylap Bee app.*

## Dosyalar

| Dosya | İçerik |
|---|---|
| `harita.json` | İl (`iller`) ve ilçe (`ilceler`) şekilleri, SVG yolu olarak |
| `_harita.py` | 1. adım: ilçeleri illere bağlar, adları eşler, koordinatları 3 ondalığa yuvarlar |
| `build_harita.py` | 2. adım: düzleme izdüşüm (enlem 39° ölçeği, genişlik 1000 birim) ve Douglas-Peucker sadeleştirme (il 0,8; ilçe 0,25 birim) |

Betikler, asıl projedeki klasör düzenine ve burada paylaşılmayan bazı ad listelerine dayanır; tek başlarına çalışmaz. Yapılan değişiklikleri (yöntemi) göstermek için eklenmiştir.

## Kaynak ve lisans

Kaynak: [geoBoundaries](https://www.geoboundaries.org/) gbOpen, Türkiye, 2021. Sınırlar © [OpenStreetMap katkıcıları](https://www.openstreetmap.org/copyright).

| Katman | `harita.json` içinde | Lisans |
|---|---|---|
| İller (ADM1) | `iller` | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |
| İlçeler (ADM2) | `ilceler` | [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |

Contains information from geoBoundaries TUR ADM2, which is made available here under the Open Database License (ODbL). The province layer is adapted from geoBoundaries TUR ADM1, licensed CC BY-SA 2.0. Each adapted layer is offered under the same license as its source.

Değişiklikler: koordinat yuvarlama, izdüşüm, sadeleştirme, il ve ilçe adlarının eklenmesi.

Sınırlar resmi sınır belgesi değildir.
