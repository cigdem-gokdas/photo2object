# photo2object

**Bir nesnenin tek fotoğrafından, gerçek boyutunda, Blender'a hazır temiz bir 3B model.**

[English](README.md)

> Durum: iskelet aşamasında. Şimdilik yalnızca `doctor` çalışıyor; `build` henüz model üretmiyor.

[photo2avatar](https://github.com/cigdem-gokdas/photo2avatar)'ın insanlar yerine nesneler için olan kardeşi.

Fotoğraftan 3B üreten modeller birimsiz bir şekil verir: kupa da gardırop da aynı boyda çıkar. photo2object
gerçek boyutu bulacak, sayının nereden geldiğini söyleyecek ve modeli Blender'a metre cinsinden verecek.

## Boyut nasıl bulunacak

Ölçeği en güvenilir kaynak belirler, diğerleri onu denetler. Çelişirlerse sana sorulur.

1. **Ölçü**: sen bir uzunluk verirsin, örneğin `yükseklik 75 cm`.
2. **Ürün**: tam modeli biliniyorsa üreticinin yayımladığı ölçüler.
3. **Referans**: nesnenin yanında boyutu bilinen bir şey, örneğin A4 kâğıt ya da banka kartı.
4. **Derinlik**: fotoğraftan metre cinsinden derinlik tahmini.
5. **Tipik**: bu tür nesnelerin genelde kaç cm olduğu, aralık olarak.

Ölçü verilmediyse sonuç tahmindir ve öyle etiketlenir. Şekil her yönde eşit ölçeklenir, esnetilmez.

## Yol haritası

- [x] İskelet: komut satırı, `doctor`, boyut kuralları
- [ ] `build`: arka plan temizliği, şekil, temiz ağ, doku, GLB ve `.blend`
- [ ] Kaynağı ve aralığıyla gerçek boyut
- [ ] Claude Code skill'i ve MCP sunucusu; açık Blender sahnesine yerleştirme
- [ ] Ölçek için insan silüetli tarayıcı önizlemesi
- [ ] Ölçüsü bilinen nesnelerle doğruluk testi, Colab, Hugging Face Space

## Lisans

Kod [Apache 2.0](LICENSE). Dağıtırken [NOTICE](NOTICE) dosyasını koru; projende bu repoya link verirsen sevinirim. Model ağırlıkları repoda yok; kendi lisanslarını korurlar.
