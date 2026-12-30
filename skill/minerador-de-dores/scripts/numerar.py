"""Mostra os comentários com o ID que a ficha deve citar.

Uso: python numerar.py PASTA
"""
import sys
from comum import ler_comentarios

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for cid, texto in ler_comentarios(sys.argv[1]).items():
        print(f"{cid}\t{texto}")
