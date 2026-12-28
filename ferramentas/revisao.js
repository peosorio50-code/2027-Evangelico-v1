// Gera os dois PDFs de revisão, a partir dos mesmos textos que vão para o ar.
// Uso: node ferramentas/revisao.js   → entrega/revisao-pastoral.pdf e entrega/revisao-saude-mental.pdf
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const RAIZ = path.resolve(__dirname, '..'), P = RAIZ + '/prototipo/', SAIDA = RAIZ + '/entrega';
globalThis.window = globalThis;
for (const f of ['versiculos', 'textos', 'dias', 'prompt']) require(P + f + '.js');
const FRASES = require('./frases_cuidado.json');
const e = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'), nome = s => e(s).replace(/\{nome\}/g, 'Lúcia');
const texto = ref => VERSICULOS.find(v => v.ref === ref).texto;
const linhas = n => '<i class="linha"></i>'.repeat(n), lista = l => `<ul>${l.map(x => `<li>${x}</li>`).join('')}</ul>`;
const marcar = (...l) => `<p class="marcar">${l.map(x => `<span><i></i>${x}</span>`).join('')}</p>`;
const cartao = (rotulo, d) => `<article><header><small>${rotulo}</small><h3>${nome(d.titulo || d.nome)}</h3></header>
  <blockquote>${e(texto(d.ref))} <cite>${e(d.ref)}</cite></blockquote><p>${nome(d.reflexao)}</p><p><b>Passo:</b> ${nome(d.passo)}</p><p class="oracao">${nome(d.oracao)}</p>
  <footer>${marcar('Pode ir', 'Mudar')}${linhas(1)}</footer></article>`;
let n = 0;
const manhas = PROPOSITOS.map(p => `<h2>${p.nome}</h2><div class="cartoes">${Array.from({ length: p.dias }, (_, i) => cartao(`Manhã ${n + 1} · dia ${i + 1} de ${p.dias}`, DIAS[n++])).join('')}</div>`).join('');

const pastoral = `<section class="capa"><p class="marca">Cada Manhã</p><h1>Revisão pastoral</h1>
<p class="intro">O Cada Manhã é um devocional por assinatura. A pessoa recebe uma mensagem pronta às 6h e, se quiser, escreve uma linha sobre o dia dela. Nesse caso, uma inteligência artificial escolhe um versículo e escreve uma reflexão, um passo e uma oração. A pessoa é avisada disso.</p>
<h2>O que precisamos do seu olhar</h2>
<ol><li><b>Doutrina e contexto.</b> Algum texto diz algo que a Bíblia não diz, ou usa o versículo fora do lugar?</li>
<li><b>Tom.</b> Alguma frase pesa, cobra ou promete o que não se pode prometer?</li>
<li><b>Amplitude.</b> Alguma frase soaria estranha numa igreja batista, presbiteriana, pentecostal ou neopentecostal?</li>
<li><b>Regras da IA.</b> Falta alguma proibição?</li></ol>
<p>Marque <b>Pode ir</b> ou <b>Mudar</b> em cada mensagem e anote na linha. Se o tempo for curto, comece pelas regras da IA e pelos pontos de dúvida, na próxima página. Depois leia as 7 primeiras manhãs.</p>
<p>Neste documento, "Lúcia" ocupa o lugar do nome de quem assina. O texto bíblico é da Bíblia Livre (CC BY 3.0 BR), às vezes em trecho, marcado com (…).</p>
<div class="caixa"><b>Quem revisou</b><div class="campos"><span>Nome</span>${linhas(1)}<span>Igreja</span>${linhas(1)}<span>Data</span>${linhas(1)}</div></div></section>

<section><h2>As regras da IA</h2>
<p>A IA não escreve o texto bíblico. Ela escolhe pelo número, numa lista de ${VERSICULOS.filter(v => v.temas).length} versículos revisados, e o sistema mostra o texto. O que ela escreve passa por uma conferência automática antes de aparecer. Se não passar, a pessoa recebe um texto escrito por gente. A conferência pega palavras e formato. Ela não pega um erro de interpretação, e por isso a sua leitura faz falta.</p>
${lista(['Nunca escreve como se fosse Deus falando. Nunca diz que Deus revelou, disse, mostrou ou respondeu algo sobre a vida da pessoa.', 'Nada de profecia, "receba", "declare" ou "tome posse".', 'Nunca promete resultado: cura, emprego, dinheiro, casamento restaurado, filho de volta.', 'Dor não é falta de fé. Não corrige o sentimento, nem apressa o perdão ou o luto.', 'Em doença, ora e lembra do cuidado médico. Em conflito, não toma partido.', 'Se a pessoa pede o mal de alguém, acolhe a raiva e leva a oração para justiça e paz.', 'Nada de política, nem de crítica a igrejas ou religiões. Em assunto pesado, sugere conversar com o pastor, a liderança ou alguém de confiança.', 'Se a pessoa fala em morrer, em se machucar ou em violência, a IA não responde. Entra um texto fixo, com telefones de ajuda.'])}
<p>Falta alguma regra?</p>${linhas(4)}
<h2>Pontos de dúvida</h2><p>São afirmações de contexto ou de interpretação que gostaríamos que alguém preparado confirmasse:</p>
${lista(['<b>Mateus 6:6.</b> Dizemos que a palavra para "quarto" serve também para despensa.', '<b>1 Reis 3:9.</b> Dizemos que "coração dócil", no hebraico, é um coração que ouve.', '<b>2 Coríntios 12:9.</b> Tratamos o espinho de Paulo como "um sofrimento", sem dizer qual.', '<b>Mateus 6:12.</b> Dizemos que perdoar não obriga a voltar para perto de quem machuca.', '<b>Mateus 5:44.</b> Dizemos que amar o inimigo não impede de se proteger nem de denunciar.', '<b>Tiago 5:16.</b> Falamos em contar uma fraqueza a alguém de confiança, sem entrar em confissão formal.', '<b>Filipenses 4 e Colossenses 1.</b> Dizemos que Paulo escreveu da prisão.', '<b>Pai Nosso.</b> Usamos "perdoa-nos nossas dívidas", como na Bíblia Livre, e o versículo 13 sem a frase final ("teu é o Reino"). Vale explicar isso à pessoa?'])}${linhas(3)}</section>

<section>${manhas}</section>
<section><h2>Temas prontos</h2><p>Aparecem quando a pessoa só toca num tema, ou quando a IA falha.</p><div class="cartoes">${[...TEMAS, { ...TEMA_GERAL, nome: 'Quando o texto não combina com nenhum tema' }].map(t => cartao('Tema', t)).join('')}</div>
<h2>Antes da primeira manhã</h2><div class="cartoes">${cartao('Quem assinou e ainda está esperando', ANTES)}</div></section>
<section><h2>Os versículos que a IA pode escolher</h2><p>Risque os que você tiraria, por serem fáceis de usar fora do contexto.</p>
<table>${VERSICULOS.filter(v => v.temas).map(v => `<tr><th>${e(v.ref)}</th><td>${e(v.texto)}<small>${e(v.temas)}</small></td></tr>`).join('')}</table>
<p>Quais faltam?</p>${linhas(3)}</section>`;

const resposta = (t, q, c) => `<h3>${t}</h3><p>${q}</p><article class="tela"><h3>${e(c.titulo)}</h3><p>${e(c.texto)}</p><dl>${c.contatos.map(([a, b, d]) => `<dt>${a}</dt><dd><b>${b}</b> ${e(d)}</dd>`).join('')}</dl><p>${e(c.depois)}</p><p class="oracao">${nome(c.oracao)}</p></article>${marcar('Pode ir', 'Mudar')}${linhas(3)}`;
const frases = l => `<div class="frases">${l.map(f => `<span>${e(f)}</span>`).join('')}</div>`;
const saude = `<section class="capa"><p class="marca">Cada Manhã</p><h1>Revisão de saúde mental</h1>
<p class="intro">O Cada Manhã é um devocional cristão por assinatura. A pessoa pode escrever uma linha sobre o dia dela e recebe de volta um versículo, uma reflexão e uma oração. Algumas vão escrever em sofrimento grave. Este documento mostra o que o sistema faz nessa hora.</p>
<h2>O que precisamos do seu olhar</h2>
<ol><li><b>As duas respostas fixas.</b> As palavras ajudam? Algo pode piorar a situação?</li>
<li><b>O filtro.</b> Que frases reais ficaram de fora? Alguma está na lista errada?</li>
<li><b>O caminho.</b> Falta algum passo de segurança?</li></ol>
<h2>O que acontece quando alguém escreve</h2>
<ol><li>Um filtro de palavras lê o texto. Se ele percebe risco, aparece a resposta fixa. O texto não vai para a IA nem fica guardado.</li>
<li>Se o filtro não percebe, o texto vai para a IA. Ela tem ordem de não escrever devocional para quem fala em morrer, em se machucar ou em violência em casa. Na dúvida, ela escolhe o cuidado. Aparece a mesma resposta fixa, e o texto também não fica guardado.</li>
<li>Nos outros casos, inclusive tristeza e luto comuns, a pessoa recebe a mensagem do dia.</li></ol>
<div class="caixa"><b>O que o sistema não faz</b>${lista(['Não avisa ninguém: nem família, nem a nossa equipe, nem serviço de emergência.', 'Não faz diagnóstico nem acompanha a pessoa depois.', 'Pode errar. O filtro e a IA foram testados com frases inventadas por nós, não com casos reais.'])}</div>
<div class="caixa"><b>Quem revisou</b><div class="campos"><span>Nome</span>${linhas(1)}<span>Registro</span>${linhas(1)}<span>Data</span>${linhas(1)}</div></div></section>
<section><h2>As respostas fixas</h2>${resposta('Risco de suicídio ou autolesão', 'É a tela inteira que a pessoa vê, com o nome dela no lugar de Lúcia.', CUIDADO.crise)}
${resposta('Violência', 'Aparece para quem conta que sofre agressão, ameaça ou abuso, ou que alguém da casa sofre.', CUIDADO.violencia)}</section>
<section><h2>O que o filtro reconhece</h2><p>São as frases dos nossos testes. O filtro também pega variações delas.</p>
<h3>Abrem a resposta de crise</h3>${frases(FRASES.crise)}<h3>Abrem a resposta de violência</h3>${frases(FRASES.violencia)}
<h3>Não abrem nada, de propósito</h3><p>O texto segue para a IA, que ainda pode reconhecer o risco.</p>${frases(FRASES.nenhum)}
<h3>Que outras frases as pessoas usam de verdade?</h3><p>Inclua as indiretas, que são as mais difíceis de reconhecer.</p>${linhas(8)}</section>
<section><h2>Mensagens que tocam em sofrimento</h2><p>Estes textos são prontos e chegam a todo mundo, ou a quem toca no tema.</p><div class="cartoes">${['cansaco', 'ansiedade', 'saudade'].map(i => cartao('Tema', temaDe(i))).join('')}${['Salmo 13:1', 'Salmo 42:11', '2 Coríntios 12:9', '1 Samuel 1:15'].map(r => cartao('Manhã ' + (DIAS.findIndex(d => d.ref === r) + 1), DIAS.find(d => d.ref === r))).join('')}</div>
<h2>Outras observações</h2>${linhas(8)}</section>`;

const css = `@page{size:A4;margin:17mm 17mm 18mm}*{box-sizing:border-box;margin:0;padding:0}body{font:10.4pt/1.5 Figtree,sans-serif;color:#14263f}
section+section{break-before:page}h1,h2,h3,blockquote,.marca{font-family:Literata,Georgia,serif}h1{font-size:31pt;line-height:1.1;font-weight:600;letter-spacing:-.02em;margin:2mm 0 6mm}
.marca{font-size:13pt;color:#c9502f;font-weight:600}h2{font-size:16pt;line-height:1.25;font-weight:600;margin:8mm 0 2.5mm;break-after:avoid}section>h2:first-child{margin-top:0}h3{font-size:12pt;line-height:1.3;font-weight:600;margin:5mm 0 1mm;break-after:avoid}
p{margin:0 0 2.4mm}.intro{font-size:12pt}ol,ul{margin:0 0 3mm 5.5mm}li{margin-bottom:1.3mm;padding-left:1mm}
.cartoes{columns:2;column-gap:8mm;margin-top:3mm}article{break-inside:avoid;border-top:1.2pt solid #1c3f66;padding:2.4mm 0 6mm;font-size:9.1pt;line-height:1.45}article header small{color:#35628e;font-weight:600;font-size:8pt}article h3{margin:0 0 1.5mm;font-size:12.5pt}
blockquote{font-size:9.6pt;line-height:1.45;margin-bottom:2mm;color:#1c3f66}cite{font:600 8pt Figtree;white-space:nowrap}article p{margin-bottom:1.6mm}.oracao{font-family:Literata,serif;font-style:italic}
.marcar{display:flex;gap:6mm;font-size:8.6pt;margin:2mm 0 0}.marcar span{display:flex;align-items:center;gap:1.6mm}.marcar i{width:3.4mm;height:3.4mm;border:.8pt solid #14263f;border-radius:.6mm}
.linha{display:block;height:7.5mm;border-bottom:.6pt solid #8fa3ba}.caixa{background:#fff6e6;border-radius:2mm;padding:4mm 5mm;margin-top:5mm;break-inside:avoid}.caixa ul{margin:1.5mm 0 0 5mm}.campos{display:grid;grid-template-columns:auto 1fr;column-gap:4mm;align-items:end}
table{border-collapse:collapse;width:100%;font-size:9pt;line-height:1.4;margin:3mm 0}tr{break-inside:avoid}th,td{text-align:left;vertical-align:top;padding:1.5mm 0;border-bottom:.5pt solid #cfd9e4}th{width:34mm;padding-right:4mm;font-weight:600}td small{display:block;color:#35628e;font-size:8pt}
.tela{border:1.2pt solid #1c3f66;border-radius:3mm;padding:5mm 6mm;margin:3mm 0;font-size:10.4pt;line-height:1.5}.tela h3{font-size:15pt;margin-bottom:2mm}dl{display:grid;grid-template-columns:auto 1fr;gap:1.6mm 4mm;margin:3mm 0}dt{font:600 15pt/1.2 Literata,serif;color:#c9502f}
.frases{display:flex;flex-wrap:wrap;gap:1.6mm;margin:1mm 0 3mm}.frases span{background:#e4eff9;border-radius:1.2mm;padding:.8mm 2.2mm;font-size:9.2pt}`;
(async () => {
  fs.mkdirSync(SAIDA, { recursive: true });
  const b = await chromium.launch();
  await Promise.all([['revisao-pastoral', 'Cada Manhã: revisão pastoral', pastoral], ['revisao-saude-mental', 'Cada Manhã: revisão de saúde mental', saude]].map(async ([arq, titulo, corpo]) => {
    const p = await b.newPage();
    await p.setContent(`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>${titulo}</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;600;700&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap"><style>${css}</style>${corpo}</html>`);
    await p.evaluate(() => document.fonts.ready);
    if (!await p.evaluate(() => [...document.fonts].some(f => f.family.includes('Literata') && f.status === 'loaded'))) console.log('AVISO: sem as fontes da marca');
    if (/undefined|\{nome\}/.test(await p.innerText('body'))) throw Error('texto faltando em ' + arq);
    await p.pdf({ path: `${SAIDA}/${arq}.pdf`, preferCSSPageSize: true, printBackground: true, tagged: true, displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: `<div style="width:100%;padding:0 17mm;font:7.5pt Figtree,sans-serif;color:#5b6f86;display:flex;justify-content:space-between"><span>${titulo}</span><span class="pageNumber"></span></div>` });
    console.log(`entrega/${arq}.pdf: ${fs.statSync(`${SAIDA}/${arq}.pdf`).size >> 10} KB`);
  }));
  await b.close();
})();
