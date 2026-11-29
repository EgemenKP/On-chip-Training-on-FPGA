"""Kardeş golden klasörlerini import yoluna ekler (her modülün tek kopyası kendi bloğunun klasöründe durur).
Kullanım (golden/<klasör>/ içindeki bir betikte; golden/blocks/<blok>/ içinde ".." yerine "..", ".."):
    import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import _yol
Bundan sonra `import pe_golden`, `import sru_golden`, `import fe_golden`, `import clu_yuvarlama`, `import sistem_golden`, `import dizi_golden`
hangi klasörden çalıştırılırsa çalıştırılsın bulunur."""
import os
import sys

_KOK = os.path.dirname(os.path.abspath(__file__))
for _blok in ("blocks/pe", "blocks/sru", "blocks/fe", "blocks/clu_round", "system_step4", "system_array"):
    _yol = os.path.join(_KOK, _blok)
    if _yol not in sys.path:
        sys.path.append(_yol)
