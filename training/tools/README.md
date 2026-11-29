# training/tools/: yardımcı betikler

| Dosya | Görevi |
|---|---|
| `fig9_ciz.py` | Shao Fig. 9'un karşılığı: epoch'a göre test hatası grafiği (`results/*/egri.csv` dosyalarından). Örnek: `python tools/fig9_ciz.py --cikti results/fig9.png results/t200_sifirdan_mu5_k4:"VGG16-like (int8)"` |
| `gece_kuyrugu.sh` | 23/24.11 gecesinin run kuyruğu (tarihsel); yeniden başlatılabilir, bitenleri atlar. Kendini `training/`'e taşır, çıktıları `results/gece/` |

Çalışma dizini `training/`.
