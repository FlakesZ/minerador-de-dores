"""Leitura da pasta de comentários, usada pelos outros scripts."""
import re
from pathlib import Path

CABECALHO = re.compile(r"^(video|visto_em|real|origem|apagar_ate)\s*:", re.I)


def ler_linhas(pasta):
    """Devolve [(nome do arquivo, texto), ...], na ordem dos arquivos e das linhas."""
    pasta = Path(pasta)
    linhas = []
    for arq in sorted(pasta.glob("*.txt")):
        if arq.name.upper() == "LEIAME.TXT":
            continue
        no_topo = True
        for linha in arq.read_text(encoding="utf-8-sig").splitlines():
            linha = linha.strip()
            if not linha:
                continue
            if no_topo and CABECALHO.match(linha):
                continue
            no_topo = False
            linhas.append((arq.stem, linha))
    if not linhas:
        raise SystemExit(f"Nenhum comentário .txt em {pasta}")
    return linhas


def ler_comentarios(pasta):
    """Devolve {'C001': texto, ...}."""
    return {f"C{i:03d}": texto for i, (_, texto) in enumerate(ler_linhas(pasta), 1)}


def ler_origens(pasta):
    """Devolve {'C001': arquivo de onde veio, ...}. O coletor grava um arquivo por vídeo."""
    return {f"C{i:03d}": arq for i, (arq, _) in enumerate(ler_linhas(pasta), 1)}


def normalizar(texto):
    texto = texto.lower().replace("’", "'")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", texto)).strip()
