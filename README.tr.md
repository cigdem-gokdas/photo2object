<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/tr/hero-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/tr/hero-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/tr/hero-dark.svg">
    <img src="art/tr/hero-light.svg" width="860" alt="photo2object. Bir eşyanın fotoğrafını ver, gerçek boyutunda, Blender&#x27;a hazır 3B modelini al. Boyutun nereden geldiğini söyler. Noktalardan oluşan bir kupa, boyuna kadar uzayan bir cetvelin yanında duruyor.">
</picture>

# photo2object

[English](README.md)

Görüntüden-3B modelleri birimsiz bir şekil verir: kupa da gardırop da aynı büyüklükte çıkar. photo2object gerçek boyutu bulur, sayının nereden geldiğini söyler ve Blender'a metre cinsinden bir model verir. [photo2avatar](https://github.com/cigdem-gokdas/photo2avatar)'ın eşyalar için olan kardeşi.

<img src="docs/examples.jpg" width="860" alt="İki satır, banka kartının yanında bir kupa ve bir sandalye: solda fotoğraf, ortada 3B model, sağda modelin arkası">

İki fotoğraf da boyutu bilinen nesnelerin render'ı, yani sonuç denetlenebiliyor:

| | Verilen | Bulunan (en x boy x derinlik) | Gerçek |
|---|---|---|---|
| Kupa | masadaki banka kartı | 10,8 x 9,5 x 7,8 cm | 11,3 x 9,5 x 8,1 cm |
| Sandalye | yüksekliği, 82 cm | 44 x 82 x 44 cm | 44 x 82 x 44 cm |

## Çalıştır

Linux ya da WSL, 8 GB NVIDIA kart, Blender 4.2 veya üstü, 15 GB boş disk ve [uv](https://docs.astral.sh/uv/) gerekir. İlk üretim yaklaşık 7,7 GB model ağırlığı indirir, yarısını saklar.

```bash
git clone https://github.com/cigdem-gokdas/photo2object && cd photo2object
uv sync --extra triposg
uv run photo2object doctor           # neyin eksik olduğunu ve çözümünü söyler
uv run photo2object build sandalye.jpg --measured height=82cm
```

Bir üretim 8 GB'lık RTX 4060'ta yaklaşık bir buçuk dakika ve 6,3 GB bellek ister.

| Ne alıyorsun? | |
|---|---|
| `model.glb` | metre cinsinden model |
| `model.blend` | tek nesne, orijini yerde, asset olarak işaretli |
| `preview.html` | modelin 1,70 m'lik bir insanla yan yana hâli; three.js'i internetten yükler |
| `report.json` | boyut, kaynağı ve rengin ne kadarının tahmin olduğu |

## Boyut nereden geliyor?

En az birini ver. En güvenilir olan ölçeği belirler, diğerleri onu denetler, çelişki varsa raporda yazar.

| Güven | Seçenek | Nedir? |
|---|---|---|
| 1. Ölçüm | `--measured height=75cm` | kendin ölçtüğün tek bir uzunluk yeter |
| 2. Ürün | `--product width=60cm` | tam bu modelin yayımlanmış ölçüleri |
| 3. Referans | `--reference card=120,340,260,428` | aynı yüzeydeki banka kartı, A4, A5 ya da letter kâğıt veya bilinen bir uzunluk: en uzun kenarının iki ucu, piksel olarak |
| 4. Tipik | `--typical height=70cm..80cm` | böyle eşyaların genelde kaç cm olduğu |

Şekil her yönde eşit ölçeklenir, uydurmak için esnetilmez. Ölçüm yoksa boyut tahmindir ve rapor aralığını verir.

## Claude ile

Claude fotoğrafa bakar, eşyanın ne olduğunu söyler, ölçüleri toplar ve modeli üretir. Blender bağlantısı varsa açık sahneye de yerleştirir. `PHOTO2OBJECT_PROJECT` değişkenini yukarıda kurduğun klasöre ayarla, sonra:

```text
/plugin marketplace add cigdem-gokdas/photo2object
/plugin install photo2object@photo2object
```

## Nasıl çalışır?

<picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="art/tr/flow-mobile-dark.svg">
    <source media="(max-width: 600px)" srcset="art/tr/flow-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="art/tr/flow-dark.svg">
    <img src="art/tr/flow-light.svg" width="860" alt="Fotoğraftan modele: BiRefNet ile kesim, TripoSG ile şekil, fotoğraftan renk, sonra verdiğin uzunluk ya da referanstan gerçek boyut, en sonunda metre cinsinden GLB ve .blend">
</picture>

1. **Kesim.** BiRefNet eşyayı ayırır; birden fazlaysa `--box` ile seçersin.
2. **Şekil.** TripoSG görünmeyen tarafıyla birlikte bütün yüzeyi üretir.
3. **Renk.** Şekil, dış çizgisi fotoğrafa oturana kadar döndürülür. Kameranın gördüğü yer fotoğrafın rengini alır; kalanı simetrik yarıdan ya da en yakın görünen yüzeyden gelir.
4. **Boyut.** Yukarıdaki kurallar, sonra metre cinsinden GLB ve `.blend`.

## Teknolojiler

| Bölüm | Teknoloji | Burada ne yapıyor? |
|---|---|---|
| Kesim | BiRefNet, ONNX Runtime | eşyayı arka plandan ayırır |
| Şekil | TripoSG, PyTorch | 3B yüzey |
| Kamera, renk, boyut | NumPy, SciPy, trimesh | fotoğrafa oturtma, doku ve ölçek |
| Son hâli | Blender | UV'ler ve `.blend` dosyası |
| Claude | skill ve MCP sunucusu | eşyayı tanır, ölçüleri toplar |
| Kalite | pytest, Ruff, GitHub Actions | her push'ta test |

## Sınırlar

- Fotoğrafın göstermediği yer, şekliyle ve rengiyle tahmindir. En iyisi önden, biraz yukarıdan ve bir yanı görünen bir fotoğraf.
- Cam, ayna, tel ve çok ince parçalar kötü çıkar.
- Fotoğraftaki ışık ve gölge renklerde kalır.
- Eşya tek parçadır: çekmeceler açılmaz.

## Lisans

[Apache 2.0](LICENSE). Yeniden dağıtırsan [NOTICE](NOTICE) dosyasını koru. Model ağırlıkları repoda yok, indirilir: [TripoSG](https://huggingface.co/VAST-AI/TripoSG) (MIT, içindeki [DINOv2](https://github.com/facebookresearch/dinov2) Apache 2.0) ve [BiRefNet](https://github.com/ZhengPeng7/BiRefNet) (MIT).
