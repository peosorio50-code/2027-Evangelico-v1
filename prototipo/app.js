"use strict";
{
const $ = id => document.getElementById(id);
const CHAVE = "cada-manha-prototipo-1";
const porId = new Map(VERSICULOS.map(v => [v.id, v]));
const porRef = new Map(VERSICULOS.map(v => [v.ref, v]));
const temaDe = id => TEMAS.find(t => t.id === id) || TEMA_GERAL;
const simples = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\s+/g, " ");

/* ---------- estado (fica só neste navegador) ---------- */
const novoEstado = () => ({
  nome: "Ana", dia: 0, rascunho: "", tema: null, entradas: [], orados: [], adiado: null, tecnico: null,
  pedidos: [
    { id: "ex1", resumo: "a entrevista do Pedro", pergunta: "Como foi a entrevista?", criado: -3, lembrar: 0, estado: "orando", exemplo: true },
    { id: "ex2", resumo: "paciência com as crianças nas férias", pergunta: "Como têm sido esses dias?", criado: -10, lembrar: 6, estado: "orando", exemplo: true },
    { id: "ex3", resumo: "a cirurgia da sua mãe", pergunta: "", criado: -47, lembrar: null, estado: "respondido", fim: -12, exemplo: true },
  ],
});
let E = novoEstado();
const aceita = d => { if (d && typeof d === "object" && Array.isArray(d.pedidos) && Array.isArray(d.entradas)) E = { ...novoEstado(), ...d }; };
try { aceita(JSON.parse(localStorage.getItem(CHAVE))); } catch { /* sem armazenamento: segue na memória */ }
const salvar = () => { try { localStorage.setItem(CHAVE, JSON.stringify(E)); } catch { /* idem */ } };

/* ---------- datas ---------- */
const data = d => new Date(2027, 0, 4 + d);
const extenso = d => data(d).toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
const curta = d => data(d).toLocaleDateString("pt-BR", { day: "numeric", month: "long" });
const quando = d => { const n = d - E.dia; return n === 1 ? "amanhã" : n < 7 ? (["domingo", "sábado"].includes(semana(d)) ? "no " : "na ") + semana(d) : `no dia ${curta(d)}`; };
const semana = d => data(d).toLocaleDateString("pt-BR", { weekday: "long" });
const atras = d => { const n = E.dia - d; return n <= 0 ? "Hoje" : n === 1 ? "Ontem" : `Há ${n} dias`; };

/* ---------- montagem segura: tudo entra como texto ---------- */
const el = (tag, props = {}, ...filhos) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === "onclick" ? n.addEventListener("click", v) : k in n && k !== "list" ? (n[k] = v) : n.setAttribute(k, v);
  n.append(...filhos.filter(f => f != null && f !== false));
  return n;
};
const por = t => /^(o|a|os|as) /i.test(t) ? `pel${t[0].toLowerCase()}${t.slice(1)}` : `por ${t}`;
const comNome = t => t.replaceAll("{nome}", E.nome);

/* ---------- mensagem ---------- */
const entradaHoje = () => E.entradas.findLast(e => e.dia === E.dia);
const mensagemDoDia = () => {
  const m = DIAS[E.dia % DIAS.length];
  return { ...m, v: porRef.get(m.ref).id, sobre: `21 dias para consagrar o ano: dia ${E.dia % 21 + 1}` };
};
const doTema = (t, extra) => ({ v: porRef.get(t.ref).id, reflexao: comNome(t.reflexao), passo: comNome(t.passo), oracao: comNome(t.oracao), ...extra });

function blocoVersiculo(id) {
  const v = porId.get(id);
  return [el("blockquote", { className: "verso", textContent: v.texto }), el("p", { className: "ref", textContent: v.ref })];
}
function mostrarMensagem() {
  const e = entradaHoje(), alvo = $("mensagem");
  if (e?.cuidado) return mostrarCuidado(e.cuidado);
  const m = e || mensagemDoDia();
  const sobre = el("p", { className: "sobre" });
  if (!e) sobre.textContent = m.sobre;
  else if (e.texto) sobre.append("Para o que você escreveu: ", el("q", { textContent: e.texto }));
  else sobre.textContent = `Para hoje: ${temaDe(e.tema).nome.toLowerCase()}`;
  const orado = E.orados.includes(E.dia);
  const pedido = e?.pedido && E.pedidos.find(p => p.id === e.pedido);
  const oracao = el("div", { className: "oracao" }, el("p", { textContent: comNome(m.oracao) }),
    orado ? el("p", { className: "feito", textContent: `Oração de hoje feita. ${E.orados.length === 1 ? "A primeira do ano" : `Já são ${E.orados.length} neste ano`}. Amanhã às 6h tem outra esperando por você.` })
          : el("button", { className: "amem", type: "button", textContent: "Amém", onclick: () => { E.orados.push(E.dia); tudo(); } }));
  const depois = el("div", { className: "depois" },
    pedido && pedido.estado === "orando" && el("p", {}, `Guardado no caderno: ${pedido.resumo}. Eu pergunto como foi ${quando(pedido.lembrar)}. `,
      el("button", { className: "texto", type: "button", textContent: "Não precisa lembrar", onclick: () => { E.pedidos = E.pedidos.filter(p => p !== pedido); tudo(); } })),
    e && el("button", { className: "texto", type: "button", textContent: "Voltar à mensagem do dia", onclick: () => { E.entradas = E.entradas.filter(x => x !== e); tudo(); } }));
  alvo.replaceChildren(sobre, ...blocoVersiculo(m.v), el("p", { className: "reflexao", textContent: comNome(m.reflexao) }),
    el("h3", { textContent: "Um passo para hoje" }), el("p", { className: "passo", textContent: comNome(m.passo) }), oracao, depois);
}
function mostrarCuidado(tipo) {
  const c = CUIDADO[tipo];
  $("mensagem").replaceChildren(el("div", { className: "ajuda" }, el("h2", { textContent: c.titulo }), el("p", { textContent: c.texto }),
    el("ul", {}, ...c.contatos.map(([n, nome, desc]) => el("li", {}, el("a", { href: `tel:${n}` }, el("b", { textContent: n }), el("span", {}, el("strong", { textContent: nome }), desc))))),
    el("p", { textContent: c.depois }), el("p", { textContent: comNome(c.oracao) }),
    el("button", { className: "texto", type: "button", textContent: "Voltar à mensagem do dia", onclick: () => { E.entradas = E.entradas.filter(x => x.dia !== E.dia); tudo(); } })));
}

/* ---------- IA ---------- */
const PROIBIDO = /\b(deus|o senhor|jesus|o espirito santo) (te |me |ja )*(disse|diz|falou|fala|revelou|revela|mostrou|respondeu|prometeu) (a |para |pra )?(voce|ti|que voce|que vai)|\bprofetiz|\btome posse|\beu declaro|\breceba (a|o|sua|seu) (bencao|vitoria|cura|milagre)|\bvoce (vai ser|sera) curad/;
const palavras = t => t.trim().split(/\s+/).length;
function conferir(r) {
  if (!r || typeof r !== "object") return null;
  if (r.cuidado === "crise" || r.cuidado === "violencia") return { cuidado: r.cuidado };
  const limpo = k => String(r[k] ?? "").replace(/\s+/g, " ").replace(/ [—–] /g, ", ").trim();
  const m = { v: Number(r.versiculo), reflexao: limpo("reflexao"), passo: limpo("passo"), oracao: limpo("oracao") };
  if (!porId.has(m.v) || palavras(m.reflexao) < 25 || palavras(m.reflexao) > 130 || !m.passo || palavras(m.passo) > 50 || palavras(m.oracao) < 15 || palavras(m.oracao) > 110) return null;
  if (PROIBIDO.test(simples(`${m.reflexao} ${m.passo} ${m.oracao}`))) return null;
  if (!/amém[.!]?$/i.test(m.oracao)) m.oracao = m.oracao.replace(/[.\s]*$/, ". Amém.");
  const l = r.lembrete;
  if (l && typeof l === "object" && String(l.resumo ?? "").trim() && String(l.pergunta ?? "").trim())
    m.lembrete = { resumo: String(l.resumo).trim().slice(0, 80), pergunta: String(l.pergunta).trim().slice(0, 100), dias: Math.min(14, Math.max(1, Math.round(Number(l.dias)) || 3)) };
  return m;
}
const claudePronto = window.claude?.use ? window.claude.use("sample").catch(() => null) : Promise.resolve(null);
const comPrazo = (p, ms) => Promise.race([p, new Promise(r => setTimeout(r, ms, null))]);
const MOTIVO = { not_granted: "sem permissão para usar a IA", rate_limited: "limite de uso da sua conta", refused: "a IA preferiu não responder", session_expired: "sua sessão do Claude expirou" };

async function perguntar(texto, tema, aoEscolher) {
  const sample = await comPrazo(claudePronto, 12000);
  if (!sample) return { motivo: "a IA não está disponível nesta tela" };
  const prompt = montarPrompt({ nome: E.nome, data: extenso(E.dia), texto, tema: tema && temaDe(tema).nome, versiculos: VERSICULOS,
    pedidos: E.pedidos.filter(p => p.estado === "orando").slice(-4).map(p => ({ pedido: p.resumo, desde: curta(p.criado) })) });
  let avisou = false;
  try {
    const bruto = await sample.json(prompt, { modelTier: "default", cache: false, onText: ({ text }) => {   // o versículo aparece antes do resto
      const m = !avisou && text.match(/"cuidado"\s*:\s*"nenhum"[\s\S]*?"versiculo"\s*:\s*(\d+)\s*,/);
      if (m && porId.has(+m[1])) { avisou = true; aoEscolher(+m[1]); }
    } });
    const ok = conferir(bruto);
    return ok ? { ok } : { motivo: "a resposta da IA não passou na conferência" };
  } catch (e) { return { motivo: MOTIVO[e?.code] || "a IA falhou desta vez" }; }
}

let ocupado = false;
async function enviar() {
  const texto = $("texto").value.trim(), tema = E.tema;
  $("aviso").textContent = "";
  if (ocupado) return;
  if (!texto && !tema) { $("aviso").textContent = "Escreva uma linha ou toque num tema. Se preferir, a mensagem de hoje já está logo abaixo."; $("texto").focus(); return; }
  const inicio = Date.now(), dia = E.dia, alvo = $("mensagem");
  const grave = ["crise", "violencia"].find(k => CUIDADO[k].pistas.test(simples(texto)));
  let nova, origem;
  if (grave) { nova = { cuidado: grave }; origem = "Texto de cuidado, sem passar pela IA"; }
  else if (!texto) { nova = doTema(temaDe(tema), { tema }); origem = "Texto pronto do tema, sem custo de IA"; }
  else {
    ocupado = true; $("enviar").disabled = true; $("enviar").textContent = "Preparando…";
    const espera = el("p", { className: "espera", textContent: "Procurando um versículo para o que você escreveu…" });
    alvo.replaceChildren(espera); irPara(alvo);
    const r = await perguntar(texto, tema, id => { espera.textContent = "Escrevendo a reflexão e a sua oração. Enquanto isso, leia com calma:"; alvo.replaceChildren(espera, ...blocoVersiculo(id)); });
    ocupado = false; $("enviar").disabled = false; $("enviar").textContent = "Preparar a minha oração";
    if (r.ok) { nova = r.ok; origem = r.ok.cuidado ? "Texto de cuidado, percebido pela IA" : "IA, com versículo do banco"; }
    else {
      const achado = tema || TEMAS.find(t => new RegExp(`\\b(${t.pistas})`).test(simples(texto)))?.id || "geral";
      nova = doTema(temaDe(achado), { tema: achado }); origem = `Texto de reserva (${r.motivo})`;
    }
    if (E.dia !== dia) return tudo();   // mudou de dia enquanto esperava
  }
  E.entradas = E.entradas.filter(e => e.dia !== E.dia);
  const entrada = { id: `e${Date.now()}`, dia: E.dia, texto: nova.cuidado ? "" : texto, ...nova };   // desabafo grave não fica guardado
  if (nova.lembrete) {
    const p = { id: `p${Date.now()}`, resumo: nova.lembrete.resumo, pergunta: nova.lembrete.pergunta, criado: E.dia, lembrar: E.dia + nova.lembrete.dias, estado: "orando" };
    E.pedidos.push(p); entrada.pedido = p.id; delete entrada.lembrete;
  }
  E.entradas.push(entrada);
  E.tecnico = { Origem: origem, ...(nova.v && { Versículo: `${porId.get(nova.v).ref} (${porId.get(nova.v).temas})` }), Tempo: `${((Date.now() - inicio) / 1000).toFixed(1).replace(".", ",")} s`,
    ...(entrada.pedido && { Lembrete: `perguntar ${quando(E.pedidos.at(-1).lembrar)}` }) };
  E.rascunho = ""; E.tema = null; $("texto").value = "";
  tudo(); irPara(alvo);
}
const irPara = n => { n.focus({ preventScroll: true }); n.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" }); };

/* ---------- lembrete e caderno ---------- */
const RESPOSTAS = [["respondido", "Foi respondido"], ["orando", "Ainda esperando"], ["diferente", "Não foi como eu pedi"]];
const RETORNO = {
  respondido: "Que bom. Está guardado no seu caderno, com a data de hoje, para você reler quando precisar lembrar.",
  orando: "Seguimos orando. Eu volto a perguntar daqui a uma semana.",
  diferente: "Sinto muito. Deus também ouve a oração de quem ficou sem entender. Se quiser, escreva acima como você está." };
function responder(p, estado) {
  if (estado === "orando") p.lembrar = E.dia + 7; else { p.estado = estado; p.fim = E.dia; p.lembrar = null; }
  tudo(); $("lembrete").replaceChildren(el("div", { className: "lembra" }, el("p", { textContent: RETORNO[estado] })));
}
const vencido = () => E.pedidos.find(p => p.estado === "orando" && p.lembrar != null && p.lembrar <= E.dia);
function mostrarLembrete() {
  const p = vencido();
  $("lembrete").replaceChildren(...(p && !entradaHoje()?.cuidado ? [el("div", { className: "lembra" }, el("p", { textContent: `${atras(p.criado)} você orou ${por(p.resumo)}.` }), el("strong", { textContent: p.pergunta }),
    el("div", { className: "escolhas" }, ...RESPOSTAS.map(([k, t]) => el("button", { type: "button", textContent: t, onclick: () => responder(p, k) }))), p.exemplo && el("p", { className: "exemplo", textContent: "Exemplo, para mostrar como o caderno funciona." }))] : []));
}
function mostrarCaderno() {
  const tirar = p => el("button", { className: "texto", type: "button", textContent: "Apagar", ariaLabel: `Apagar ${p.resumo}`, onclick: () => { E.pedidos = E.pedidos.filter(x => x !== p); tudo(); } });
  const item = (p, det) => el("li", { className: `pedido ${p.estado}` }, el("div", {}, el("strong", { textContent: p.resumo }), el("small", { textContent: det + (p.exemplo ? " (exemplo)" : "") })), tirar(p));
  const orando = E.pedidos.filter(p => p.estado === "orando"), resp = E.pedidos.filter(p => p.estado === "respondido"), dif = E.pedidos.filter(p => p.estado === "diferente");
  const dias = E.entradas.filter(e => !e.cuidado).toReversed();
  const parte = (t, itens, vazio) => (itens.length || vazio) && el("div", {}, el("h3", { textContent: t }), itens.length ? el("ul", {}, ...itens) : el("p", { className: "vazio", textContent: vazio }));
  $("caderno").replaceChildren(...[
    parte("Em oração", orando.map(p => item(p, `Desde ${curta(p.criado)}${p.lembrar > E.dia ? `, eu pergunto ${quando(p.lembrar)}` : ""}`)), "Nenhum pedido por enquanto. Escreva o primeiro acima."),
    parte("Respondidos", resp.map(p => item(p, `Pedido em ${curta(p.criado)}, respondido em ${curta(p.fim)}`))),
    parte("Foi diferente do que eu pedi", dif.map(p => item(p, `Pedido em ${curta(p.criado)}`))),
    parte("Dias anteriores", dias.map(e => el("li", {}, el("details", {}, el("summary", {}, e.texto || temaDe(e.tema).nome, el("small", { textContent: `${curta(e.dia)}, ${porId.get(e.v).ref}` })), el("p", { textContent: porId.get(e.v).texto }), el("p", { textContent: e.reflexao }), el("p", { textContent: e.oracao }))))),
  ].filter(Boolean));
}

/* ---------- tela ---------- */
function mostrarTemas() {
  $("temas").replaceChildren(...TEMAS.map(t => el("button", { type: "button", textContent: t.nome, ariaPressed: String(E.tema === t.id), onclick: ev => { E.tema = E.tema === t.id ? null : t.id; $("aviso").textContent = ""; salvar(); for (const b of $("temas").children) b.ariaPressed = String(b === ev.currentTarget && E.tema === t.id); } })));
}
function tudo() {
  $("saudacao").textContent = `Bom dia, ${E.nome}`; $("data").textContent = extenso(E.dia).replace(/^./, c => c.toUpperCase());
  $("ceu").classList.toggle("amanheceu", E.orados.includes(E.dia) || !!entradaHoje());
  mostrarTemas(); mostrarLembrete(); mostrarMensagem(); mostrarCaderno();
  $("tecnico").replaceChildren(...Object.entries(E.tecnico || { Origem: "Mensagem pronta do dia" }).flatMap(([k, v]) => [el("dt", { textContent: k }), el("dd", { textContent: v })]));
  $("pular").disabled = !E.pedidos.some(p => p.estado === "orando" && p.lembrar > E.dia);
  salvar();
}
function tela() {
  const cad = location.hash === "#caderno";
  $("tela-hoje").hidden = cad; $("tela-caderno").hidden = !cad;
  for (const [id, on] of [["aba-hoje", !cad], ["aba-caderno", cad]]) on ? $(id).setAttribute("aria-current", "page") : $(id).removeAttribute("aria-current");
}
const mudarDia = d => { E.dia = d; E.tecnico = null; location.hash = "#hoje"; tudo(); scrollTo({ top: 0, behavior: "smooth" }); };

const FRASES = ["Amanhã meu marido tem uma entrevista e ninguém dorme aqui em casa.", "Briguei com a minha mãe no Natal e não consigo pedir perdão.", "Minha filha passou na prova! Estou sem palavras.",
  "Cuido do meu pai acamado sem ajuda e hoje perdi a paciência com ele.", "Oro há dois anos por isso e nada muda. Estou com raiva de Deus.", "O aluguel vence sexta e só tenho metade.",
  "Faz um ano que perdi meu irmão.", "Quero que minha vizinha pague pelo que fez.", "nem sei", "Não quero mais viver."];

/* ---------- ligações ---------- */
$("escrever").addEventListener("submit", ev => { ev.preventDefault(); enviar(); });
$("texto").addEventListener("input", () => { E.rascunho = $("texto").value; salvar(); });
$("nome").addEventListener("input", () => { E.nome = $("nome").value.trim() || "Ana"; tudo(); });
$("novo").addEventListener("submit", ev => {
  ev.preventDefault(); const t = $("novo-pedido").value.trim(); if (!t) return $("novo-pedido").focus();
  E.pedidos.push({ id: `p${Date.now()}`, resumo: t, pergunta: "Como está esse pedido?", criado: E.dia, lembrar: E.dia + 7, estado: "orando" }); $("novo-pedido").value = ""; tudo();
});
let confirma = 0;
$("apagar").addEventListener("click", () => {
  if (Date.now() - confirma > 5000) { confirma = Date.now(); $("apagar").textContent = "Toque de novo para apagar tudo"; setTimeout(() => { $("apagar").textContent = "Apagar tudo"; }, 5000); return; }
  E = { ...novoEstado(), nome: E.nome, dia: E.dia, pedidos: [] }; confirma = 0; $("texto").value = ""; $("apagar").textContent = "Apagar tudo"; tudo();
});
$("avancar").addEventListener("click", () => mudarDia(E.dia + 1));
$("pular").addEventListener("click", () => { const d = Math.min(...E.pedidos.filter(p => p.estado === "orando" && p.lembrar > E.dia).map(p => p.lembrar)); if (isFinite(d)) mudarDia(d); });
$("voltar").addEventListener("click", () => { E = { ...novoEstado(), nome: E.nome }; $("texto").value = ""; mudarDia(0); });
$("frases").replaceChildren(...FRASES.map(f => el("button", { type: "button", textContent: f, onclick: () => { location.hash = "#hoje"; tela(); $("texto").value = E.rascunho = f; E.tema = null; mostrarTemas(); salvar(); irPara($("escrever")); $("texto").focus({ preventScroll: true }); } })));
addEventListener("hashchange", tela);

const abrir = d => { if (d?.estado) aceita(d.estado); $("nome").value = E.nome; $("texto").value = E.rascunho || ""; tela(); tudo(); };
window.claude?.hot?.snapshot?.(() => ({ estado: E }));
window.claude?.hot?.ready ? window.claude.hot.ready(abrir) : abrir();
}
