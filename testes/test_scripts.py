import datetime as dt
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "skill" / "minerador-de-dores" / "scripts"))
import coletar_youtube as col  # noqa: E402
from comparar_fichas import tabela  # noqa: E402
from comum import ler_comentarios  # noqa: E402
from conferir_ficha import avisar_fonte_unica, conferir  # noqa: E402

EXEMPLO = RAIZ / "exemplos" / "cachorro-sozinho"


class Ficha(unittest.TestCase):
    def setUp(self):
        self.com = ler_comentarios(EXEMPLO)
        self.ficha = (EXEMPLO / "ficha.md").read_text(encoding="utf-8")

    def test_exemplo_confere(self):
        self.assertEqual(conferir(self.com, self.ficha), [])

    def erro(self, antes, depois, esperado):
        self.assertIn(antes, self.ficha)
        erros = conferir(self.com, self.ficha.replace(antes, depois, 1))
        self.assertTrue(any(esperado in e for e in erros), erros)

    def test_pega_contagem_errada(self):
        self.erro("| 3 | C002, C010, C025 |", "| 4 | C002, C010, C025 |", "mas há 3 IDs")

    def test_pega_trecho_inventado(self):
        self.erro("encontrar tudo no lugar", "encontrar a casa perfeita", "trecho não está")

    def test_pega_comentario_esquecido(self):
        self.erro("| 1 | C014 |", "| 0 | |", "C014 ficou sem classificação")

    def test_pega_id_inexistente(self):
        self.erro("| 1 | C014 |", "| 1 | C999 |", "C999 não existe")

    def test_avisa_tema_de_um_video_so(self):
        ids = [f"C{i:03d}" for i in range(1, 13)]
        origens = {i: "v1" if n < 6 else "v2" for n, i in enumerate(ids)}
        ficha = ("## Dores\n| Tema | n | IDs | Trechos |\n|---|---|---|---|\n"
                 f"| um só | 6 | {', '.join(ids[:6])} | |\n"
                 f"| espalhado | 6 | {', '.join(ids[3:9])} | |\n")
        self.assertEqual(avisar_fonte_unica(origens, ficha), ["Dores / um só: 6 de 6 vêm só de v1"])
        self.assertEqual(avisar_fonte_unica({i: "v1" for i in ids}, ficha), [])

    def test_comparacao(self):
        saida = tabela([("a", self.ficha), ("b", self.ficha)])
        self.assertIn("(5; 17%)", saida)
        self.assertIn("amostra pequena", saida)


def item(texto):
    return {"snippet": {"topLevelComment": {"snippet": {"textDisplay": texto, "authorDisplayName": "Fulana de Tal"}}}}


def api_falsa(recurso, p, chave):
    if recurso == "search":
        return {"items": [{"id": {"videoId": v}, "snippet": {"title": "t"}} for v in ("v1", "v2", "v3")]}
    if p["videoId"] == "v2":
        raise col.ErroAPI("commentsDisabled", "")
    if p["videoId"] == "v3":
        return {"items": [item("primeira  linha\nsegunda"), item("repetido")]}
    if "pageToken" not in p:
        return {"items": [item("repetido")], "nextPageToken": "x"}
    return {"items": [item("fala com @joao.silva ou ana@site.com, (31) 98888-7777, https://x.co/a")]}


class Coleta(unittest.TestCase):
    def test_coleta(self):
        with tempfile.TemporaryDirectory() as d:
            pasta, achados, avisos = col.coletar("Cão só", 3, 50, "BR", "pt", d, "k", api_falsa, dt.date(2026, 12, 30))
            self.assertEqual(pasta.name, "2026-12-30_cao-so")
            tudo = " ".join(a.read_text(encoding="utf-8") for a in pasta.glob("*.txt"))
            for proibido in ("Fulana", "joao", "ana@", "98888", "x.co"):
                self.assertNotIn(proibido, tudo)
            self.assertEqual(list(ler_comentarios(pasta).values()), [
                "repetido", "fala com [perfil] ou [e-mail], [telefone], [link]", "primeira linha segunda"])
            self.assertEqual(avisos, ["v2: pulado (commentsDisabled)"])
            self.assertIn("apagar_ate: 2027-01-29", tudo)
            de_novo, _, _ = col.coletar("Cão só", 3, 50, "BR", "pt", d, "k", api_falsa, dt.date(2026, 12, 30))
            self.assertTrue(de_novo.name.endswith("_v2"))

    def test_chave_guardada_uma_vez(self):
        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.dict("os.environ", {"YOUTUBE_API_KEY": ""}):
            arq = Path(d) / "sub" / "k"
            with self.assertRaises(SystemExit):
                col.achar_chave(padrao=arq)
            col.guardar_chave(arq, ler=lambda _: "  abc \n")
            self.assertEqual(col.achar_chave(padrao=arq), "abc")
            self.assertEqual(col.achar_chave(arquivo=arq, padrao=Path(d) / "nada"), "abc")

    def test_tira_nome_de_quem_se_apresenta(self):
        self.assertEqual(col.tirar_dados_pessoais("Oi, meu nome é João Silva tenho 8 anos"),
                         "Oi, meu nome é [nome] tenho 8 anos")
        self.assertEqual(col.tirar_dados_pessoais("me chamo Ana, tudo bem?"), "me chamo [nome], tudo bem?")
        self.assertEqual(col.tirar_dados_pessoais("eu sou o melhor"), "eu sou o melhor")

    def test_limpar_so_o_vencido_e_so_o_que_criou(self):
        with tempfile.TemporaryDirectory() as d:
            col.coletar("a", 3, 5, "BR", "pt", d, "k", api_falsa, dt.date(2026, 1, 1))
            col.coletar("b", 3, 5, "BR", "pt", d, "k", api_falsa, dt.date(2026, 1, 20))
            minha = Path(d) / "minha"
            minha.mkdir()
            (minha / "LEIAME.txt").write_text("nicho: x\napagar_ate: 2020-01-01\n", encoding="utf-8")
            self.assertEqual(col.limpar(d, dt.date(2026, 1, 31)), ["2026-01-01_a"])
            self.assertTrue(minha.exists())


if __name__ == "__main__":
    unittest.main()
