"""Coleta comentários públicos de um nicho pela API oficial do YouTube.

Uso:
  python coletar_youtube.py "cachorro que não fica sozinho" --videos 10 --por-video 50
  python coletar_youtube.py --guardar-chave
  python coletar_youtube.py --limpar

A chave é guardada uma vez só, com --guardar-chave, num arquivo da sua pasta de
usuário. Também valem --chave-arquivo e a variável YOUTUBE_API_KEY. Nome de
autor, foto e link de perfil não são gravados. As pastas valem 30 dias; --limpar apaga as vencidas.
"""
import argparse
import datetime as dt
import getpass
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/"
VALIDADE_DIAS = 30
ARQUIVO_CHAVE = Path.home() / ".minerador-de-dores" / "youtube.key"


class ErroAPI(Exception):
    def __init__(self, motivo, mensagem):
        super().__init__(mensagem)
        self.motivo = motivo


def chamar(recurso, parametros, chave):
    # a chave vai no cabeçalho, e não na URL, para não aparecer em log
    pedido = urllib.request.Request(API + recurso + "?" + urllib.parse.urlencode(parametros),
                                    headers={"X-Goog-Api-Key": chave})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            return json.load(resposta)
    except urllib.error.HTTPError as erro:
        try:
            corpo = json.load(erro)["error"]
            motivo = (corpo.get("errors") or [{}])[0].get("reason", str(erro.code))
            mensagem = corpo.get("message", "")
        except (ValueError, KeyError, TypeError):
            motivo, mensagem = str(erro.code), "resposta sem detalhe"
        raise ErroAPI(motivo, mensagem) from None
    except urllib.error.URLError as erro:
        raise ErroAPI("rede", str(erro.reason)) from None


def guardar_chave(destino=ARQUIVO_CHAVE, ler=getpass.getpass):
    chave = ler("Cole a chave e tecle Enter (ela não aparece na tela): ").strip()
    if not chave:
        raise SystemExit("Chave vazia. Nada foi guardado.")
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(chave, encoding="utf-8")
    try:
        destino.chmod(0o600)
    except OSError:
        pass
    return destino


def achar_chave(arquivo=None, padrao=ARQUIVO_CHAVE):
    """Ordem: arquivo indicado, variável de ambiente, arquivo guardado."""
    if arquivo:
        if not Path(arquivo).is_file():
            raise SystemExit(f"Não achei o arquivo da chave: {arquivo}")
        chave = Path(arquivo).read_text(encoding="utf-8-sig").strip()
    else:
        chave = os.environ.get("YOUTUBE_API_KEY", "").strip()
        if not chave and Path(padrao).is_file():
            chave = Path(padrao).read_text(encoding="utf-8-sig").strip()
    if not chave:
        raise SystemExit("Falta a chave. Rode uma vez: python coletar_youtube.py --guardar-chave")
    return chave


def tirar_dados_pessoais(texto):
    texto = re.sub(r"(?i:\b(meu nome é|me chamo|eu sou [oa]|aqui é [oa]))\s+[A-ZÀ-Ý][\wÀ-ÿ]+(?:\s+[A-ZÀ-Ý][\wÀ-ÿ]+)*",
                   r"\1 [nome]", texto)
    texto = re.sub(r"https?://\S+|www\.\S+", "[link]", texto)
    texto = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[e-mail]", texto)
    texto = re.sub(r"(?<!\w)@[\w.\-]+", "[perfil]", texto)
    texto = re.sub(r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}(?!\d)", "[telefone]", texto)
    return re.sub(r"\s+", " ", texto).strip()


def buscar_videos(nicho, quantos, pais, idioma, chave, api=chamar):
    dados = api("search", {"part": "snippet", "type": "video", "q": nicho,
                           "maxResults": min(quantos, 50), "regionCode": pais,
                           "relevanceLanguage": idioma}, chave)
    return [(i["id"]["videoId"], i["snippet"]["title"]) for i in dados.get("items", [])]


def buscar_comentarios(video, quantos, chave, api=chamar):
    textos, pagina = [], None
    while len(textos) < quantos:
        parametros = {"part": "snippet", "videoId": video, "order": "relevance",
                      "textFormat": "plainText", "maxResults": min(100, quantos - len(textos))}
        if pagina:
            parametros["pageToken"] = pagina
        dados = api("commentThreads", parametros, chave)
        for item in dados.get("items", []):
            texto = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
            texto = tirar_dados_pessoais(texto)
            if texto:
                textos.append(texto)
        pagina = dados.get("nextPageToken")
        if not pagina:
            break
    return textos[:quantos]


def apelido(nicho):
    simples = unicodedata.normalize("NFKD", nicho).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", simples).strip("-")[:50] or "nicho"


def coletar(nicho, videos, por_video, pais, idioma, raiz, chave, api=chamar, hoje=None):
    hoje = hoje or dt.date.today()
    base = Path(raiz) / f"{hoje.isoformat()}_{apelido(nicho)}"
    pasta, versao = base, 2
    while pasta.exists():
        pasta, versao = Path(f"{base}_v{versao}"), versao + 1

    achados, vistos, avisos = [], set(), []
    for video, titulo in buscar_videos(nicho, videos, pais, idioma, chave, api):
        try:
            textos = buscar_comentarios(video, por_video, chave, api)
        except ErroAPI as erro:
            if erro.motivo in ("commentsDisabled", "videoNotFound"):
                avisos.append(f"{video}: pulado ({erro.motivo})")
                continue
            if not achados:
                raise
            avisos.append(f"parou em {video}: {erro.motivo}")
            break
        novos = []
        for texto in textos:
            if texto.lower() not in vistos:
                vistos.add(texto.lower())
                novos.append(texto)
        if novos:
            achados.append((video, titulo, novos))
    if not achados:
        raise SystemExit("Nenhum comentário encontrado. Tente outro termo de busca.")

    pasta.mkdir(parents=True)
    vence = (hoje + dt.timedelta(days=VALIDADE_DIAS)).isoformat()
    for ordem, (video, _titulo, textos) in enumerate(achados, 1):
        topo = f"video: {video}\nvisto_em: {hoje.isoformat()}\nreal: sim\n\n"
        (pasta / f"{ordem:02d}_{video}.txt").write_text(topo + "\n".join(textos) + "\n", encoding="utf-8")
    (pasta / "LEIAME.txt").write_text(
        f"nicho: {nicho}\npais_idioma: {pais} {idioma}\norigem: YouTube Data API\napagar_ate: {vence}\n",
        encoding="utf-8")
    return pasta, achados, avisos


def limpar(raiz, hoje=None):
    """Apaga só as pastas criadas por este script (origem: YouTube Data API) já vencidas."""
    hoje, apagadas = hoje or dt.date.today(), []
    for leiame in Path(raiz).glob("*/LEIAME.txt"):
        texto = leiame.read_text(encoding="utf-8-sig")
        data = re.search(r"^apagar_ate:\s*(\d{4}-\d{2}-\d{2})\s*$", texto, re.M)
        if "origem: YouTube Data API" in texto and data and dt.date.fromisoformat(data.group(1)) <= hoje:
            shutil.rmtree(leiame.parent)
            apagadas.append(leiame.parent.name)
    return apagadas


def principal():
    p = argparse.ArgumentParser(description="Coleta comentários públicos pela API oficial do YouTube.")
    p.add_argument("nicho", nargs="?", help="o que buscar, entre aspas")
    p.add_argument("--videos", type=int, default=10, help="quantos vídeos (1 a 50)")
    p.add_argument("--por-video", type=int, default=50, help="comentários por vídeo")
    p.add_argument("--pais", default="BR")
    p.add_argument("--idioma", default="pt")
    p.add_argument("--raiz", default="entradas", help="pasta onde gravar")
    p.add_argument("--guardar-chave", action="store_true", help="guarda a chave uma vez e sai")
    p.add_argument("--chave-arquivo", help="arquivo de texto só com a chave")
    p.add_argument("--limpar", action="store_true", help="apaga as coletas vencidas e sai")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.guardar_chave:
        print(f"Chave guardada em {guardar_chave()}. Não precisa colar de novo.")
        return
    if a.limpar:
        apagadas = limpar(a.raiz)
        print("Apagadas: " + ", ".join(apagadas) if apagadas else "Nada vencido.")
        return
    if not a.nicho:
        p.error("diga o nicho")
    if not 1 <= a.videos <= 50 or a.por_video < 1:
        p.error("use de 1 a 50 vídeos e pelo menos 1 comentário por vídeo")
    chave = achar_chave(a.chave_arquivo)
    try:
        pasta, achados, avisos = coletar(a.nicho, a.videos, a.por_video, a.pais, a.idioma, a.raiz, chave)
    except ErroAPI as erro:
        raise SystemExit(f"A API recusou ({erro.motivo}): {erro}")
    for aviso in avisos:
        print("AVISO:", aviso)
    for video, titulo, textos in achados:
        print(f"{len(textos):4d}  {video}  {titulo}")
    print(f"Total: {sum(len(t) for _, _, t in achados)} comentários em {pasta}")


if __name__ == "__main__":
    principal()
