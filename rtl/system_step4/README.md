# rtl/system_step4/: Adım 4, tek PE'li tam sistem

> **Durum:** ⚠️ Eski mimari, testleri geçiyor. Güncel sistem [`../system_array/`](../system_array/). `psum_fifo.v` güncel sistemde de
> kullanılıyor.
> **Ne:** Shao Fig. 8'in ana denetleyicisi (FSM) ve veri yolu, **tek PE** ile: FSM bir training adımının (FP + CLU + BP + WG + weight
> update) komutlarını üretir, komut yürütücü bunları PE motoru, SRU, GMS çıkış FIFO'su ve function engine'e yaptırır.
> **Shao'daki karşılığı:** III-D, Fig. 8 (s. 258); Shao denetleyici için tek cümle veriyor, ayrıntılar `[Çıkarım]` (bkz. `FSM_DESIGN.md`).
> **İlgili kararlar:** D43–D56 (sistem ve FSM), D63 (64 gruplu SRU), D64–D67 (entegrasyon), D69 (tek PE).

## Ne yapar

Adım 4, Adım 5'in (16×16 dizi) öncesinde bütün akışı tek bir PE ile kurup golden modelle bit bit doğruladı. Yapı:

```
sistem_ust
├── master_controller   FSM: komut sırası, s_a, katman tablosu (D46–D56)
└── sistem_veriyolu
    ├── komut_yurutucu  komutları bloklara yaptırır, her komut için kom_bitti (A2)
    │   ├── pe_motoru   bir PE geçişi: ön-getirme (dolgu, çift/tek, BP s2) + pe_birlesik + psum_fifo + grup toplayıcı (D66)
    │   ├── SRU         blocks/sru/ (hedef girişli, 64 grup; D61, D63, D70)
    │   ├── grup_fifo   GMS çıkış FIFO'su, 64 grup (A3)
    │   └── fe_top      ReLU, weight update, CLU (blocks/fe/, blocks/clu/)
    └── bellek          test belleği: AKT, HATA, AGR, ETİKET tek bayt dizisinde (D67)
```

Adım 5'ten farkları: tek PE (dizide 256), tek bayt dizili test belleği (dizide çok bankalı tamponlar), GMS'li ayrı KOPYA geçişi
(dizide GMS ön-getirmede, D78), komutlar PE komutu düzeyinde (dizide DİZİ geçiş komutu). Bir training adımı ag1'de 1186 komut ve
25.434 çevrim sürer (dizili sistemde 2518 çevrim).

## Dosyalar

| Dosya | Görevi |
|---|---|
| `master_controller.v` | FSM (`AW = 16, LMAX = 8, CW = 8, HEDEF_AKT = 7`); portlar aşağıda |
| `maks_reg.v` | Max Regs; yalnız `tb_fsm` kullanır. Sistemde G SRU'dan gelir (D49, sözleşme A1) |
| `sistem_ust.v` | Üst modül: FSM + veri yolu (Paket 3) |
| `sistem_veriyolu.v` | Komut yürütücü + bellek (FSM'siz veri yolu, Paket 2) |
| `komut_yurutucu.v` | Komut yürütücü (A2) |
| `pe_motoru.v` | Bir PE geçişi; PE olarak `blocks/pe/pe_birlesik.v` (D69) |
| `psum_fifo.v` | Psum FIFO; burada int32 × 256, dizili sistemde PE başına 128 bit × 64 (D74) |
| `grup_fifo.v` | GMS çıkış FIFO'su, 64 grup (A3) |
| `bellek.v` | Test belleği: satır başına 16 bayt, iki okuma ve bir yazma portu (A5) |
| `pe_sarmalayici.v` | Egemen'in beş PE devresini `mod` girişiyle seçen eski sarmalayıcı (5 devre × 9 MAC = 45 MAC); yalnız `tb_pe_blok` ve `tb_pe_birlesik` için referans |
| `pe_sarmalayici_simler.sv` | Yalnız Icarus testi: Egemen'in PE testbench'lerini sarmalayıcıdan geçiren kabuklar |
| `tb_*.sv` | Testbench'ler (aşağıda) |
| `run_sim.tcl` | Altı testi Vivado XSIM'de koşar |
| `FSM_DESIGN.md` | FSM ve Max Regs tasarımı: komut seti, döngüler, kararlar (02–03.11 kaydı) |
| `INTERFACE.md` | Adım 4.0 arayüz sözleşmesi, A1–A7 (03.11 kaydı) |

Golden model ve vektörler: [`golden/system_step4/`](../../golden/system_step4/).

### `master_controller` portları

| Port | Yön | Genişlik | Açıklama |
|---|---|---|---|
| `clk`, `rst` | giriş | 1 | Saat; eşzamanlı, aktif-yüksek reset |
| `basla` | giriş | 1 | 1 çevrimlik darbe; training adımını başlatır |
| `cfg_L`, `cfg_batch`, `cfg_m_u`, `cfg_s_a0` | giriş | 4, 8, 4, 8 | Ağ parametreleri (`cfg_s_a0` işaretli) |
| `cfg_cin` … `cfg_sw` | giriş | LMAX × 8 | Katman tablosu; katman l, `[8*(l-1) +: 8]` bitlerinde |
| `maks_G` | giriş | 6 | G (sistemde SRU'dan) |
| `kom_bitti` | giriş | 1 | 1 çevrimlik darbe: komutun işi bitti |
| `kom_gecerli` | çıkış | 1 | Komut geçerli; her komut için bir kez yükselir |
| `kom` | çıkış | 10 × AW | Komut; alan i `[AW*i +: AW]` bitlerinde (0 op … 9 a3) |
| `mesgul`, `bitti` | çıkış | 1 | Çalışıyor / BİTTİ tamamlandı |

`maks_reg #(AW = 16, AD = 6)`: FSM'in komut yolunu dinler; girişleri grubun yerel maksimumu (`yerel_gecerli`, `yerel_grup`,
`yerel_maks`), çıkışları `lms_kaydirma` (l = max(0, B(M) − hedef)), `G` (max(0, B(global maks) − hedef)) ve `gms_kaydirma` (KOPYA/WU'daki
grubun Δ'sı).

### Vektör biçimleri (`golden/system_step4/vectors/`, ag1 kökte, ag2 `ag2/`'de)

| Dosya | Biçim |
|---|---|
| `komutlar.txt` | ilk satır sayı; sonra her satır `op faz katman b x y z a1 a2 a3` |
| `maksreg.txt` | ilk satır sayı; sonra `1 grup M l` (grubun yerel maksimumu ve LMS kaydırması), `2 0 G 0` (ÖLÇEK), `3 grup Δ 0` (KOPYA/WU) |
| `ag_yapilandirma.txt` | ilk satır `L B m_u s_a0 N`; sonra katman başına `cin cout h w s p relu s_w` |
| `pe_izi.txt` | her PE komutunda PE'nin çevrim çevrim girişleri, çıkışları ve grubu |
| `veriyolu_duzen.txt`, `veriyolu_bellek.txt` | bellek düzeni (taban adresleri) ve her baytın başlangıç/beklenen değeri |

## Nasıl test edilir

Vivado Tcl Console (açık proje varsa kapatıp; repo boşluk ve Türkçe karakter içermeyen bir yolda olmalı):
`source C:/<repo yolu>/rtl/system_step4/run_sim.tcl`. Betik kendi klasöründe geçici bir
proje (`vivado_sim/`) kurar, her testi kendi simülasyon kümesinde (`sim_tb_fsm` …) koşar, sonda `OZET` yazar; ilk satırı `BOLUCU: gercek IP (...)` ya da davranışsal model kullanıldıysa onu söyler. Bir test derlenemez ya
da çalıştırılamazsa betik durmaz, `CALISTIRILAMADI` ve log'lardaki `ERROR` satırlarını yazıp sıradakine geçer. Yalnız bazı testler için:
`set sadece {tb_sistem}` sonra `source ...`.

| Testbench | Neyi sınar | Beklenen |
|---|---|---|
| `tb_fsm` | FSM + Max Regs, sahte bloklarla; 3 tur (ag1, ag2, ag1), 4633 komut, 1564 Max Regs olayı | 6.206/6.206 |
| `tb_sru_buyuk` | 64 gruplu SRU tamponu (D63) | 8.508/8.508 |
| `tb_pe_blok` | PE sarmalayıcısı (Egemen'in modüllerine karşı) + Psum FIFO (kuyruk modeline karşı) | 380.490/380.490 |
| `tb_pe_birlesik` | tek PE (`pe_birlesik`, 9 MAC) eski sarmalayıcıya karşı (D69) | 80.357/80.357 |
| `tb_veriyolu` | komut yürütücü + PE motoru + SRU + GMS FIFO + function engine + bellek; ag1 ve ag2 | 71.048/71.048 |
| `tb_sistem` | tam sistem: komutları FSM üretir, 3 tur (ag1, ag2, ag1), aralarında reset yok | 21.415/21.415 |

29.11: altısı XSIM'de (davranışsal bölücü) ve Ego'nun Vivado 2026.1 koşusunda (gerçek `div_gen` IP'si) geçti. 03.11'de de Ömer'in
Vivado koşularında gerçek IP'yle geçmişti (o gün `tb_pe_birlesik` henüz yoktu).

## Doğrulama özeti (02–03.11)

| Test | Ne kontrol ediliyor | Bilinçli hata (mutasyon) |
|---|---|---|
| `tb_fsm` (02.11) | FSM'in her komutu ve Max Regs olayları golden'a karşı | RTL'de 23/23, golden'da 16/16 yakalandı |
| `tb_sru_buyuk` (Paket 1) | 6 case (64, 60, 56, 17, 1 grup ve karışık boylu 64 grup): her grubun LMS/GMS çıkışı, sayısı, sırası, G, `layer_done`, fazla çıkış yok. Eski 16 gruplu SRU aynı testte 1241 hata verir | MAX_GROUPS 60, 5 bitlik sayaçlar yakalandı |
| `tb_pe_blok` (Paket 1) | sarmalayıcı adım adım (400 bölüm, 8 modun hepsi, mod değişimleri, WG `rst`); FIFO 60.000 çevrim (dolu 5567 çevrim, boş, doluyken yazma, boşken okuma) | 9/9 |
| `tb_veriyolu` (Paket 2) | PE izi (mod, T, 9 ağırlık, her çevrimde 13 giriş, geçerli çıkışlar, SRU'ya giden grup), SRU olayları (l, B, G, grup sayısı, Δ), bellek (her bayt beklenen değerde, çıkış baytları tam bir kez; bölgeler arasındaki 16 baytlık boşluklar desenle dolu, taşan okuma/yazma yakalanır), hata bayrakları; ag1 1186 komut / 944 PE geçişi, ag2 2261 / 1908 | 32'den 30'u; kalan 2'si davranışı değiştirmiyor |
| `tb_sistem` (Paket 3) | FSM'in her komutu (10 alan, s_a'lar dahil), ÖLÇEK'te G ve grup sayısı, el sıkışma, son bellek, durum; ag1 1186 komut / 25.434 çevrim, ag2 2261 / 48.828 | 6/6 |

Ayrıca: Egemen'in altı SRU testi ve `tb_sru_gradyan` 64 gruplu kopyada aynen geçti; Egemen'in PE testbench'leri sarmalayıcıdan
geçirilince FP s1 38/38, BP s1 34/34, FP s2 24/24, BP s2 32/32, WG s1 5/5, WG s2 5/5 (çıkış kaymaları değişmedi: FP s1, BP s1 ve FP s2'de
2, BP s2'de 1; D16). Yosys yapısal sentezinde yeni RTL'de latch yok; Egemen'in `stochastic_round.v`'sindeki latch uyarısı duruyor (D68).

## Kapsam dışı
16×16 dizi, çok bankalı tamponlar ve komut boru hattı Adım 5'te (`system_array/`). Sistem golden'ındaki CLU, Egemen'in CLU'suyla 1940
vektörde birebir aynı (D60).

## Geçmiş
- 02.11: FSM ve Max Regs (Icarus ve Vivado'da PASS). O gün SRU'da ±127 doyma ve CLU'da stokastik yuvarlama denendi; 03.11'de ikisi
  de geri alındı (D59, D60).
- 03.11: Paket 1 (64 gruplu SRU, PE sarmalayıcısı, Psum FIFO), Paket 2 (komut yürütücü, PE motoru, bellek, `tb_veriyolu`), Paket 3
  (`sistem_ust`, `tb_sistem`); hepsi Vivado'da gerçek IP'yle PASS. Aynı akşam tek PE (D69) sarmalayıcının yerini aldı.
- Vivado notları: ilk koşularda `tb_pe_blok` ve `tb_veriyolu` `USF-XSim-62` verdi; testler ayrı simülasyon kümelerine alınınca geçti.
  Uzun oturumda "Spawn failed" görülürse Vivado'yu yeniden açıp `set sadece {...}` ile kalan testleri koşmak yeter.
- Eski not metni (02–03.11, paket paket güncellemeler): `once-rtl-belge` etiketindeki `rtl/system_step4/README.md`.
