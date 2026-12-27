// Textos fixos do Cada Manhã, escritos à mão. {nome} vira o primeiro nome da pessoa.
// Servem para três coisas: a mensagem que já vem pronta de manhã, a resposta de quem só toca
// num tema, e a reserva quando a IA falha. Precisam de revisão pastoral antes do lançamento.

// Propósito do mês: 21 dias para consagrar o ano (4 a 24 de janeiro de 2027). O protótipo tem 7 dias.
window.DIAS = [
  { ref: "Lamentações 3:22-23",
    reflexao: "Quem escreveu isso estava olhando para uma cidade destruída. Não era um dia bom, nem um começo bonito. Mesmo assim, ele reparou numa coisa: a misericórdia de Deus tinha chegado de novo, junto com a manhã. O ano vira uma vez só. Isso aqui acontece todo dia, inclusive nos que começam mal.",
    passo: "Antes de abrir as mensagens do celular, diga em voz alta uma coisa que você quer entregar a Deus neste ano.",
    oracao: "Senhor, sou eu, {nome}. Eu te agradeço porque a tua misericórdia já estava aqui quando eu acordei. Recebe este ano, começando por este dia. Amém." },
  { ref: "Salmo 5:3",
    reflexao: "Davi fazia duas coisas de manhã: falava e esperava. A segunda parte é a que a gente costuma pular. Entregamos o pedido e já saímos correndo para resolver sozinhos. Esperar não é ficar parado. É seguir o dia de olhos abertos, sabendo que alguém ouviu.",
    passo: "Faça um pedido só, o mais importante de hoje. Depois fique um minuto em silêncio.",
    oracao: "Senhor, de manhã tu ouves a minha voz. Este é o meu pedido de hoje, e eu deixo com o Senhor. Ensina {nome} a esperar sem desistir. Amém." },
  { ref: "Marcos 1:35",
    reflexao: "Na véspera, a cidade inteira tinha batido à porta de Jesus com doentes e problemas. No dia seguinte todos procurariam por ele de novo. No meio disso, ele achou um pedaço de madrugada para orar. Se até Jesus separou esse tempo num dia cheio, ele não é luxo de quem tem a agenda vazia.",
    passo: "Escolha o seu lugar de oração para as próximas manhãs: a cozinha, a varanda, o ponto de ônibus.",
    oracao: "Pai, o dia já vem cheio. Antes que todos me chamem, eu quero te ouvir. Guarda este pedacinho da manhã para {nome} e para o Senhor. Amém." },
  { ref: "Provérbios 16:9",
    reflexao: "Planejar é bom, e a Bíblia não reclama de quem planeja. Ela só lembra que o plano é nosso e o passo é de Deus. Isso tira um peso: se o caminho mudar no meio do ano, não quer dizer que tudo deu errado. Pode ser só uma curva que não estava no seu papel.",
    passo: "Escreva um plano deste ano e, ao lado dele, a frase: \"Senhor, dirige os meus passos\".",
    oracao: "Senhor, estes são os planos de {nome}. Alguns são grandes, outros são simples. Dirige os meus passos, também quando o caminho mudar. Amém." },
  { ref: "Salmo 90:12",
    reflexao: "Contar os dias não é ter pressa. É perceber que cada um deles vale. Moisés não pediu mais tempo: pediu um coração sábio para usar o tempo que tinha. Muita coisa que parece urgente hoje não vai fazer falta em dezembro. E uma conversa de dez minutos com alguém pode fazer.",
    passo: "Dê dez minutos do seu dia para uma pessoa, sem o celular na mão.",
    oracao: "Senhor, ensina {nome} a contar os dias. Mostra o que é importante de verdade e me dá coragem para deixar o resto esperar. Amém." },
  { ref: "Josué 24:15",
    reflexao: "Josué não disse que a casa dele era perfeita. Disse a quem ela ia servir. É uma decisão, e decisão se renova: na mesa, no jeito de falar, no perdão pedido depois da briga. Ninguém serve a Deus em casa por um dia de festa. É nos dias comuns.",
    passo: "Ore hoje pelo nome de cada pessoa que mora com você, ou da família que está longe.",
    oracao: "Senhor, {nome} e esta casa são teus. Cuida de cada um pelo nome. Que a paz comece por mim. Amém." },
  { ref: "Colossenses 3:23",
    reflexao: "Paulo escreveu isso para gente que fazia trabalho pesado e sem reconhecimento. Lavar, carregar, servir. Ele não disse que o trabalho era pequeno: disse para quem ele estava sendo feito. A louça de hoje, a planilha, a faxina, o cuidado com alguém. Deus vê o que ninguém agradece.",
    passo: "Escolha a tarefa mais chata do dia e faça essa primeiro, como quem faz para o Senhor.",
    oracao: "Senhor, recebe o trabalho de {nome}, também a parte que ninguém vê. Dá força para as minhas mãos e alegria para o meu coração. Amém." },
];

// Temas que a pessoa pode só tocar. "pistas" ajudam a achar o tema quando a IA não está disponível.
window.TEMAS = [
  { id: "gratidao", nome: "Gratidão", ref: "Salmo 103:2", pistas: "gratid|agradec|obrigad|feliz|alegr|consegui|passou n|aprovad|vitoria|deu certo|nasceu",
    reflexao: "Neste salmo, Davi conversa com a própria alma: \"não te esqueças\". Ele sabia que a gente lembra fácil do que faltou e esquece rápido do que chegou. Gratidão é memória treinada. O dia bom de hoje pode virar força num dia difícil, se você guardar.",
    passo: "Escreva no caderno três coisas boas de hoje, com detalhes, para reler depois.",
    oracao: "Senhor, sou eu, {nome}, e hoje eu só quero agradecer. Pelo que deu certo, por quem esteve comigo e pelo que eu nem percebi. Não me deixes esquecer. Amém." },
  { id: "cansaco", nome: "Cansaço", ref: "Mateus 11:28-29", pistas: "cansa|exaust|sobrecarreg|nao aguento|esgotad|sem forca|sem energia|correria",
    reflexao: "Jesus não disse \"venham quando estiverem melhores\". Chamou justamente quem estava sem forças. Ele também não mandou fazer mais uma coisa: ofereceu carregar junto. Descansar não é falhar com quem precisa de você. É lembrar que o peso do mundo nunca foi seu.",
    passo: "Tire uma tarefa da lista de hoje. Uma só, sem culpa.",
    oracao: "Jesus, aqui está {nome}, sem muita força para falar. Eu entrego o que estou carregando sem ajuda. Ensina o meu corpo e o meu coração a descansar em ti. Amém." },
  { id: "ansiedade", nome: "Ansiedade", ref: "Filipenses 4:6-7", pistas: "ansi|preocup|nervos|insonia|nao consigo dormir|medo|entrevista|prova|aflit|angusti",
    reflexao: "Paulo escreveu isto preso, sem saber como seria o dia seguinte. Ele não manda fingir calma. Manda transformar a preocupação em pedido, com nome e detalhe, e entregar. A paz de que ele fala não depende de já ter a resposta: ela guarda o coração enquanto a resposta não vem.",
    passo: "Diga em voz alta a sua maior preocupação de hoje, começando com \"Senhor, eu te entrego\".",
    oracao: "Senhor, tu sabes o que não sai da cabeça de {nome}. Eu te entrego isso agora, do jeito que está. Guarda o meu coração e a minha mente em Cristo Jesus. Amém." },
  { id: "decisao", nome: "Uma decisão", ref: "Tiago 1:5", pistas: "decis|decidir|escolh|nao sei se|nao sei o que fazer|duvida|mudar de|aceitar|proposta",
    reflexao: "Tiago diz que Deus dá sabedoria \"sem repreender\". Ele não vai achar a sua dúvida boba nem perguntar por que você demorou a pedir. Sabedoria costuma chegar aos poucos: numa conversa, num conselho, na paz que fica depois de orar mais de uma vez. Não precisa ser hoje.",
    passo: "Anote as opções e converse com uma pessoa madura na fé antes de decidir.",
    oracao: "Senhor, {nome} precisa de sabedoria. Mostra o que eu não estou vendo, fecha o que não for bom e me dá paciência para não decidir no susto. Amém." },
  { id: "doenca", nome: "Alguém doente", ref: "Salmo 46:1", pistas: "doent|hospital|cirurgia|exame|cancer|internad|tratamento|uti|diagnostic|medico",
    reflexao: "\"Socorro oportuno\" quer dizer ajuda na hora em que se precisa dela. No corredor do hospital, na espera do exame, na madrugada sem dormir. O salmo não promete que a angústia não vem. Diz que, quando ela vem, existe um lugar para se abrigar. E quem cuida também precisa de abrigo.",
    passo: "Mande uma mensagem curta para a pessoa: \"Estou orando por você agora\". E siga com ela o que o médico orientou.",
    oracao: "Senhor, sê refúgio para quem está doente e para {nome}, que está ao lado. Dá sabedoria aos médicos, alívio na dor e companhia nas horas longas. Amém." },
  { id: "filhos", nome: "Filhos", ref: "Números 6:24-26", pistas: "filh|neto|neta|crianca|menino|menina|adolescente|bebe|gravid",
    reflexao: "Essa bênção foi dita sobre um povo inteiro no meio do deserto, longe de casa e sem saber o caminho. Continua boa para dizer sobre um filho de qualquer idade: o que dorme no quarto ao lado e o que já saiu e quase não liga. Você não consegue ir junto a todo lugar. A bênção vai.",
    passo: "Diga essa bênção hoje sobre os seus filhos, pelo nome, mesmo que eles não estejam por perto.",
    oracao: "Senhor, abençoa e guarda os que {nome} ama. Faz o teu rosto brilhar sobre eles. Onde eu não alcanço, o Senhor alcança. Dá a eles a tua paz. Amém." },
  { id: "saudade", nome: "Saudade de alguém", ref: "João 11:35", pistas: "saudade|faleceu|morreu|morte|luto|partiu|enterro|perdi (meu|minha)|velorio",
    reflexao: "É um dos versículos mais curtos da Bíblia. Jesus sabia que ia encontrar Lázaro de novo, e mesmo assim chorou diante do túmulo do amigo. Ele não apressou ninguém nem disse que era falta de fé. A saudade não é o contrário da esperança. É o amor que continua sem ter para onde ir.",
    passo: "Conte hoje a alguém uma lembrança boa dessa pessoa.",
    oracao: "Jesus, tu também choraste por um amigo. Fica com {nome} nesta saudade. Eu te agradeço pela vida de quem eu amo e pela esperança que o Senhor nos deu. Amém." },
  { id: "dinheiro", nome: "Dinheiro", ref: "Mateus 6:34", pistas: "dinheiro|conta|divida|aluguel|boleto|desempreg|salario|emprego|financ|pagar",
    reflexao: "Jesus falou isso para gente que não tinha certeza do pão do dia seguinte. Ele não disse que a conta não existe. Disse que o medo de amanhã não paga a conta e ainda gasta a força de hoje. Um dia de cada vez também é um jeito de organizar a casa: o que dá para resolver hoje, hoje.",
    passo: "Coloque no papel o que vence nesta semana e escolha uma conta para negociar ou resolver.",
    oracao: "Pai, tu conheces as contas de {nome}. Dá sabedoria para cada decisão, portas de trabalho honesto e calma para resolver uma coisa por vez. O pão nosso de cada dia nos dá hoje. Amém." },
  { id: "casamento", nome: "Casamento", ref: "Efésios 4:2-3", pistas: "marido|esposa|casament|conjuge|namorad|noiv|separa|divorc",
    reflexao: "Paulo usa a palavra \"tolerando\", que é bem pouco romântica e muito verdadeira. Amor de todo dia inclui paciência com a toalha no lugar errado e com o silêncio depois do trabalho. Guardar a unidade dá trabalho, e o trabalho é dos dois. Você pode começar pela parte que é sua.",
    passo: "Faça hoje um elogio sincero, sem emendar nenhuma cobrança.",
    oracao: "Senhor, cuida deste relacionamento. Dá a {nome} humildade para ouvir, coragem para falar com calma e sabedoria para saber a hora de cada coisa. Amém." },
  { id: "recomeco", nome: "Recomeço", ref: "Isaías 43:18-19", pistas: "recome|comecar de novo|nova fase|passado|errei|arrepend|culpa|virar a pagina|ano novo",
    reflexao: "O povo que ouviu isso estava longe de casa, vivendo de lembranças. Deus não mandou apagar a história deles. Mandou não morar nela. A coisa nova aparece como um caminho no deserto: começa estreito, sem placa, e a gente só vê o próximo trecho. Já serve para andar.",
    passo: "Escolha um passo pequeno que o seu eu de seis meses atrás não daria. Dê esse passo hoje.",
    oracao: "Senhor, {nome} quer recomeçar. Perdoa o que ficou para trás e me ensina a não morar lá. Abre os meus olhos para o caminho que o Senhor já está fazendo. Amém." },
];
window.TEMA_GERAL = { id: "geral", nome: "Sem tema", ref: "Romanos 8:26",
  reflexao: "Tem dia em que a gente não sabe explicar o que está sentindo, nem para nós mesmos. Paulo conhecia isso. Ele diz que, quando faltam as palavras, o Espírito ora por nós. A oração não precisa sair bonita nem completa para chegar. A linha que você escreveu já é um começo.",
  passo: "Fique um minuto em silêncio e respire devagar. Se vier uma palavra só, ore essa palavra.",
  oracao: "Senhor, {nome} não sabe bem como orar hoje. O Senhor conhece o que eu escrevi e o que eu não consegui escrever. Fica comigo neste dia. Amém." };

// Desabafo grave: não passa pela IA. Texto para revisar também com profissional de saúde mental.
window.CUIDADO = {
  crise: {
    pistas: /\b(me matar|suicid\w*|tirar (a )?minha (propria )?vida|acabar com (a )?minha vida|nao quero (mais )?(viver|existir|estar viv[oa])|(quero|queria|vontade de) morrer(?! de (rir|vergonha|calor|medo|saudade|fome|amores|cansaco|frio))|queria estar mort[oa]|melhor (se eu )?(morrer|morresse)|sumir (do mundo|para sempre)|me cortar|me machucar|desistir da vida|nao vale a pena viver)\b/,
    titulo: "Antes da oração, fale com alguém agora",
    texto: "O que você escreveu é importante, e você não precisa atravessar isso sem companhia. Tem gente pronta para ouvir neste momento, sem julgar.",
    contatos: [["188", "CVV", "Ligação gratuita, 24 horas, em todo o Brasil. Também por chat em cvv.org.br."],
               ["192", "SAMU", "Se existe perigo agora, ligue ou vá ao pronto-socorro mais próximo."]],
    depois: "Avise também uma pessoa de confiança: alguém da família, da igreja, da vizinhança. Pode ser só: \"não estou bem, fica comigo?\"",
    oracao: "Senhor, fica perto de {nome} agora e me ajuda a pedir ajuda. Amém." },
  violencia: {
    pistas: /\b(me bat(e|ia|eu|eram|em|endo)(?! (um|uma|aquel\w*|esse|essa|saudade\w*|tristeza|medo|desanimo|cansaco|sono|fome|ansiedade|vontade|culpa))|me agred\w*|apanhei|apanho dele|me ameac\w*|me empurr\w*|me enforc\w*|medo do meu (marido|companheiro|namorado|pai|ex)(?! (perder|perca|ficar|fique|morrer|morra|adoecer|nao|ir|sair|estar|viajar|cair|piorar))|abus\w* (de mim|sexual\w*)|fui (estuprad|abusad)\w*|bate (em mim|nos meus filhos|nas criancas))\b/,
    titulo: "A sua segurança vem primeiro",
    texto: "Violência não é vontade de Deus para ninguém. Orar e perdoar nunca significam continuar em perigo. O que está acontecendo não é culpa sua.",
    contatos: [["190", "Polícia", "Se há perigo agora."],
               ["180", "Central de Atendimento à Mulher", "Gratuito, 24 horas. Orienta e recebe denúncia, e você não precisa se identificar."],
               ["100", "Disque Direitos Humanos", "Para violência contra criança, pessoa idosa ou com deficiência."]],
    depois: "Se puder, vá para perto de alguém de confiança e conte o que está acontecendo.",
    oracao: "Senhor, cuida de {nome}. Mostra um caminho seguro e pessoas em quem confiar. Amém." },
};

// Ajudantes usados pelo app e pela página de vendas
window.simples = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\s+/g, " ");
window.temaDe = id => TEMAS.find(t => t.id === id) || TEMA_GERAL;
window.temaDoTexto = texto => TEMAS.find(t => new RegExp(`\\b(${t.pistas})`).test(simples(texto))) || TEMA_GERAL;
window.desabafoGrave = texto => ["crise", "violencia"].find(k => CUIDADO[k].pistas.test(simples(texto)));
