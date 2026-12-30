# minerador-de-dores

Skill para o Claude que transforma comentários públicos em uma ficha de **desejos, dores e objeções**, com contagem, e em 3 rascunhos de oferta para testar.

*A Claude skill that turns public comments into a counted map of desires, pains and objections, plus three low-ticket offer drafts. Instructions and output are in Brazilian Portuguese.*

## O que ela faz

1. Lê arquivos `.txt` com um comentário por linha.
2. Descarta spam e tira dados pessoais.
3. Classifica, conta e ranqueia os temas, e confere se a soma fecha.
4. Propõe 3 ofertas, cada uma ligada aos comentários que a sustentam.
5. Passa cada oferta por um checklist de conformidade.

## O que ela não faz

- **Não coleta comentários.** Você copia ou exporta, respeitando os termos de cada site.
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

## Estado

v0.1. Testada só com a amostra sintética. O próximo passo é rodar com comentários reais e publicar o que falhar.

## Licença

[MIT](LICENSE)
