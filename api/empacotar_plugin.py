#!/usr/bin/env python3
"""Empacota a pasta premiere-plugin num arquivo .ccx (instalável com duplo clique no Creative Cloud).

Uso: python api/empacotar_plugin.py [SAIDA.ccx]
"""
import json
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PLUGIN = RAIZ / "premiere-plugin"


def empacotar(saida=None):
    manifesto = json.loads((PLUGIN / "manifest.json").read_text(encoding="utf-8"))
    saida = Path(saida) if saida else RAIZ / f"MoneyMidia-{manifesto['version']}.ccx"
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        for arq in sorted(PLUGIN.rglob("*")):
            if arq.is_file():
                z.write(arq, arq.relative_to(PLUGIN).as_posix())  # barras "/" dentro do zip
    return saida


if __name__ == "__main__":
    print(empacotar(sys.argv[1] if len(sys.argv) > 1 else None))
