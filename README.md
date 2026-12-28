# Cada Manhã

Devocional diário por assinatura para o público evangélico. A pessoa escreve uma linha sobre o dia e recebe um versículo, uma reflexão, um passo e uma oração para aquilo. Nome provisório.

## Protótipo da tela do dia (`prototipo/`)

| Arquivo | O que tem |
|---|---|
| `index.html`, `estilo.css`, `app.js` | A tela: mensagem do dia, campo de escrita, caderno de orações e painel de testes |
| `dias.js` | As 56 manhãs prontas, escritas à mão: 21 para consagrar o ano, 7 de gratidão e 28 para aprender a orar |
| `textos.js` | 10 temas, 1 geral, as respostas de cuidado e o filtro que reconhece crise e violência |
| `prompt.js` | As instruções para a IA e a conferência do que ela devolve |
| `versiculos.js` | Banco de 103 versículos: 78 que a IA pode escolher e 25 só das manhãs prontas. Gerado, não editar à mão |

A IA de verdade só responde dentro do claude.ai. Abrindo o arquivo direto no navegador, a página usa os textos escritos à mão.

## Site (`site/`)

| Página | O que é |
|---|---|
| `index.html` | Vendas: amostra grátis e oferta |
| `manha.html` | A página da assinante: mensagem do dia, escrita, caderno e assinatura |
| `obrigado.html` | Depois da compra: o que acontece agora e reenvio do link |
| `privacidade.html` | Privacidade e termos |

### Página de vendas

A pessoa escreve uma linha, recebe a mensagem grátis e depois vê a oferta. `config.js` é o único arquivo para editar: preços, links da Kiwify, pixel, garantia, data de início e títulos.

- O título muda sozinho: virada até 3/1/2027, 21 manhãs até 24/1/2027 e, depois disso, um título sem data. `?titulo=1`, `?titulo=2` e `?titulo=3` mostram cada um. A faixa de janeiro some depois de 24/1/2027.
- `textos.js`, `versiculos.js` e `prompt.js` são atalhos para `prototipo/`. O `prompt.js` só carrega dentro do claude.ai e não precisa subir para o site.
- O checkout recebe `sck=<ref>` e os `utm_*`. O que a pessoa escreve nunca vai para a Kiwify, para o pixel nem para o contador de eventos.

## Servidor (`servidor/`)

Um módulo para o servidor que já atende os outros produtos (FastAPI + SQLite). Como instalar: [`docs/COMO-SUBIR.md`](docs/COMO-SUBIR.md).

| Arquivo | O que tem |
|---|---|
| `manha.py` | Rotas `/api/manha/...`, vendas da Kiwify, IA, envio das 6h, limpeza e comandos. Tabelas próprias (`manha_*`) |
| `manha_textos.json` | Os textos, os versículos e as instruções da IA. Gerado de `prototipo/`, não editar à mão |
| `instalar_ganchos.py` | Liga o módulo ao `servidor.py` que já está no ar, sem trocar o arquivo |
| `teste_manha.py` | Teste de ponta a ponta com uma cópia do `servidor.py` |
| `instalar.sh` | Instala ou atualiza tudo na VPS com um comando, e desfaz sozinho se o servidor não voltar |

Respostas prontas para clientes: [`docs/ATENDIMENTO.md`](docs/ATENDIMENTO.md).

Mudou um texto em `prototipo/`? Rode `exportar_textos.js` e `empacotar.py`, e suba os zips de novo.

## Criativos (`criativos/`)

Anúncios, vídeos, imagens da Kiwify e a imagem do link (`site/capa.jpg`), desenhados em HTML. Datas, textos e links: [`docs/ANUNCIOS.md`](docs/ANUNCIOS.md).

```
node criativos/render_estaticos.js     # imagens em entrega/criativos/
node criativos/render_videos.js        # vídeos 9:16, sem áudio (precisa do ffmpeg)
python3 ferramentas/empacotar.py       # junta tudo em entrega/*.zip
```

`tela.png` é a página da assinante fotografada por `tela.js`. Mudou a página? Apague o arquivo e gere de novo.

## Regras que o código garante

- A IA escolhe o número de um versículo do banco e nunca escreve o texto bíblico.
- Resposta com versículo inexistente, tamanho errado ou tom de profecia é descartada e entra um texto escrito à mão.
- Desabafo com risco de vida ou violência que o filtro reconhece não vai para a IA: mostra CVV 188, SAMU 192, 190 e 180. O texto não fica guardado. Se só a IA perceber o risco, também não fica.
- O link do e-mail sozinho não abre o caderno: cada aparelho novo confirma o e-mail da assinatura.
- O texto da amostra some em até 30 dias, e o caderno, 90 dias depois do fim da assinatura.
- Escrever é opcional. A mensagem do dia já vem pronta.

## Antes de lançar

- Revisão pastoral dos versículos, dos textos e do prompt: entregar `entrega/revisao-pastoral.pdf`.
- Revisão das respostas de cuidado por profissional de saúde mental: entregar `entrega/revisao-saude-mental.pdf`. Os dois saem de `node ferramentas/revisao.js`.
- Escrever o propósito de março em `prototipo/dias.js` antes de 1/3/2027. As 56 manhãs prontas acabam em 28/2 para quem começou em 4/1. Depois disso o servidor gira pelos temas.
- Ampliar o banco de versículos.
- Conferir a política de privacidade com quem cuida da parte jurídica.
- Conferir as correções de digitação feitas na Bíblia Livre (lista `ERROS` em `ferramentas/gerar_versiculos.py`).

## Comandos

```bash
python3 ferramentas/gerar_versiculos.py PorBLivre.json
```

```bash
node ferramentas/exportar_textos.js
```

```bash
python3 ferramentas/empacotar.py
```

Testes. Os dois últimos precisam de uma pasta com o `servidor.py` (não fica neste repositório) e de `pip install fastapi httpx anthropic uvicorn`:

```bash
node ferramentas/testar_prototipo.js
```

```bash
node ferramentas/testar_site.js
```

```bash
python servidor/teste_manha.py PASTA_DO_SERVIDOR
```

```bash
PYTHON=python node ferramentas/testar_assinante.js PASTA_DO_SERVIDOR
```

Texto bíblico: Bíblia Livre, licença Creative Commons Atribuição 3.0 Brasil.
