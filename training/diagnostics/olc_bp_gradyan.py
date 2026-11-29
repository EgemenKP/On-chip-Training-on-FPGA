# =============================================================================
#  olc_bp_gradyan.py — int8 BP hata nicemlemesi gradyanı nasıl bozuyor? (teşhis, 24.11; eğitim yok)
#  Aynı ağırlık + aynı batch: karma bp_int=False (float BP) ile bp_int=True (int8 BP) karşılaştırılır.
#  Katman başına: dW yönü (kosinüs), dW büyüklük oranı |q|/|f|, gelen hatanın sıfır oranı ve norm oranı.
#  Kullanım: python olc_bp_gradyan.py [--goruntu_G] [--gms_yok] [--ae alg1|round|round_hepsi] [--durum results/l_goruntu_G/durum.pt] [--batch_say 4]
# =============================================================================
import argparse

import torch
import torch.nn.functional as F

import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # training/ (hizli_model, egit, karma)
import hizli_model as H
from egit import veri
from karma import KarmaAg


def gradyanlar(m, x, y):
    ara = []
    m.zero_grad()
    out = m(x, ara)
    hata = [None] * len(ara)
    for i, (h, _) in enumerate(ara):
        if h.requires_grad:
            h.register_hook(lambda g, i=i: hata.__setitem__(i, g.detach().clone()))
    F.cross_entropy(out, y).backward()
    return [W.grad.detach().clone() for W in m.W], hata


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ag", default="vgg16like")
    ap.add_argument("--goruntu_G", action="store_true")
    ap.add_argument("--gms_yok", action="store_true")
    ap.add_argument("--durum", default=None, help="karma durum.pt (yoksa tohum 1 başlangıcı)")
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--batch_say", type=int, default=4)
    ap.add_argument("--ae", choices=["alg1", "round", "round_hepsi"], default="alg1",
                    help="a ve e yuvarlaması: alg1 (D33) | round: 1. aşama (LMS) RoundShift, GMS Alg. 1 (A2 ile aynı) | "
                         "round_hepsi: iki aşama da RoundShift (NITI ayarı; yalnızca bu ölçümde, modüle dokunmadan)")
    ap.add_argument("--alt", choices=["shao", "niti"], default="shao", help="Alg. 1 satır 6 alt yarı: shao (D33) | niti (Alg. 3)")
    a = ap.parse_args()
    H.ALT_YARI = a.alt
    if a.ae != "alg1":
        H.YUVARLAMA_AE = "round"
    if a.ae == "round_hepsi":
        H.sru_yuvarla = H.round_shift
    torch.manual_seed(1)
    mf = KarmaAg(a.ag, False, gms=not a.gms_yok, goruntu=a.goruntu_G).to(H.DEV)
    mq = KarmaAg(a.ag, True, gms=not a.gms_yok, goruntu=a.goruntu_G).to(H.DEV)
    if a.durum:
        mf.load_state_dict(torch.load(a.durum, map_location="cpu", weights_only=False)["model"])
    mq.load_state_dict(mf.state_dict())
    L = len(mf.W)
    top = {k: torch.zeros(L, dtype=torch.float64) for k in ("cos", "oran", "sifir_q", "sifir_f", "hata_oran", "hata_cos")}
    yk, _ = veri(a.batch, isci=0)
    torch.manual_seed(5)
    for b, (x, y) in enumerate(yk):
        if b == a.batch_say:
            break
        x, y = x.to(H.DEV), y.to(H.DEV)
        gf, ef = gradyanlar(mf, x, y)
        gq, eq = gradyanlar(mq, x, y)
        for i in range(L):
            f, q = gf[i].double().flatten(), gq[i].double().flatten()
            top["cos"][i] += F.cosine_similarity(f, q, dim=0).item()
            top["oran"][i] += (q.norm() / f.norm().clamp(min=1e-300)).item()
            if ef[i] is not None:
                hf, hq = ef[i].double().flatten(), eq[i].double().flatten()
                top["sifir_f"][i] += (hf == 0).double().mean().item()
                top["sifir_q"][i] += (hq == 0).double().mean().item()
                top["hata_oran"][i] += (hq.norm() / hf.norm().clamp(min=1e-300)).item()
                top["hata_cos"][i] += F.cosine_similarity(hf, hq, dim=0).item()
    n = min(a.batch_say, b + 1)
    print(f"== {a.durum or 'başlangıç (tohum 1)'}; goruntu_G={a.goruntu_G} gms_yok={a.gms_yok} ae={a.ae} alt={a.alt}; {n} batch × {a.batch}")
    print("katman  dW_cos   dW_|q|/|f|   gelen hata: cos   |q|/|f|   sıfır_f  sıfır_q   (gelen hata = katman çıkışına gelen)")
    for i in range(L):
        print(f"{i + 1:6d}  {top['cos'][i] / n:7.4f}  {top['oran'][i] / n:10.4f}   {top['hata_cos'][i] / n:13.4f}  "
              f"{top['hata_oran'][i] / n:8.4f}  {top['sifir_f'][i] / n:7.3f}  {top['sifir_q'][i] / n:7.3f}")


if __name__ == "__main__":
    main()
