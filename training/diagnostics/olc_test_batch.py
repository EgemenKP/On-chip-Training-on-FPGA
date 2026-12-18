"""Test batch boyunun Final Model test doğruluğuna etkisi (18.12; eğitim yok, aritmetik DEĞİŞMEZ).
Soru: C2d-200 koşularının test doğruluğu --test_batch 500 ile ölçüldü; int ileri geçişte giriş ölçeği (D23) ve GMS'in
ortak G'si batch boyunca. Donanım komutunun b alanı 8 bit (batch <= 256) → 500'lük batch donanımda birebir yok.
Ölçüm: 200. epoch ağırlıklarıyla (durum.pt) test seti 500, 250 ve 200'lük batch'lerle. 500 egri.csv'nin son satırını
vermeli (doğrulama). Önceden yazılan beklenti (Claude): fark <= ~0,3 puan.
Kullanım: python diagnostics/olc_test_batch.py
"""
import os
import sys

import torch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import egit as E               # noqa: E402
import hizli_model as H        # noqa: E402

KOSULAR = ["results/kopru_c2d_200", "results/kopru_c2d_200_t2"]
BATCHLER = [500, 250, 200]

# C2d-200 komutu: --grup 16 --g_lms 7 --ae round --alt niti --guncelleme shao (ileri geçişi ae/alt/grup etkiler)
H.GRUP, H.DOYMA, H.YUVARLAMA_AE, H.ALT_YARI = 16, False, "round", "niti"
H.GMS_YUV, H.GRUP_G, H.G_LMS, H.GUNCELLEME = "alg1", None, 7, "shao"

kok = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
for k in KOSULAR:
    d = torch.load(os.path.join(kok, k, "durum.pt"), map_location="cpu", weights_only=False)
    K = E.int_ag_kur(d["ag"], 1, d.get("init", "xavier"))
    for kat, (W, sw) in zip(K, d["agirlik"]):
        if W is not None:
            kat.W, kat.sw = W.to(H.DEV), sw
    son = open(os.path.join(kok, k, "egri.csv")).read().strip().splitlines()[-1].split(",")
    sonuc = []
    for b in BATCHLER:
        _, test_y = E.veri(256, 0, b)
        sonuc.append(f"{b}: {E.int_test(K, test_y):.2f}")
    print(f"{k} (epoch {d['epoch']}, egri.csv test {son[2]}): " + ", ".join(sonuc), flush=True)
