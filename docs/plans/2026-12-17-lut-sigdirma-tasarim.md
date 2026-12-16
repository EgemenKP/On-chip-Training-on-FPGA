# VC709'a sığdırma: GMS daraltma + Psum FIFO → BRAM (tasarım, 17.12.2026)

> **Durum:** Onaylandı (Ego, 17.12) ve uygulandı: D110 (`c9bbbf9`), D111 (`02cfc1d`). Ölçülen toplam LUT 342.385 (%79,0),
> BRAM 1.280 (%87,1); ayrıntı DEVIATIONS D110/D111. Plan: `2026-12-17-lut-sigdirma-plan.md`.
> **Hazırlayan:** Claude (öneri, ölçüm betikleri, tahminler). Ölçümler bu belgedeki spike'lardan; LUT/BRAM tahminleri
> `[Çıkarım]`. Danışmana: iki küçültme de Claude önerisi, Shao'dan gelmiyor.

## Amaç ve neden

D109 sonrası sentez (17.12): toplam **445.693 LUT (%102,9)**. Place & route için hedef ~%85 = 368.220 LUT → en az
**~77,5k** düşmek. Amaç Table I/II'nin gerçek (yerleştirme sonrası) zamanlama ve güç sayılarını alabilmek.

- **Hedefler:** LUT ≤ %85; aritmetik bit-exact aynı (D109'un %84,99'u etkilenmez); bütün testler PASS.
- **Hedef dışı:** WNS −11,85 ns (CLU → bölücü yolu) ayrı iş; place & route'un kendisi; güç; D74'ün FIFO derinliği
  (BRAM 512 derinliği bedava sunuyor ama 64 korunur, not olarak kalır).
- **Anti-hedef:** aritmetiği değiştirmek; blok ve Adım 4 testlerinin davranışını değiştirmek.

## Yaklaşımlar (seçilen: 1)

1. **GMS daraltma + Psum FIFO → BRAM, satır başına bellek, ortak işaretçi (seçildi, 17.12).** ~−97k LUT tahmini, BRAM
   %56 → ~%88. Aritmetik ve sistem zamanlaması aynı (spike'larla gösterildi).
2. GMS daraltma + LMS zaman paylaşımı (16 → 8): ~−100k, BRAM'a dokunmaz; GOPS düşer, motor denetimi yeniden yazılır. Seçilmedi.
3. FIFO'yu PE başına ayrı BRAM: 512 RAMB36 (%91), yapı aynı. Satır başına bellekten ~50 RAMB36 pahalı. Seçilmedi.
   Yönlendirmeli (bypass) BRAM FIFO: spike gereksiz gösterdi (~16k LUT + 32k FF geri getirirdi).

## Ölçümler (spike, scratchpad; repo'da yok)

- **GMS daraltma `[Ölçüldü]`:** 8 bit girişli yuvarlayıcı (`sr8_round`), `stochastic_round` (rtn = 0) ile bütün girdi uzayında
  aynı: 256 giriş × 32 bp × ALT_NITI 0/1 = 16.384/16.384; ayarlar bilerek karıştırılınca 448 fark yakalanıyor. Tek başına
  sentez (flatten none): `gms_group16` 4.388 → 1.044 LUT (şerit 274 → 65); 16 grup ≈ **−53,5k**.
- **FIFO BRAM zamanlaması `[Ölçüldü]`:** Psum FIFO'nun BRAM davranışlı modeli (baş kayıt 1 çevrim gecikmeli, aynı kenarda
  yazılan adres okunursa X) ile `tb_dizi_motoru` 57957/57957, `tb_sistem_dizi` 65142/65142, `tb_fsm_dizi` 80832/80832
  PASS, X kullanımı 0. Yani motorun gerçek zamanlamasında (BP s2 boşaltması dahil) yazılan kayıt en erken 2 çevrim sonra
  kullanılıyor. `tb_pe_dizi` FAIL: kendi rastgele uyaranı yazdığını hemen okuyor (saatsiz okuma sözleşmesini sınıyor).
  Sınır: 6 test ağı (en çok 48 kanal, batch 4); VGG ölçeği simüle edilmedi.

## Tasarım

**1) GMS daraltma (D110):**
- Yeni `rtl/blocks/sru/sr8_round.v` (spike'taki modül; `ALT_NITI` parametresi). `gms_group16` bütün kullanıcılarında onu
  kullanır (girişi her yerde LMS'in 8 bitlik çıkışı; davranış aynı olduğu için blok testleri değişmeden geçmeli).
- Eşdeğerlik testi `tb_sr8_esdeger.sv` `rtl/blocks/sru/run_sim.tcl`'e eklenir (16.384 durum).
- Golden değişmez (davranış aynı).

**2) Psum FIFO → BRAM (D111):**
- Yeni `rtl/system_array/psum_bellek.v`: bütün dizinin Psum FIFO'su; tek işaretçi seti (yaz/oku/doluluk), **satır başına bir
  bellek** (16 PE × 128 bit = 2.048 bit genişlik, 64 derinlik; `(* ram_style = "block" *)`), saatli okuma, okuma adresi =
  bir sonraki baş (FWFT). Dışarıya `pe_dizi`'nin bugünkü portları aynı kalır (`ps_bas_flat`, `ps_tasma`, `ps_eksik`, `ps_bos`).
- **Koruma:** "baş kayıt geçersizken kullanıldı" (yazmadan sonraki ilk çevrimde `ps_oku`/`ps_sec`) yapışkan bayrağı,
  `ps_tasma`'ya VEYA'lanır `[Claude'un kararı]` → mevcut testler (bayraklar 0 kalmalı) ihlali kendiliğinden yakalar.
- `pe_dizi.v`: PE başına `psum_fifo` örnekleri kalkar, `psum_bellek` gelir. `rtl/system_step4/psum_fifo.v` değişmez (Adım 4).
- `tb_pe_dizi.sv`: uyaran "yazılan kayıt en erken 2 çevrim sonra okunur/seçilir" kuralına uyar; referans kuyruğu aynı kalır.
- `sentez.tcl` dizi parçasının dosya listesi güncellenir.
- Beklenen `[Çıkarım]`: dizi parçası LUT 148.214 → ~104k (LUTRAM 44.032 → ~0), BRAM 0 → ~464 RAMB36
  (satır başına ⌈2.048/72⌉ = 29); toplam BRAM 824 → ~1.288 tile (%87,6).

## Doğrulama ve sentez

- XSIM: system_array 6/6, blocks/sru 8/8 + yeni eşdeğerlik testi, system_step4 6/6; beklenen sayılar değişmez.
- Sentez: iki parça da (dizi + sistem, 07.11/17.12 ayarıyla). Beklenen toplam ~348k LUT (~%80) `[Çıkarım]`; tahminlerim D109'da
  3–6 kat şaşmıştı, karar ölçülen sayıyla verilir.
- **Karar kapısı:** toplam > %85 çıkarsa durulur, sıradaki adım Ego'ya sorulur (aday: LMS zaman paylaşımı).

## Riskler

- BRAM %87–88: yerleştirme ve kablolama zorlaşabilir `[Çıkarım]`; place & route'ta görülür.
- 2.048 bit genişlikli bellek çıkarımı (inference) uzun sürebilir ya da beklenmedik eşlenebilir; sentez raporunda RAMB36
  sayısı kontrol edilir.
- FIFO zamanlama güvencesi 6 test ağına dayanıyor; koruma bayrağı daha büyük ağlarda ihlali raporlar ama düzeltmez.

## Uygulayıcıya kalan

Modül içi kodlama, bayrağın tam koşulu, testbench uyaranının kısıtlanma biçimi. Süre tahmini ~1–1,5 gün (simülasyon ve iki
sentez dahil).
