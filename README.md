# Cada Manhã

Devocional diário por assinatura para o público evangélico. A pessoa escreve uma linha sobre o dia e recebe um versículo, uma reflexão, um passo e uma oração para aquilo. Nome provisório.

## Protótipo da tela do dia (`prototipo/`)

| Arquivo | O que tem |
|---|---|
| `index.html`, `estilo.css`, `app.js` | A tela: mensagem do dia, campo de escrita, caderno de orações e painel de testes |
| `textos.js` | Textos escritos à mão: 7 dias do propósito de janeiro, 10 temas, 1 geral e as respostas de cuidado |
| `prompt.js` | As instruções para a IA |
| `versiculos.js` | Banco de 78 versículos. Gerado, não editar à mão |

A IA de verdade só responde dentro do claude.ai. Abrindo o arquivo direto no navegador, a página usa os textos escritos à mão.

## Regras que o código garante

- A IA escolhe o número de um versículo do banco e nunca escreve o texto bíblico.
- Resposta com versículo inexistente, tamanho errado ou tom de profecia é descartada e entra um texto escrito à mão.
- Desabafo com risco de vida ou violência que o filtro reconhece não vai para a IA: mostra CVV 188, SAMU 192, 190 e 180. O texto não fica guardado.
- Escrever é opcional. A mensagem do dia já vem pronta.

## Antes de lançar

- Revisão pastoral dos versículos, dos textos e do prompt.
- Revisão das respostas de cuidado por profissional de saúde mental.
- Conferir as correções de digitação feitas na Bíblia Livre (lista `ERROS` em `ferramentas/gerar_versiculos.py`).

## Comandos

```bash
python3 ferramentas/gerar_versiculos.py PorBLivre.json
```

```bash
node ferramentas/testar_prototipo.js
```

Texto bíblico: Bíblia Livre, licença Creative Commons Atribuição 3.0 Brasil.
