# minerador-de-dores

Skill para o Claude que transforma comentários públicos em uma ficha de **desejos, dores e objeções**, com contagem, e em 3 rascunhos de oferta para testar.

*A Claude skill that turns public comments into a counted map of desires, pains and objections, plus three low-ticket offer drafts. Instructions and output are in Brazilian Portuguese.*

## O que ela faz

1. Busca comentários de um nicho pela API oficial do YouTube, ou lê arquivos `.txt` que você trouxer.
2. Descarta spam e tira dados pessoais.
3. Classifica, conta e ranqueia os temas, com o ID de cada comentário.
4. Propõe 3 ofertas, cada uma ligada aos comentários que a sustentam.
5. Passa cada oferta por um checklist de conformidade.
6. Confere a ficha por script: contas, IDs e trechos citados.
7. Compara dois ou mais nichos lado a lado.

## O que ela não faz

- **Não raspa páginas.** A coleta automática usa só a API oficial do YouTube. De outros sites, você traz os comentários, respeitando os termos de cada um.
- **Não diz se um nicho vende.** Comentário mostra incômodo, não compra.
- **Não dá parecer jurídico.** O checklist é uma triagem.

## Instalar

No Claude Code, copie a pasta da skill para a pasta de skills:

```bash
git clone https://github.com/FlakesZ/minerador-de-dores.git
mkdir -p ~/.claude/skills
cp -r minerador-de-dores/skill/minerador-de-dores ~/.claude/skills/
```

## Usar

### Só dizendo o nicho

1. No [Google Cloud](https://console.cloud.google.com/), crie um projeto, ative a **YouTube Data API v3** e crie uma chave de API restrita a ela.
2. Guarde a chave **uma vez**: `python skill/minerador-de-dores/scripts/coletar_youtube.py --guardar-chave`. Ela vai para um arquivo de texto na sua pasta de usuário, fora do repositório. Nunca a cole na conversa.
3. Peça ao Claude: `minerar dores do nicho "cachorro que não fica sozinho"`.

Para coletar sem o Claude, a partir da pasta do repositório:

```bash
python skill/minerador-de-dores/scripts/coletar_youtube.py "como fazer currículo" --videos 10 --por-video 40
```

Use um projeto do Google Cloud só para o coletor. Se você já tem outro programa ligado ao YouTube, não reaproveite o projeto dele: os termos pedem um projeto por programa.

O coletor não grava nome, foto nem link de quem comentou, e troca @, e-mail, telefone e link por marcadores. Nomes escritos no meio do texto podem escapar: revise antes de compartilhar. A coleta vale 30 dias; apague as vencidas com `python coletar_youtube.py --limpar`. Quem usa a chave responde pelos [termos da API](https://developers.google.com/youtube/terms/developer-policies).

### Com os seus arquivos

Crie uma pasta com os comentários e um `LEIAME.txt`:

```
nicho: cachorro que não aceita ficar sozinho em casa
pais_idioma: BR pt
```

Depois peça ao Claude: `minerar dores da pasta exemplos/cachorro-sozinho`.

## Exemplo

[`exemplos/cachorro-sozinho`](exemplos/cachorro-sozinho) traz a entrada e a [ficha pronta](exemplos/cachorro-sozinho/ficha.md). Os 32 comentários são **sintéticos**, escritos para testar o formato: os números não descrevem mercado nenhum.

| Categoria | Tema mais citado | n |
|---|---|---|
| Desejo | Sair sem culpa, com o cão tranquilo | 3 |
| Dor | Barulho e reclamação de vizinhos | 3 |
| Objeção | "Não serve para o meu caso" | 5 |

## Testes

Só biblioteca padrão do Python 3.9 ou mais novo:

```bash
python -m unittest discover -s testes
python skill/minerador-de-dores/scripts/conferir_ficha.py exemplos/cachorro-sozinho exemplos/cachorro-sozinho/ficha.md
```

## Estado

v0.4. Duas rodadas reais: 241 comentários sobre currículo e 489 sobre IA no trabalho.

- **O que incomodava:** era preciso colar a chave a cada rodada. Agora ela é guardada uma vez.
- **O que escapou:** nome de quem se apresenta no comentário ("meu nome é…"). O coletor passou a tirar; outros jeitos de se apresentar ainda podem escapar.

- **O que falhou na primeira:** o tema mais citado vinha inteiro de um vídeo só, e nada avisava. Agora a conferência avisa.
- **O que ainda depende de julgamento:** a classificação é feita por um leitor só. Os scripts conferem contas, IDs e trechos, não se o tema foi bem escolhido.

## Licença

[MIT](LICENSE)
