// Testa a página de vendas no Chromium com servidor, Kiwify e IA simulados. Nada sai para a internet.
// Uso: node ferramentas/testar_site.js   (precisa do Playwright; TELAS=pasta guarda as capturas)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const SITE = path.resolve(__dirname, '../site') + '/', OUT = (process.env.TELAS || require('os').tmpdir()) + '/', URL_ = 'https://manha.teste/';
const TIPO = { html: 'text/html', css: 'text/css', js: 'text/javascript' };
let ok = 0, bad = 0; const t = (n, c, x = '') => { c ? ok++ : (bad++, console.log('FALHOU', n, x)); };
const SEGREDO = 'minha irmã Zulmira está doente';
const boa = { v: 7, reflexao: 'A Zulmira está no seu coração hoje, e dá para sentir o peso disso.', passo: 'Ligue para ela.', oracao: 'Senhor, cuida da Zulmira. Amém.', lembrete: { resumo: 'a Zulmira', pergunta: 'Como está a Zulmira?', dias: 3 } };
const cfgTeste = s => s.replace('CHECKOUT_MENSAL: ""', 'CHECKOUT_MENSAL: "https://pay.kiwify.com.br/MENSAL1"').replace('CHECKOUT_ANUAL: ""', 'CHECKOUT_ANUAL: "https://pay.kiwify.com.br/ANUAL1"').replace('PIXEL: ""', 'PIXEL: "123"');
(async () => {
  const b = await chromium.launch();
  const abrir = async ({ api = boa, status = 200, cfg = true, q = '', hoje = '2026-12-28T10:00:00', claude, v = [390, 844] } = {}) => {
    const c = await b.newContext({ viewport: { width: v[0], height: v[1] }, reducedMotion: 'reduce' }), p = await c.newPage();
    Object.assign(p, { erros: [], pedidos: [], eventos: [], fora: [], kiwify: [] });
    p.on('pageerror', e => p.erros.push(e.message));
    await p.clock.setFixedTime(new Date(hoje));
    await c.route('**/*', async r => {
      const u = new URL(r.request().url()), corpo = r.request().postData() || '';
      if (u.origin + '/' === URL_) { const f = u.pathname === '/' ? 'index.html' : u.pathname.slice(1); let s = fs.readFileSync(SITE + f, 'utf8'); if (f === 'config.js' && cfg) s = cfgTeste(s); return r.fulfill({ contentType: TIPO[f.split('.').pop()], body: s }); }
      if (u.pathname === '/api/evento') { p.eventos.push(corpo); return r.fulfill({ body: '{}' }); }
      if (u.pathname === '/api/manha/amostra') { if (r.request().method() === 'OPTIONS') return r.fulfill({ headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*' } }); p.pedidos.push(JSON.parse(corpo)); return r.fulfill({ status, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify(api) }); }
      if (u.host === 'pay.kiwify.com.br') { p.kiwify.push(u); return r.fulfill({ contentType: 'text/html', body: 'kiwify' }); }
      if (/fonts\.g/.test(u.host)) return r.continue().catch(() => {});
      p.fora.push(u.href + corpo); return r.fulfill({ contentType: 'text/javascript', body: '' });
    });
    if (claude) await p.addInitScript(m => { const s = async () => ({}); s.json = async (i, o) => { window.__p = i; if (m.code) throw m; o.onText({ text: JSON.stringify(m).slice(0, 60), delta: '' }); return m; }; window.claude = { use: async () => s }; }, claude);
    await p.goto(URL_ + q); return p;
  };
  const escrever = async (p, x, nome = 'ana maria', aceite = true) => { await p.fill('#texto', x); if (nome) await p.fill('#nome', nome); if (aceite) await p.check('#aceite'); await p.click('#enviar'); await p.waitForFunction(() => !document.querySelector('#enviar').disabled); };
  const res = p => p.innerText('#resposta'), erro = p => p.innerText('#erro');

  // formulário
  let p = await abrir({ q: '?utm_source=facebook&utm_campaign=virada' });
  t('titulo da virada', /pé direito/.test(await p.innerText('h1'))); t('aceite escondido', !await p.isVisible('#aceite'));
  await p.click('#enviar'); t('vazio', /Escreva uma linha/.test(await erro(p)));
  await escrever(p, SEGREDO, '', false); t('sem nome', /primeiro nome/.test(await erro(p)));
  await escrever(p, SEGREDO, 'ana', false); t('sem autorizacao', /autorização/.test(await erro(p)) && !p.pedidos.length);
  await escrever(p, SEGREDO);
  t('pedido ao servidor', p.pedidos.length === 1 && p.pedidos[0].nome === 'Ana' && p.pedidos[0].texto === SEGREDO && p.pedidos[0].aceite === true && /^cm/.test(p.pedidos[0].ref), p.pedidos);
  t('resposta', /Salmo 46:1/.test(await res(p)) && /cuida da Zulmira/.test(await res(p))); t('ponte com lembrete', /na quinta-feira chegaria esta pergunta: “Como está a Zulmira\?”/.test(await res(p)), await res(p));
  await p.screenshot({ path: OUT + 'site-resposta.png' });
  await escrever(p, SEGREDO); await escrever(p, SEGREDO); t('limite gratis', p.pedidos.length === 2 && /já foram usadas/.test(await erro(p)));
  await p.fill('#texto', ''); await p.click('#temas button >> nth=1'); await p.click('#enviar'); t('tema nao usa servidor', p.pedidos.length === 2 && /Mateus 11:28/.test(await res(p)) && /aqui está Ana/.test(await res(p)) && /cansaço/.test(await res(p)));
  // compra
  const ref = p.pedidos[0].ref;
  await p.click('#comprar'); await p.waitForURL(/kiwify/); let u = p.kiwify[0]; t('mensal', u.pathname === '/MENSAL1' && u.searchParams.get('sck') === ref && u.searchParams.get('utm_campaign') === 'virada' && u.searchParams.get('utm_source') === 'facebook', u.href);
  await p.goBack(); await p.check('[value=anual]'); t('rotulo anual', /R\$\s127 por ano/.test(await p.innerText('#comprar'))); await p.click('#comprar'); await p.waitForURL(/ANUAL1/); t('origem guardada', p.kiwify[1].searchParams.get('utm_campaign') === 'virada', p.kiwify[1].href);
  const tudo = p.eventos.join() + p.fora.join() + p.kiwify.join(); t('nada do texto vaza', !/Zulmira|doente|"?ana/i.test(decodeURIComponent(tudo)), tudo.slice(0, 400));
  t('eventos', ['Entrou', 'Escreveu', 'AmostraPronta', 'CheckoutMensal', 'CheckoutAnual'].every(e => p.eventos.join().includes(`"${e}"`)), p.eventos); t('sem erros', !p.erros.length, p.erros);
  // servidor fora, resposta estranha, cuidado
  p = await abrir({ status: 500 }); await escrever(p, 'estou exausta'); t('servidor fora', /Mateus 11:28/.test(await res(p))); t('falha nao gasta amostra', await p.evaluate(() => !localStorage.manha_gratis));
  for (const [n, api] of [['v inexistente', { ...boa, v: 999 }], ['sem oracao', { ...boa, oracao: '' }], ['lista', []]]) { p = await abrir({ api }); await escrever(p, 'estou exausta'); t('ruim ' + n, /Mateus 11:28/.test(await res(p)) && !p.erros.length, await res(p) + p.erros); }
  p = await abrir({ api: { ...boa, reflexao: '<img src=x onerror=alert(1)>' } }); await escrever(p, '<b>oi</b>'); t('sem html', await p.evaluate(() => !document.querySelector('#resposta img, #resposta q b')));
  p = await abrir({ api: { cuidado: 'violencia' } }); await escrever(p, 'algo'); t('cuidado do servidor', /180/.test(await res(p)) && !/Quero isto/.test(await res(p)));
  p = await abrir(); await escrever(p, 'Não quero mais viver', '', false); t('crise sem nome, sem oferta, sem servidor', /188/.test(await res(p)) && /perto de mim/.test(await res(p)) && !/Quero isto/.test(await res(p)) && !p.pedidos.length, await res(p)); await p.screenshot({ path: OUT + 'site-cuidado.png' });
  // datas
  for (const [d, h, jan, ini] of [['2027-01-03T23:50:00', /pé direito/, true, /segunda-feira, 4 de janeiro/], ['2027-01-04T06:00:00', /21 manhãs/, true, /amanhã, às 6h/], ['2027-01-24T22:00:00', /21 manhãs/, true, /amanhã/], ['2027-01-25T08:00:00', /Escreva uma linha/, false, /amanhã/]]) { p = await abrir({ hoje: d }); t('data ' + d, h.test(await p.innerText('h1')) && await p.isVisible('.janeiro') === jan && ini.test(await p.innerText('#inicio-texto')), await p.innerText('h1') + await p.innerText('#inicio-texto')); }
  p = await abrir({ q: '?titulo=2' }); t('titulo por link', /21 manhãs/.test(await p.innerText('h1')));
  t('calendario', await p.evaluate(() => new Date(2027, 0, 4).getDay() === 1 && document.querySelectorAll('.calendario b').length === 21 && [...document.querySelectorAll('.calendario b')].pop().textContent === '24'));
  // sem checkout configurado e dentro do claude.ai
  p = await abrir({ cfg: false }); await p.click('#comprar'); t('sem checkout', /ainda não abriram/.test(await p.innerText('#aviso-compra')));
  const ia = { cuidado: 'nenhum', versiculo: 61, reflexao: 'palavra '.repeat(55).trim() + '.', passo: 'Ore.', oracao: 'Senhor, ' + 'palavra '.repeat(38).trim() + '. Amém.', lembrete: null };
  p = await abrir({ claude: ia, cfg: false }); await escrever(p, SEGREDO); t('claude', /Filipenses 4:6-7/.test(await res(p)) && !p.pedidos.length && !p.eventos.length && await p.evaluate(() => __p.includes('Zulmira') && !__p.includes('undefined')), await res(p)); await p.click('#comprar'); t('previa', /Prévia/.test(await p.innerText('#aviso-compra'))); t('erros claude', !p.erros.length, p.erros);
  p = await abrir({ claude: { code: 'not_granted' } }); await escrever(p, 'estou exausta'); t('claude negado', /Mateus 11:28/.test(await res(p)));
  // privacidade, larguras e alvos
  p = await abrir({ q: 'privacidade.html' }); t('privacidade', /contato@/.test(await p.innerText('main')) && await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  for (const w of [320, 360, 390, 720, 960, 1280, 1600]) {
    p = await abrir({ v: [w, 844] }); await escrever(p, SEGREDO); await p.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; }));
    const s = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]); t('rolagem ' + w, s[0] <= s[1], s);
    const sob = await p.evaluate(() => { const a = document.querySelector('.dizer p').getBoundingClientRect().bottom, c = document.querySelector('.cena').getBoundingClientRect(); return innerWidth < 960 ? a - c.top : 0; }); t('texto sobre a casa ' + w, sob <= 1, sob);
    const peq = await p.evaluate(() => [...document.querySelectorAll('button,.botao,summary,.topo a,footer a,input[type=text]')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 41).map(e => e.textContent + e.getBoundingClientRect().height)); t('alvos ' + w, !peq.length, peq);
    if ([390, 720, 1280].includes(w)) { await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(150); await p.screenshot({ path: OUT + `site-${w}.png` }); await p.screenshot({ path: OUT + `site-${w}-tudo.png`, fullPage: true }); }
  }
  console.log(ok, 'ok', bad, 'falhas'); await b.close();
})();
