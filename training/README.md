# training/: CIFAR-10 int8 training (Shao Fig. 9'un karşılığı)

> **Durum:** ✅ Güncel. Sıfırdan 200 epoch tam int8 VGG16-like: test **%73,9**; aynı ağın float training'i %83,9.
> **Ne:** Donanımın bit-exact yazılım modeliyle (`hizli_model.py`) CIFAR-10'da int8 training; teşhis modları (karma) ve
> ölçüm betikleri. Deneylerin hikâyesi: [`docs/README.md`](../docs/README.md).
> **Shao'daki karşılığı:** IV, Fig. 9 (s. 258). **İlgili kararlar:** D87–D89, D101, D102 (ve D102 ekleri).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `egit.py` | Training betiği: `--mod int` (tam int8), `--mod float`, `--mod karma` (forward int8, backward/update float) |
| `hizli_model.py` | `golden/system_array/dizi_golden.py`'nin GPU'daki bit-exact kopyası; teşhis bayrakları (`GORUNTU_G`, `GUNCELLEME` vb.) varsayılanda kapalı |
| `karma.py` | Karma mod: forward int8 (bit-exact), backward float32 autograd (STE) |
| `kontrol_hizli.py` | `hizli_model` ↔ dizi golden bit-exact |
| `kontrol_karma.py`, `kontrol_goruntu_int.py`, `kontrol_maxpool_fc.py`, `kontrol_vgg_olcek.py` | Karma mod, görüntü başına G yolu, max-pool/FC ve VGG ölçeği doğruluk testleri |
| [`diagnostics/`](diagnostics/) | Ölçüm ve teşhis betikleri |
| [`tools/`](tools/) | Fig. 9 çizimi, gece run kuyruğu |
| `results/` | Run çıktıları (eğri, checkpoint, log). Git'te yalnız belgelerde atıf yapılan 9 run'ın `egri.csv` ve `kaynak.txt`'si (17 dosya; `vgg16like_float200`'ün `kaynak.txt`'si yok) |

## Nasıl çalıştırılır
Çalışma dizini `training/`. CIFAR-10 verisi repo'nun bir üstündeki `veri/` klasöründe beklenir (`egit.py` indirmez;
torchvision'ın CIFAR-10 klasör düzeniyle önceden konmalı).

```
python kontrol_hizli.py
python egit.py --mod int --goruntu_G --ae round --guncelleme kesir --mu 5 --kesir 4 --epoch 200 --cikti results/t200 --log results/t200.log
```

İkinci komut %73,9'luk run'ın ayarıdır (görüntü başına G, a/e için round-to-nearest, kesir bitli güncelleme). Bu ayarlar
`hizli_model`'in teşhis bayraklarıdır; golden/RTL'e henüz taşınmadı. Bayrak verilmezse aritmetik golden/RTL ile aynıdır.

## Testler (29.11)
`kontrol_hizli` PASS · `kontrol_karma` 10/10 · `kontrol_goruntu_int` 6/6 · `kontrol_maxpool_fc` PASS · `kontrol_vgg_olcek` PASS.
