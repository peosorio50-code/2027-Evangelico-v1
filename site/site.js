"use strict";
{
const C = window.CFG, $ = id => document.getElementById(id), todos = s => document.querySelectorAll(s);
const NO_AR = location.protocol === "https:" && !window.claude?.use;   // só o site publicado conta eventos
const NO_CLAUDE = !!window.claude?.use;                 // página aberta dentro do claude.ai: a amostra usa o Claude de quem abriu
const ler = (k, v) => { try { return JSON.parse(localStorage.getItem(k)) ?? v; } catch { return v; } };
const gravar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* sem armazenamento */ } };
const el = (tag, props = {}, ...filhos) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === "onclick" ? n.addEventListener("click", v) : k in n ? (n[k] = v) : n.setAttribute(k, v);
  n.append(...filhos.filter(f => f != null && f !== false));
  return n;
};
const real = v => "R$\u00a0" + v.toLocaleString("pt-BR", Number.isInteger(v) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dia = s => { const [a, m, d] = s.split("-").map(Number); return new Date(a, m - 1, d); };
const HOJE = new Date(); HOJE.setHours(0, 0, 0, 0);
const busca = new URLSearchParams(location.search);

/* ---------- origem, eventos e pixel (nunca levam o texto da pessoa) ---------- */
const UTM = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "src"];
let origem = Object.fromEntries(UTM.filter(k => busca.get(k)).map(k => [k, busca.get(k).slice(0, 200)]));
if (Object.keys(origem).length) gravar("manha_origem", origem); else origem = ler("manha_origem", {});
let ref = ler("manha_ref", null);
if (typeof ref !== "string" || !/^cm[a-z0-9]{12,36}$/.test(ref)) { ref = "cm" + Array.from(crypto.getRandomValues(new Uint8Array(12)), b => b.toString(36).padStart(2, "0")).join(""); gravar("manha_ref", ref); }
const contados = new Set();
function conta(evento, padrao, dados) {
  if (!NO_AR || contados.has(evento)) return;
  contados.add(evento);
  try { navigator.sendBeacon(C.API + "/api/evento", new Blob([JSON.stringify({ s: ref, e: evento, p: "manha", src: (origem.utm_content || origem.src || origem.utm_source || "").slice(0, 40) })], { type: "text/plain" })); } catch { /* o contador não pode travar a venda */ }
  if (padrao && window.fbq) fbq("track", padrao, dados || {});
}
if (C.PIXEL && NO_AR) {
  const f = window.fbq = function () { f.callMethod ? f.callMethod(...arguments) : f.queue.push(arguments); };
  window._fbq = f; f.push = f; f.loaded = true; f.version = "2.0"; f.queue = [];
  document.head.append(el("script", { async: true, src: "https://connect.facebook.net/en_US/fbevents.js" }));
  fbq("init", C.PIXEL); fbq("track", "PageView");
}

/* ---------- textos que dependem de data, preço e contato ---------- */
const escolhido = C.TITULOS[Number(busca.get("titulo")) - 1] || C.TITULOS.find(t => HOJE <= dia(t.ate)) || C.TITULOS.at(-1);
$("titulo").textContent = escolhido.h;
for (const n of todos("[data-ate]")) n.hidden = HOJE > dia(n.dataset.ate);
for (const n of todos("[data-contato]")) { n.href = "mailto:" + C.CONTATO; n.textContent = C.CONTATO; }
for (const n of todos("[data-garantia]")) n.textContent = C.GARANTIA_DIAS;
for (const n of todos("[data-preco]")) n.textContent = real(n.dataset.preco === "anual" ? C.ANUAL : C.MENSAL);
$("conta-anual").textContent = `Dá ${real(Math.round(C.ANUAL / 12 * 100) / 100)} por mês. Renova uma vez por ano.`;
const inicio = dia(C.INICIO), antes = HOJE < inicio;
$("inicio-texto").textContent = antes ? `Assinando agora, a sua primeira manhã é ${inicio.toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" })}.` : "Assinando hoje, a sua primeira manhã é amanhã, às 6h.";

$("calendario").replaceChildren(...["seg", "ter", "qua", "qui", "sex", "sáb", "dom"].map(d => el("small", { textContent: d })), ...Array.from({ length: 21 }, (_, i) => el("b", { textContent: i + 4 })));
// Só os títulos da primeira semana. As mensagens completas ficam no servidor, para quem assina.
const SEMANA_1 = [["A misericórdia antes dos planos", "Lamentações 3:22-23"], ["Falar com Deus e esperar", "Salmo 5:3"], ["Um lugar para orar no dia cheio", "Marcos 1:35"], ["Os planos são nossos, os passos são dele", "Provérbios 16:9"],
  ["Contar os dias com sabedoria", "Salmo 90:12"], ["Eu e a minha casa", "Josué 24:15"], ["O trabalho que ninguém vê", "Colossenses 3:23"]];
$("dias").replaceChildren(...SEMANA_1.map(([titulo, ref], i) => el("li", {}, el("b", { textContent: i + 1 }), el("span", {}, titulo, el("small", { textContent: ref })))), el("li", { textContent: antes ? "E mais 14 manhãs, até 24 de janeiro." : "E mais 14 manhãs, uma por dia." }));

/* ---------- amostra grátis ---------- */
let tema = null, ocupado = false;
const versiculo = v => VERSICULOS.find(x => x.id === v);
const semana = d => { const s = d.toLocaleDateString("pt-BR", { weekday: "long" }); return (/feira/.test(s) ? "na " : "no ") + s; };
const comNome = (t, nome) => t.replaceAll("{nome}", nome);
$("temas").replaceChildren(...TEMAS.map(t => el("button", { type: "button", textContent: t.nome, ariaPressed: "false", onclick: () => {
  tema = tema === t.id ? null : t.id; $("erro").textContent = "";
  [...$("temas").children].forEach((b, i) => { b.ariaPressed = String(TEMAS[i].id === tema); });
} })));
$("texto").addEventListener("input", () => { $("aceite-linha").hidden = !$("texto").value.trim(); conta("Escreveu"); });

const carregarPrompt = () => new Promise(r => { if (window.pedirMensagem) return r(); document.head.append(el("script", { src: "prompt.js", onload: r, onerror: r })); });
const extenso = d => d.toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
async function pedir(dados, aoEscolher) {
  if (NO_CLAUDE) {
    await carregarPrompt();
    return (await pedirMensagem(window.claude.use("sample").catch(() => null), { ...dados, data: extenso(HOJE), tema: dados.tema && temaDe(dados.tema).nome, pedidos: [], versiculos: VERSICULOS }, aoEscolher)).ok;
  }
  const corte = new AbortController(), relogio = setTimeout(() => corte.abort(), 45000);
  try {
    const r = await fetch(C.API + "/api/manha/amostra", { method: "POST", headers: { "Content-Type": "application/json" }, signal: corte.signal, body: JSON.stringify({ ref, aceite: true, ...dados }) });
    const j = r.ok ? await r.json() : null;            // o servidor confere a resposta da IA; aqui só o formato
    if (j?.cuidado === "crise" || j?.cuidado === "violencia") return { cuidado: j.cuidado };
    return j && versiculo(j.v) && [j.reflexao, j.passo, j.oracao].every(x => typeof x === "string" && x.trim()) ? j : null;
  } catch { return null; } finally { clearTimeout(relogio); }
}

const area = $("resposta");
const irPara = n => { n.focus({ preventScroll: true }); n.scrollIntoView({ block: "start" }); };
const blocoVerso = v => [el("p", { className: "verso", textContent: versiculo(v).texto }), el("p", { className: "ref", textContent: versiculo(v).ref })];

function mostrarCuidado(tipo, nome) {
  const c = CUIDADO[tipo];
  area.replaceChildren(el("div", { className: "ajuda" }, el("h2", { textContent: c.titulo }), el("p", { textContent: c.texto }),
    el("ul", {}, ...c.contatos.map(([n, t, desc]) => el("li", {}, el("a", { href: `tel:${n}` }, el("b", { textContent: n }), el("span", {}, el("strong", { textContent: t }), desc))))),
    el("p", { textContent: c.depois }), el("p", { textContent: comNome(c.oracao, nome) })));
}
function mostrarMensagem(m, { texto, nome, tema }) {
  const l = m.lembrete, quando = l && new Date(HOJE.getFullYear(), HOJE.getMonth(), HOJE.getDate() + Math.max(1, Math.min(14, Number(l.dias) || 3)));
  const sobre = el("p", { className: "sobre" });
  texto ? sobre.append("Para o que você escreveu: ", el("q", { textContent: texto })) : sobre.append(`Para hoje: ${temaDe(tema).nome.toLowerCase()}`);
  area.replaceChildren(sobre, ...blocoVerso(m.v),
    el("div", { className: "duas" },
      el("div", {}, el("p", { className: "reflexao", textContent: m.reflexao }), el("h3", { textContent: "Um passo para hoje" }), el("p", { textContent: m.passo })),
      el("div", { className: "oracao" }, el("p", { textContent: m.oracao }))),
    el("div", { className: "ponte" }, el("div", {},
      el("h3", { textContent: l ? `Na assinatura, ${semana(quando)} chegaria esta pergunta: “${l.pergunta}”` : `${nome}, isto foi para hoje. Amanhã é outro dia.` }),
      el("p", { textContent: l ? "O pedido fica no seu caderno de orações, e a próxima manhã continua a conversa." : "Na assinatura, toda manhã começa com uma mensagem pronta e um lugar para contar como você está." })),
      el("a", { className: "botao", href: "#assinar", textContent: "Quero isto toda manhã" })),
    el("button", { className: "texto", type: "button", textContent: "Escrever outra", onclick: () => { $("texto").scrollIntoView({ block: "center" }); $("texto").focus({ preventScroll: true }); } }));
}

$("amostra").addEventListener("submit", async ev => {
  ev.preventDefault();
  if (ocupado) return;
  const texto = $("texto").value.trim(), nome = $("nome").value.trim().split(/\s+/)[0].slice(0, 24).replace(/^./, c => c.toUpperCase());
  const falta = (msg, campo) => { $("erro").textContent = msg; campo.focus(); };
  if (!texto && !tema) return falta("Escreva uma linha ou toque num tema.", $("texto"));
  const grave = texto && desabafoGrave(texto);
  if (grave) { $("erro").textContent = ""; area.hidden = false; mostrarCuidado(grave, nome || "mim"); return irPara(area); }   // antes de qualquer exigência, e sem oferta
  if (!nome) return falta("Escreva o seu primeiro nome, para a oração sair com ele.", $("nome"));
  if (texto && !$("aceite").checked) return falta("Para preparar a mensagem com o que você escreveu, marque a autorização.", $("aceite"));
  $("erro").textContent = "";
  let m = null;
  if (texto) {
    const usadas = ler("manha_gratis", 0);
    if (!NO_CLAUDE && usadas >= C.GRATIS) { $("erro").textContent = `As ${C.GRATIS} mensagens grátis deste aparelho já foram usadas. Você ainda pode tocar num tema ou assinar para escrever todo dia.`; return; }
    ocupado = true; $("enviar").disabled = true; $("enviar").textContent = "Preparando…";
    const espera = el("p", { className: "espera", textContent: "Procurando um versículo para o que você escreveu…" });
    area.hidden = false; area.replaceChildren(espera); irPara(area);
    try { m = await pedir({ nome, texto, tema }, v => { espera.textContent = "Escrevendo a reflexão e a sua oração. Enquanto isso, leia com calma:"; area.replaceChildren(espera, ...blocoVerso(v)); }); }
    finally { ocupado = false; $("enviar").disabled = false; $("enviar").textContent = "Preparar a minha oração"; }
    if (m?.cuidado) { mostrarCuidado(m.cuidado, nome); return irPara(area); }
    if (m) gravar("manha_gratis", usadas + 1);
  }
  if (!m) { const t = tema ? temaDe(tema) : temaDoTexto(texto); m = { v: VERSICULOS.find(v => v.ref === t.ref).id, reflexao: comNome(t.reflexao, nome), passo: comNome(t.passo, nome), oracao: comNome(t.oracao, nome) }; }
  area.hidden = false; mostrarMensagem(m, { texto, nome, tema }); irPara(area);
  conta("AmostraPronta", "ViewContent", { content_name: "Cada Manhã" });
});

/* ---------- planos ---------- */
const plano = () => document.querySelector("[name=plano]:checked").value;
const rotulo = () => { $("comprar").textContent = plano() === "anual" ? `Assinar por ${real(C.ANUAL)} por ano` : `Assinar por ${real(C.MENSAL)} por mês`; $("aviso-compra").textContent = ""; };
$("planos").addEventListener("change", rotulo); rotulo();
$("planos").addEventListener("submit", ev => {
  ev.preventDefault();
  const p = plano(), base = p === "anual" ? C.CHECKOUT_ANUAL : C.CHECKOUT_MENSAL;
  conta(p === "anual" ? "CheckoutAnual" : "CheckoutMensal", "InitiateCheckout", { value: p === "anual" ? C.ANUAL : C.MENSAL, currency: "BRL" });
  if (!base) { $("aviso-compra").textContent = NO_CLAUDE ? "Prévia: no site, este botão abre o checkout da Kiwify." : "As assinaturas ainda não abriram. Tente de novo em breve."; return; }
  const u = new URL(base); u.searchParams.set("sck", ref);
  for (const [k, v] of Object.entries(origem)) if (k !== "src") u.searchParams.set(k, v);
  location.href = u.href;
});
new IntersectionObserver((v, o) => { if (v.some(x => x.isIntersecting)) { conta("ViuPlanos"); o.disconnect(); } }, { threshold: .4 }).observe($("assinar"));
conta("Entrou");
}
