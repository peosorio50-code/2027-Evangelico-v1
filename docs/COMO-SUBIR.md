# Cada Manhã: como subir

O site fica no Cloudflare Pages e as rotas entram no servidor que já está no ar (`/opt/mapadaalma`). Não precisa de porta, túnel nem domínio novo.

**Arquivos** (gerados por `python3 ferramentas/empacotar.py`, pasta `entrega/`):
- `atualizacao-servidor-manha.zip`: vai para a VPS;
- `site-cada-manha.zip`: vai para o Cloudflare Pages.

**Terminais:** **Mac** é o seu computador. **VPS** é o terminal do servidor. Cada comando diz onde roda.

A ordem importa: servidor primeiro, depois o site, depois a Kiwify. Assim nenhuma venda chega antes de ter quem receba.

---

## Parte 1: servidor

1. **Mac**, na pasta onde está o zip (troque `IP_DA_VPS`):

   ```bash
   scp -o ServerAliveInterval=20 atualizacao-servidor-manha.zip root@IP_DA_VPS:/root/
   ```

2. **VPS.** Guarde uma cópia e descompacte. O zip não tem `servidor.py`, então nada do que vende hoje é trocado:

   ```bash
   cd /opt/mapadaalma && cp servidor.py /root/servidor-antes-manha.py && unzip -o /root/atualizacao-servidor-manha.zip && (chown mapa:mapa manha.py manha_textos.json instalar_ganchos.py teste_manha.py 2>/dev/null; true)
   ```

3. **VPS.** Veja se os ganchos cabem no seu `servidor.py`. Este comando não muda nada:

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python instalar_ganchos.py --conferir
   ```

   - `dá para instalar`: siga.
   - `PAREI`: não siga. Mande o `servidor.py` da VPS para o Claude (nunca o `.env`).

4. **VPS.** Rode o teste. Ele trabalha numa cópia em pasta temporária, não manda e-mail e não encosta no banco de verdade:

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python teste_manha.py /opt/mapadaalma
   ```

   Tem que terminar com `conferências passaram`. Se der `FALHOU`, pare e mande a última linha para o Claude.

5. **VPS.** Escolha o modelo da IA. O comando lista os que a sua chave pode usar:

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python manha.py modelos
   ```

   Se der erro de autenticação, a chave da Anthropic venceu ou está errada. Crie outra sem validade e troque no `.env`.

6. **VPS.** Abra o `.env`:

   ```bash
   nano /opt/mapadaalma/.env
   ```

   Acrescente no fim, com o nome exato do modelo escolhido:

   ```
   MANHA_MODELO=
   MANHA_SITE=https://manha.meuversiculo.online
   MANHA_REMETENTE=Cada Manhã <manha@meuversiculo.online>
   MANHA_CONTATO=contato@meuversiculo.online
   ```

   Salve com Ctrl+O, Enter e Ctrl+X.

7. **VPS.** Instale os ganchos e reinicie só este serviço:

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python instalar_ganchos.py && systemctl restart mapadaalma && sleep 3 && curl -s localhost:8010/health
   ```

   Tem que aparecer `{"ok":true...}`.

8. **VPS.** Confira tudo, com uma chamada de verdade à IA:

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python manha.py diagnostico
   ```

   Todas as linhas precisam começar com `OK`. As que começam com `--` dizem o que falta.

9. **VPS.** Mande para você a mensagem da primeira manhã (troque `SEU_EMAIL`):

   ```bash
   cd /opt/mapadaalma && ./venv/bin/python manha.py teste SEU_EMAIL
   ```

   Chegou no spam? O domínio ainda não está verificado na Resend, ou é novo demais. Resolva antes de vender.

**Deu errado e os outros produtos pararam?** Volte em 10 segundos (**VPS**):

```bash
cp /root/servidor-antes-manha.py /opt/mapadaalma/servidor.py && systemctl restart mapadaalma
```

## Parte 2: site

1. Cloudflare → Workers e Pages → Criar → Pages → Fazer upload de ativos.
2. Nome do projeto: `cada-manha`. Arraste o `site-cada-manha.zip` e implante.
3. No projeto, Domínios personalizados → `manha.meuversiculo.online`.
4. Abra o site, escreva uma linha e toque em preparar. A mensagem tem que falar do que você escreveu. Se vier um texto geral, a IA não respondeu: volte ao passo 8 da Parte 1.

Quer testar antes de ligar o domínio? Use o endereço `https://cada-manha.pages.dev` no navegador e em `MANHA_SITE`, e reinicie. Depois troque os dois.

## Parte 3: Kiwify

1. Crie o produto como **assinatura**, com o nome **`Cada Manhã`**. O servidor separa as vendas por esse nome, então ele precisa aparecer inteiro. Não ponha "2027" no nome: esse número é de outro produto.
2. Dois planos: **mensal R$ 19,90** e **anual R$ 127**.
   Imagem do produto, banners e descrição prontos: pasta `kiwify` do zip dos criativos e o fim do [`ANUNCIOS.md`](ANUNCIOS.md).
3. Garantia: **15 dias**, igual ao site. Se a Kiwify não deixar, avise o Claude para mudar o site.
4. Página de obrigado: `https://manha.meuversiculo.online/obrigado`
5. Webhook: a mesma URL dos outros produtos (`https://api.mapadaalma.online/webhook/kiwify/<segredo>`), só para o Cada Manhã, com **todos os eventos**, inclusive os de assinatura (renovada, atrasada, cancelada).
6. O webhook novo tem um token. No `.env`, acrescente uma vírgula e o token no fim da linha `KIWIFY_TOKEN`, sem espaço, e reinicie (**VPS**):

   ```bash
   systemctl restart mapadaalma
   ```

7. Copie os dois links de checkout para o `site/config.js`, gere o zip de novo e suba no Cloudflare (Criar nova implantação).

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

**Cancelamento por e-mail:** cancele na Kiwify. O aviso chega aqui sozinho, e a pessoa recebe até o fim do período pago.

**Conteúdo:** quem começa em 4/1 termina as 28 manhãs prontas em 31/1. O servidor avisa por e-mail quando faltarem 10. O próximo propósito vai em `prototipo/dias.js`.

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
