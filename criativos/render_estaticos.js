// Gera as imagens. Uso: node criativos/render_estaticos.js [pasta]   (padrão: entrega/criativos)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const RAIZ = path.resolve(__dirname, '..'), SAIDA = path.resolve(process.argv[2] || RAIZ + '/entrega/criativos');
const F1 = '1-virada-ate-3-de-janeiro', F2 = '2-janeiro-de-4-a-24', F3 = '3-o-ano-todo';
// [id, pasta, nome, opções da página]. "alta" = 9:16, para stories e reels; "fase2" = sem a data de início
const PECAS = [
  ['e1', F1, 'e1-de-joelhos'], ['e1', F1, 'e1-de-joelhos', 'alta'], ['e2', F1, 'e2-lista-de-planos'], ['e3', F1, 'e3-a-b-c-d'], ['e3', F1, 'e3-a-b-c-d', 'alta'], ['e4', F1, 'e4-calendario'],
  ['e2', F2, 'e2-lista-de-planos', 'fase2'], ['e4', F2, 'e4-21-manhas', 'fase2'], ['e5', F2, 'e5-sete-primeiras'],
  ['e6', F3, 'e6-linha-e-oracao'], ['e6', F3, 'e6-linha-e-oracao', 'alta'], ['e7', F3, 'e7-temas'], ['e7', F3, 'e7-temas', 'alta'], ['e8', F3, 'e8-como-foi'], ['e9', F3, 'e9-conversa'], ['e10', F3, 'e10-preco'],
];
const passaDaBorda = id => [...document.querySelectorAll(`#${id} h1,#${id} h2,#${id} p,#${id} li,#${id} b,#${id} span,#${id} small`)].filter(n => { const r = n.getBoundingClientRect(), q = document.getElementById(id).getBoundingClientRect();
  return r.left < q.left + 20 || r.right > q.right - 20 || r.bottom > q.bottom - 20 || (getComputedStyle(n).display !== 'inline' && n.scrollWidth > n.clientWidth + 4); }).map(n => `${id}: ${n.textContent.slice(0, 40)}`);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 1350 } }); const corte = [];
  if (!fs.existsSync(__dirname + '/tela.png')) await require('./tela.js')(b);   // a tela do celular é a página de verdade da assinante
  const abrir = async u => { await p.goto('file://' + __dirname + '/' + u); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(250); };
  for (const modo of [undefined, 'alta', 'fase2']) {
    await abrir('estaticos.html' + (modo ? '?' + modo : ''));
    for (const [id, pasta, nome] of PECAS.filter(x => x[3] === modo)) {
      fs.mkdirSync(`${SAIDA}/${pasta}`, { recursive: true });
      await (await p.$('#' + id)).screenshot({ path: `${SAIDA}/${pasta}/${nome}-${modo === 'alta' ? '9x16' : '4x5'}.png` });
      corte.push(...await p.evaluate(passaDaBorda, id));
    }
  }
  await abrir('kiwify.html'); fs.mkdirSync(SAIDA + '/kiwify', { recursive: true });
  for (const [id, nome] of [['produto', 'produto-1000x1000'], ['computador', 'banner-computador-1200x400'], ['celular', 'banner-celular-1080x540']]) await (await p.$('#' + id)).screenshot({ path: `${SAIDA}/kiwify/${nome}.png` });
  await (await p.$('#link')).screenshot({ path: RAIZ + '/site/capa.jpg', type: 'jpeg', quality: 88 });
  await b.close();
  if (corte.length) { console.log('PASSA DA BORDA:', corte); process.exitCode = 1; } else console.log('ok', PECAS.length, 'anúncios + imagens da Kiwify em', SAIDA);
})();
