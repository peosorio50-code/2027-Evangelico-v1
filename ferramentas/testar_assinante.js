// Testa a página da assinante (manha.html) e a de obrigado no Chromium, contra o servidor de verdade com relógio e IA de mentira.
// Uso: PYTHON=venv/bin/python node ferramentas/testar_assinante.js PASTA_COM_O_SERVIDOR_PY   (TELAS=pasta guarda as capturas)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const RAIZ = path.resolve(__dirname, '..'), SITE = RAIZ + '/site/', OUT = (process.env.TELAS || require('os').tmpdir()) + '/', URL_ = 'https://manha.meuversiculo.online/', PORTA = process.env.PORTA || '8099', LOCAL = `http://127.0.0.1:${PORTA}`;
const TIPO = { html: 'text/html', css: 'text/css', js: 'text/javascript' };
let ok = 0, bad = 0; const t = (n, c, x = '') => { c ? ok++ : (bad++, console.log('FALHOU', n, typeof x === 'string' ? x.slice(0, 700) : x)); };
// Aplica o _headers como o Cloudflare Pages, para a política de segurança também ser testada
const REGRAS = fs.readFileSync(SITE + '_headers', 'utf8').split('\n').filter(l => l && !l.startsWith('#')).reduce((r, l) => { l.startsWith('/') ? r.push([l, {}]) : (r.at(-1)[1][l.slice(0, l.indexOf(':')).trim()] = l.slice(l.indexOf(':') + 1).trim()); return r; }, []);
const cabecalhos = c => Object.assign({}, ...REGRAS.filter(([p]) => c.startsWith(p.replace('*', ''))).map(x => x[1]));
const teste = async (acao, j = []) => (await fetch(`${LOCAL}/teste/${acao}`, { method: 'POST', body: JSON.stringify(j) })).json();
const kiwify = (evento, order, email, x = {}) => fetch(`${LOCAL}/webhook/kiwify/segredo`, { method: 'POST', body: JSON.stringify({ order_id: order, order_status: 'paid', webhook_event_type: evento, Product: { product_name: 'Cada Manhã' }, Customer: { first_name: 'Ana', email }, Commissions: { charge_amount: 1990 }, subscription_id: 'S-' + email, Subscription: { plan: { frequency: 'monthly' } }, ...x }) });
(async () => {
  const srv = spawn(process.env.PYTHON || 'python3', [RAIZ + '/servidor/teste_manha.py', process.argv[2], '--servir', PORTA], { stdio: ['ignore', 'pipe', 'inherit'], env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } });
  process.on('exit', () => srv.kill());
  await new Promise((r, x) => { srv.stdout.on('data', d => /no ar/.test(d) && r()); srv.on('exit', () => x(new Error('servidor de teste não subiu'))); });
  for (let i = 0; i < 50; i++) { try { if ((await fetch(LOCAL + '/health')).ok) break; } catch { } await new Promise(r => setTimeout(r, 200)); }
  const b = await chromium.launch();
  const contexto = async (o = {}) => {
    const c = await b.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce', ...o }); c.caiu = false; c.fora = [];
    await c.route('**/*', async r => {
      const q = r.request(), u = new URL(q.url());
      if (u.origin + '/' === URL_) { const f = u.pathname === '/' ? 'index.html' : /\./.test(u.pathname) ? u.pathname.slice(1) : u.pathname.slice(1) + '.html'; return r.fulfill({ contentType: TIPO[f.split('.').pop()] + '; charset=utf-8', headers: cabecalhos(u.pathname), body: fs.readFileSync(SITE + f) }); }
      if (u.host === 'api.mapadaalma.online') {
        if (c.caiu) return r.abort();
        const x = await fetch(LOCAL + u.pathname + u.search, { method: q.method(), headers: await q.allHeaders(), body: q.postData() || undefined }).catch(() => null);
        if (!x || c.caiu) return r.abort().catch(() => {});
        return r.fulfill({ status: x.status, headers: Object.fromEntries(x.headers), body: Buffer.from(await x.arrayBuffer()) }).catch(() => {});
      }
      if (/fonts\.g/.test(u.host)) return r.continue().catch(() => {});
      c.fora.push(u.href); return r.fulfill({ body: '' });
    });
    return c;
  };
  const pagina = async (c, caminho, hoje = '2026-12-28T10:00:00') => { const p = await c.newPage(); p.erros = []; p.on('pageerror', e => p.erros.push(e.message)); p.on('console', m => m.type() === 'error' && /Content Security|CORS/.test(m.text()) && p.erros.push(m.text())); await p.clock.setFixedTime(new Date(hoje)); await p.goto(URL_ + caminho); return p; };
  const visivel = (p, s) => p.waitForSelector(s, { state: 'visible', timeout: 5000 }).then(() => true, () => false), app = p => p.innerText('#app');
  const boa = (x = {}) => ({ cuidado: 'nenhum', versiculo: 7, reflexao: 'Você contou da entrevista de amanhã, e dá para sentir o quanto ela importa. O salmo diz que Deus é socorro bem presente. Bem presente quer dizer perto, na sala de espera e também na volta para casa.', passo: 'Antes de sair, respire e ore uma frase só.', oracao: 'Senhor, amanhã eu tenho essa entrevista e estou com medo. Dá a Ana calma para falar e paz para esperar a resposta. Amém.', lembrete: { resumo: 'a entrevista de amanhã', pergunta: 'Como foi a entrevista?', dias: 2 }, ...x });

  // compra → e-mail → aparelho novo
  await kiwify('order_approved', 'P1', 'ana@teste.com');
  let est = await teste('rodar'); const link = est.emails[0].html.match(/href="https:\/\/manha\.meuversiculo\.online\/(manha#l=[\w-]+)"/)[1];
  let c = await contexto(), p = await pagina(c, link);
  t('pede confirmação', await visivel(p, '#email') && /Confirme que é você/.test(await app(p))); t('link sai da barra', !/l=/.test(p.url()), p.url());
  await p.screenshot({ path: OUT + 'assinante-entrar.png' });
  await p.fill('#email', 'torto'); await p.click('#entrar-botao'); t('e-mail torto', /e-mail completo/.test(await p.innerText('#entrar-aviso')));
  await p.fill('#email', 'outra@teste.com'); await p.click('#entrar-botao'); await p.waitForFunction(() => /não é o e-mail/.test(document.querySelector('#entrar-aviso').textContent)); t('e-mail de outra pessoa', !await p.isVisible('#tela-hoje'));
  await p.fill('#email', 'Ana@Teste.com '); await p.click('#entrar-botao'); t('entrou', await visivel(p, '#tela-hoje'));
  t('antes de começar', /Bom dia, Ana/.test(await p.innerText('h1')) && /Salmo 130:5/.test(await app(p)) && /28 de dezembro de 2026/.test(await p.innerText('#data')), await app(p));
  await p.reload(); t('continua dentro', await visivel(p, '#tela-hoje'));
  // escrever: autorização, tema, IA, falha
  await p.click('#enviar'); t('vazio', /Escreva uma linha/.test(await p.innerText('#aviso')));
  await p.click('#temas button >> nth=0'); await p.click('#enviar'); await p.waitForFunction(() => /Para hoje: gratidão/i.test(document.querySelector('#mensagem').innerText)); t('tema sem autorização', true);
  await p.fill('#texto', 'Amanhã tenho uma entrevista e estou com medo'); t('aceite aparece', await p.isVisible('#aceite')); await p.click('#enviar'); t('exige aceite', /marque a autorização/.test(await p.innerText('#aviso')));
  await p.reload(); await visivel(p, '#tela-hoje'); t('rascunho guardado', /entrevista/.test(await p.inputValue('#texto')));
  await teste('ia', [null, null]); await p.check('#aceite'); await p.click('#enviar'); await p.waitForFunction(() => /Desta vez não consegui/.test(document.querySelector('#mensagem').innerText)); t('IA fora: conta a verdade', /Tentar de novo/.test(await app(p)));
  await teste('ia', [boa()]); await p.click('text=Tentar de novo com o que eu escrevi'); await p.waitForFunction(() => /Salmo 46:1/.test(document.querySelector('#mensagem').innerText));
  let x = await app(p); t('mensagem', /Para o que você escreveu: .*entrevista/.test(x) && /Eu pergunto como foi na quarta-feira/.test(x), x); t('fim da vez', !await p.isVisible('#escrever'));
  await p.screenshot({ path: OUT + 'assinante-hoje.png', fullPage: true });
  await p.click('.amem'); t('amém', await visivel(p, '.feito') && /A primeira manhã chega segunda-feira, 4 de janeiro/.test(await p.innerText('.feito')), await app(p));
  await p.click('text=Ver a mensagem pronta de hoje'); t('mensagem pronta', /Salmo 130:5/.test(await p.innerText('#mensagem'))); await p.click('text=Voltar à minha mensagem'); t('volta', /Salmo 46:1/.test(await p.innerText('#mensagem')));
  // caderno
  await p.click('#aba-caderno'); await p.fill('#novo-pedido', 'a viagem da Júlia'); await p.click('#novo button'); await p.waitForFunction(() => /viagem da Júlia/.test(document.querySelector('#caderno').innerText)); t('pedido', /eu pergunto no dia 4 de janeiro/.test(await p.innerText('#caderno')), await p.innerText('#caderno'));
  await p.fill('#novo-pedido', 'quero morrer'); await p.click('#novo button'); t('cuidado no pedido', await visivel(p, '.ajuda') && /188/.test(await app(p))); await p.screenshot({ path: OUT + 'assinante-cuidado.png' });
  await p.click('text=Voltar à mensagem do dia'); t('volta da ajuda', /Salmo 46:1/.test(await p.innerText('#mensagem')));
  await p.click('#aba-caderno'); await p.screenshot({ path: OUT + 'assinante-caderno.png', fullPage: true });
  await p.fill('#nome', '  ana paula '); await p.click('#conta form button'); await p.waitForFunction(() => /Ana Paula/.test(document.querySelector('h1').textContent)); t('nome', true);
  await p.click('text=Parar de receber'); t('para e-mail', await visivel(p, 'text=O e-mail da manhã está desligado')); await p.click('text=Voltar a receber'); await visivel(p, 'text=O e-mail da manhã está ligado');
  // dia seguinte, lembrete, conexão que cai
  await teste('hora', [2026, 12, 30, 7]); await p.close(); p = await pagina(c, 'manha', '2026-12-30T07:00:00'); await visivel(p, '#tela-hoje');
  x = await app(p); t('lembrete', /Há 2 dias você orou pela entrevista de amanhã/.test(x) && /Como foi a entrevista\?/.test(x), x); await p.screenshot({ path: OUT + 'assinante-lembrete.png' });
  await p.click('text=Foi respondido'); await p.waitForFunction(() => /Que bom\./.test(document.querySelector('#lembrete').innerText)); await p.click('#aba-caderno'); t('respondido', /Respondidos/i.test(await p.innerText('#caderno')) && /28 de dezembro/.test(await p.innerText('#caderno')), await p.innerText('#caderno'));
  await p.click('#aba-hoje'); await teste('demora', [4]); await teste('ia', [boa({ versiculo: 5 })]); await p.fill('#texto', 'hoje a internet caiu'); await p.click('#enviar'); t('espera', /Procurando um versículo/.test(await app(p))); await p.waitForTimeout(800); c.caiu = true; await p.waitForTimeout(4200); c.caiu = false;
  await p.waitForFunction(() => /internet caiu/.test(document.querySelector('#mensagem q')?.textContent || ''), null, { timeout: 15000 }); t('conexão caiu no meio: recupera a resposta', (await teste('rodar')).ia.filter(d => d.texto === 'hoje a internet caiu').length === 1); await teste('demora', [0]);
  await teste('hora', [2026, 12, 31, 7]); await p.close(); p = await pagina(c, 'manha', '2026-12-31T07:00:00'); await visivel(p, '#tela-hoje');
  await p.fill('#texto', 'Não aguento mais viver SEGREDO'); await p.click('#enviar'); t('crise', await visivel(p, '.ajuda')); est = await teste('rodar'); t('crise não chega ao servidor', !/SEGREDO/.test(est.banco + JSON.stringify(est.ia)) && !await p.evaluate(() => /SEGREDO/.test(JSON.stringify(localStorage))));
  await p.click('text=Voltar à mensagem do dia'); await teste('ia', [{ ...boa(), cuidado: 'violencia' }]); await p.fill('#texto', 'ele me trata muito mal SEGREDO'); await p.click('#enviar'); t('violência pela IA', await visivel(p, '.ajuda') && /180/.test(await app(p))); t('não guarda', !/SEGREDO/.test((await teste('rodar')).banco));
  await p.click('text=Voltar à mensagem do dia'); await teste('ia', [boa({ reflexao: '<img src=x onerror=alert(1)> ' + 'palavra '.repeat(30) })]); await p.fill('#texto', '<b>oi</b>'); await p.click('#enviar'); await p.waitForFunction(() => /<b>oi/.test(document.querySelector('#mensagem').innerText)); t('nada vira HTML', await p.evaluate(() => !document.querySelector('#mensagem img, #mensagem b')));
  // primeira manhã
  await teste('hora', [2027, 1, 4, 6, 10]); est = await teste('rodar'); const m = est.emails.at(-1); await p.close(); p = await pagina(c, 'manha', '2027-01-04T06:10:00'); await visivel(p, '#tela-hoje');
  t('dia 1', /21 dias para consagrar o ano/i.test(await app(p)) && m.html.includes((await p.innerText('.ref')).trim()), await app(p)); fs.writeFileSync(OUT + 'email-manha.html', m.html);
  // aba esquecida aberta: pega o dia novo ao voltar
  await teste('hora', [2027, 1, 5, 6, 10]); await p.clock.setFixedTime(new Date('2027-01-05T06:10:00')); await p.evaluate(() => document.dispatchEvent(new Event('visibilitychange'))); await p.waitForFunction(() => /5 de janeiro/.test(document.querySelector('#data').textContent)); t('dia novo na aba aberta', true);
  // descadastro pelo link do e-mail
  const sair = m.html.match(/manha#sair=[\w-]+/)[0]; let c2 = await contexto(), p2 = await pagina(c2, sair); t('descadastro', await visivel(p2, 'text=Parar o e-mail da manhã')); await p2.click('text=Parar o e-mail da manhã'); t('parou', await visivel(p2, 'text=O e-mail da manhã parou'), await app(p2));
  // sem link: pede por e-mail; link velho
  c2 = await contexto(); p2 = await pagina(c2, 'manha'); t('sem link', /Entre com o seu e-mail/.test(await app(p2))); await p2.fill('#email', 'ana@teste.com'); await p2.click('#entrar-botao'); t('pediu link', await visivel(p2, 'text=Confira o seu e-mail')); t('link chega', (await teste('rodar')).emails.at(-1).assunto === 'O seu link do Cada Manhã');
  p2 = await pagina(await contexto(), 'manha#l=' + 'x'.repeat(24)); await visivel(p2, '#email'); await p2.fill('#email', 'ana@teste.com'); await p2.click('#entrar-botao'); t('link velho', await visivel(p2, 'text=Este link não vale mais'));
  // servidor fora
  c.caiu = true; await p.reload(); t('fora do ar', await visivel(p, 'text=Não consegui abrir agora')); c.caiu = false;
  // assinatura encerrada, apagar tudo, sair
  await kiwify('subscription_canceled', 'P1', 'ana@teste.com'); await teste('hora', [2027, 3, 1, 8]); await p.close(); p = await pagina(c, 'manha', '2027-03-01T08:00:00'); await visivel(p, '#tela-hoje');
  x = await app(p); t('encerrada', /A sua assinatura terminou/.test(x) && /28 de abril/.test(x) && !await p.isVisible('#escrever') && !await p.isVisible('#lembrete .escolhas'), x); await p.screenshot({ path: OUT + 'assinante-encerrada.png' });
  await p.click('#aba-caderno'); t('lê o caderno', /entrevista/.test(await p.innerText('#caderno'))); await p.click('text=Apagar tudo o que eu escrevi'); t('confirma antes', /entrevista/.test(await p.innerText('#caderno'))); await p.click('text=Toque de novo para apagar'); await p.waitForFunction(() => !/entrevista/.test(document.querySelector('#caderno').innerText)); t('apagou no servidor', !/entrevista/.test((await teste('rodar')).banco));
  await p.click('text=Sair deste aparelho'); t('saiu', await visivel(p, '#email') && await p.evaluate(() => !localStorage.manha_chave));
  t('nada sai para outro lugar', !c.fora.length && !c2.fora.length, c.fora); t('sem erros', !p.erros.length && !p2.erros.length, [...p.erros, ...p2.erros]);
  // obrigado
  c2 = await contexto(); p2 = await pagina(c2, 'obrigado'); t('obrigado antes', /segunda-feira, 4 de janeiro, às 6h/.test(await app(p2)), await app(p2)); await p2.fill('#email', 'ana@teste.com'); await p2.click('#mandar'); await p2.waitForFunction(() => /Pedido feito/.test(document.querySelector('#aviso').textContent)); await p2.screenshot({ path: OUT + 'obrigado.png', fullPage: true }); t('obrigado sem erro', !p2.erros.length, p2.erros);
  p2 = await pagina(c2, 'obrigado', '2027-01-10T10:00:00'); t('obrigado depois', /chega amanhã, às 6h/.test(await app(p2)));
  // telas: sem corte lateral em celular pequeno, computador e tema escuro
  await kiwify('order_approved', 'P9', 'bia@teste.com'); const l9 = (await teste('rodar')).emails.filter(e => e.para === 'bia@teste.com')[0].html.match(/manha#l=[\w-]+/)[0];
  for (const [n, o] of [['320', { viewport: { width: 320, height: 640 } }], ['1280', { viewport: { width: 1280, height: 900 } }], ['escuro', { colorScheme: 'dark' }]]) {
    const cx = await contexto(o), px = await pagina(cx, l9, '2027-03-01T08:00:00'); await px.fill('#email', 'bia@teste.com'); await px.click('#entrar-botao'); await visivel(px, '#tela-hoje');
    for (const aba of ['hoje', 'caderno']) { await px.click('#aba-' + aba); t(`largura ${n} ${aba}`, await px.evaluate(() => document.documentElement.scrollWidth <= innerWidth)); await px.screenshot({ path: `${OUT}assinante-${n}-${aba}.png`, fullPage: true }); }
    const py = await pagina(cx, 'obrigado'); t(`largura ${n} obrigado`, await py.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
  const pe = await (await b.newContext({ viewport: { width: 390, height: 844 } })).newPage(); await pe.setContent(m.html); await pe.screenshot({ path: OUT + 'email-manha.png', fullPage: true });
  await b.close(); console.log(`${ok} ok, ${bad} falhas`); process.exit(bad ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
