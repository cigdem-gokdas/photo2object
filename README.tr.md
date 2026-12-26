# photo2object

**Bir nesnenin tek fotoğrafından, gerçek boyutunda ve Blender'a hazır bir 3B model.**

[![CI](https://github.com/cigdem-gokdas/photo2object/actions/workflows/ci.yml/badge.svg)](https://github.com/cigdem-gokdas/photo2object/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)

[English](README.md)

[photo2avatar](https://github.com/cigdem-gokdas/photo2avatar)'ın kardeşi: insanlar yerine eşyalar için.

Fotoğraftan 3B üreten modeller şekli birimsiz verir: kupa da gardırop da aynı büyüklükte çıkar. photo2object gerçek
boyutu bulur, sayının nereden geldiğini söyler ve Blender'a metre cinsinden bir model verir.

![Bir kupa ve bir sandalye: fotoğraf, model ve modelin arkası](docs/examples.jpg)

*Solda fotoğraf, sonra modelin önü ve arkası. İki fotoğraf da boyutu bilinen nesnelerin render'ı:*

| | Verilen | Bulunan (genişlik x yükseklik x derinlik) | Gerçek |
|---|---|---|---|
| Kupa | masadaki banka kartı | 10,8 x 9,5 x 7,8 cm | 11,3 x 9,5 x 8,1 cm |
| Sandalye | yüksekliği, 82 cm | 44 x 82 x 44 cm | 44 x 82 x 44 cm |

Bir üretim 8 GB'lık RTX 4060'ta yaklaşık bir buçuk dakika sürer ve 6,3 GB bellek kullanır.

```bash
photo2object build sandalye.jpg --measured height=82cm --typical height=75cm..95cm
```

Çıktılar: `model.glb`, `model.blend` (tek nesne, orijini tabanında, asset olarak işaretli), `preview.html` (model ve
karşılaştırmak için 1,70 m boyunda bir insan; three.js'i internetten yükler) ve `report.json`.

## Boyut nereden geliyor

En az biri gerekir. En güvenilir olan ölçeği belirler, ötekiler onu denetler; çelişki varsa rapora yazılır. Eksenler:
`width` genişlik, `height` yükseklik, `depth` derinlik.

| | Seçenek | |
|---|---|---|
| Ölçü | `--measured height=75cm` | kendi ölçtüğün tek bir uzunluk yeter |
| Ürün | `--product width=60cm` | tam bu modelin yayımlanmış ölçüleri |
| Referans | `--reference card=120,340,260,428` | nesneyle aynı yüzeyde duran banka kartı, A4, A5, letter kâğıt ya da bilinen bir uzunluk: en uzun kenarının iki ucu, piksel olarak |
| Tipik | `--typical height=70cm..80cm` | böyle eşyaların olağan ölçüsü |

Şekil her yönde eşit ölçeklenir, sığsın diye çekiştirilmez. Ölçü verilmediyse boyut bir tahmindir; rapor aralığını da
yazar. Dik duran ya da nesnenin yanında tutulan referans `"upright card=..."` diye yazılır; o ancak kameraya nesneyle
yaklaşık aynı uzaklıktaysa işe yarar.

## Claude ile

Eklentide bir beceri (skill) ve bir MCP sunucusu var. Claude fotoğrafa bakar, nesnenin ne olduğunu söyler, ölçüleri toplar,
modeli üretir ve Blender bağlantısı varsa açık sahneye yerleştirir.

```
/plugin marketplace add cigdem-gokdas/photo2object
/plugin install photo2object@photo2object
```

Eklenti, kurulu bir photo2object'i kullanır (aşağıda): `PHOTO2OBJECT_PROJECT` değişkenine onun klasörünü yaz.

## Kurulum

Linux ya da WSL, 8 GB'lık bir NVIDIA ekran kartı ve CUDA araçları (`nvcc`), Blender 4.2 veya yenisi, [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/cigdem-gokdas/photo2object && cd photo2object
uv sync --extra triposg
uv run photo2object doctor
```

İlk üretim yaklaşık 7,7 GB model ağırlığı indirir ve yarısını saklar. photo2avatar'ın indirdiği ağırlıklar varsa onları
kullanır.

## Nasıl çalışıyor

1. **Kesme**: BiRefNet nesneyi ayırır; birden çok nesne varsa `--box` seçer.
2. **Şekil**: TripoSG görünmeyen yanıyla birlikte bütün yüzeyi üretir.
3. **Kamera**: şekil, dış çizgisi kesilen parçaya uyana dek döndürülür; böylece hangi pikselin nereye geldiği bilinir.
4. **Renk**: kameranın gördüğü yerde fotoğraf, simetrik nesnede öteki yarı, kalanında görülen en yakın yüzeyin renkleri.
   Ne kadarının tahmin olduğu raporda yazar.
5. **Boyut**: yukarıdaki kurallar, ardından metre cinsinden GLB ve `.blend`.

## Sınırlar

- Fotoğrafın göstermediği yer şekilde de renkte de tahmindir. En iyisi önden, biraz yukarıdan ve bir yanı gösteren kare.
- Cam, ayna, tel ve çok ince parçalar kötü çıkar.
- Fotoğraftaki ışık ve gölge renklerde kalır.
- Nesne tek parçadır: çekmeceler açılmaz.

## Yol haritası

- [ ] Ölçüsü bilinen nesnelerde karşılaştırma
- [ ] Aynı nesnenin birden çok fotoğrafı
- [ ] Colab defteri ve Hugging Face Space

## Lisans

Kod: [Apache 2.0](LICENSE). Dağıtırsan [NOTICE](NOTICE) dosyasını koru; bağlantı vermen beni sevindirir.
Model ağırlıkları depoda yok, indirilir: [TripoSG](https://huggingface.co/VAST-AI/TripoSG) (MIT;
[DINOv2](https://github.com/facebookresearch/dinov2) ile, Apache 2.0) ve
[BiRefNet](https://github.com/ZhengPeng7/BiRefNet) (MIT).
