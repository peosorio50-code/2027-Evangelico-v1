// Fotografa a página da assinante (site/manha.html) com uma resposta de exemplo. Salva em criativos/tela.png
const fs = require('fs'), path = require('path'), SITE = path.resolve(__dirname, '../site') + '/', TIPO = { html: 'text/html', css: 'text/css', js: 'text/javascript' };
const EXEMPLO = { nome: 'Ana', hoje: '2027-01-11', aceite: true, emails: true, comecou: true, orado: false, orados: 7, pode_escrever: false, dia: null, entradas: [], pedidos: [],
  entrada: { id: 1, estado: 'pronta', data: '2027-01-11', origem: 'ia', texto: 'Amanhã meu filho faz prova e eu não consigo dormir.', tema: null, ref: 'Salmo 46:1', verso: 'Deus é nosso refúgio e força; socorro oportuno nas angústias.', reflexao: 'Prova de filho também tira o sono da mãe.', passo: 'Ore por ele antes de deitar.', oracao: 'Senhor, amanhã o meu filho vai fazer essa prova. Dá a ele calma, memória e sono bom esta noite. O resultado eu deixo contigo. Amém.', pedido: null },
  assinatura: { ativa: true, status: 'ativo', plano: 'mensal', ate: '2027-02-04', inicio: '2027-01-04', guardado_ate: null } };
module.exports = async b => {
  const c = await b.newContext({ viewport: { width: 390, height: 869 }, deviceScaleFactor: 3, reducedMotion: 'reduce' }), p = await c.newPage();
  await c.route('**/*', r => { const u = new URL(r.request().url());
    if (u.host === 'cadamanha.teste') { const f = u.pathname.slice(1); return r.fulfill({ contentType: TIPO[f.split('.').pop()], body: fs.readFileSync(SITE + f) }); }
    if (u.pathname === '/api/manha/hoje') return r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*' }, body: JSON.stringify(EXEMPLO) });
    return r.continue().catch(() => {}); });
  await p.addInitScript(() => localStorage.setItem('manha_chave', 'x'.repeat(40)));
  await p.goto('https://cadamanha.teste/manha.html'); await p.waitForSelector('.amem'); await p.evaluate(() => document.fonts.ready);
  await p.addStyleTag({ content: '.topo{padding-top:30px!important}.ceu{height:262px!important}.ceu svg{transform:translateY(22px)}' }); await p.waitForTimeout(200);   // espaço para a borda do celular
  await p.screenshot({ path: __dirname + '/tela.png' }); await c.close();
};
if (require.main === module) (async () => { const b = await require('playwright').chromium.launch(); await module.exports(b); await b.close(); })();
