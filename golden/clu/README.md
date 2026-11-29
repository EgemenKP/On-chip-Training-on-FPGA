# golden/clu/: CLU golden modeli

> **Durum:** ✅ Vektörler güncel ve `rtl/blocks/clu/` testi bunlarla geçiyor. Üretici betik bu makinede çalışmıyor (aşağıda).
> **Ne:** Cross-Entropy Loss Unit'in (Shao Alg. 2, Fig. 7) int8 golden modeli ve test vektörleri.
> **İlgili kararlar:** D1–D5, D57, D60.

| Dosya | Görevi |
|---|---|
| `golden_model.py` | CLU'nun bit-exact modeli (Algoritma 2, D4'teki 184/2^7 yaklaşımıyla) |
| `gen_vectors.py` | `vectors/vectors.txt`'yi üreten betik; içinde başka bir ortamın yolu var (`/home/claude/clu/`), bu haliyle çalışmaz |
| `vectors/vectors.txt` | `tb_clu`'nun okuduğu vektörler |

Bu vektörler ayrıca `golden/fe/clu_vektor_uret.py`'ye girdi olur (`python clu_vektor_uret.py ../clu/vectors/vectors.txt`).
