# Cada Manhã: como subir

O site fica no Cloudflare Pages e as rotas entram no servidor que já está no ar (`/opt/mapadaalma`). Não precisa de porta, túnel nem domínio novo.

**Arquivos** (gerados por `python3 ferramentas/empacotar.py`, pasta `entrega/`):
- `atualizacao-servidor-manha.zip`: vai para a VPS;
- `site-cada-manha.zip`: vai para o Cloudflare Pages.

**Terminais:** **Mac** é o seu computador. **VPS** é o terminal do servidor. Cada comando diz onde roda.

A ordem importa: servidor primeiro, depois o site, depois a Kiwify. Assim nenhuma venda chega antes de ter quem receba.

---

## Parte 1: servidor

São três comandos. O instalador testa tudo numa cópia, guarda uma cópia de antes, preenche o `.env`, liga o Cada Manhã e reinicia só o `mapadaalma`. Se o servidor não voltar, ele desfaz sozinho.

1. **Mac**, na pasta onde está o zip (troque `IP_DA_VPS`):

   ```bash
   scp -o ServerAliveInterval=20 atualizacao-servidor-manha.zip root@IP_DA_VPS:/root/
   ```

2. **VPS.** Troque `NOME_DO_MODELO` pelo nome que o Claude passou na conversa. Sem o nome, ele mostra a lista e pergunta:

   ```bash
   cd /root && rm -rf manha-novo && unzip -q atualizacao-servidor-manha.zip -d manha-novo && bash manha-novo/instalar.sh NOME_DO_MODELO
   ```

   - `PRONTO`: siga. Leia as linhas do diagnóstico que começam com `--`: elas dizem o que falta.
   - `PAREI`: nada mudou, ou já voltou como estava. Mande as últimas linhas para o Claude, nunca o `.env`.
   - Linha `-- IA: AuthenticationError`: a chave da Anthropic venceu ou está errada. Crie outra sem validade, troque no `.env` e rode o comando de novo. Os outros produtos usam a mesma chave.

3. **VPS.** Mande para você a mensagem da primeira manhã (troque `SEU_EMAIL`):

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python manha.py teste SEU_EMAIL
   ```

   Chegou no spam? O domínio ainda não está verificado na Resend, ou é novo demais. Resolva antes de vender.

**Para atualizar depois:** os mesmos dois primeiros comandos, sem o nome do modelo.

**Algo estranho nos outros produtos?** Desligue o Cada Manhã em 10 segundos (**VPS**). Os assinantes e os textos continuam guardados:

```bash
cd /opt/mapadaalma && ./venv/bin/python instalar_ganchos.py --desfazer && systemctl restart mapadaalma
```

## Parte 2: site

1. Cloudflare → Workers e Pages → Criar → Pages → Fazer upload de ativos.
2. Nome do projeto: `cada-manha`. Arraste o `site-cada-manha.zip` e implante.
3. No projeto, Domínios personalizados → `manha.meuversiculo.online`.
4. Abra o site, escreva uma linha e toque em preparar. A mensagem tem que falar do que você escreveu. Se vier um texto geral, a IA não respondeu: volte ao diagnóstico da Parte 1 (`manha.py diagnostico`).

Quer testar antes de ligar o domínio? Use o endereço `https://cada-manha.pages.dev` no navegador e em `MANHA_SITE`, e reinicie. Depois troque os dois.

## Parte 3: Kiwify

Caminhos conferidos na central de ajuda da Kiwify em 28/12/2026. Textos, imagem e banners estão na parte 6 do [`ANUNCIOS.md`](ANUNCIOS.md) e na pasta `kiwify` do zip dos criativos.

1. **Produtos → Criar produto.** Duas escolhas não podem ser mudadas depois:
   - pagamento: **Assinatura recorrente**;
   - entrega: **área de membros externa**. A Kiwify só cobra e avisa o nosso servidor.
2. **Dados do produto:**
   - nome: **`Cada Manhã`**. O servidor separa as vendas por esse nome. Não ponha "2027": esse número é de outro produto;
   - descrição: a da parte 6 do `ANUNCIOS.md`;
   - site: `https://manha.meuversiculo.online`.
3. **Adicionar plano**, duas vezes. Deixe os dois sem número fixo de cobranças:
   - `Mensal`, frequência mensal, **R$ 19,90**;
   - `Anual`, frequência anual, **R$ 127**. Pode liberar o parcelamento.
4. **Aba Configurações:** imagem do produto, banners, garantia de **15 dias** e, em **Pixels de conversão**, o pixel da marca evangélica. Deixe o **Pix Automático ligado**, como já vem: a pessoa autoriza uma vez, e as renovações saem sozinhas.
   A Kiwify devolve sozinha só até 7 dias. Do 8º ao 15º, quem clica em reembolsar são vocês, no painel. Se não houver campo para mudar a garantia, deixe 7 lá: a promessa de 15 do site continua valendo, cumprida à mão.
5. **Página de obrigado:** `https://manha.meuversiculo.online/obrigado`, no mesmo campo que vocês usaram nos outros produtos.
6. **Apps → Webhooks → Criar Webhook**, só para o Cada Manhã, com **todos os eventos** marcados, inclusive os três de assinatura (renovada, atrasada, cancelada). A URL é a mesma dos outros produtos: `https://api.mapadaalma.online/webhook/kiwify/<segredo>`.
7. **Token do webhook novo.** Abra o `.env` na **VPS**, vá até o fim da linha `KIWIFY_TOKEN`, digite uma vírgula e cole o token, sem espaço. Não apague os que já estão lá:

   ```bash
   nano /opt/mapadaalma/.env
   ```

   Salve (Ctrl+O, Enter, Ctrl+X) e reinicie:

   ```bash
   systemctl restart mapadaalma
   ```

8. **Aba Links:** copie os dois links de checkout, o do mensal e o do anual, para o `site/config.js`. Gere o zip de novo e suba no Cloudflare (Criar nova implantação).

## Parte 4: teste com uma compra de verdade

Este teste é obrigatório. A Kiwify não publica o formato do aviso de assinatura, então só uma compra real confirma que o servidor lê tudo certo.

1. Faça a amostra grátis no site, assine o mensal e pague.
2. O e-mail "A sua assinatura do Cada Manhã está confirmada" chega em poucos minutos. Abra o link, confirme o e-mail e escreva uma linha.
3. **VPS**, com o e-mail da compra:

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python manha.py buscar EMAIL
   ```

   Confira o plano, o valor e a data `até`, que é a da próxima cobrança.
4. Cancele a assinatura na Kiwify. O e-mail de cancelamento tem que chegar, e o `buscar` tem que mostrar `cancelado`.
5. Peça o reembolso. O `buscar` tem que mostrar `reembolsado` e `SEM acesso`.

Se alguma data ou plano vier errado, mande para o Claude o arquivo mais novo `webhook-*.json` da pasta de logs, **depois de trocar nome, e-mail, CPF e telefone por letras X**.

## Parte 5: anúncios

Só ligue depois que a Parte 4 passar inteira. O que sobe em cada data, os textos e os links estão no [`ANUNCIOS.md`](ANUNCIOS.md).

## Antes de ter 100 assinantes

O plano grátis da Resend manda 100 e-mails por dia. Aqui, cada assinante recebe um por dia. Passe para um plano pago antes disso, porque quem ficar de fora da cota não recebe a mensagem naquele horário. O servidor tenta de novo e avisa no `ADMIN_EMAIL`.

## Dia a dia (VPS, em `/opt/mapadaalma`)

| Comando | Para quê |
|---|---|
| `./venv/bin/python manha.py status` | Assinantes, receita por mês, envios de hoje, uso da IA. Só números |
| `./venv/bin/python manha.py funil 7` | Funil da página de vendas |
| `./venv/bin/python manha.py experimentar "TEXTO"` | Ver o que a IA responde para um texto. Bom para a revisão pastoral |
| `./venv/bin/python manha.py ver 3` | Ler a mensagem pronta do dia 3 |
| `./venv/bin/python manha.py buscar EMAIL` | Situação de uma pessoa |
| `./venv/bin/python manha.py liberar EMAIL 1 NOME` | Dar 1 mês de acesso (cortesia ou venda que não chegou) |
| `./venv/bin/python manha.py trocar-link EMAIL` | A pessoa acha que alguém entrou no caderno dela |
| `./venv/bin/python manha.py apagar EMAIL` | Pedido de exclusão (LGPD) |

**Respostas prontas para clientes:** `docs/ATENDIMENTO.md`.

**Conteúdo:** quem começa em 4/1 termina as 56 manhãs prontas em 28/2. O servidor avisa por e-mail quando faltarem 10. O próximo propósito vai em `prototipo/dias.js`.

## Outras opções do `.env`

| Nome | Padrão | O que faz |
|---|---|---|
| `MANHA_INICIO` | `2027-01-04` | Primeira manhã enviada. Mude junto com o `INICIO` do `config.js` |
| `MANHA_HORA` | `6` | Hora do envio, em Brasília |
| `MANHA_AMOSTRAS_DIA` | `600` | Teto de amostras grátis com IA por dia, para um pico não virar conta alta |
| `MANHA_ESFORCO` | `medium` | Quanto a IA pensa. `low` custa menos |
| `MANHA_RECUPERACAO` | `1` | `0` desliga o e-mail de Pix não pago, cartão recusado e carrinho abandonado |
| `MANHA_INTERVALO_MS` | `600` | Pausa entre os e-mails da manhã |
| `MANHA_ANTHROPIC_API_KEY` | vazio | Chave só deste produto, para separar o custo |
