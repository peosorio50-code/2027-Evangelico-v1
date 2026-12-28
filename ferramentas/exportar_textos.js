// Leva os textos do protótipo para o servidor: escreve servidor/manha_textos.json.
// Rode sempre que mexer em textos.js, dias.js, versiculos.js ou prompt.js.
// Uso: node ferramentas/exportar_textos.js            (escreve)
//      node ferramentas/exportar_textos.js --conferir (só diz se o arquivo está em dia)
const fs = require("fs"), path = require("path"), P = f => path.join(__dirname, "../prototipo", f), DESTINO = path.join(__dirname, "../servidor/manha_textos.json");
globalThis.window = globalThis;
for (const f of ["versiculos.js", "textos.js", "dias.js", "prompt.js"]) require(P(f));

const erros = [], refs = new Set(VERSICULOS.map(v => v.ref));
for (const t of [...DIAS, ...TEMAS, TEMA_GERAL, ANTES]) {
  if (!refs.has(t.ref)) erros.push(`${t.ref} não está no banco de versículos`);
  if (!/Amém\.$/.test(t.oracao)) erros.push(`${t.ref}: a oração não termina em "Amém."`);
  if (/[—–]/.test(t.reflexao + t.passo + t.oracao)) erros.push(`${t.ref}: tem travessão`);
}
for (const d of DIAS) if (!d.titulo) erros.push(`${d.ref}: falta o título, que é o assunto do e-mail`);
if (PROPOSITOS.reduce((s, p) => s + p.dias, 0) !== DIAS.length) erros.push("a soma de PROPOSITOS não bate com o número de mensagens em DIAS");
if (erros.length) { console.error(erros.join("\n")); process.exit(1); }

const cuidado = Object.fromEntries(Object.entries(CUIDADO).map(([k, c]) => [k, { ...c, pistas: c.pistas.source }]));
const saida = JSON.stringify({ versiculos: VERSICULOS, dias: DIAS.map((d, i) => ({ ...d, sobre: sobreODia(i) })), antes: ANTES, temas: TEMAS, tema_geral: TEMA_GERAL, cuidado,
  proibido: PROIBIDO.source, sistema: promptSistema(VERSICULOS) }, null, 1) + "\n";
if (process.argv.includes("--conferir")) {
  const igual = fs.existsSync(DESTINO) && fs.readFileSync(DESTINO, "utf8") === saida;
  console.log(igual ? "manha_textos.json está em dia" : "manha_textos.json está DESATUALIZADO: rode node ferramentas/exportar_textos.js");
  process.exit(igual ? 0 : 1);
}
fs.writeFileSync(DESTINO, saida);
console.log(`${DIAS.length} manhãs, ${TEMAS.length + 1} temas, ${VERSICULOS.length} versículos -> servidor/manha_textos.json (${Math.round(saida.length / 1024)} KB)`);
