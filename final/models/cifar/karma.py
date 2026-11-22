# =============================================================================
#  karma.py — öğrenme etabı teşhisi (22.11): ileri geçiş int (hizli_model ile bit bit), geri geçiş float32
#  autograd (STE), hata nicemleme isteğe bağlı (bp_int), güncelleme float (SGD, egit.py).
#    T1: bp_int=False  → yalnızca ileri geçiş int8 (ağırlık + SRU aktivasyon)
#    T2: bp_int=True   → ileri + geri geçişin hatası int8 (SRU, 7 bit, grup 16; H.ALT_YARI / H.YUVARLAMA_AE geçerli)
#  Golden/RTL yolu değil; yalnızca vgg16like (tamamen konvolüsyonel) için. Plan: docs/plans/2026-11-22-ogrenme-etabi.md
#  Hazırlayan: Claude, 22.11.2026
# =============================================================================
import math

import torch
import torch.nn as nn
from torch.nn.grad import conv2d_input, conv2d_weight

import hizli_model as H
from egit import FloatAg, ag_tanimi, float_to_int8


def hata_nicemle(g):
    """float hata -> SRU ile 8 bit (grup 16, ortak G) -> aynı ölçekte float. Sıfır tensör sıfır döner."""
    m = g.abs().max().item()
    if m == 0:
        return torch.zeros_like(g)
    k = 30 - math.ceil(math.log2(m))                    # en büyük |g| * 2^k <= 2^30 (int64'te tam)
    Y = torch.round(g.double() * 2.0 ** k).long()
    E8, G = H.sru_katman(Y, 7)
    return (E8.double() * 2.0 ** (G - k)).to(g.dtype)


class HataNicemle(torch.autograd.Function):
    """İleri: kimlik. Geri: gelen gradyanı nicemle (logits'te CLU'nun yerinde)."""
    @staticmethod
    def forward(ctx, x):
        return x.view_as(x)

    @staticmethod
    def backward(ctx, g):
        return hata_nicemle(g)


class KarmaKatman(torch.autograd.Function):
    """x = A8 * 2^s_x (float32'de tam). İleri: int conv + SRU (hizli_model). Geri: STE, float32 conv gradyanları."""
    @staticmethod
    def forward(ctx, x, s_x, Wf, s, p, relu, bp_int, ilk, kayit):
        A8 = torch.round(x.double() * 2.0 ** (-s_x)).long()
        W8, sw = float_to_int8(Wf.detach())
        Y8, G = H.sru_katman(H.conv_fp(A8, W8, s, p), 7)
        if relu:
            Y8 = Y8.clamp(min=0)
        s_y = s_x + sw + G
        kayit.append(s_y)
        out = (Y8.double() * 2.0 ** s_y).float()
        ctx.save_for_backward(x, W8, out)
        ctx.ayar = (sw, s, p, relu, bp_int, ilk)
        return out

    @staticmethod
    def backward(ctx, g):
        x, W8, out = ctx.saved_tensors
        sw, s, p, relu, bp_int, ilk = ctx.ayar
        if relu:
            g = g * (out > 0).to(g.dtype)                     # ReLU-geri (D86 ile aynı yer)
        Wd = W8.to(g.dtype) * 2.0 ** sw
        dW = conv2d_weight(x, Wd.shape, g, stride=s, padding=p)
        dx = None
        if not ilk:                                           # 1. katmanda BP yok (D46)
            dx = conv2d_input(x.shape, Wd, g, stride=s, padding=p)
            if bp_int:
                dx = hata_nicemle(dx)
        return dx, None, dW, None, None, None, None, None, None


class KarmaAg(nn.Module):
    """Ana ağırlıklar float (FloatAg ile aynı başlatma); her adımda float_to_int8 ile nicemlenip int ileri geçişte."""
    def __init__(self, ad, bp_int):
        super().__init__()
        tanim = ag_tanimi(ad)
        assert all(t[0] == "conv" for t in tanim), "karma yalnızca tamamen konvolüsyonel ağlar için"
        convlar = [m for m in FloatAg(ad).modules() if isinstance(m, nn.Conv2d)]
        self.W = nn.ParameterList([nn.Parameter(c.weight.detach().clone()) for c in convlar])
        self.ayar = [(t[2], 1, t[3] if len(t) > 3 else True) for t in tanim]
        self.bp_int = bp_int

    def forward(self, x, ara=None):
        A8, s = float_to_int8(x)
        h, kayit = A8.float() * 2.0 ** s, [s]
        for i, (Wf, (st, p, relu)) in enumerate(zip(self.W, self.ayar)):
            h = KarmaKatman.apply(h, kayit[-1], Wf, st, p, relu, self.bp_int, i == 0, kayit)
            if ara is not None:
                ara.append((h, kayit[-1]))
        h = h.flatten(1)
        return HataNicemle.apply(h) if self.bp_int else h
