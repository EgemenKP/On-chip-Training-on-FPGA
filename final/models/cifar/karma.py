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
import torch.nn.functional as F
from torch.nn.grad import conv2d_input, conv2d_weight

import hizli_model as H
from egit import FloatAg, ag_tanimi, float_to_int8


def hata_nicemle(g, gms=True, goruntu=False):
    """float hata -> SRU ile 8 bit (grup 16, ortak G) -> aynı ölçekte float. Sıfır tensör sıfır döner.
    gms=False: ortak G yok, her grup kendi l'siyle 7 bit (GMS teşhisi, 23.11).
    goruntu=True: ortak G görüntü başına (batch boyunca değil); her görüntü tek başına standart yoldan geçmiş gibi (24.11)."""
    if goruntu:
        m = g.detach().abs().flatten(1).amax(1).double()
        k = torch.where(m > 0, 30 - torch.ceil(torch.log2(m.clamp(min=1e-300))), torch.zeros_like(m))
        sek = [-1] + [1] * (g.dim() - 1)
        Y = torch.round(g.double() * torch.pow(2.0, k).view(sek)).long()
        c8, l = grup_olcekli(Y)
        Gn = l.flatten(1).amax(1)
        E8 = H.sru_yuvarla(c8, Gn.view(sek) - l)
        return (E8.double() * torch.pow(2.0, (Gn.double() - k)).view(sek)).to(g.dtype)
    m = g.abs().max().item()
    if m == 0:
        return torch.zeros_like(g)
    k = 30 - math.ceil(math.log2(m))                    # en büyük |g| * 2^k <= 2^30 (int64'te tam)
    Y = torch.round(g.double() * 2.0 ** k).long()
    if not gms:
        c8, l = grup_olcekli(Y)
        return (c8.double() * 2.0 ** (l - k).double()).to(g.dtype)
    E8, G = H.sru_katman(Y, 7)
    return (E8.double() * 2.0 ** (G - k)).to(g.dtype)


def grup_olcekli(Y):
    """SRU'nun LMS kısmı, ortak G (GMS) olmadan: her grup kendi l'siyle 7 bite (GRUP=0: tensör tek grup).
    Dönüş (c8, l), ikisi de Y ile aynı şekil. GMS teşhis koşusu (22.11) için; donanımda yok."""
    yuv = H.sru_yuvarla if H.YUVARLAMA_AE == "alg1" else H.round_shift
    if not H.GRUP:
        l = (H.B(Y.abs().max().view(1)) - 7).clamp(min=0)
        return yuv(Y, l.view([1] * Y.dim())), l.view([1] * Y.dim()).expand_as(Y)
    N, C, g = Y.shape[0], Y.shape[1], H.GRUP
    T = -(-C // g)
    pad = T * g - C
    Yp = F.pad(Y, [0, 0] * (Y.dim() - 2) + [0, pad]) if pad else Y
    Yg = Yp.view(N, T, g, *Y.shape[2:])
    l = (H.B(Yg.abs().amax(2, keepdim=True)) - 7).clamp(min=0)
    c8 = yuv(Yg, l)
    l = l.expand_as(Yg)
    kes = lambda t: t.reshape(N, T * g, *Y.shape[2:])[:, :C].contiguous()
    return kes(c8), kes(l)


class HataNicemle(torch.autograd.Function):
    """İleri: kimlik. Geri: gelen gradyanı nicemle (logits'te CLU'nun yerinde)."""
    @staticmethod
    def forward(ctx, x, gms=True, goruntu=False):
        ctx.gms, ctx.goruntu = gms, goruntu
        return x.view_as(x)

    @staticmethod
    def backward(ctx, g):
        return hata_nicemle(g, ctx.gms, ctx.goruntu), None, None


class KarmaKatman(torch.autograd.Function):
    """x = A8 * 2^s_x (float32'de tam). İleri: int conv + SRU (hizli_model). Geri: STE, float32 conv gradyanları."""
    @staticmethod
    def forward(ctx, x, s_x, Wf, s, p, relu, bp_int, ilk, kayit, gms=True, goruntu=False):
        W8, sw = float_to_int8(Wf.detach())
        if goruntu:
            # Görüntü başına G (aday 2, 23.11): s_x (N,) tensör; her görüntünün conv'u yalnızca kendi kanallarını
            # topladığı için int8 PE ile uyumlu. LMS grup başına, GMS'in ortak G'si görüntü başına.
            olcek = torch.pow(2.0, -s_x.double()).view(-1, *[1] * (x.dim() - 1))
            A8 = torch.round(x.double() * olcek).long()
            c8, l = grup_olcekli(H.conv_fp(A8, W8, s, p))
            Gn = l.flatten(1).amax(1)
            Y8 = H.sru_yuvarla(c8, Gn.view(-1, 1, 1, 1) - l)
            if relu:
                Y8 = Y8.clamp(min=0)
            s_y = s_x + sw + Gn
            out = (Y8.double() * torch.pow(2.0, s_y.double()).view(-1, 1, 1, 1)).float()
        elif gms:
            A8 = torch.round(x.double() * 2.0 ** (-s_x)).long()
            Y8, G = H.sru_katman(H.conv_fp(A8, W8, s, p), 7)
            if relu:
                Y8 = Y8.clamp(min=0)
            s_y = s_x + sw + G
            out = (Y8.double() * 2.0 ** s_y).float()
        else:
            # Ortak G yok: giriş grup başına ölçekli (s_x = en küçük üs); conv float64'te tam (|toplam| < 2^53)
            A = torch.round(x.double() * 2.0 ** (-s_x))
            assert A.abs().max().item() < 2.0 ** 32, "gms_yok: grup üsleri arası fark float64 tamlığını aşıyor"
            Y = F.conv2d(A, W8.double(), stride=s, padding=p).round().long()
            c8, l = grup_olcekli(Y)
            if relu:
                c8 = c8.clamp(min=0)
            out = (c8.double() * 2.0 ** (l + s_x + sw).double()).float()
            s_y = s_x + sw + int(l.min().item())
        kayit.append(s_y)
        ctx.save_for_backward(x, W8, out)
        ctx.ayar = (sw, s, p, relu, bp_int, ilk, gms, goruntu)
        return out

    @staticmethod
    def backward(ctx, g):
        x, W8, out = ctx.saved_tensors
        sw, s, p, relu, bp_int, ilk, gms, goruntu = ctx.ayar
        if relu:
            g = g * (out > 0).to(g.dtype)                     # ReLU-geri (D86 ile aynı yer)
        Wd = W8.to(g.dtype) * 2.0 ** sw
        dW = conv2d_weight(x, Wd.shape, g, stride=s, padding=p)
        dx = None
        if not ilk:                                           # 1. katmanda BP yok (D46)
            dx = conv2d_input(x.shape, Wd, g, stride=s, padding=p)
            if bp_int:
                dx = hata_nicemle(dx, gms, goruntu)
        return dx, None, dW, None, None, None, None, None, None, None, None


class KarmaAg(nn.Module):
    """Ana ağırlıklar float (FloatAg ile aynı başlatma); her adımda float_to_int8 ile nicemlenip int ileri geçişte."""
    def __init__(self, ad, bp_int, gms=True, goruntu=False):
        super().__init__()
        tanim = ag_tanimi(ad)
        assert all(t[0] == "conv" for t in tanim), "karma yalnızca tamamen konvolüsyonel ağlar için"
        convlar = [m for m in FloatAg(ad).modules() if isinstance(m, nn.Conv2d)]
        self.W = nn.ParameterList([nn.Parameter(c.weight.detach().clone()) for c in convlar])
        self.ayar = [(t[2], 1, t[3] if len(t) > 3 else True) for t in tanim]
        self.bp_int, self.gms, self.goruntu = bp_int, gms, goruntu

    def forward(self, x, ara=None):
        A8, s = float_to_int8(x)
        h, kayit = A8.float() * 2.0 ** s, [torch.full((x.shape[0],), s, device=x.device) if self.goruntu else s]
        for i, (Wf, (st, p, relu)) in enumerate(zip(self.W, self.ayar)):
            h = KarmaKatman.apply(h, kayit[-1], Wf, st, p, relu, self.bp_int, i == 0, kayit, self.gms, self.goruntu)
            if ara is not None:
                ara.append((h, kayit[-1]))
        h = h.flatten(1)
        return HataNicemle.apply(h, self.gms, self.goruntu) if self.bp_int else h
