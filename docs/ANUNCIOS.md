# Cada Manhã: anúncios e textos da Kiwify

## 1. O que sobe em cada data

As pastas do zip já estão separadas por validade. Peça vencida sai do ar no dia indicado, porque a data escrita nela deixa de ser verdade.

| Pasta | No ar | Peças |
|---|---|---|
| `1-virada-ate-3-de-janeiro` | até 3/1, 23h59 | `e1` de joelhos, `e2` lista de planos, `e3` A, B, C ou D, `e4` calendário, `v1` da noite para a manhã, `v3` lista de planos |
| `2-janeiro-de-4-a-24` | de 4/1 a 24/1 | `e2`, `e4` e `v3` sem a data de início, `e5` sete primeiras manhãs |
| `3-o-ano-todo` | sempre | `e6` linha e oração, `e7` temas, `e8` como foi?, `e9` conversa, `e10` preço, `v2` linha e oração |

`4x5` é para o feed. `9x16` é para stories e reels, com o texto fora da área que o Instagram cobre.

**Para começar, suba estes 5:** `e1` (4x5 e 9x16 no mesmo anúncio), `e3` (idem), `v1`, `e6` (idem) e `v2`. Os três primeiros testam a virada, e os dois últimos testam o produto. Os outros entram no lugar dos que não venderem.

## 2. Textos

**Texto da virada** (pasta 1)

> Lentilha, romã, pé direito. Toda virada tem o seu costume.
>
> O Cada Manhã propõe outro começo: 21 manhãs de oração, de 4 a 24 de janeiro. Às 6h chega no e-mail um versículo, uma reflexão curta e uma oração.
>
> E quando o dia pede uma oração só para ele, basta escrever uma linha. "Amanhã meu filho faz prova", por exemplo. A oração sai para aquilo.
>
> Experimente de graça no site, sem cadastro. Depois, R$ 19,90 por mês.

Título: `21 manhãs para começar 2027 em oração` · Descrição: `Primeira oração grátis`

**Texto de janeiro** (pasta 2)

> 21 manhãs para consagrar o ano: primeiro a misericórdia, depois os planos, a casa e o trabalho.
>
> A primeira chega na manhã seguinte à assinatura, às 6h, no e-mail. É um versículo, uma reflexão curta e uma oração. Para ler antes de o dia começar.
>
> Experimente de graça no site, sem cadastro. Depois, R$ 19,90 por mês.

Título: `21 manhãs para consagrar o ano` · Descrição: `Primeira oração grátis`

**Texto do ano todo** (pasta 3)

> "Amanhã meu filho faz prova e eu não consigo dormir."
>
> No Cada Manhã, uma linha como essa vira um versículo, uma reflexão e uma oração para aquele dia. Dias depois, vem a pergunta: como foi?
>
> E nos dias sem tempo de escrever, a mensagem das 6h já chega pronta no e-mail.
>
> Experimente de graça, sem cadastro. Depois, R$ 19,90 por mês.

Título: `Escreva uma linha. Receba uma oração.` · Descrição: `Grátis para experimentar`

**Botão:** Saiba mais.

## 3. Links

O fim do link (`titulo=`) faz a página abrir com a mesma frase do anúncio.

Site do anúncio:

| Peça | Link |
|---|---|
| `e1`, `v1` | `https://manha.meuversiculo.online/?titulo=1` |
| `e2`, `e3`, `e4`, `e5`, `v3` | `https://manha.meuversiculo.online/?titulo=2` |
| `e6` a `e10`, `v2` | `https://manha.meuversiculo.online/?titulo=3` |

Parâmetros de URL (campo próprio do anúncio, igual para todos):

```
utm_source=facebook&utm_medium=pago&utm_campaign={{campaign.name}}&utm_content={{ad.name}}
```

Dê ao anúncio o nome do arquivo (`e1-de-joelhos`). É por ele que você descobre qual vendeu.

## 4. Campanha

- **Página:** use a do Meu Versículo ou a do Eu e a Minha Casa. Nunca a do Meu Santo Protetor.
- **Público:** Brasil, 25 a 65+, todos os gêneros, amplo. O Meta não deixa segmentar por religião, e a peça já escolhe quem para.
- **Objetivo:** vendas, evento de compra. Se a compra de teste não aparecer no pixel, use "iniciar finalização da compra", que o site manda sozinho.
- **Formato:** 1 campanha, 1 conjunto, 5 anúncios. Com menos de uma semana até a virada, dividir em mais conjuntos só espalha a verba.
- **Audience Network:** desligue. O CTR alto demais que você já viu em outro produto pode ter vindo dela.
- **A conta aqui é outra.** Entram R$ 19,90 no primeiro mês, menos a taxa. Se o assinante custar mais que isso, o lucro só aparece nas renovações. Acompanhe três números: custo por assinante, quantos escolhem o anual (R$ 127 na hora) e quantos renovam em fevereiro.
- **Música dos vídeos:** eles não têm áudio. Escolha na biblioteca do Meta algo calmo e instrumental.

Funil do site e assinaturas por anúncio (**VPS**). A lista usa o nome do anúncio, por isso o nome tem que ser o do arquivo:

```bash
cd /opt/mapadaalma && ./venv/bin/python manha.py funil
```

## 5. Antes de publicar uma peça nova

- [ ] Fala do produto e da situação, nunca da fé de quem lê. Nada de "você é evangélico?" ou "a sua fé esfriou?".
- [ ] Não promete resposta, cura, emprego nem "Deus vai falar com você".
- [ ] Prazo só se for verdadeiro, com o dia de sair do ar.
- [ ] Sem depoimento inventado. A conversa do `e9` traz o aviso "Cena ilustrativa", e o `e6` e o `e8` dizem que são exemplos.
- [ ] Preço e garantia iguais aos do site e da Kiwify.

## 6. Kiwify

- **Nome do produto:** `Cada Manhã`
- **Imagem:** `kiwify/produto-1000x1000.png`
- **Banners do checkout:** `kiwify/banner-computador-1200x400.png` e `kiwify/banner-celular-1080x540.png`
- **Cores do checkout:** fundo `#FFFAF0`, botão `#C9502F`

**Descrição:**

> O Cada Manhã é um devocional diário por assinatura. Toda manhã, às 6h, chega no seu e-mail um versículo, uma reflexão curta, um passo para o dia e uma oração.
>
> Se quiser, escreva uma linha sobre o seu dia. O versículo, a reflexão e a oração passam a ser para aquilo. Dias depois, o Cada Manhã pergunta como foi, e tudo fica guardado no seu caderno de orações.
>
> O que vem na assinatura:
> • a mensagem pronta de cada manhã, por e-mail;
> • uma mensagem por dia para o que você escrever;
> • o caderno de orações;
> • um propósito novo por mês. Janeiro começa com 21 dias para consagrar o ano.
>
> A mensagem para o que você escreve é preparada por inteligência artificial. O versículo sai sempre de uma lista fixa da Bíblia Livre, nunca é escrito por ela.
>
> Funciona no navegador do celular, sem baixar aplicativo. Cancele quando quiser. Material devocional cristão, sem ligação com nenhuma igreja: não substitui a Bíblia aberta, o culto nem a conversa com o pastor.

## 7. Convite para quem já é cliente

É a venda mais barata do lançamento, e serve de teste antes do anúncio. Regras:

- Só para quem comprou da marca **evangélica**. Nunca para a lista da marca católica.
- Diga de onde a pessoa conhece vocês e ofereça a saída. Quem pedir para sair, sai na hora.
- Mande em lotes de até 100 por dia, por causa do limite da Resend e para não queimar o domínio que entrega os produtos.
- Um e-mail e, no máximo, um lembrete. No WhatsApp, só para quem já conversou com vocês por lá.

**E-mail.** Assunto: `Uma oração para começar o dia 4`

> Oi, NOME!
>
> Você comprou o PRODUTO com a gente, e por isso estou escrevendo.
>
> Dia 4 de janeiro começa o Cada Manhã. Todo dia, às 6h, chega no seu e-mail um versículo, uma reflexão curta e uma oração. Se quiser, você escreve uma linha sobre o seu dia, e a oração vem para aquilo.
>
> Janeiro abre com 21 dias para consagrar o ano. Custa R$ 19,90 por mês, e você cancela quando quiser.
>
> Dá para experimentar antes, sem pagar: escreva uma linha e veja a oração que chega.
>
> https://manha.meuversiculo.online/?utm_source=email&utm_medium=clientes&utm_content=convite-email
>
> Um abraço,
> SEU NOME
>
> Não quer mais receber os nossos convites? Responda "sair".

**WhatsApp:**

> Oi, NOME! Aqui é SEU NOME, do PRODUTO. Dia 4 começa o Cada Manhã: uma mensagem com versículo e oração todo dia às 6h, e você pode escrever uma linha para a oração ser sobre o seu dia. Dá para experimentar de graça aqui: https://manha.meuversiculo.online/?utm_source=whatsapp&utm_medium=clientes&utm_content=convite-whats
>
> Se não quiser receber convites, é só me dizer.

Depois de 4/1, troque a primeira frase por "O Cada Manhã já começou, e você começa do dia 1 na manhã seguinte à assinatura".
