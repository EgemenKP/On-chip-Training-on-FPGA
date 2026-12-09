# =============================================================================
#  hizli_model.py — Dizi golden'ının (dizi_golden.py, tensör düzeyi II') GPU'daki bit bit kopyası
# -----------------------------------------------------------------------------
#  Amaç: Shao Fig. 9'un karşılığı (CIFAR-10 eğitimi) için golden'ın aritmetiğini hızlı koşturmak.
#  Golden (Python listeleri) ile RTL bit bit aynı; bu dosya golden'la bit bit aynı olmalı
#  (tests: kontrol_et() ag1, ag2 ve rastgele ağlarda dizi_golden.tensor_adimi_dizi ile karşılaştırır).
#
#  Aritmetik (DEVIATIONS'taki kararlarla):
#    - Konvolüsyonlar im2col + torch._int_mm: int8 x int8 -> int32 birikim (PE'nin MAC'i, taşmada sarar).
#      BP'nin col2im toplamı float64'te (tam).
#    - SRU: grup = bir konumdaki 16 kanal (D76); LMS (Alg. 1, SRU-a1/a2, doymasız D59) -> paylaşılan G ->
#      GMS (Δ = G − l, SRU-a8). FP'de ReLU, BP'de ReLU-geri (maske nihai aktivasyon, D86).
#    - WG: gradyan grupları aynı (c, ki, kj)deki 16 çıkış kanalı, hedef m_u (D40, D76); w − g ±127 (D41).
#    - CLU: sistem_golden.clu_yer_tutucu'nun vektör hâli (D1–D9, D60).
#    - s_a(l) = s_a(l−1) + s_w + G (D32).
#  Hazırlayan: Claude, 04.11.2026 (final/, Adım 6)
# =============================================================================

import torch
import torch.nn.functional as F

DEV = "cuda" if torch.cuda.is_available() else "cpu"
DOYMA = False              # D59: SRU doymasız (True: ±127, D38 — yalnızca ablasyon için)
GRUP = 16                  # D76: grup = 16 kanal (0: bütün tensör tek grup — NITI tarzı ablasyon)
YUVARLAMA_AE = "alg1"      # D33: a ve e için Alg. 1 | "round": NITI'nin RoundShift'i (ablasyon)
GRUP_G = None              # g (WG) için SRU grup boyu; None = GRUP (C2c teşhisi, 06.12)
G_LMS = None               # g (WG) LMS hedefi; None = m_u (tek hedef). 7: LMS 7 bit, m_u'ya GMS'te inilir (C2d, 06.12)
GMS_YUV = "alg1"           # GMS aşaması (Δ = G − l): Alg. 1 (Shao: LMS ile aynı birim) | "round": RoundShift (C2b′ teşhisi, 06.12)
ALT_YARI = "shao"          # SRU-a1: Alg. 1 satır 6'nın alt yarısı. "shao" = f[bp/2, 0] (golden/RTL, Shao'nun yazımı)
                           # | "niti" = f[bp/2-1, 0] (NITI Alg. 3; ablasyon, 06.11)
GUNCELLEME = "shao"        # ağırlık güncellemesi: "shao" (golden/RTL) | "sr" | "kesir" | "sr_kesir" (teşhis deneyleri; _guncelle)
KESIR = 3                  # "kesir" için ağırlığın ek alt bit sayısı
GORUNTU_G = False          # True: GMS'in ortak G'si görüntü başına (öğrenme etabı 24.11; golden/RTL DEĞİL). _goruntu_* bkz.
_GW_KAYIT = None           # test için: liste verilirse egitim_adimi her katmanın Gw'sini (li, Gw) ekler

_IKI_KUVVET = None


def B(m):
    """D28: bit_length (m >= 0, int64)."""
    global _IKI_KUVVET
    if _IKI_KUVVET is None or _IKI_KUVVET.device != m.device:
        _IKI_KUVVET = (2 ** torch.arange(0, 62, device=m.device, dtype=torch.int64))
    return (m.unsqueeze(-1) >= _IKI_KUVVET).sum(-1)


def sarma8(q):
    return torch.remainder(q + 128, 256) - 128


def sru_yuvarla(q32, bp):
    """sru_golden.sru_yuvarla'nın vektör hâli (Alg. 1, ALT_YARI = shao, TEK_BP = makale)."""
    bp = bp.expand_as(q32) if torch.is_tensor(bp) else torch.full_like(q32, bp)
    isaret = torch.where(q32 < 0, -1, 1)
    m = q32.abs()
    q = (m >> bp) & 0xFF
    f = m & ((torch.ones_like(bp) << bp) - 1)
    tek = (bp % 2) == 1
    f = torch.where(tek, f >> 1, f)
    bp2 = torch.where(tek, bp - 1, bp)
    h = bp2 // 2
    ust = f >> h
    alt = f & ((torch.ones_like(h) << (h + (1 if ALT_YARI == "shao" else 0))) - 1)
    q = q + ((bp2 > 0) & (ust > alt)).long()
    q = q * isaret
    if DOYMA:
        q = q.clamp(-127, 127)
    return sarma8(q)


def round_shift(q32, bp):
    """NITI RoundShift (ablasyon): en yakına, atılan en üst bit 1 ise yukarı (işaret-büyüklük)."""
    bp = bp.expand_as(q32) if torch.is_tensor(bp) else torch.full_like(q32, bp)
    isaret = torch.where(q32 < 0, -1, 1)
    m = q32.abs()
    q = (m >> bp) + torch.where(bp > 0, (m >> (bp - 1).clamp(min=0)) & 1, 0)
    return (q * isaret).clamp(-127, 127)


# ----------------------------------------------------------------------------
# int8 x int8 -> int32 çarpımlar (PE'nin MAC'leri)
# ----------------------------------------------------------------------------
def int_mm(a, b):
    """a (m, k), b (k, n) int8 değerli (herhangi tamsayı tipi) -> int64 (int32 birikim, taşmada sarar)."""
    m, k = a.shape
    n = b.shape[1]
    M_, K_, N_ = max(32, -(-m // 8) * 8), -(-k // 8) * 8, -(-n // 8) * 8
    A = torch.zeros((M_, K_), dtype=torch.int8, device=a.device)
    Bm = torch.zeros((K_, N_), dtype=torch.int8, device=a.device)
    A[:m, :k] = a.to(torch.int8)
    Bm[:k, :n] = b.to(torch.int8)
    return torch._int_mm(A, Bm)[:m, :n].long()


def im2col(X, s, p):
    """X (N, C, H, W) int8 değerli -> (N*Ho*Wo, C*9) int8, Ho, Wo. Sütun sırası (c, ki, kj)."""
    N, C, H, W = X.shape
    cols = F.unfold(X.to(torch.float16), kernel_size=3, stride=s, padding=p)   # int8 fp16'da tam
    Ho, Wo = (H + 2 * p - 3) // s + 1, (W + 2 * p - 3) // s + 1
    return cols.transpose(1, 2).reshape(N * Ho * Wo, C * 9).to(torch.int8), Ho, Wo


def conv_fp(X, Wt, s, p):
    """Y[n, o] = sum_c conv(X[n, c], W[o, c]) — int32."""
    N = X.shape[0]
    cols, Ho, Wo = im2col(X, s, p)
    Y = int_mm(cols, Wt.reshape(Wt.shape[0], -1).t())
    return Y.view(N, Ho, Wo, -1).permute(0, 3, 1, 2).contiguous()


def conv_bp(E, Wt, s, p, H, W):
    """dX: E (N, Cout, Ho, Wo), W (Cout, Cin, 3, 3) -> (N, Cin, H, W) (ref_bp).
    Batch, ara tensör (N*Ho*Wo, Cin*9) ~2^25 elemanı geçmeyecek parçalara bölünür: görüntüler bağımsız, sonuç aynı;
    yalnızca GPU bellek tepesi düşer (6 GB'ta taşma → 25.11 yavaşlaması)."""
    N, Co, Ho, Wo = E.shape
    adim = max(1, (1 << 25) // (Ho * Wo * Wt.shape[1] * 9))
    if N > adim:
        return torch.cat([_conv_bp(E[i:i + adim], Wt, s, p, H, W) for i in range(0, N, adim)])
    return _conv_bp(E, Wt, s, p, H, W)


def _conv_bp(E, Wt, s, p, H, W):
    N, Co, Ho, Wo = E.shape
    Ecol = E.permute(0, 2, 3, 1).reshape(N * Ho * Wo, Co)
    Ci = Wt.shape[1]
    cols = int_mm(Ecol, Wt.reshape(Co, -1)).view(N, Ho, Wo, Ci, 3, 3)    # (N*Ho*Wo, Cin*9), sıra (c, ki, kj)
    # col2im: 9 çekirdek konumunun kaydırılmış toplamı, int64'te (tam; 25.11'e kadar float64 F.fold'du, aynı sonuç,
    # ~10x yavaş — hız profili docs/denetim/2026-11-25-int8-av.md)
    Hp, Wp = (Ho - 1) * s + 3, (Wo - 1) * s + 3
    dXp = torch.zeros((N, Ci, Hp, Wp), dtype=torch.int64, device=E.device)
    for ki in range(3):
        for kj in range(3):
            dXp[:, :, ki:ki + (Ho - 1) * s + 1:s, kj:kj + (Wo - 1) * s + 1:s] += cols[..., ki, kj].permute(0, 3, 1, 2)
    dX = torch.zeros((N, Ci, H + 2 * p, W + 2 * p), dtype=torch.int64, device=E.device)
    dX[:, :, :Hp, :Wp] = dXp[:, :, :H + 2 * p, :W + 2 * p]
    return dX[:, :, p:p + H, p:p + W].contiguous()


def conv_wg(X, E, s, p):
    """G[o, c, ki, kj] = sum_{n, i, j} Xp[n, c, s*i+ki, s*j+kj] * E[n, o, i, j] (batch üzerinden de toplar)."""
    N, Co, Ho, Wo = E.shape
    cols, _, _ = im2col(X, s, p)
    Ecol = E.permute(0, 2, 3, 1).reshape(N * Ho * Wo, Co)
    G = int_mm(Ecol.t().contiguous(), cols)                              # (Cout, Cin*9)
    return G.view(Co, X.shape[1], 3, 3)


# ----------------------------------------------------------------------------
# SRU: LMS -> paylaşılan G -> GMS, grup = kanal ekseninde 16'lık parçalar (D76)
# ----------------------------------------------------------------------------
def sru_katman(Y, hedef, grup=None, lms=None):
    """Y (N, C, ...) int32. Dönüş: (GMS sonrası int8 değerler, G). Grup: aynı (n, konum)daki 16 kanal."""
    N, C = Y.shape[0], Y.shape[1]
    g = (GRUP if grup is None else grup) or None
    if g is None:                                                         # NITI tarzı: tek grup
        M = Y.abs().max()
        l = (B(M.view(1)) - hedef).clamp(min=0)
        yuv = sru_yuvarla if YUVARLAMA_AE == "alg1" or hedef != 7 else round_shift
        return yuv(Y, l.view([1] * Y.dim())), int(l.item())
    T = -(-C // g)
    pad = T * g - C
    Yp = F.pad(Y, [0, 0] * (Y.dim() - 2) + [0, pad]) if pad else Y
    Yg = Yp.view(N, T, g, *Y.shape[2:])
    M = Yg.abs().amax(2, keepdim=True)
    Bv = B(M)
    l = (Bv - (hedef if lms is None else lms)).clamp(min=0)          # lms >= hedef → G − l >= 0
    yuv = sru_yuvarla if YUVARLAMA_AE == "alg1" or hedef != 7 else round_shift
    c8 = yuv(Yg, l)
    G = max(0, int(Bv.max().item()) - hedef)
    out = (round_shift if GMS_YUV == "round" else sru_yuvarla)(c8, G - l)
    return out.view(N, T * g, *Y.shape[2:])[:, :C].contiguous(), G


def sru_wg(Gw, m_u):
    """WG gradyanı (Cout, Cin, 3, 3): grup = aynı (c, ki, kj)deki 16 çıkış kanalı, hedef m_u."""
    g8, G = sru_katman(Gw.permute(1, 0, 2, 3).contiguous(), m_u, GRUP_G, G_LMS)
    return g8.permute(1, 0, 2, 3).contiguous(), G


# ----------------------------------------------------------------------------
# CLU (sistem_golden.clu_yer_tutucu, D60 = a)
# ----------------------------------------------------------------------------
def clu(a, s_a, y):
    """a (N, 10) int8 değerli, s_a int, y (N,) -> e (N, 10)."""
    if s_a > -7:
        t = (a * 184) >> 7
        t = t << s_a if s_a >= 0 else t >> (-s_a)
        ofset = t.max(1, keepdim=True).values - 10
        g = (torch.ones_like(t) << (t - ofset).clamp(min=0)) - 1
    else:
        g = (1 << (1 - 2 * s_a)) + a * (1 << (1 - s_a)) + a * a
    toplam = g.sum(1, keepdim=True)
    g2 = torch.div(g << 11, toplam, rounding_mode="floor")
    toplam2 = g2.sum(1, keepdim=True)
    e = g2 - toplam2 * F.one_hot(y, a.shape[1]).long()
    return ((e + 8) >> 4).clamp(-127, 127)


# ----------------------------------------------------------------------------
# Ağ ve bir eğitim adımı (dizi_golden.tensor_adimi_dizi ile aynı sıra)
# ----------------------------------------------------------------------------
class Katman:
    """tur: 'conv' (3x3, s, p) | 'fc' | 'maxpool' (2x2). relu: çıkışta ReLU."""
    def __init__(self, tur, cin=0, cout=0, s=1, p=1, relu=True, sw=-8):
        self.tur, self.cin, self.cout, self.s, self.p, self.relu, self.sw = tur, cin, cout, s, p, relu, sw
        self.W = None


def ileri(katmanlar, A0, s_a0, kayit=None):
    """Dönüş: (aktivasyonlar listesi, s_a listesi, G listesi, maxpool indisleri)."""
    if GORUNTU_G:
        return _goruntu_ileri(katmanlar, A0, s_a0)
    A, s_a, Gs, idx = [A0], [s_a0], [], {}
    for li, k in enumerate(katmanlar):
        X = A[-1]
        if k.tur == "maxpool":
            Y, ix = F.max_pool2d(X.double(), 2, 2, return_indices=True)
            idx[li] = (ix, X.shape)
            A.append(Y.long()); s_a.append(s_a[-1]); Gs.append(None)
            continue
        if k.tur == "fc":
            Y = int_mm(X.reshape(X.shape[0], -1), k.W.t())
        else:
            Y = conv_fp(X, k.W, k.s, k.p)
        Y8, G = sru_katman(Y, 7)
        if k.relu:
            Y8 = Y8.clamp(min=0)
        A.append(Y8); s_a.append(s_a[-1] + k.sw + G); Gs.append(G)
    return A, s_a, Gs, idx


def egitim_adimi(katmanlar, A0, s_a0, y, m_u):
    """Bir eğitim adımı; ağırlıkları yerinde günceller. Dönüş: dict(A, E, s_a, G)."""
    if GORUNTU_G:
        return _goruntu_adim(katmanlar, A0, s_a0, y, m_u)
    A, s_a, G_ileri, idx = ileri(katmanlar, A0, s_a0)
    L = len(katmanlar)
    son = A[-1].reshape(A[-1].shape[0], -1)
    E = {L: clu(son, s_a[-1], y).view(A[-1].shape)}
    G_geri = {}
    for li in reversed(range(L)):
        k = katmanlar[li]
        El = E[li + 1]
        X = A[li]
        if k.tur == "maxpool":
            ix, sh = idx[li]
            dX = F.max_unpool2d(El.double(), ix, 2, 2, output_size=sh[2:]).long()
            if li > 0 and katmanlar[li - 1].relu and katmanlar[li - 1].tur != "maxpool":
                dX = torch.where(A[li] > 0, dX, torch.zeros_like(dX))
            E[li] = dX
            continue
        if li > 0:                                               # 1. katmanda BP yok (D46)
            if k.tur == "fc":
                dX = int_mm(El.reshape(El.shape[0], -1), k.W).view(X.shape)
            else:
                dX = conv_bp(El, k.W, k.s, k.p, X.shape[2], X.shape[3])
            dX8, G = sru_katman(dX, 7)
            G_geri[("BP", li + 1)] = G
            if _relu_once(katmanlar, li - 1):                    # ReLU-geri, maske nihai aktivasyon (D86)
                dX8 = torch.where(X > 0, dX8, torch.zeros_like(dX8))
            E[li] = dX8
        if k.tur == "fc":
            Gw = int_mm(El.reshape(El.shape[0], -1).t().contiguous(), X.reshape(X.shape[0], -1))
            g8, G = sru_katman(Gw.t().contiguous().view(Gw.shape[1], Gw.shape[0]), m_u, GRUP_G, G_LMS)
            g8 = g8.t()
        else:
            Gw = conv_wg(X, El, k.s, k.p)
            g8, G = sru_wg(Gw, m_u)
        G_geri[("WG", li + 1)] = G
        if _GW_KAYIT is not None:
            _GW_KAYIT.append((li, Gw.clone()))
        _guncelle(k, Gw, g8, m_u)
    return dict(A=A, E=E, s_a=s_a, G_ileri=G_ileri, G_geri=G_geri)


# ----------------------------------------------------------------------------
# Ağırlık güncellemesi. "shao" = golden/RTL (D41). Diğerleri yalnızca teşhis deneyi (10.11, Adım 3):
#   "sr"    : g8 yerine Gw'nin katman ölçekli (2^G) gerçek stokastik yuvarlaması, m_u bit (küçük gradyanlar
#             olasılıkla ±1 alır; beklenen değer yansız). Ağırlık int8 kalır.
#   "kesir" : ağırlığın KESIR bitlik alt kısmı ayrıca tutulur (W_k = W * 2^KESIR); g8 W_k'den çıkarılır,
#             ileri/geri geçişte W = round(W_k / 2^KESIR) kullanılır (adım büyüklüğü m_u'dan ayrılır).
#   "sr_kesir" (04.12): kesir + g8 yerine "sr"deki gerçek stokastik yuvarlama (Alg. 1, m < 2^(bp/2) değerleri hep
#             0'a götürür; olc_g8_stokastik.py). Golden/RTL'de YOK; donanımda LFSR ister.
# ----------------------------------------------------------------------------
def _guncelle(k, Gw, g8, m_u):
    if GUNCELLEME == "shao":
        k.W = (k.W - g8).clamp(-127, 127)                       # D41
        return
    if GUNCELLEME == "sr":
        G = max(0, int(B(Gw.abs().max().view(1)).item()) - m_u)
        g = Gw.double() / 2.0 ** G
        g8 = (torch.floor(g.abs() + torch.rand_like(g)) * torch.sign(g)).clamp(-(2 ** m_u - 1), 2 ** m_u - 1).long()
        k.W = (k.W - g8).clamp(-127, 127)
        return
    if GUNCELLEME == "sr_kesir":                                # 04.12 teşhis: g8 yerine aynı G ile gerçek stokastik
        G = max(0, int(B(Gw.abs().max().view(1)).item()) - m_u)  # (sru_wg'nin G'si; olc_g8_stokastik.py), sonra kesir
        g = Gw.double() / 2.0 ** G
        g8 = (torch.floor(g.abs() + torch.rand_like(g)) * torch.sign(g)).clamp(-(2 ** m_u - 1), 2 ** m_u - 1).long()
    elif GUNCELLEME != "kesir":
        raise ValueError(GUNCELLEME)
    if getattr(k, "Wk", None) is None:
        k.Wk = k.W.long() << KESIR
    k.Wk = (k.Wk - g8).clamp(-(127 << KESIR), 127 << KESIR)
    k.W = ((k.Wk + (1 << (KESIR - 1))) >> KESIR).clamp(-127, 127)


def _relu_once(katmanlar, li):
    """maxpool'un girişi ReLU'lu bir katmansa maske gerekir."""
    while li >= 0 and katmanlar[li].tur == "maxpool":
        li -= 1
    return li >= 0 and katmanlar[li].relu


# ----------------------------------------------------------------------------
# Görüntü başına G (öğrenme etabı, 24.11; teşhis — golden/RTL'de YOK). Shao III-B'nin "katmanın bütün çıkışları"
# ifadesinin görüntü başına okunması: LMS aynı (16'lık grup), GMS'in ortak G'si her görüntü için ayrı. s_a ve hata
# üsleri (N,) tensör. FP/BP görüntü başına bağımsız (int8 PE olduğu gibi). WG batch boyunca topladığı için
# görüntülerin katkıları ortak üsse hizalanır: Gw = sum_n (X_n ⊗ E_n) << (t_n − t_min), t_n = s_a[n] + s_e[n]
# (donanımda görüntü başına kaydırmalı birikim demek; int64'te, taşma yok). CLU görüntü başına s_a ile.
# Yalnızca tamamen konvolüsyonel ağlar (vgg16like).
# ----------------------------------------------------------------------------
def sru_goruntu(Y, hedef):
    """sru_katman'ın görüntü başına G'li hâli. Dönüş: (int8 değerler, Gn (N,))."""
    N, C = Y.shape[0], Y.shape[1]
    g = GRUP
    T = -(-C // g)
    pad = T * g - C
    Yp = F.pad(Y, [0, 0] * (Y.dim() - 2) + [0, pad]) if pad else Y
    Yg = Yp.view(N, T, g, *Y.shape[2:])
    l = (B(Yg.abs().amax(2, keepdim=True)) - hedef).clamp(min=0)
    yuv = sru_yuvarla if YUVARLAMA_AE == "alg1" or hedef != 7 else round_shift
    c8 = yuv(Yg, l)
    Gn = l.flatten(1).amax(1)
    out = sru_yuvarla(c8, Gn.view(-1, *[1] * (c8.dim() - 1)) - l)
    return out.view(N, T * g, *Y.shape[2:])[:, :C].contiguous(), Gn


def clu_goruntu(a, s_a, y):
    """clu'nun satır başına s_a (N,) ile hâli; her satır clu(a[n], s_a[n], y[n]) ile aynı."""
    s = s_a.view(-1, 1)
    t = (a * 184) >> 7
    t = torch.where(s >= 0, t << s.clamp(min=0), t >> (-s).clamp(min=0))
    ofset = t.max(1, keepdim=True).values - 10
    g1 = (torch.ones_like(t) << (t - ofset).clamp(min=0)) - 1
    sk = s.clamp(max=-7)                                         # ikinci dal yalnızca s <= -7 satırlarında geçerli
    g2 = (torch.ones_like(t) << (1 - 2 * sk)) + a * (torch.ones_like(t) << (1 - sk)) + a * a
    g = torch.where(s > -7, g1, g2)
    toplam = g.sum(1, keepdim=True)
    g2b = torch.div(g << 11, toplam, rounding_mode="floor")
    toplam2 = g2b.sum(1, keepdim=True)
    e = g2b - toplam2 * F.one_hot(y, a.shape[1]).long()
    return ((e + 8) >> 4).clamp(-127, 127)


def _goruntu_ileri(katmanlar, A0, s_a0):
    assert all(k.tur == "conv" for k in katmanlar), "GORUNTU_G yalnızca tamamen konvolüsyonel ağlar için"
    s0 = s_a0 if torch.is_tensor(s_a0) else torch.full((A0.shape[0],), s_a0, device=A0.device, dtype=torch.long)
    A, s_a, Gs = [A0], [s0], []
    for k in katmanlar:
        Y8, Gn = sru_goruntu(conv_fp(A[-1], k.W, k.s, k.p), 7)
        if k.relu:
            Y8 = Y8.clamp(min=0)
        A.append(Y8); s_a.append(s_a[-1] + k.sw + Gn); Gs.append(Gn)
    return A, s_a, Gs, {}


def _goruntu_adim(katmanlar, A0, s_a0, y, m_u):
    A, s_a, G_ileri, _ = _goruntu_ileri(katmanlar, A0, s_a0)
    L = len(katmanlar)
    N = A0.shape[0]
    E = {L: clu_goruntu(A[-1].reshape(N, -1), s_a[-1], y).view(A[-1].shape)}
    s_e = {L: torch.zeros(N, device=A0.device, dtype=torch.long)}
    G_geri = {}
    for li in reversed(range(L)):
        k = katmanlar[li]
        El, X = E[li + 1], A[li]
        if li > 0:                                               # 1. katmanda BP yok (D46)
            dX8, Gn = sru_goruntu(conv_bp(El, k.W, k.s, k.p, X.shape[2], X.shape[3]), 7)
            G_geri[("BP", li + 1)] = Gn
            if _relu_once(katmanlar, li - 1):
                dX8 = torch.where(X > 0, dX8, torch.zeros_like(dX8))
            E[li] = dX8
            s_e[li] = s_e[li + 1] + k.sw + Gn
        t = s_a[li] + s_e[li + 1]
        # 26.11: hatası tümden 0 görüntünün WG katkısı 0, üssü (Gn=0 → s_e katman başına ~11 geride) anlamsız; tmin'e
        # katılırsa << (tv - tmin) 63'ü aşıyor, int64 taşıyor (alt katmanlarda Gw=0/çöp; 200 epoch çöküşü).
        canli = El.reshape(N, -1).ne(0).any(1)
        Gw = None
        if bool(canli.any()):
            tmin = int(t[canli].min().item())
            for tv in torch.unique(t[canli]).tolist():
                idx = ((t == tv) & canli).nonzero().flatten()
                parca = conv_wg(X[idx], El[idx], k.s, k.p)
                assert tv - tmin + int(B(parca.abs().max().view(1)).item()) + 8 < 63, "WG hizalaması int64'ü taşırır"
                parca = parca << (tv - tmin)
                Gw = parca if Gw is None else Gw + parca
        else:
            Gw = torch.zeros_like(k.W, dtype=torch.long)
        g8, G = sru_wg(Gw, m_u)
        G_geri[("WG", li + 1)] = G
        if _GW_KAYIT is not None:
            _GW_KAYIT.append((li, Gw.clone()))
        _guncelle(k, Gw, g8, m_u)
    return dict(A=A, E=E, s_a=s_a, s_e=s_e, G_ileri=G_ileri, G_geri=G_geri)
