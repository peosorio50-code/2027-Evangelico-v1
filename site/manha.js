"use strict";
// A página da assinante. Tudo o que ela mostra vem do servidor; neste aparelho ficam só a chave de acesso e o rascunho.
{
const $ = id => document.getElementById(id), C = window.CFG;
const ler = k => { try { return localStorage.getItem(k) || ""; } catch { return ""; } };
const gravar = (k, v) => { try { v ? localStorage.setItem(k, v) : localStorage.removeItem(k); } catch { /* navegação privada: segue na memória */ } };
const el = (tag, props = {}, ...filhos) => {   // tudo entra como texto, nunca como HTML
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === "onclick" ? n.addEventListener("click", v) : k in n ? (n[k] = v) : n.setAttribute(k, v);
  n.append(...filhos.filter(f => f != null && f !== false));
  return n;
};
let chave = ler("manha_chave"), E = null, tema = null, verPronta = false, retorno = null, ocupado = false;

/* ---------- servidor ---------- */
class Falha extends Error { constructor(status, corpo) { super(corpo?.erro || "rede"); this.status = status; this.corpo = corpo; } }
async function pedir(rota, dados = {}, segundos = 25) {
  const corte = new AbortController(), relogio = setTimeout(() => corte.abort(), segundos * 1000);
  let r, j = null;
  try {
    r = await fetch(`${C.API}/api/manha/${rota}`, { method: "POST", headers: { "Content-Type": "application/json" }, signal: corte.signal, body: JSON.stringify({ t: chave, ...dados }) });
    j = await r.json().catch(() => null);
  } catch { throw new Falha(0); } finally { clearTimeout(relogio); }
  if (!r.ok || !j) throw new Falha(r.status, j);
  return j;
}
// Muda alguma coisa e redesenha com o que o servidor devolveu
async function mudar(rota, dados, avisarEm) {
  try { E = await pedir(rota, dados); desenhar(); return true; }
  catch (e) {
    if (e.status === 401) return sair(), false;
    if (e.corpo?.estado) { E = e.corpo.estado; desenhar(); }
    if (avisarEm) avisarEm.textContent = e.message === "autorizacao" ? "Para guardar o que você escreve, marque a autorização." : "Não consegui salvar agora. Confira a internet e tente de novo.";
    return false;
  }
}

/* ---------- datas (vêm do servidor como 2027-01-04) ---------- */
const dia = s => { const [a, m, d] = s.slice(0, 10).split("-").map(Number); return new Date(a, m - 1, d); };
const soma = (s, n) => { const d = dia(s); d.setDate(d.getDate() + n); return d; };
const dias = (a, b) => Math.round((dia(b) - dia(a)) / 864e5);
const extenso = s => dia(s).toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long", year: "numeric" }).replace(/^./, c => c.toUpperCase());
const curta = s => dia(s).toLocaleDateString("pt-BR", { day: "numeric", month: "long" });
const semana = s => dia(s).toLocaleDateString("pt-BR", { weekday: "long" });
const quando = s => { const n = dias(E.hoje, s); return n <= 1 ? "amanhã" : n < 7 ? (/feira/.test(semana(s)) ? "na " : "no ") + semana(s) : `no dia ${curta(s)}`; };
const atras = s => { const n = dias(s, E.hoje); return n <= 0 ? "Hoje" : n === 1 ? "Ontem" : `Há ${n} dias`; };
const por = t => /^(o|a|os|as) /i.test(t) ? `pel${t[0].toLowerCase()}${t.slice(1)}` : `por ${t}`;

/* ---------- telas ---------- */
const TELAS = ["tela-aviso", "tela-entrar", "tela-hoje", "tela-caderno"];
const so = id => { for (const t of TELAS) $(t).hidden = t !== id; };
const irPara = n => { n.focus({ preventScroll: true }); n.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" }); };
function tela() {
  if (!E) return;
  const cad = location.hash === "#caderno";
  so(cad ? "tela-caderno" : "tela-hoje"); $("abas").hidden = false;
  for (const [id, on] of [["aba-hoje", !cad], ["aba-caderno", cad]]) on ? $(id).setAttribute("aria-current", "page") : $(id).removeAttribute("aria-current");
}

/* ---------- entrar ---------- */
let link = "";
function mostrarEntrar(titulo, texto) {
  E = null; $("abas").hidden = true; $("saudacao").textContent = "Bom dia"; $("data").textContent = "";
  $("entrar-titulo").textContent = titulo; $("entrar-texto").textContent = texto; $("entrar-aviso").textContent = "";
  $("email").value ||= ler("manha_email"); $("entrar-botao").textContent = link ? "Abrir neste aparelho" : "Receber o meu link"; so("tela-entrar");
}
const pedirEntrada = () => link ? mostrarEntrar("Confirme que é você", "Este link abre um caderno de orações pessoal. Digite o e-mail da assinatura para abrir neste aparelho. É só na primeira vez.")
  : mostrarEntrar("Entre com o seu e-mail", "Digite o e-mail que você usou na compra. Você recebe um link para abrir o seu espaço neste aparelho.");
function sair() { chave = ""; gravar("manha_chave", ""); pedirEntrada(); }
$("entrar").addEventListener("submit", async ev => {
  ev.preventDefault();
  const email = $("email").value.trim().toLowerCase(), aviso = $("entrar-aviso");
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { aviso.textContent = "Escreva o e-mail completo, como maria@gmail.com."; return $("email").focus(); }
  $("entrar-botao").disabled = true; aviso.textContent = "";
  try {
    if (link) {
      chave = (await pedir("entrar", { link, email })).t; gravar("manha_chave", chave); gravar("manha_email", email); link = "";
      $("entrar-botao").disabled = false; return abrir();
    }
    await pedir("link", { email }); gravar("manha_email", email);
    mostrarEntrar("Confira o seu e-mail", `Se ${email} tiver uma assinatura, o link chega em alguns minutos. Olhe também no spam e em Promoções.`);
  } catch (e) {
    if (e.message === "email") aviso.textContent = "Este não é o e-mail desta assinatura. Confira se é o mesmo da compra.";
    else if (e.message === "link") { link = ""; pedirEntrada(); $("entrar-aviso").textContent = "Este link não vale mais. Peça um novo aqui."; }
    else aviso.textContent = e.message === "limite" ? "Foram muitas tentativas. Espere uma hora e tente de novo." : "Não consegui falar com o servidor. Confira a internet e tente de novo.";
  }
  $("entrar-botao").disabled = false;
});

/* ---------- mensagem ---------- */
const blocoVersiculo = m => [el("blockquote", { className: "verso", textContent: m.verso }), el("p", { className: "ref", textContent: m.ref })];
function mostrarMensagem() {
  const alvo = $("mensagem"), e = E.entrada?.estado === "pronta" && !verPronta ? E.entrada : null, m = e || E.dia;
  if (!m) return alvo.replaceChildren();
  const sobre = el("p", { className: "sobre" });
  if (!e) sobre.textContent = m.sobre;
  else if (e.origem === "reserva") sobre.append(`Desta vez não consegui preparar uma oração só para o que você escreveu. Por enquanto, esta é sobre ${temaDe(e.tema).id === "geral" ? "os dias em que faltam palavras" : temaDe(e.tema).nome.toLowerCase()}.`);
  else if (e.texto) sobre.append("Para o que você escreveu: ", el("q", { textContent: e.texto }));
  else sobre.textContent = `Para hoje: ${temaDe(e.tema).nome.toLowerCase()}`;
  const pedido = e?.pedido && E.pedidos.find(p => p.id === e.pedido);
  const oracao = el("div", { className: "oracao" }, el("p", { textContent: m.oracao }),
    E.orado ? el("p", { className: "feito", textContent: `Oração de hoje feita. ${E.comecou ? "Amanhã às 6h tem outra esperando por você." : `A primeira manhã chega ${semana(E.assinatura.inicio)}, ${curta(E.assinatura.inicio)}.`}` })
            : el("button", { className: "amem", type: "button", textContent: "Amém", onclick: ev => { ev.currentTarget.disabled = true; mudar("amem").then(ok => { if (!ok) mostrarMensagem(); }); } }));
  const depois = el("div", { className: "depois" },
    pedido?.estado === "orando" && pedido.lembrar > E.hoje && el("p", {}, `Guardado no caderno: ${pedido.resumo}. Eu pergunto como foi ${quando(pedido.lembrar)}. `,
      el("button", { className: "texto", type: "button", textContent: "Não precisa lembrar", onclick: () => mudar("pedido/apagar", { id: pedido.id }) })),
    e?.origem === "reserva" && E.pode_escrever && el("button", { className: "texto", type: "button", textContent: "Tentar de novo com o que eu escrevi", onclick: () => { $("texto").value = e.texto; enviar(); } }),
    E.entrada?.estado === "pronta" && el("button", { className: "texto", type: "button", textContent: verPronta ? "Voltar à minha mensagem" : "Ver a mensagem pronta de hoje", onclick: () => { verPronta = !verPronta; mostrarMensagem(); irPara(alvo); } }));
  alvo.replaceChildren(sobre, ...blocoVersiculo(m), el("p", { className: "reflexao", textContent: m.reflexao }),
    el("h3", { textContent: "Um passo para hoje" }), el("p", { className: "passo", textContent: m.passo }), oracao, depois);
}
function mostrarCuidado(tipo) {
  const c = CUIDADO[tipo], nome = E?.nome || "mim";
  location.hash = "#hoje"; tela(); $("lembrete").replaceChildren();
  $("mensagem").replaceChildren(el("div", { className: "ajuda" }, el("h2", { textContent: c.titulo }), el("p", { textContent: c.texto }),
    el("ul", {}, ...c.contatos.map(([n, t, desc]) => el("li", {}, el("a", { href: `tel:${n}` }, el("b", { textContent: n }), el("span", {}, el("strong", { textContent: t }), desc))))),
    el("p", { textContent: c.depois }), el("p", { textContent: c.oracao.replaceAll("{nome}", nome) }),
    el("button", { className: "texto", type: "button", textContent: "Voltar à mensagem do dia", onclick: () => desenhar() })));
  irPara($("mensagem"));
}

/* ---------- escrever ---------- */
const FRASES = { ja_escreveu: "A sua mensagem de hoje já está pronta, logo abaixo.", gerando: "", autorizacao: "Para preparar a mensagem com o que você escreveu, marque a autorização.", vazio: "Escreva uma linha ou toque num tema." };
async function enviar() {
  if (ocupado) return;
  const texto = $("texto").value.trim(), aviso = $("aviso"); aviso.textContent = "";
  const grave = texto && desabafoGrave(texto);
  if (grave) { $("texto").value = ""; gravar("manha_rascunho", ""); return mostrarCuidado(grave); }   // nem sai do aparelho
  if (!texto && !tema) { aviso.textContent = "Escreva uma linha ou toque num tema. Se preferir, a mensagem de hoje já está logo abaixo."; return $("texto").focus(); }
  if (texto && !E.aceite && !$("aceite").checked) { $("aceite-linha").hidden = false; aviso.textContent = FRASES.autorizacao; return $("aceite").focus(); }
  ocupado = true; $("enviar").disabled = true; $("enviar").textContent = "Preparando…";
  if (texto) { $("mensagem").replaceChildren(el("p", { className: "espera", textContent: "Procurando um versículo para o que você escreveu e preparando a sua oração. Leva menos de um minuto." })); irPara($("mensagem")); }
  let cuidado = null;
  try {
    const r = await pedir("escrever", { texto, tema, aceite: E.aceite || $("aceite").checked }, 95);
    cuidado = r.cuidado; E = r; pronto();
  } catch (e) {
    if (e.status === 401) { ocupado = false; return sair(); }
    if (e.corpo?.estado) { E = e.corpo.estado; if (e.message === "ja_escreveu") pronto(); }
    else if (e.status) aviso.textContent = FRASES[e.message] || "Não consegui preparar agora. O que você escreveu continua aqui. Tente de novo em alguns minutos.";
    if (!e.status || e.message === "gerando") { if (await esperar()) pronto(); else aviso.textContent = "A internet falhou no meio do caminho. O que você escreveu continua aqui. Tente de novo."; }
  }
  ocupado = false; $("enviar").disabled = false; $("enviar").textContent = "Preparar a minha oração";
  desenhar();
  if (cuidado) mostrarCuidado(cuidado); else if (E.entrada) irPara($("mensagem"));
}
function pronto() { $("texto").value = ""; gravar("manha_rascunho", ""); tema = null; verPronta = false; }
// A conexão caiu ou o servidor ainda está preparando: a resposta fica guardada lá, então é só perguntar de novo
async function esperar() {
  for (let i = 0; i < 25; i++) {
    await new Promise(r => setTimeout(r, 4000));
    try { E = await pedir("hoje"); if (E.entrada?.estado !== "gerando") return !!E.entrada; } catch (e) { if (e.status) return false; }
  }
  return false;
}

/* ---------- lembrete e caderno ---------- */
const RESPOSTAS = [["respondido", "Foi respondido"], ["orando", "Ainda esperando"], ["diferente", "Não foi como eu pedi"]];
const RETORNO = {
  respondido: "Que bom. Está guardado no seu caderno, com a data de hoje, para você reler quando precisar lembrar.",
  orando: "Seguimos orando. Eu volto a perguntar daqui a uma semana.",
  diferente: "Sinto muito. Deus também ouve a oração de quem ficou sem entender. Se quiser, escreva hoje como você está." };
function mostrarLembrete() {
  const p = E.assinatura.ativa && E.pedidos.find(p => p.estado === "orando" && p.lembrar && p.lembrar <= E.hoje);
  $("lembrete").replaceChildren(...[retorno && el("div", { className: "lembra" }, el("p", { textContent: RETORNO[retorno] })),
    p && el("div", { className: "lembra" }, el("p", { textContent: `${atras(p.criado)} você orou ${por(p.resumo)}.` }), el("strong", { textContent: p.pergunta }),
      el("div", { className: "escolhas" }, ...RESPOSTAS.map(([k, t]) => el("button", { type: "button", textContent: t, onclick: async () => { retorno = k; if (!await mudar("pedido/responder", { id: p.id, estado: k })) { retorno = null; mostrarLembrete(); } } }))))].filter(Boolean));
}
function mostrarCaderno() {
  const tirar = (rota, id, oque) => el("button", { className: "texto", type: "button", textContent: "Apagar", ariaLabel: `Apagar ${oque}`, onclick: () => mudar(rota, { id }) });
  const item = (p, det) => el("li", { className: `pedido ${p.estado}` }, el("div", {}, el("strong", { textContent: p.resumo }), el("small", { textContent: det })), tirar("pedido/apagar", p.id, p.resumo));
  const de = s => E.pedidos.filter(p => p.estado === s);
  const parte = (t, itens, vazio) => (itens.length || vazio) && el("div", {}, el("h3", { textContent: t }), itens.length ? el("ul", {}, ...itens) : el("p", { className: "vazio", textContent: vazio }));
  $("caderno").replaceChildren(...[
    parte("Em oração", de("orando").map(p => item(p, `Desde ${curta(p.criado)}${E.assinatura.ativa && p.lembrar > E.hoje ? `, eu pergunto ${quando(p.lembrar)}` : ""}`)), E.assinatura.ativa ? "Nenhum pedido por enquanto. Escreva o primeiro acima." : "Nenhum pedido."),
    parte("Respondidos", de("respondido").map(p => item(p, `Pedido em ${curta(p.criado)}, respondido em ${curta(p.fim)}`))),
    parte("Foi diferente do que eu pedi", de("diferente").map(p => item(p, `Pedido em ${curta(p.criado)}`))),
    parte("Dias anteriores", E.entradas.map(e => el("li", {}, el("details", {}, el("summary", {}, e.texto || temaDe(e.tema).nome, el("small", { textContent: `${curta(e.data)}, ${e.ref}` })),
      el("p", { textContent: e.verso }), el("p", { textContent: e.reflexao }), el("p", { textContent: e.oracao }), tirar("entrada/apagar", e.id, `o dia ${curta(e.data)}`))))),
  ].filter(Boolean));
}
let confirma = 0;
function mostrarConta() {
  const a = E.assinatura, nome = el("input", { id: "nome", type: "text", maxLength: 24, value: E.nome, autocomplete: "given-name" }), aviso = el("p", { className: "aviso", role: "alert" });
  const pessoa = el("form", { className: "novo", noValidate: true }, el("label", { htmlFor: "nome", textContent: "Que nome usar nas suas orações" }), el("div", {}, nome, el("button", { type: "submit", textContent: "Salvar" })), aviso);
  pessoa.addEventListener("submit", ev => { ev.preventDefault(); nome.value.trim() ? mudar("nome", { nome: nome.value }, aviso) : nome.focus(); });
  const apagar = el("button", { className: "texto perigo", type: "button", textContent: "Apagar tudo o que eu escrevi", onclick: () => {
    if (Date.now() - confirma > 5000) { confirma = Date.now(); apagar.textContent = "Toque de novo para apagar. Não dá para desfazer"; setTimeout(() => { apagar.textContent = "Apagar tudo o que eu escrevi"; }, 5000); return; }
    confirma = 0; mudar("apagar-tudo", {}, aviso); } });
  $("conta").replaceChildren(...[el("h2", { textContent: "Sua assinatura" }),
    el("p", { textContent: a.ativa ? `Plano ${a.plano}. ${a.status === "cancelado" ? `Cancelada: as mensagens chegam até ${curta(a.ate)}.` : a.status === "atrasado" ? "O último pagamento não passou. Procure o e-mail da Kiwify para resolver." : `A próxima renovação é em ${curta(a.ate)}.`}` : "A assinatura terminou." }),
    a.ativa && el("p", {}, E.emails ? "O e-mail da manhã está ligado. " : "O e-mail da manhã está desligado. ", el("button", { className: "texto", type: "button", textContent: E.emails ? "Parar de receber" : "Voltar a receber", onclick: () => mudar("emails", { ligado: !E.emails }, aviso) })),
    a.ativa && pessoa,
    el("p", {}, "Para cancelar ou tirar dúvidas, escreva para ", el("a", { href: `mailto:${C.CONTATO}`, textContent: C.CONTATO }), "."),
    el("p", { className: "rodape" }, "O que você escreve fica só no seu caderno. A inteligência artificial lê para preparar a oração, e você apaga quando quiser. ", el("a", { href: "privacidade.html", textContent: "Privacidade e termos" })), apagar,
    el("button", { className: "texto", type: "button", textContent: "Sair deste aparelho", onclick: sair })].filter(Boolean));
}

/* ---------- desenhar ---------- */
function mostrarTemas() {
  $("temas").replaceChildren(...TEMAS.map(t => el("button", { type: "button", textContent: t.nome, ariaPressed: String(tema === t.id), onclick: () => { tema = tema === t.id ? null : t.id; $("aviso").textContent = ""; [...$("temas").children].forEach((b, i) => { b.ariaPressed = String(TEMAS[i].id === tema); }); } })));
}
const linhaAceite = () => { $("aceite-linha").hidden = E.aceite || !$("texto").value.trim(); $("aceite-linha-2").hidden = E.aceite || !$("novo-pedido").value.trim(); };
function desenhar() {
  const a = E.assinatura;
  $("saudacao").textContent = E.nome ? `Bom dia, ${E.nome}` : "Bom dia"; $("data").textContent = extenso(E.hoje);
  $("ceu").classList.toggle("amanheceu", E.orado || !!E.entrada);
  $("escrever").hidden = !E.pode_escrever; $("novo").hidden = !a.ativa;
  $("fim").hidden = a.ativa;
  if (!a.ativa) $("fim").replaceChildren(el("strong", { textContent: "A sua assinatura terminou" }), el("p", { textContent: `O seu caderno fica guardado até ${curta(a.guardado_ate)}. Até lá, você pode reler ou apagar.` }), el("p", {}, el("a", { href: "index.html#assinar", textContent: "Voltar a receber toda manhã" })));
  mostrarTemas(); linhaAceite(); mostrarLembrete(); mostrarMensagem(); mostrarCaderno(); mostrarConta(); tela();
}
$("escrever").addEventListener("submit", ev => { ev.preventDefault(); enviar(); });
$("texto").addEventListener("input", () => { gravar("manha_rascunho", $("texto").value); linhaAceite(); });
$("novo-pedido").addEventListener("input", linhaAceite);
$("novo").addEventListener("submit", async ev => {
  ev.preventDefault();
  const resumo = $("novo-pedido").value.trim(), aviso = $("aviso-pedido"); aviso.textContent = "";
  if (!resumo) return $("novo-pedido").focus();
  const grave = desabafoGrave(resumo);
  if (grave) { $("novo-pedido").value = ""; return mostrarCuidado(grave); }
  if (await mudar("pedido", { resumo, aceite: E.aceite || $("aceite-2").checked }, aviso)) { $("novo-pedido").value = ""; linhaAceite(); }
});
addEventListener("hashchange", () => { if (/^#(l|sair)=/.test(location.hash)) return comecar(); retorno = null; tela(); if (E) mostrarLembrete(); scrollTo(0, 0); });
// Página aberta desde ontem: ao voltar para ela, busca o dia novo
document.addEventListener("visibilitychange", () => { const h = new Date(), k = `${h.getFullYear()}-${String(h.getMonth() + 1).padStart(2, "0")}-${String(h.getDate()).padStart(2, "0")}`; if (!document.hidden && E && !ocupado && E.hoje !== k) abrir(); });

async function abrir() {
  try { E = await pedir("hoje"); retorno = null; $("texto").value ||= ler("manha_rascunho"); desenhar();
    if (E.entrada?.estado === "gerando") { ocupado = true; $("enviar").disabled = true; $("mensagem").replaceChildren(el("p", { className: "espera", textContent: "A sua oração está quase pronta…" })); if (await esperar()) pronto(); ocupado = false; $("enviar").disabled = false; if (E) desenhar(); }
  } catch (e) {
    if (e.status === 401) return sair();
    so("tela-aviso"); $("tela-aviso").replaceChildren(el("h2", { textContent: "Não consegui abrir agora" }), el("p", { textContent: "Pode ser a internet ou o nosso servidor. A mensagem de hoje também está no seu e-mail." }),
      el("button", { className: "principal", type: "button", textContent: "Tentar de novo", onclick: () => location.reload() }));
  }
}
function comecar() {
  const h = new URLSearchParams(location.hash.slice(1)), parar = h.get("sair"), l = h.get("l");
  if (parar || l) history.replaceState(null, "", location.pathname + "#hoje");   // o link some da barra e do histórico
  if (parar) {
    so("tela-aviso"); $("abas").hidden = true;
    const p = el("p", { textContent: "A assinatura e o seu caderno continuam. Só o e-mail para." });
    const b = el("button", { className: "principal", type: "button", textContent: "Parar o e-mail da manhã", onclick: async () => {
      b.disabled = true;
      try { if (!(await fetch(`${C.API}/api/manha/sair?t=${encodeURIComponent(parar)}`, { method: "POST" })).ok) throw 0; $("tela-aviso").replaceChildren(el("h2", { textContent: "Pronto" }), el("p", { textContent: "O e-mail da manhã parou. A mensagem continua aqui na página, e dá para ligar de novo no Caderno, no fim da tela." })); }
      catch { b.disabled = false; p.textContent = "Não consegui agora. Confira a internet e toque de novo."; } } });
    return $("tela-aviso").replaceChildren(el("h2", { textContent: "Parar de receber o e-mail da manhã?" }), p, b);
  }
  if (l && !chave) { link = l; return pedirEntrada(); }   // aparelho que já entrou continua entrando sem perguntar nada
  chave ? abrir() : pedirEntrada();
}
comecar();
}
