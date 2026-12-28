# Respostas prontas de atendimento

Copie, troque o que está em MAIÚSCULAS e mande. Responda em até 1 dia útil: assinatura mal atendida vira contestação no cartão.

Antes de responder, veja a situação da pessoa (**VPS**):

```bash
cd /opt/mapadaalma && ./venv/bin/python manha.py buscar EMAIL
```

## Quero cancelar

**Antes:** cancele a assinatura na Kiwify. O servidor é avisado sozinho e não corta o período já pago.

> Oi, NOME! Cancelei a sua assinatura, e você não vai ter novas cobranças. Você continua recebendo as mensagens até DATA, que é o fim do período já pago. O seu caderno continua aberto por mais 90 dias depois disso, para reler ou apagar. Se puder contar o que faltou, eu leio com atenção. Um abraço!

## Quero meu dinheiro de volta

**Até 15 dias da compra:** devolva pela Kiwify, sem pedir motivo. O acesso termina sozinho.

> Oi, NOME! Pedi agora a devolução de R$ VALOR, e a sua assinatura está cancelada. No Pix, o valor costuma voltar rápido. No cartão, aparece como estorno nesta fatura ou na próxima, conforme o banco. Agradeço por ter experimentado.

**Depois de 15 dias:** cancele a próxima cobrança. Se a pessoa foi cobrada sem perceber e não usou, devolver a última mensalidade custa menos que uma contestação.

> Oi, NOME! O prazo de 15 dias para devolução terminou em DATA. Já cancelei a sua assinatura, então não há nova cobrança, e você recebe as mensagens até DATA. Se houve algum engano na cobrança, me conte o que aconteceu que eu verifico.

## Não recebi a mensagem

**Antes:** veja no `buscar` se a assinatura está ativa e se o e-mail está certo. Se ela desligou os e-mails sem querer, o botão "Voltar a receber" fica no fim da página dela, em "Sua assinatura".

> Oi, NOME! A mensagem sai às 6h, de manha@meuversiculo.online. Veja se ela caiu em Spam ou em Promoções. Se estiver lá, arraste para a caixa principal, que as próximas chegam no lugar certo. Enquanto isso, a mensagem de hoje já está na sua página: LINK. Se não aparecer, me avise.

## Perdi o link ou troquei de aparelho

> Oi, NOME! Abra https://manha.meuversiculo.online/manha.html e digite o e-mail da compra. O link chega em alguns minutos. Se não chegar, olhe o Spam ou me responda aqui.

**Se alguém entrou no caderno dela**, use `manha.py trocar-link EMAIL`. O link antigo e os aparelhos param de funcionar, e ela recebe um link novo.

## Comprei com o e-mail errado

**Antes:** confirme que a compra é dela (nome e data na Kiwify). O caminho mais seguro é devolver essa compra pela Kiwify e pedir que ela assine de novo com o e-mail certo. Assim as próximas cobranças já chegam ligadas ao e-mail novo.

> Oi, NOME! Achei a sua compra. Ela entrou com o e-mail EMAIL_ERRADO, por isso nada chegou. Devolvi o valor agora. É só assinar de novo com o e-mail certo em https://manha.meuversiculo.online, e o link de acesso chega em seguida.

Se ela não quiser comprar de novo, libere um mês com `manha.py liberar EMAIL_CERTO 1 NOME` e chame o Claude para juntar as duas assinaturas antes da próxima cobrança.

## É uma inteligência artificial que escreve?

> Oi, NOME! Em parte. A mensagem que chega às 6h foi escrita antes e é igual para todos. Quando você escreve uma linha sobre o seu dia, uma inteligência artificial escolhe um versículo numa lista que nós revisamos e escreve a reflexão e a oração. O texto da Bíblia nunca é escrito por ela. Ela pode errar, e não fala em nome de Deus. Se algo soar estranho, me mande que eu olho.

## De que igreja vocês são? Que Bíblia usam?

> Oi, NOME! Não somos de uma igreja específica, e o conteúdo é para cristãos evangélicos de qualquer denominação. O texto bíblico é da Bíblia Livre, uma tradução em português de uso aberto. O Cada Manhã acompanha o seu dia, mas não substitui a sua igreja nem o seu pastor.

## Quero apagar os meus dados

**Antes:** peça que ela escreva do e-mail da compra. Se a assinatura estiver ativa, cancele primeiro na Kiwify. Depois rode `manha.py apagar EMAIL`. Com período pago ainda correndo, ele apaga os textos e avisa que o cadastro fica até o acesso acabar. Nesse caso, rode de novo depois da data.

> Oi, NOME! Apaguei tudo o que você escreveu e o seu cadastro. Fica só o registro do pagamento, sem nome nem e-mail, pelo prazo que a lei exige. Os dados da compra ficam com a Kiwify, e o pedido para apagar esses é feito direto a ela.

## Encontrei um erro num texto

> Oi, NOME! Agradeço muito por avisar. Vou conferir com calma e corrigir se for o caso.

Mande para o Claude o versículo e a frase. A correção entra no próximo pacote.

## A pessoa conta algo grave no e-mail

Se ela falar em morrer, em se machucar ou em violência em casa, responda na hora, com as suas palavras e sem sermão. Não mande versículo no lugar de ajuda.

> NOME, que bom que você escreveu. O que você está passando é sério, e você merece ajuda agora. Ligue para o CVV no 188, é gratuito e atende 24 horas. Se houver perigo neste momento, ligue 192 (SAMU) ou 190 (Polícia). Tem alguém de confiança que possa ficar com você hoje?

Depois, confira se ela respondeu. Não prometa acompanhamento que você não pode dar.
