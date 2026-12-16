# VC709'a sığdırma (GMS daraltma + Psum FIFO → BRAM) Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Toplam LUT'u 445.693'ten (%102,9) %85'in (368.220) altına indirmek; aritmetik ve sistem davranışı bit-exact aynı.

**Architecture:** (1) GMS'in 16 × 16 yuvarlayıcısı 8 bit girişli `sr8_round` olur (davranış aynı). (2) 256 PE'nin Psum FIFO'su,
tek işaretçi setli, satır başına bir BRAM bellekli `psum_bellek` olur; baş kayıt saatli okunur (FWFT, okuma adresi = bir sonraki
baş) ve "baş geçersizken kullanıldı" yapışkan bayrağı `ps_tasma`'ya VEYA'lanır.

**Tech Stack:** Verilog-2001 / SystemVerilog testbench, Vivado 2026.1 XSIM (batch: xvlog → xelab → xsim, `-d SIM_DAVRANISSAL`),
Vivado batch sentez (`rtl/system_array/sentez.tcl`).

**Spec:** [`docs/plans/2026-12-17-lut-sigdirma-tasarim.md`](2026-12-17-lut-sigdirma-tasarim.md) (onay: Ego, 17.12)

## Global Constraints

- Dal: `d109-final-model`. Commit'lerde Co-Authored-By satırı yok. Push yok (Ego'ya sorulur).
- `rtl/system_step4/psum_fifo.v` değişmez (Adım 4 onu kullanıyor).
- Golden ve test vektörleri değişmez; bütün mevcut testlerin beklenen sayıları değişmez (`tb_pe_dizi` hariç: uyaranı değişir, yeni sayı kaydedilir).
- DEVIATIONS: yeni maddeler D110 (GMS daraltma) ve D111 (Psum FIFO → BRAM); eski maddeler silinmez, sıradaki boş numara D112 olur.
- Sentez raporları repo'ya girmeden önce anonimleştirilir (`Host` → `<host>`, yerel yol → `<repo>`); repo public.
- Sentez ayarı 17.12 ile aynı: `set hizli 0; set duzlestir none; set guc 0`.
- Karar kapısı: Task 3'te toplam LUT > %85 ise dur, Ego'ya sor.

## Review Focus

1. VGG ölçeğinde yazmadan hemen sonra baş kaydın kullanılması (spike yalnız 6 test ağını gösterdi) → koruma bayrağı ihlali `ps_tasma`'da raporlamalı. Test: Task 2 Step 2 (eski uyaranla `tb_pe_dizi` bayrağı yakalar).
2. Akış ortasında `ps_temizle` (işaretçiler, bayraklar ve geçerlilik birlikte sıfırlanmalı) → `tb_pe_dizi`'nin rastgele temizlemesi bunu sınar (Task 2 Step 4).
3. BRAM çıkarımı sessizce başarısız olur (bellek LUTRAM/FF'e eşlenir) → Task 3 Step 3'te RAMB36 ≈ 464 ve dizi parçasında LUTRAM ≈ 0 kontrolü.
4. `sr8_round`'ta −128 girişi ve bp ≥ 9 kaydırmaları → eşdeğerlik testi bütün 256 girişi ve 32 bp'yi kapsar (Task 1 Step 1).
5. FIFO doluyken yazma / boşken okuma bayrakları (`tasma`, `eksik`) eski anlamını korur → `tb_pe_dizi` ve sistem testlerinde bayraklar 0 (Task 2 Step 4–5).

---

### Task 1: GMS daraltma (`sr8_round`, D110)

**Files:**
- Create: `rtl/blocks/sru/sr8_round.v`
- Create: `rtl/blocks/sru/tb_sr8_esdeger.sv`
- Modify: `rtl/blocks/sru/gms_group16.v` (16 `stochastic_round` → `sr8_round`)
- Modify: `rtl/blocks/sru/run_sim.tcl` (test listesi + beklenen satır)

**Interfaces:**
- Produces: `module sr8_round #(parameter ALT_NITI = 0) (input signed [7:0] v, input [4:0] bp, output signed [7:0] q_out, output tasma)`
  — davranışı `stochastic_round #(.ALT_NITI(A))` ile `q32 = {{24{v[7]}}, v}`, `rtn = 0` iken bit bit aynı.
- `gms_group16`'nın portları ve `ALT_NITI` parametresi değişmez.

- [ ] **Step 1: Eşdeğerlik testini yaz** — `tb_sr8_esdeger.sv`: `stochastic_round` ile `sr8_round`'u ALT_NITI 0 ve 1 için yan yana
  koyar; v = 0..255 (işaretli 8 bit), bp = 0..31, her durumda `q_out` ve `tasma` `!==` ile karşılaştırılır. Son satır:
  `SONUC tb_sr8_esdeger: PASS 16384/16384` ya da `FAIL <hata> hata / 16384`. (Spike'taki `tb_esdeger.sv` temel alınır,
  scratchpad `gms_olcum/`.)
- [ ] **Step 2: Koş, başarısız olduğunu gör** — xvlog `tb_sr8_esdeger.sv` + `stochastic_round.v`.
  Expected: elaborasyon hatası `Module <sr8_round> not found`.
- [ ] **Step 3: `sr8_round.v`'yi yaz** — spike'taki modül (scratchpad `gms_olcum/gms_dar.v` içindeki `sr8_round`); başlığa D110
  açıklaması. Sonra `gms_group16.v`'de `stochastic_round #(.ALT_NITI(ALT_NITI)) ... .q32(lin_ext[i]) ... .rtn(1'b0)` →
  `sr8_round #(.ALT_NITI(ALT_NITI)) ... .v(lin[i])`; kullanılmayan `lin_ext` kalkar.
- [ ] **Step 4: Eşdeğerlik testi** — Expected: `SONUC tb_sr8_esdeger: PASS 16384/16384`.
- [ ] **Step 5: Etki alanındaki bütün testler (XSIM, arka planda)** — `rtl/blocks/sru` 9 test (yenisi dahil), `rtl/system_step4` 6 test,
  `rtl/system_array` 6 test (dosya listeleri her klasörün `run_sim.tcl`'inden). Expected: beklenen sayılar değişmeden PASS
  (`tb_sround_official` 2297/2297, `tb_sru_katman` 52/52, `tb_sistem` 21415/21415, `tb_on_getirme` 25054785/25054785,
  `tb_sistem_dizi` 65142/65142 …).
- [ ] **Step 6: `run_sim.tcl`** — `testler` listesine `tb_sr8_esdeger`, başlıktaki "Testler" ve "Beklenen" bloklarına satırı ekle.
- [ ] **Step 7: Commit** — `git add rtl/blocks/sru/{sr8_round.v,tb_sr8_esdeger.sv,gms_group16.v,run_sim.tcl}`,
  mesaj `D110: GMS yuvarlayıcısı 8 bit girişli (sr8_round), davranış aynı`.

### Task 2: Psum FIFO → BRAM (`psum_bellek`, D111)

**Files:**
- Create: `rtl/system_array/psum_bellek.v`
- Modify: `rtl/system_array/pe_dizi.v` (PE başına `psum_fifo` → tek `psum_bellek`)
- Modify: `rtl/system_array/tb_pe_dizi.sv` (uyaran kuralı)
- Modify: `rtl/system_array/run_sim.tcl` (dosya listesi: `system_step4/psum_fifo` → `system_array/psum_bellek`; `tb_pe_dizi` beklenen sayısı)
- Modify: `rtl/system_array/sentez.tcl` (dizi parçası `read_verilog` listesi aynı değişiklik)

**Interfaces:**
- Produces: `module psum_bellek #(parameter R = 16, C = 16, DERINLIK = 64, AW = 6) (input clk, rst, yaz, oku, sec,
  input [R*C*128-1:0] yaz_flat, output [R*C*128-1:0] bas_flat, output bos, dolu, output reg tasma, eksik, gecersiz)`
  - `rst` = `ps_temizle` (eşzamanlı); `yaz`/`oku`/`bos`/`dolu`/`tasma`/`eksik` bugünkü `psum_fifo`'yla aynı anlam (tek işaretçi seti).
  - Bellek: satır başına `(* ram_style = "block" *) reg [C*128-1:0] mem [0:DERINLIK-1]`; okuma saatli, adres = `oku_ptr + gercek_oku`.
  - `gecersiz` (yapışkan, `rst` ile temizlenir): önceki kenarda `gercek_yaz && oku_adr == yaz_ptr` olduysa ve bu çevrimde
    `(oku || sec) && !bos` ise 1.
- `pe_dizi` portları değişmez; `ps_tasma = tasma | gecersiz`, `ps_eksik = eksik`, `ps_bos = bos`, `ps_bas_flat = bas_flat`;
  `b_gec` ve `a_ps` aynı ifadeler, `bas` = `bas_flat[128*I +: 128]`, `bos` = ortak `bos`.

- [ ] **Step 1: `psum_bellek.v`'yi yaz, `pe_dizi.v`'yi bağla** — başlıkta D111, FWFT/çarpışma açıklaması ve bayrağın koşulu.
- [ ] **Step 2: Eski uyaranla `tb_pe_dizi` (koruma testi)** — Expected: `SONUC tb_pe_dizi: FAIL ...` ve testbench'in bayrak
  kontrolü `ps_tasma`'yı 1 bulur (bayrak ihlali yakalıyor). Çıktı satırını kaydet.
- [ ] **Step 3: `tb_pe_dizi.sv` uyaran kuralı** — önceki kenarda `ps_yaz && (doluluk - ps_oku == 0)` olduysa bu çevrim
  `ps_oku = 0; ps_sec = 0` (yazılan kayıt en erken 2 çevrim sonra okunur/seçilir). Referans kuyruğu değişmez; başlık yorumuna
  kural ve D111 eklenir.
- [ ] **Step 4: `tb_pe_dizi`** — Expected: `SONUC tb_pe_dizi: PASS n/n` (n değişebilir; yeni n `run_sim.tcl`'e yazılır).
  Aynı uyaranla eski `psum_fifo` da PASS vermeli (kural yalnız kısıtlar) — bir kez `psum_fifo.v` ile koşup doğrula.
- [ ] **Step 5: system_array'in diğer 5 testi** — Expected: `tb_grup_kurucu` 664/664, `tb_on_getirme` 25054785/25054785,
  `tb_dizi_motoru` 57957/57957, `tb_fsm_dizi` 80832/80832, `tb_sistem_dizi` 65142/65142 (419000 çevrim).
- [ ] **Step 6: `run_sim.tcl` ve `sentez.tcl` dosya listeleri** — `system_step4/psum_fifo` yerine `system_array/psum_bellek`.
- [ ] **Step 7: Commit** — mesaj `D111: Psum FIFO BRAM'da (psum_bellek, satır başına bellek, ortak işaretçi, koruma bayrağı)`.

### Task 3: Sentez ve karar kapısı

**Files:**
- Modify: `rtl/system_array/sentez_cikti/{kaynak,kaynak_hiyerarsi,zamanlama}_{dizi,sistem}_sentez.txt` (yeniden üretilir)

- [ ] **Step 1: Eski raporları yedekle** — `sentez_cikti/`'de dizi raporları ve `dizi_sentez.dcp` → `d110once_` önekli kopya;
  sistem raporları → `d110once_` (git dışı).
- [ ] **Step 2: İki parçayı sentezle (arka planda, RAM ve aşama bekçisiyle)** — `set asama dizi` sonra `set asama sistem`;
  Global Constraints'teki ayarla. Expected: iki log'da `SENTEZ BITTI`, `ERROR` yok.
- [ ] **Step 3: Ölç** — dizi parçası: LUTRAM ≈ 0, RAMB36 ≈ 464 (satır başına 29); sistem parçası: 16 GMS grubu ≈ 1.044 + bağlam.
  Toplam LUT = dizi + sistem; toplam BRAM = dizi + sistem.
- [ ] **Step 4: Karar kapısı** — toplam LUT ≤ 368.220 ise devam; değilse dur ve Ego'ya sayılarla sor (aday: LMS zaman paylaşımı).
- [ ] **Step 5: Anonimleştir ve kontrol et** — `Host`/yerel yol değişimi; `grep` ile bilgisayar adı ve yol 0.

### Task 4: Belgeler ve commit

**Files:**
- Modify: `DEVIATIONS.md` (D110, D111 maddeleri Adım 6 sonuna; D dizini satırları; D74 ve D12/D17 satırlarına "fiziksel yer D111";
  "Güncel durum" Sentez satırı; sıradaki boş numara D112)
- Modify: `RESULTS.md` (Table I satırları: LUT, LUTRAM, FF, BRAM), `README.md` (Sentez paragrafı, zayıflık 1),
  `rtl/system_array/sentez_cikti/README.md`, `rtl/system_array/README.md` (dosya listesi, `tb_pe_dizi` notu)
- Modify (repo dışı): memory `lut-sigdirma.md`

- [ ] **Step 1: D110 ve D111** — Kayıt kurallarına göre: Özet satırı, Ne, Shao ne diyor (Fig. 2: FIFO PE içinde; D111 fiziksel
  yerden sapma), Kanıt (`[Ölçüldü]` spike'lar ve Task 3 sayıları), Durum. Danışman notu: Claude önerisi.
- [ ] **Step 2: Table I ve README'ler** — ölçülen sayılarla; D109 ve D110/111 öncesi sayılar parantezde.
- [ ] **Step 3: Commit** — mesaj `D110/D111 sentezi: LUT <toplam> (%<oran>), BRAM <tile>; belgeler`.
- [ ] **Step 4: Ego'ya rapor** — Vivado'da `rtl/system_array/run_sim.tcl` ve `rtl/blocks/sru/run_sim.tcl` (gerçek bölücü IP'siyle)
  koşulması; push sorusu; place & route'un sıradaki adım olup olmadığı.
