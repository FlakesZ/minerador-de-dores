"""Compara nichos: os temas mais citados de cada ficha, em % dos comentários úteis.

Uso: python comparar_fichas.py FICHA1.md FICHA2.md [...]
"""
import sys
from pathlib import Path
from conferir_ficha import CATEGORIAS, ler_temas, ler_totais


def resumir(ficha):
    totais, temas = ler_totais(ficha), ler_temas(ficha)
    if not totais or not temas or not totais[1]:
        raise SystemExit("Ficha fora do formato; rode conferir_ficha.py nela antes.")
    uteis, celulas = totais[1], []
    for categoria in CATEGORIAS:
        da_vez = [t for t in temas if t["categoria"] == categoria]
        maior = max(da_vez, key=lambda t: t["n"], default=None)
        celulas.append(f"{maior['tema']} ({maior['n']}; {100 * maior['n'] / uteis:.0f}%)"
                       if maior else "sem tema")
    return uteis, celulas


def tabela(fichas):
    linhas = ["| Ficha | Úteis | Desejo nº 1 | Dor nº 1 | Objeção nº 1 |", "|---|---|---|---|---|"]
    for nome, texto in fichas:
        uteis, celulas = resumir(texto)
        aviso = " (amostra pequena)" if uteis < 100 else ""
        linhas.append(f"| {nome} | {uteis}{aviso} | " + " | ".join(celulas) + " |")
    linhas += ["", "As porcentagens descrevem cada amostra. Não medem tamanho de mercado nem venda."]
    return "\n".join(linhas)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(tabela([(Path(a).stem if Path(a).stem != "ficha" else Path(a).resolve().parent.name,
                   Path(a).read_text(encoding="utf-8-sig")) for a in sys.argv[1:]]))
