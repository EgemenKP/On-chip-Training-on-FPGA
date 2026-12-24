"""Golden klasörlerini import yoluna ekler; her modülün tek kopyası kendi klasöründedir.

Bir betikten kullanımı (blocks/<blok>/ içinden parents[2], system_*/ içinden parents[1]):
    import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); import _yol
"""
import pathlib
import sys

if not __debug__:
    raise SystemExit("golden modelleri assert ile kendini denetler; python -O ile çalıştırılamaz")

_KOK = pathlib.Path(__file__).resolve().parent
for _klasor in ("blocks/pe", "blocks/sru", "blocks/clu", "blocks/fe", "blocks/clu_round", "system_step4", "system_array"):
    _yol = str(_KOK / _klasor)
    if _yol not in sys.path:
        sys.path.append(_yol)
