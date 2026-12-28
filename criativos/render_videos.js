// Gera os vídeos 9:16 de videos.html, quadro a quadro. Sem áudio: a música vem da biblioteca do Meta.
// Uso: node criativos/render_videos.js            (entrega/criativos/.../*.mp4)
//      node criativos/render_videos.js --quadros PASTA   (só um quadro a cada 1,5 s, para conferir)
const { chromium } = require('playwright'), fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const FPS = 30, SAIDA = path.resolve(__dirname, '../entrega/criativos'), so = process.argv[2] === '--quadros' && path.resolve(process.argv[3]);
const NOMES = { amanhecer: '1-virada-ate-3-de-janeiro/v1-da-noite-para-a-manha', lista: '1-virada-ate-3-de-janeiro/v3-lista-de-planos', lista2: '2-janeiro-de-4-a-24/v3-lista-de-planos', linha: '3-o-ano-todo/v2-linha-e-oracao' };
(async () => {
  const b = await chromium.launch();
  await Promise.all(Object.keys(NOMES).map(async id => {
    const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
    await p.goto('file://' + __dirname + '/videos.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
    const dur = await p.evaluate(id => { mostra(id); return VIDEOS[id].dur; }, id), foto = async (t, f) => { await p.evaluate(([id, t]) => VIDEOS[id].f(t), [id, t]); await p.screenshot({ path: f, type: 'jpeg', quality: so ? 70 : 96 }); };
    if (so) { fs.mkdirSync(so, { recursive: true }); for (let t = 0, n = 0; t < dur; t += 1.5, n++) await foto(t, `${so}/${id}-${String(n).padStart(2, '0')}.jpg`); return; }
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'quadros-')), mp4 = `${SAIDA}/${NOMES[id]}-9x16.mp4`; fs.mkdirSync(path.dirname(mp4), { recursive: true });
    for (let n = 0; n < dur * FPS; n++) await foto(n / FPS, `${dir}/${String(n).padStart(4, '0')}.jpg`);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', FPS, '-i', `${dir}/%04d.jpg`, '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', mp4]);
    fs.rmSync(dir, { recursive: true }); console.log('ok', path.relative(SAIDA, mp4), dur + 's');
  }));
  await b.close();
})();
