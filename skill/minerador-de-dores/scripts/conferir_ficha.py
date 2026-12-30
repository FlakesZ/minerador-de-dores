"""Confere a ficha contra os comentários: contas, IDs e trechos citados.

Uso: python conferir_ficha.py PASTA_DOS_COMENTARIOS FICHA.md
Sai com código 0 se tudo bate e 1 se achou problema.
"""
import re
import sys
from collections import Counter
from pathlib import Path
from comum import ler_comentarios, ler_origens, normalizar

CATEGORIAS = ("Desejos", "Dores", "Objeções")
ID = re.compile(r"\bC\d{3,}\b")


def ler_temas(ficha):
    """Lê as tabelas 'tema | n | IDs | trechos' das três categorias."""
    temas = []
    for categoria in CATEGORIAS:
        achado = re.search(rf"^## {categoria}\s*\n(.*?)(?=^## |\Z)", ficha, re.M | re.S)
        if not achado:
            continue
        for linha in achado.group(1).splitlines():
            colunas = [c.strip() for c in linha.strip().strip("|").split("|")]
            if len(colunas) < 4 or not colunas[1].isdigit():
                continue
            temas.append({
                "categoria": categoria, "tema": colunas[0], "n": int(colunas[1]),
                "ids": ID.findall(colunas[2]), "trechos": colunas[3],
            })
    return temas


def ler_totais(ficha):
    achado = re.search(r"lidos:\s*(\d+).*?úteis:\s*(\d+).*?descartados:\s*(\d+)", ficha)
    return tuple(map(int, achado.groups())) if achado else None


def conferir(comentarios, ficha):
    erros = []
    temas, totais = ler_temas(ficha), ler_totais(ficha)
    if not temas:
        return ["nenhuma tabela no formato 'tema | n | IDs | trechos'"]
    if not totais:
        return ["faltam os totais 'lidos: n · úteis: u · descartados: d'"]
    lidos, uteis, descartados = totais
    linha = re.search(r"^Descartados:(.*)$", ficha, re.M)
    fora = set(ID.findall(linha.group(1))) if linha else set()

    if lidos != len(comentarios):
        erros.append(f"a ficha diz {lidos} lidos; a pasta tem {len(comentarios)}")
    if lidos != uteis + descartados:
        erros.append(f"lidos ({lidos}) não é úteis + descartados ({uteis + descartados})")
    if len(fora) != descartados:
        erros.append(f"{descartados} descartados, mas {len(fora)} IDs listados")

    vezes = Counter()
    for t in temas:
        nome = f"{t['categoria']} / {t['tema']}"
        if t["n"] != len(t["ids"]):
            erros.append(f"{nome}: n = {t['n']}, mas há {len(t['ids'])} IDs")
        if len(set(t["ids"])) != len(t["ids"]):
            erros.append(f"{nome}: ID repetido no mesmo tema")
        vezes.update(set(t["ids"]))
        textos = [normalizar(comentarios.get(i, "")) for i in t["ids"]]
        for trecho in re.findall(r"[\"“]([^\"”]+)[\"”](?!\s*\(paráfrase\))", t["trechos"]):
            if len(trecho.split()) > 15:
                erros.append(f"{nome}: trecho com mais de 15 palavras")
            if not any(normalizar(trecho) in texto for texto in textos):
                erros.append(f"{nome}: trecho não está nos IDs citados: \"{trecho}\"")

    for i in sorted((set(vezes) | fora) - set(comentarios)):
        erros.append(f"{i} não existe na pasta")
    for i in sorted(set(vezes) & fora):
        erros.append(f"{i} está classificado e descartado ao mesmo tempo")
    for i in sorted(set(comentarios) - set(vezes) - fora):
        erros.append(f"{i} ficou sem classificação")
    for i, n in sorted(vezes.items()):
        if n > 2:
            erros.append(f"{i} aparece em {n} temas (o máximo é 2)")
    if len(vezes) != uteis:
        erros.append(f"a ficha diz {uteis} úteis; os temas cobrem {len(vezes)}")
    return erros


def avisar_fonte_unica(origens, ficha, minimo=5, fatia=0.8):
    """Aponta tema com muitos comentários e quase todos do mesmo arquivo (vídeo)."""
    if len(set(origens.values())) < 2:
        return []
    avisos = []
    for t in ler_temas(ficha):
        fontes = Counter(origens[i] for i in t["ids"] if i in origens)
        total = sum(fontes.values())
        if total < minimo:
            continue
        arquivo, n = fontes.most_common(1)[0]
        if n / total >= fatia:
            avisos.append(f"{t['categoria']} / {t['tema']}: {n} de {total} vêm só de {arquivo}")
    return avisos


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    texto_ficha = Path(sys.argv[2]).read_text(encoding="utf-8-sig")
    problemas = conferir(ler_comentarios(sys.argv[1]), texto_ficha)
    for a in avisar_fonte_unica(ler_origens(sys.argv[1]), texto_ficha):
        print("AVISO:", a)
    for p in problemas:
        print("ERRO:", p)
    print("Ficha com problema." if problemas else "Ficha confere: contas, IDs e trechos batem.")
    sys.exit(1 if problemas else 0)
