# Cada Manhã

Devocional diário por assinatura para o público evangélico. A pessoa escreve uma linha sobre o dia e recebe um versículo, uma reflexão, um passo e uma oração para aquilo. Nome provisório.

## Protótipo da tela do dia (`prototipo/`)

| Arquivo | O que tem |
|---|---|
| `index.html`, `estilo.css`, `app.js` | A tela: mensagem do dia, campo de escrita, caderno de orações e painel de testes |
| `textos.js` | Textos escritos à mão: 7 dias do propósito de janeiro, 10 temas, 1 geral e as respostas de cuidado |
| `prompt.js` | As instruções para a IA e a conferência do que ela devolve |
| `versiculos.js` | Banco de 78 versículos. Gerado, não editar à mão |

A IA de verdade só responde dentro do claude.ai. Abrindo o arquivo direto no navegador, a página usa os textos escritos à mão.

## Página de vendas (`site/`)

A pessoa escreve uma linha, recebe a mensagem grátis e depois vê a oferta. `config.js` é o único arquivo para editar: preços, links da Kiwify, pixel, garantia, data de início e títulos.

- O título muda sozinho: virada até 3/1/2027, 21 manhãs até 24/1/2027 e, depois disso, um título sem data. `?titulo=1`, `?titulo=2` e `?titulo=3` mostram cada um. A faixa de janeiro some depois de 24/1/2027.
- `textos.js`, `versiculos.js` e `prompt.js` são atalhos para `prototipo/`. O `prompt.js` só carrega dentro do claude.ai e não precisa subir para o site.
- O checkout recebe `sck=<ref>` e os `utm_*`. O que a pessoa escreve nunca vai para a Kiwify, para o pixel nem para o contador de eventos.

### O que o servidor ainda precisa ter

`POST /api/manha/amostra` recebe `{ref, aceite, nome, texto, tema}` e devolve `{v, reflexao, passo, oracao, lembrete}` (`v` é o número do versículo) ou `{cuidado: "crise"}` / `{cuidado: "violencia"}`. Regras:

- limite por IP e por `ref`, e apagar em até 30 dias o texto de quem não assinou (está na política de privacidade);
- não guardar o texto quando a resposta for de cuidado;
- liberar o endereço do site no CORS.

Sem essa rota, a página mostra um texto escrito à mão ligado ao tema.

## Regras que o código garante

- A IA escolhe o número de um versículo do banco e nunca escreve o texto bíblico.
- Resposta com versículo inexistente, tamanho errado ou tom de profecia é descartada e entra um texto escrito à mão.
- Desabafo com risco de vida ou violência que o filtro reconhece não vai para a IA: mostra CVV 188, SAMU 192, 190 e 180. O texto não fica guardado.
- Escrever é opcional. A mensagem do dia já vem pronta.

## Antes de lançar

- Revisão pastoral dos versículos, dos textos e do prompt.
- Revisão das respostas de cuidado por profissional de saúde mental.
- Escrever os dias 8 a 21 do propósito de janeiro e ampliar o banco de versículos.
- Conferir a política de privacidade com quem cuida da parte jurídica.
- Conferir as correções de digitação feitas na Bíblia Livre (lista `ERROS` em `ferramentas/gerar_versiculos.py`).

## Comandos

```bash
python3 ferramentas/gerar_versiculos.py PorBLivre.json
```

```bash
node ferramentas/testar_prototipo.js
```

```bash
node ferramentas/testar_site.js
```

Texto bíblico: Bíblia Livre, licença Creative Commons Atribuição 3.0 Brasil.
