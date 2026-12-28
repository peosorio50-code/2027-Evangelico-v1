"""Cada Manhã: devocional diário por assinatura (público evangélico), dentro do servidor que já atende os outros produtos.

O site é estático (Cloudflare Pages) e chama estas rotas em https://api.mapadaalma.online/api/manha/...
  POST /api/manha/amostra            página de vendas: prepara a mensagem grátis para o que a pessoa escreveu
  POST /api/manha/entrar             aparelho novo: link do e-mail + e-mail da assinatura → chave deste aparelho
  POST /api/manha/link               manda de novo o link de acesso (responde sempre igual: não revela quem assina)
  POST /api/manha/hoje               tudo o que a página da assinante mostra
  POST /api/manha/escrever           a adaptação do dia (uma por dia): versículo, reflexão, passo e oração
  POST /api/manha/amem, /pedido, /pedido/responder, /pedido/apagar, /entrada/apagar, /apagar-tudo, /nome, /emails
  GET e POST /api/manha/sair?t=...   parar de receber o e-mail da manhã (não cancela a assinatura)
A venda chega pelo MESMO webhook da Kiwify (/webhook/kiwify/<segredo>): o servidor.py vê "Cada Manhã" no nome do produto e chama
evento_kiwify() daqui. Este módulo tem tabelas próprias (manha_*) e não mexe em nenhuma outra compra.
Os textos (manhãs prontas, temas, versículos, instruções da IA) ficam em manha_textos.json, gerado por ferramentas/exportar_textos.js.

Comandos (na VPS, em /opt/mapadaalma):
  ./venv/bin/python manha.py diagnostico              → confere a configuração, o remetente, a IA e os textos
  ./venv/bin/python manha.py modelos                  → modelos de IA que a sua chave pode usar (para o MANHA_MODELO)
  ./venv/bin/python manha.py experimentar "TEXTO"     → pede à IA de verdade uma mensagem para esse texto e mostra na tela
  ./venv/bin/python manha.py teste EMAIL              → manda para EMAIL a mensagem da primeira manhã, como a assinante recebe
  ./venv/bin/python manha.py ver N                    → mostra a mensagem pronta do dia N
  ./venv/bin/python manha.py status                   → assinantes, receita por mês, envios de hoje, uso da IA e amostras (só números)
  ./venv/bin/python manha.py funil [DIAS]             → funil da página de vendas (contador próprio)
  ./venv/bin/python manha.py buscar EMAIL             → situação de uma pessoa, cobranças e link de acesso
  ./venv/bin/python manha.py liberar EMAIL [MESES] [NOME] → dá acesso sem cobrança (cortesia, teste ou venda que não chegou)
  ./venv/bin/python manha.py trocar-link EMAIL        → invalida o link e os aparelhos atuais e manda um link novo
  ./venv/bin/python manha.py apagar EMAIL             → LGPD: apaga o que a pessoa escreveu e o cadastro (mantém o valor pago)
"""
import asyncio, calendar, concurrent.futures, datetime as dt, html as H, ipaddress, json, logging, os, pathlib, re, secrets, sys, threading, time, unicodedata
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse

router = APIRouter()  # antes do import do servidor: ele inclui estas rotas ao carregar
import servidor as S  # noqa: E402

log = logging.getLogger("mapa")  # mesmo arquivo de log do servidor. Nunca registre aqui o que a pessoa escreveu.
T = json.loads(pathlib.Path(__file__).with_name("manha_textos.json").read_text(encoding="utf-8"))
VERSOS = {v["id"]: v for v in T["versiculos"]}
POR_REF = {v["ref"]: v for v in T["versiculos"]}
TEMAS = {t["id"]: t for t in T["temas"]}
CUIDADO = {k: re.compile(c["pistas"]) for k, c in T["cuidado"].items()}
PROIBIDO = re.compile(T["proibido"])
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
FOLGA = {"ativo": 10, "atrasado": 5}   # dias de tolerância depois do vencimento: um aviso atrasado da Kiwify não corta quem pagou
TENTATIVAS_IA = 3                      # por dia. Só conta de novo quando a IA falhou: deu certo, a adaptação do dia foi usada
_trab = {"ok": False, "limpeza": ""}
_pool = concurrent.futures.ThreadPoolExecutor(max_workers=8, thread_name_prefix="manha-ia")  # fila própria: não segura os outros produtos
_na_fila = {"n": 0}
_limites = {}
try:
    from zoneinfo import ZoneInfo
    FUSO = ZoneInfo("America/Sao_Paulo")
except Exception:  # sem a base de fusos: o Brasil não tem mais horário de verão
    FUSO = dt.timezone(dt.timedelta(hours=-3))


# ------------------------------------------------------------------ configuração e datas
def cfg(k, padrao=""):
    v = os.environ.get(k)
    return v.strip() if v and v.strip() else padrao


def site():
    return cfg("MANHA_SITE", "https://manha.meuversiculo.online").rstrip("/")


def api():
    return cfg("MANHA_API", S.CFG["API_URL"]).rstrip("/")


def contato():
    return cfg("MANHA_CONTATO", "contato@meuversiculo.online")


def remetente():
    """Remetente da marca evangélica. Sem um configurado, NÃO usa o de outra marca: devolve None e o envio para com aviso."""
    if cfg("MANHA_REMETENTE"):
        return cfg("MANHA_REMETENTE")
    m = re.search(r"[^\s<>]+@[^\s<>]+", S.CFG.get("EMAIL_REMETENTE_PROMESSA") or "")
    return f"Cada Manhã <{m[0]}>" if m else None


def _relogio():
    return dt.datetime.now(FUSO)


def hoje():
    return _relogio().date()


def agora():
    return _relogio().replace(tzinfo=None).isoformat(timespec="seconds")


def _antes(**k):
    return (_relogio().replace(tzinfo=None) - dt.timedelta(**k)).isoformat(timespec="seconds")


def _data(v):
    """Aceita as formas de data que aparecem na Kiwify e no banco. Devolve date ou None."""
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    t = str(v or "").strip()
    try:
        d = dt.datetime.fromisoformat(t.replace("Z", "+00:00"))
        return (d.astimezone(FUSO) if d.tzinfo else d).date()
    except ValueError:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", t)
        try:
            return dt.date(*map(int, m.groups())) if m else None
        except ValueError:
            return None


def _mais_meses(d, n):
    a, m = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + a, m + 1, min(d.day, calendar.monthrange(d.year + a, m + 1)[1]))


def curta(d):
    d = _data(d)
    return f"{d.day} de {MESES[d.month - 1]}"


def extenso(d):
    return f"{SEMANA[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}"


# ------------------------------------------------------------------ banco
def tabelas():
    with S._lock, S.db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS manha_assinantes(id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE, nome TEXT, link TEXT UNIQUE, token TEXT UNIQUE,
            sair TEXT UNIQUE, status TEXT, plano TEXT, sub_id TEXT, acesso_ate TEXT, fim TEXT, inicio TEXT, aceite TEXT, emails INT DEFAULT 1, ref TEXT,
            criado TEXT, atualizado TEXT);
        CREATE TABLE IF NOT EXISTS manha_cobrancas(order_id TEXT PRIMARY KEY, assinante_id INT, sub_id TEXT, status TEXT, plano TEXT, meses INT, valor INT,
            metodo TEXT, ate TEXT, criado TEXT, atualizado TEXT);
        CREATE TABLE IF NOT EXISTS manha_dias(assinante_id INT, data TEXT, n INT, envio TEXT, tentativas INT DEFAULT 0, envio_em TEXT, aberto TEXT, amem TEXT,
            ia INT DEFAULT 0, PRIMARY KEY(assinante_id, data));
        CREATE TABLE IF NOT EXISTS manha_entradas(id INTEGER PRIMARY KEY AUTOINCREMENT, assinante_id INT, chave TEXT, data TEXT, estado TEXT, origem TEXT,
            texto TEXT, tema TEXT, v INT, reflexao TEXT, passo TEXT, oracao TEXT, pedido_id INT, criado TEXT, UNIQUE(assinante_id, chave));
        CREATE TABLE IF NOT EXISTS manha_pedidos(id INTEGER PRIMARY KEY AUTOINCREMENT, assinante_id INT, resumo TEXT, pergunta TEXT, criado TEXT, lembrar TEXT,
            estado TEXT, fim TEXT);
        CREATE TABLE IF NOT EXISTS manha_amostras(id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT, criado TEXT, nome TEXT, texto TEXT, tema TEXT, resposta TEXT);
        CREATE TABLE IF NOT EXISTS manha_avisos(assinante_id INT, tipo TEXT, chave TEXT, criado TEXT, enviado TEXT, tentativas INT DEFAULT 0, tentado TEXT,
            PRIMARY KEY(assinante_id, tipo, chave));
        CREATE TABLE IF NOT EXISTS manha_recup(id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT, nome TEXT, tipo TEXT, link TEXT, plano TEXT, status TEXT,
            criado TEXT, enviado TEXT);
        CREATE TABLE IF NOT EXISTS manha_uso(data TEXT, origem TEXT, chamadas INT DEFAULT 0, ok INT DEFAULT 0, entrada INT DEFAULT 0, cache_escrita INT DEFAULT 0,
            cache_leitura INT DEFAULT 0, saida INT DEFAULT 0, PRIMARY KEY(data, origem));
        CREATE INDEX IF NOT EXISTS manha_dias_data ON manha_dias(data);
        CREATE INDEX IF NOT EXISTS manha_ped_ass ON manha_pedidos(assinante_id);
        CREATE INDEX IF NOT EXISTS manha_cob_ass ON manha_cobrancas(assinante_id);
        CREATE INDEX IF NOT EXISTS manha_am_ref ON manha_amostras(ref);
        CREATE INDEX IF NOT EXISTS manha_recup_email ON manha_recup(email);
        """)


def iniciar():
    """Chamado no startup do servidor.py: cria as tabelas e liga o trabalhador (uma vez só)."""
    tabelas()
    if _trab["ok"]:
        return
    _trab["ok"] = True
    with S._lock, S.db() as c:  # caiu no meio de uma resposta da IA: libera a pessoa para mandar de novo (o texto está no aparelho dela)
        c.execute("DELETE FROM manha_entradas WHERE estado='gerando'")
    threading.Thread(target=_trabalhador, daemon=True, name="manha").start()
    log.info("manha: iniciado")


def _um(sql, *args):
    with S.db() as c:
        r = c.execute(sql, args).fetchone()
    return dict(r) if r else None


def _todos(sql, *args):
    with S.db() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


# ------------------------------------------------------------------ textos
def _txt(v, n):
    return re.sub(r"[ \t]+", " ", v).strip()[:n] if isinstance(v, str) else ""


def _nome(v, palavras=1):
    """Só o primeiro nome, com letras. Na página, a pessoa pode escolher um nome composto (Ana Paula)."""
    p = [re.sub(r"[^\w'’-]|[\d_]", "", x) for x in _txt(v, 80).split()[:palavras]]
    return " ".join(x[:1].upper() + (x[1:].lower() if x.isupper() else x[1:]) for x in p if x)[:24].strip()


def simples(t):
    t = "".join(ch for ch in unicodedata.normalize("NFD", t.lower()) if not "\u0300" <= ch <= "\u036f")
    return re.sub(r"\s+", " ", t)


def desabafo_grave(texto):
    t = simples(texto or "")
    return next((k for k in ("crise", "violencia") if CUIDADO[k].search(t)), None)


def tema_do_texto(texto):
    t = simples(texto or "")
    return next((x for x in T["temas"] if re.search(r"\b(" + x["pistas"] + ")", t)), T["tema_geral"])


def com_nome(t, nome):
    if nome:
        return t.replace("{nome}", nome)
    return re.sub(r"(^|[.!?] )tua ovelha", r"\1Tua ovelha", t.replace("{nome}", "tua ovelha"))  # sem nome é raro: a Kiwify manda


def do_tema(t, nome):
    return {"v": POR_REF[t["ref"]]["id"], **{k: com_nome(t[k], nome) for k in ("reflexao", "passo", "oracao")}}


def mensagem_pronta(n, nome):
    """A mensagem escrita à mão. n é a posição da pessoa na sequência (0 = primeira manhã); None = ainda não começou."""
    if n is None:
        t, sobre, titulo = T["antes"], T["antes"]["titulo"], T["antes"]["titulo"]
    elif n < len(T["dias"]):
        t = T["dias"][n]; sobre, titulo = t["sobre"], t["titulo"]
    else:  # acabaram as mensagens prontas: gira pelos temas até o próximo propósito ser escrito (o admin é avisado antes)
        giro = T["temas"] + [T["tema_geral"]]
        t = giro[(n - len(T["dias"])) % len(giro)]; sobre = "Mensagem do dia"
        titulo = f"Para hoje: {t['nome'].lower()}" if t is not T["tema_geral"] else "Quando faltam as palavras"
    v = POR_REF[t["ref"]]
    return {"sobre": sobre, "titulo": titulo, "ref": v["ref"], "verso": v["texto"], **{k: com_nome(t[k], nome) for k in ("reflexao", "passo", "oracao")}}


# ------------------------------------------------------------------ IA
_TEXTO = {"type": ["string", "null"]}
ESQUEMA = {"type": "object", "additionalProperties": False, "required": ["cuidado", "versiculo", "reflexao", "passo", "oracao", "lembrete"], "properties": {
    "cuidado": {"type": "string", "enum": ["nenhum", "crise", "violencia"]}, "versiculo": {"type": ["integer", "null"]},
    "reflexao": _TEXTO, "passo": _TEXTO, "oracao": _TEXTO,
    "lembrete": {"anyOf": [{"type": "object", "additionalProperties": False, "required": ["resumo", "pergunta", "dias"], "properties": {
        "resumo": {"type": "string"}, "pergunta": {"type": "string"}, "dias": {"type": "integer"}}}, {"type": "null"}]}}}


def prompt_dados(d):
    j = lambda x: json.dumps(x, ensure_ascii=False)
    return (f"Dados de hoje\nNome: {j(d['nome']) if d.get('nome') else 'não informou (ore sem usar nome)'}\nData: {d['data']}\nTema que ela tocou: {j(d['tema']) if d.get('tema') else 'nenhum'}\n"
            f"Pedidos de oração recentes (use só se tiver ligação clara com hoje): {j(d['pedidos']) if d.get('pedidos') else 'nenhum'}\n"
            f"O que ela escreveu: {j(d['texto'])}")


def conferir(r):
    """Confere tudo o que a IA devolve (igual ao conferirResposta do prompt.js). O que não passa vira None e entra um texto escrito à mão."""
    if not isinstance(r, dict):
        return None
    if r.get("cuidado") in ("crise", "violencia"):
        return {"cuidado": r["cuidado"]}
    limpo = lambda k: re.sub(r" [—–] ", ", ", re.sub(r"\s+", " ", r[k] if isinstance(r.get(k), str) else "")).strip()
    m = {"v": r.get("versiculo"), "reflexao": limpo("reflexao"), "passo": limpo("passo"), "oracao": limpo("oracao")}
    n = {k: len(m[k].split()) for k in ("reflexao", "passo", "oracao")}
    if type(m["v"]) is not int or m["v"] not in VERSOS or not 25 <= n["reflexao"] <= 130 or not 1 <= n["passo"] <= 50 or not 15 <= n["oracao"] <= 110:
        return None
    if PROIBIDO.search(simples(f"{m['reflexao']} {m['passo']} {m['oracao']}")):
        return None
    if not re.search(r"amém[.!]?$", m["oracao"], re.I):
        m["oracao"] = re.sub(r"[.\s]*$", "", m["oracao"]) + ". Amém."
    l = r.get("lembrete")
    if isinstance(l, dict) and _txt(l.get("resumo"), 80) and _txt(l.get("pergunta"), 100):
        dias = l.get("dias")
        m["lembrete"] = {"resumo": _txt(l["resumo"], 80), "pergunta": _txt(l["pergunta"], 100), "dias": min(14, max(1, dias)) if isinstance(dias, int) else 3}
    return m


def _cliente_ia():
    import anthropic
    chave = cfg("MANHA_ANTHROPIC_API_KEY") or None  # vazio = usa a ANTHROPIC_API_KEY do servidor
    return anthropic.Anthropic(api_key=chave, max_retries=0) if chave else anthropic.Anthropic(max_retries=0)


def _chamar_ia(dados, segundos):
    """Uma chamada. Devolve (resposta em JSON, uso). Levanta erro em qualquer falha: quem chama decide o que mostrar."""
    if S.CFG.get("MOCK_IA") == "1":
        p = "palavra " * 30
        return {"cuidado": "nenhum", "versiculo": 61, "reflexao": p.strip() + ".", "passo": "Ore por isso agora.", "oracao": f"Senhor, cuida de {dados['nome']}. {p.strip()}. Amém.",
                "lembrete": None}, None
    import anthropic
    modelo = cfg("MANHA_MODELO")
    if not modelo:
        raise RuntimeError("MANHA_MODELO vazio no .env (rode: manha.py modelos)")
    cli = _cliente_ia()
    # As instruções e a lista de versículos são iguais para todo mundo: ficam em cache e custam 10% na releitura.
    base = dict(model=modelo, max_tokens=8000, timeout=segundos, messages=[{"role": "user", "content": prompt_dados(dados)}],
                system=[{"type": "text", "text": T["sistema"], "cache_control": {"type": "ephemeral"}}])
    fmt = {"effort": cfg("MANHA_ESFORCO", "medium"), "format": {"type": "json_schema", "schema": ESQUEMA}}
    try:  # se o modelo recusar por engano, a própria API tenta num modelo reserva
        msg = cli.beta.messages.create(**base, output_config=fmt, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
    except (TypeError, AttributeError, anthropic.BadRequestError):
        try:
            msg = cli.messages.create(**base, output_config=fmt)
        except TypeError:  # SDK antigo, sem output_config: o formato já está pedido nas instruções
            msg = cli.messages.create(**base)
    if msg.stop_reason != "end_turn":
        raise RuntimeError(f"stop_reason={msg.stop_reason}")
    blocos = [b.text for b in msg.content if getattr(b, "type", "") == "text"]
    txt = blocos[-1] if blocos else ""
    return json.loads(txt[txt.find("{"): txt.rfind("}") + 1]), getattr(msg, "usage", None)


def perguntar(dados, origem, limite):
    """Pede a mensagem à IA e confere. Tenta de novo uma vez se a primeira falhar rápido. Devolve o resultado conferido ou None.
    limite é a hora (time.monotonic) em que a pessoa precisa ter uma resposta: a espera na fila também conta."""
    for vez in (1, 2):
        resta = limite - time.monotonic()
        if resta < (20 if vez == 2 else 8):
            break
        uso = ok = None
        try:
            bruto, uso = _chamar_ia(dados, resta)
            ok = conferir(bruto)
            if not ok:
                log.warning("manha: resposta da IA não passou na conferência (%s, tentativa %s)", origem, vez)
        except Exception as x:
            log.warning("manha: IA falhou (%s, tentativa %s): %s %s", origem, vez, type(x).__name__, str(x)[:200])
            if vez == 2 or limite - time.monotonic() < 20:
                S.alerta_admin("Cada Manhã: a IA falhou", f"{type(x).__name__}: {str(x)[:500]}\nQuem escreveu recebeu um texto pronto do tema. Confira: manha.py diagnostico")
        _contar_uso(origem, bool(ok), uso)
        if ok:
            return ok
    return None


def _contar_uso(origem, ok, uso):
    g = lambda k: int(getattr(uso, k, 0) or 0)
    with S._lock, S.db() as c:
        c.execute("INSERT OR IGNORE INTO manha_uso(data,origem) VALUES(?,?)", (hoje().isoformat(), origem))
        c.execute("UPDATE manha_uso SET chamadas=chamadas+1, ok=ok+?, entrada=entrada+?, cache_escrita=cache_escrita+?, cache_leitura=cache_leitura+?, saida=saida+? "
                  "WHERE data=? AND origem=?", (int(ok), g("input_tokens"), g("cache_creation_input_tokens"), g("cache_read_input_tokens"), g("output_tokens"),
                                                hoje().isoformat(), origem))


async def _na_pool(fn, *args):
    """Roda na fila própria da IA. Com fila grande demais, avisa na hora em vez de deixar a pessoa esperando."""
    if _na_fila["n"] >= 40:
        return None
    _na_fila["n"] += 1
    try:
        return await asyncio.get_running_loop().run_in_executor(_pool, fn, *args)
    finally:
        _na_fila["n"] -= 1


# ------------------------------------------------------------------ entrada das rotas
async def _json(req, limite=6000):
    corpo = await req.body()
    if len(corpo) > limite:
        raise HTTPException(413, "grande demais")
    try:
        j = json.loads(corpo or b"{}")
    except ValueError:
        raise HTTPException(400, "json inválido")
    if not isinstance(j, dict):
        raise HTTPException(400, "json inválido")
    return j


def _ip(req):
    ip = req.headers.get("cf-connecting-ip") or (req.headers.get("x-forwarded-for") or "").split(",")[0].strip() or (req.client.host if req.client else "")
    try:  # no IPv6, uma casa inteira usa o mesmo /64
        e = ipaddress.ip_address(ip)
        return str(ipaddress.ip_network(f"{ip}/64", strict=False)) if e.version == 6 else ip
    except ValueError:
        return "?"


def _limite(chave, maximo, segundos):
    """True se ainda pode. Fica só na memória: o IP não vai para o banco nem para o log."""
    t = time.time()
    if len(_limites) > 20000:
        _limites.clear()
    l = [x for x in _limites.get(chave, []) if t - x < segundos]
    ok = len(l) < maximo
    _limites[chave] = l + [t] if ok else l
    return ok


def _erro(status, codigo, **extra):
    return JSONResponse({"erro": codigo, **extra}, status_code=status)


# ------------------------------------------------------------------ amostra grátis (página de vendas)
def _ref_ok(ref):
    return isinstance(ref, str) and re.fullmatch(r"cm[a-z0-9]{12,36}", ref) is not None


@router.post("/api/manha/amostra")
async def api_amostra(req: Request):
    j = await _json(req)
    ref, texto, tema = j.get("ref"), _txt(j.get("texto"), 400), j.get("tema") if j.get("tema") in TEMAS else None
    if not _ref_ok(ref) or not texto:
        return _erro(400, "dados")
    grave = desabafo_grave(texto)
    if grave:
        return {"cuidado": grave}
    if j.get("aceite") is not True:
        return _erro(400, "autorizacao")
    usadas = _um("SELECT COUNT(*) n FROM manha_amostras WHERE ref=?", ref)["n"]
    if usadas >= int(cfg("MANHA_GRATIS", "2")) or not _limite("amostra:" + _ip(req), 40, 3600) or not _limite("ref:" + ref, 5, 3600):
        return _erro(429, "limite")
    gastas = (_um("SELECT chamadas FROM manha_uso WHERE data=? AND origem='amostra'", hoje().isoformat()) or {}).get("chamadas", 0)
    if gastas >= int(cfg("MANHA_AMOSTRAS_DIA", "600")):
        S.alerta_admin("Cada Manhã: teto de amostras do dia", f"{gastas} amostras com IA hoje. As próximas recebem o texto pronto do tema. O teto é MANHA_AMOSTRAS_DIA no .env.")
        return _erro(429, "teto_do_dia")
    nome = _nome(j.get("nome"))
    r = await _na_pool(_preparar_amostra, ref, nome, texto, tema, time.monotonic() + 42)
    return r if r else _erro(503, "indisponivel")  # a página mostra o texto pronto do tema


def _preparar_amostra(ref, nome, texto, tema, limite):
    r = perguntar({"nome": nome, "data": extenso(hoje()), "texto": texto, "tema": TEMAS[tema]["nome"] if tema else None, "pedidos": []}, "amostra", limite)
    if r and not r.get("cuidado"):  # quando a IA percebe risco, o texto não é guardado
        with S._lock, S.db() as c:
            c.execute("INSERT INTO manha_amostras(ref,criado,nome,texto,tema,resposta) VALUES(?,?,?,?,?,?)",
                      (ref, agora(), nome, texto, tema, json.dumps(r, ensure_ascii=False)))
    return r


# ------------------------------------------------------------------ assinante: acesso
def tem_acesso(a, dia=None):
    ate = _data(a["acesso_ate"])
    return bool(ate) and (dia or hoje()) <= ate + dt.timedelta(days=FOLGA.get(a["status"], 0))


def _assinante(j):
    t = j.get("t")
    a = _um("SELECT * FROM manha_assinantes WHERE token=?", t) if isinstance(t, str) and len(t) >= 20 else None
    if not a:
        raise HTTPException(401, "entre de novo")
    return a


def _reler(a):
    return _um("SELECT * FROM manha_assinantes WHERE id=?", a["id"])


def _garantir_dia(c, a, d):
    """Cria a linha do dia da pessoa. A posição na sequência anda um passo por dia usado, então ninguém pula mensagem se o servidor falhar."""
    if d < _data(a["inicio"]):
        c.execute("INSERT OR IGNORE INTO manha_dias(assinante_id,data) VALUES(?,?)", (a["id"], d.isoformat()))
    else:
        c.execute("INSERT OR IGNORE INTO manha_dias(assinante_id,data,n) SELECT ?,?,COALESCE(MAX(n),-1)+1 FROM manha_dias WHERE assinante_id=?",
                  (a["id"], d.isoformat(), a["id"]))
    return dict(c.execute("SELECT * FROM manha_dias WHERE assinante_id=? AND data=?", (a["id"], d.isoformat())).fetchone())


@router.post("/api/manha/entrar")
async def api_entrar(req: Request):
    """O link do e-mail sozinho não abre o caderno: devocional é encaminhado para a família inteira. Em aparelho novo, a pessoa confirma o e-mail."""
    j = await _json(req)
    link, email = j.get("link"), _txt(j.get("email"), 120).lower()
    if not isinstance(link, str) or not _limite("entrar:" + _ip(req), 40, 3600) or not _limite("entrar:" + link[:60], 10, 3600):
        return _erro(429, "limite")
    a = _um("SELECT * FROM manha_assinantes WHERE link=?", link) if len(link) >= 16 else None
    if not a:
        return _erro(404, "link")
    if email != a["email"]:
        return _erro(403, "email")
    return {"t": a["token"]}


@router.post("/api/manha/link")
async def api_link(req: Request):
    j = await _json(req)
    email = _txt(j.get("email"), 120).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return _erro(400, "email")
    if _limite("link:" + _ip(req), 20, 3600) and _limite("link:" + email, 3, 3600):
        a = _um("SELECT * FROM manha_assinantes WHERE email=?", email)
        if a:
            avisar(a["id"], "link", agora())
    return {"ok": True}  # sempre igual: não revela quem assina


# ------------------------------------------------------------------ assinante: a página
def _entrada_publica(e):
    if e["estado"] == "gerando":
        return {"id": e["id"], "estado": "gerando"}
    v = VERSOS[e["v"]]
    return {"id": e["id"], "estado": "pronta", "data": e["data"], "origem": e["origem"], "texto": e["texto"] or "", "tema": e["tema"], "ref": v["ref"], "verso": v["texto"],
            "reflexao": e["reflexao"], "passo": e["passo"], "oracao": e["oracao"], "pedido": e["pedido_id"]}


def estado(a, **extra):
    d, chave = hoje(), hoje().isoformat()
    ativo = tem_acesso(a)
    with S._lock, S.db() as c:
        if ativo:
            dia = _garantir_dia(c, a, d)
            c.execute("UPDATE manha_dias SET aberto=? WHERE assinante_id=? AND data=? AND aberto IS NULL", (agora(), a["id"], chave))
        else:
            dia = {"n": None, "amem": None, "ia": 0}
        entradas = [dict(r) for r in c.execute("SELECT * FROM manha_entradas WHERE assinante_id=? ORDER BY data DESC, id DESC LIMIT 120", (a["id"],))]
        pedidos = [dict(r) for r in c.execute("SELECT id,resumo,pergunta,criado,lembrar,estado,fim FROM manha_pedidos WHERE assinante_id=? ORDER BY id", (a["id"],))]
        orados = c.execute("SELECT COUNT(*) FROM manha_dias WHERE assinante_id=? AND amem IS NOT NULL", (a["id"],)).fetchone()[0]
    e = next((x for x in entradas if x["chave"] == chave), None)
    if e and e["estado"] == "gerando" and e["criado"] < _antes(minutes=2):
        e = None  # ficou pelo caminho: a pessoa pode mandar de novo
    fim = _data(a["fim"]) or d
    return {"nome": a["nome"] or "", "hoje": chave, "aceite": bool(a["aceite"]), "emails": bool(a["emails"]), "comecou": d >= _data(a["inicio"]),
            "dia": mensagem_pronta(dia["n"], a["nome"]) if ativo else None, "orado": bool(dia["amem"]), "orados": orados,
            "entrada": _entrada_publica(e) if e else None, "pode_escrever": ativo and not (e and e["origem"] == "ia") and dia["ia"] < TENTATIVAS_IA,
            "entradas": [_entrada_publica(x) for x in entradas if x["estado"] == "pronta" and x["chave"] != chave], "pedidos": pedidos,
            "assinatura": {"ativa": ativo, "status": a["status"], "plano": a["plano"], "ate": a["acesso_ate"], "inicio": a["inicio"],
                           "guardado_ate": None if ativo else (fim + dt.timedelta(days=90)).isoformat()}, **extra}


@router.post("/api/manha/hoje")
async def api_hoje(req: Request):
    return estado(_assinante(await _json(req)))


@router.post("/api/manha/escrever")
async def api_escrever(req: Request):
    j = await _json(req)
    a = _assinante(j)
    texto, tema = _txt(j.get("texto"), 600), j.get("tema") if j.get("tema") in TEMAS else None
    grave = desabafo_grave(texto)
    if grave:  # antes de qualquer outra regra, e sem guardar nada
        return estado(a, cuidado=grave)
    if not tem_acesso(a):
        return _erro(402, "sem_acesso", estado=estado(a))
    if not texto and not tema:
        return _erro(400, "vazio")
    if not texto:  # só tocou num tema: texto pronto, sem IA
        if (_entrada_de_hoje(a) or {}).get("origem") == "ia":
            return _erro(409, "ja_escreveu", estado=estado(a))
        _guardar_entrada(a["id"], hoje(), {**do_tema(TEMAS[tema], a["nome"]), "origem": "tema", "tema": tema, "texto": ""})
        return estado(a)
    if not a["aceite"]:
        if j.get("aceite") is not True:
            return _erro(400, "autorizacao")
        _mudar(a, aceite=agora())
    vez = _reservar_ia(a)
    if vez in ("ja_escreveu", "gerando"):
        return _erro(409, vez, estado=estado(a))
    pedidos = [{"pedido": p["resumo"], "desde": curta(p["criado"])} for p in
               _todos("SELECT resumo, criado FROM manha_pedidos WHERE assinante_id=? AND estado='orando' ORDER BY id DESC LIMIT 4", a["id"])[::-1]]
    dados = {"nome": a["nome"], "data": extenso(hoje()), "texto": texto, "tema": TEMAS[tema]["nome"] if tema else None, "pedidos": pedidos}
    args = (a["id"], hoje(), a["nome"], dados, tema)
    # Se a IA já falhou demais hoje, ou se a fila está cheia, entra o texto pronto do tema
    r = (await _na_pool(_preparar_dia, *args, time.monotonic() + 80) if vez == "ok" else None) or _preparar_dia(*args, None)
    return estado(_reler(a), **({"cuidado": r["cuidado"]} if r.get("cuidado") else {}))


def _entrada_de_hoje(a):
    return _um("SELECT * FROM manha_entradas WHERE assinante_id=? AND chave=?", a["id"], hoje().isoformat())


def _reservar_ia(a):
    """Marca o dia como "gerando" (evita toque duplo) e gasta uma tentativa. O texto só é guardado depois que a IA diz que não é um caso de cuidado."""
    d = hoje()
    with S._lock, S.db() as c:
        dia = _garantir_dia(c, a, d)
        e = c.execute("SELECT * FROM manha_entradas WHERE assinante_id=? AND chave=?", (a["id"], d.isoformat())).fetchone()
        if e and e["origem"] == "ia":
            return "ja_escreveu"
        if e and e["estado"] == "gerando" and e["criado"] >= _antes(minutes=2):
            return "gerando"
        if dia["ia"] >= TENTATIVAS_IA:
            return "limite"
        c.execute("UPDATE manha_dias SET ia=ia+1 WHERE assinante_id=? AND data=?", (a["id"], d.isoformat()))
        c.execute("DELETE FROM manha_entradas WHERE assinante_id=? AND chave=?", (a["id"], d.isoformat()))
        c.execute("INSERT INTO manha_entradas(assinante_id,chave,data,estado,criado) VALUES(?,?,?,'gerando',?)", (a["id"], d.isoformat(), d.isoformat(), agora()))
    return "ok"


def _preparar_dia(aid, d, nome, dados, tema, limite):
    r = perguntar(dados, "assinante", limite) if limite else None
    if r and r.get("cuidado"):
        with S._lock, S.db() as c:
            c.execute("DELETE FROM manha_entradas WHERE assinante_id=? AND chave=?", (aid, d.isoformat()))
        return r
    if r:
        r = {**r, "origem": "ia"}
    else:
        t = TEMAS[tema] if tema else tema_do_texto(dados["texto"])
        r = {**do_tema(t, nome), "origem": "reserva", "tema": t["id"]}
    r.setdefault("tema", tema)
    r["texto"] = dados["texto"]
    _guardar_entrada(aid, d, r, bool(limite))
    return r


def _guardar_entrada(aid, d, r, reservada=False):
    with S._lock, S.db() as c:
        if reservada and not c.execute("SELECT 1 FROM manha_entradas WHERE assinante_id=? AND chave=? AND estado='gerando'", (aid, d.isoformat())).fetchone():
            return  # a pessoa apagou o caderno enquanto a mensagem era preparada: não guarda de volta
        pid, l = None, r.get("lembrete")
        if l:
            pid = c.execute("INSERT INTO manha_pedidos(assinante_id,resumo,pergunta,criado,lembrar,estado) VALUES(?,?,?,?,?,'orando')",
                            (aid, l["resumo"], l["pergunta"], d.isoformat(), (d + dt.timedelta(days=l["dias"])).isoformat())).lastrowid
        c.execute("DELETE FROM manha_entradas WHERE assinante_id=? AND chave=?", (aid, d.isoformat()))
        c.execute("INSERT INTO manha_entradas(assinante_id,chave,data,estado,origem,texto,tema,v,reflexao,passo,oracao,pedido_id,criado) "
                  "VALUES(?,?,?,'pronta',?,?,?,?,?,?,?,?,?)", (aid, d.isoformat(), d.isoformat(), r["origem"], r["texto"], r.get("tema"), r["v"], r["reflexao"],
                                                              r["passo"], r["oracao"], pid, agora()))


def _mudar(a, **campos):
    with S._lock, S.db() as c:
        c.execute(f"UPDATE manha_assinantes SET {', '.join(k + '=?' for k in campos)}, atualizado=? WHERE id=?", (*campos.values(), agora(), a["id"]))
    a.update(campos)


@router.post("/api/manha/amem")
async def api_amem(req: Request):
    a = _assinante(await _json(req))
    if tem_acesso(a):
        with S._lock, S.db() as c:
            _garantir_dia(c, a, hoje())
            c.execute("UPDATE manha_dias SET amem=COALESCE(amem,?) WHERE assinante_id=? AND data=?", (agora(), a["id"], hoje().isoformat()))
    return estado(a)


@router.post("/api/manha/pedido")
async def api_pedido(req: Request):
    j = await _json(req)
    a = _assinante(j)
    resumo = _txt(j.get("resumo"), 80)
    grave = desabafo_grave(resumo)
    if grave:
        return estado(a, cuidado=grave)
    if not tem_acesso(a):
        return _erro(402, "sem_acesso", estado=estado(a))
    if not resumo:
        return _erro(400, "vazio")
    if not a["aceite"]:
        if j.get("aceite") is not True:
            return _erro(400, "autorizacao")
        _mudar(a, aceite=agora())
    if _um("SELECT COUNT(*) n FROM manha_pedidos WHERE assinante_id=?", a["id"])["n"] >= 1000:
        return _erro(429, "limite")
    with S._lock, S.db() as c:
        c.execute("INSERT INTO manha_pedidos(assinante_id,resumo,pergunta,criado,lembrar,estado) VALUES(?,?,?,?,?,'orando')",
                  (a["id"], resumo, "Como está esse pedido?", hoje().isoformat(), (hoje() + dt.timedelta(days=7)).isoformat()))
    return estado(a)


@router.post("/api/manha/pedido/responder")
async def api_responder(req: Request):
    j = await _json(req)
    a = _assinante(j)
    novo = j.get("estado")
    if novo not in ("orando", "respondido", "diferente"):
        return _erro(400, "estado")
    with S._lock, S.db() as c:
        if novo == "orando":
            c.execute("UPDATE manha_pedidos SET estado='orando', fim=NULL, lembrar=? WHERE id=? AND assinante_id=?",
                      ((hoje() + dt.timedelta(days=7)).isoformat(), j.get("id"), a["id"]))
        else:
            c.execute("UPDATE manha_pedidos SET estado=?, fim=?, lembrar=NULL WHERE id=? AND assinante_id=?", (novo, hoje().isoformat(), j.get("id"), a["id"]))
    return estado(a)


@router.post("/api/manha/pedido/apagar")
async def api_pedido_apagar(req: Request):
    j = await _json(req)
    a = _assinante(j)
    with S._lock, S.db() as c:
        c.execute("DELETE FROM manha_pedidos WHERE id=? AND assinante_id=?", (j.get("id"), a["id"]))
        c.execute("UPDATE manha_entradas SET pedido_id=NULL WHERE pedido_id=? AND assinante_id=?", (j.get("id"), a["id"]))
    return estado(a)


@router.post("/api/manha/entrada/apagar")
async def api_entrada_apagar(req: Request):
    j = await _json(req)
    a = _assinante(j)
    with S._lock, S.db() as c:
        c.execute("DELETE FROM manha_entradas WHERE id=? AND assinante_id=? AND chave<>?", (j.get("id"), a["id"], hoje().isoformat()))
    return estado(a)


@router.post("/api/manha/apagar-tudo")
async def api_apagar_tudo(req: Request):
    a = _assinante(await _json(req))
    _apagar_escritos(a["id"])
    _mudar(a, aceite=None)  # apagar o caderno também retira a autorização; a página pede de novo se a pessoa voltar a escrever
    return estado(a)


def _apagar_escritos(aid):
    with S._lock, S.db() as c:
        # a marca de que a IA já foi usada hoje fica (sem o texto), para apagar não virar um jeito de pedir outra
        if c.execute("SELECT 1 FROM manha_entradas WHERE assinante_id=? AND chave=? AND origem='ia'", (aid, hoje().isoformat())).fetchone():
            c.execute("UPDATE manha_dias SET ia=? WHERE assinante_id=? AND data=?", (TENTATIVAS_IA, aid, hoje().isoformat()))
        c.execute("DELETE FROM manha_entradas WHERE assinante_id=?", (aid,))
        c.execute("DELETE FROM manha_pedidos WHERE assinante_id=?", (aid,))


@router.post("/api/manha/nome")
async def api_nome(req: Request):
    j = await _json(req)
    a = _assinante(j)
    n = _nome(j.get("nome"), 2)
    if not n:
        return _erro(400, "vazio")
    _mudar(a, nome=n)
    return estado(a)


@router.post("/api/manha/emails")
async def api_emails(req: Request):
    j = await _json(req)
    a = _assinante(j)
    _mudar(a, emails=int(j.get("ligado") is True))
    return estado(a)


PAGINA_SAIR = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cada Manhã</title>
<body style="font:18px/1.5 Georgia,serif;color:#14263f;max-width:480px;margin:0 auto;padding:64px 20px">{}</body></html>"""


@router.get("/api/manha/sair", response_class=HTMLResponse)
def sair_pagina(t: str = ""):  # abrir não desliga nada: alguns leitores de e-mail abrem os links sozinhos
    return PAGINA_SAIR.format(f'<h1>Parar de receber o e-mail da manhã?</h1><p>A assinatura e o seu caderno continuam. Só o e-mail para.</p>'
                              f'<form method="post" action="?t={H.escape(re.sub(r"[^A-Za-z0-9_-]", "", t), True)}"><button style="font:inherit;padding:12px 20px">Parar o e-mail</button></form>')


@router.post("/api/manha/sair", response_class=HTMLResponse)
def sair_confirmar(t: str = ""):
    a = _um("SELECT * FROM manha_assinantes WHERE sair=?", t) if len(t) >= 16 else None
    if a:
        _mudar(a, emails=0)
    return PAGINA_SAIR.format("<h1>Pronto</h1><p>O e-mail da manhã parou. A mensagem continua chegando na sua página, e dá para ligar de novo em Caderno, no fim da tela.</p>"
                              f"<p>Para cancelar a assinatura, escreva para {H.escape(contato())}.</p>")


# ------------------------------------------------------------------ e-mails
AZUL, TINTA, SUAVE, OURO = "#1c3f66", "#14263f", "#4c5f7a", "#ffd75e"
_P = f'style="margin:0 0 16px;font:400 17px/1.6 Arial,Helvetica,sans-serif;color:{TINTA}"'


def _botao(url, texto):
    return (f'<p style="margin:26px 0"><a href="{H.escape(url, True)}" style="background:{AZUL};color:#ffffff;text-decoration:none;font:bold 17px Arial,Helvetica,sans-serif;'
            f'padding:15px 24px;border-radius:12px;display:inline-block">{H.escape(texto)}</a></p>')


def _moldura(corpo, previa, rodape):
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"></head>
<body style="margin:0;background:#e4eff9"><div style="display:none;max-height:0;overflow:hidden">{H.escape(previa)}</div>
<div style="background:#e4eff9;padding:20px 10px"><div style="max-width:560px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden">
<div style="background:#86bbe0;background:linear-gradient(#86bbe0,#fbd3bd 70%,#fff0c4);padding:20px 26px;font:bold 20px Georgia,serif;color:#12243d">Cada Manhã</div>
<div style="padding:28px 26px 14px">{corpo}</div>
<div style="padding:6px 26px 26px;font:400 13px/1.6 Arial,Helvetica,sans-serif;color:{SUAVE}">{rodape}</div></div></div></body></html>"""


def _mandar(para, assunto, html, sair=None):
    rem = remetente()
    if not rem:
        if S.CFG.get("RESEND_API_KEY"):
            raise RuntimeError("sem remetente: preencha MANHA_REMETENTE no .env (domínio verificado na Resend)")
        rem = "Cada Manhã <teste@exemplo.com>"
    cab = None
    if sair:
        url = f"{api()}/api/manha/sair?t={sair}"
        cab = {"List-Unsubscribe": f"<{url}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    S.enviar_email(para, assunto, html, remetente=rem, reply_to=contato(), headers=cab)


def link_de(a):
    return f"{site()}/manha#l={a['link']}"


def _rodape(a=None, sair=False):
    r = f'Dúvidas? Responda este e-mail ou escreva para {H.escape(contato())}.'
    if sair and a:
        r += (f'<br>Versículos da Bíblia Livre (CC BY 3.0 BR). Se quiser encaminhar esta mensagem, pode: o botão pede o seu e-mail antes de abrir o seu caderno em outro aparelho.'
              f'<br><a href="{H.escape(site())}/manha#sair={a["sair"]}" style="color:{SUAVE}">Parar de receber o e-mail da manhã</a>')
    return r


def email_manha(a, n, pergunta=False):
    """O e-mail das 6h: a mensagem inteira, para quem só quer ler e orar."""
    m = mensagem_pronta(n, a["nome"])
    e = H.escape
    aviso = f'<p style="margin:0 0 20px;padding:14px 18px;background:#e4eff9;border-radius:12px;font:400 16px/1.5 Arial,Helvetica,sans-serif;color:{TINTA}">Tem uma pergunta esperando por você na sua página.</p>' if pergunta else ""
    corpo = f"""{aviso}<p style="margin:0 0 16px;font:400 15px Arial,Helvetica,sans-serif;color:{SUAVE}">{e(m['sobre'])}</p>
<p style="margin:0;font:400 24px/1.4 Georgia,serif;color:{TINTA}">{e(m['verso'])}</p>
<p style="margin:12px 0 24px;font:bold 16px Arial,Helvetica,sans-serif;color:{AZUL}">{e(m['ref'])}</p>
<p {_P}>{e(m['reflexao'])}</p>
<p style="margin:22px 0 4px;font:bold 16px Arial,Helvetica,sans-serif;color:{TINTA}">Um passo para hoje</p><p {_P}>{e(m['passo'])}</p>
<div style="background:{OURO};border-radius:14px;padding:22px 22px;margin:24px 0 0;font:400 20px/1.5 Georgia,serif;color:#1b2740">{e(m['oracao'])}</div>
{_botao(link_de(a), "Contar como estou hoje")}
<p style="margin:0 0 8px;font:400 15px/1.5 Arial,Helvetica,sans-serif;color:{SUAVE}">Escreva uma linha e receba um versículo e uma oração para o que você está vivendo.</p>"""
    return m["titulo"], _moldura(corpo, f"{m['ref']}. {m['reflexao'][:90]}", _rodape(a, True))


def email_aviso(a, tipo):
    e = H.escape
    def ola(t):
        t = f"{a['nome']}, {t}" if a["nome"] else t[0].upper() + t[1:]
        return f'<p style="margin:0 0 14px;font:400 26px/1.25 Georgia,serif;color:{TINTA}">{e(t)}</p>'
    if tipo == "boas_vindas":
        ini = _data(a["inicio"])
        assunto = "A sua assinatura do Cada Manhã está confirmada"
        corpo = ola("que bom ter você aqui") + (
            f'<p {_P}>A sua primeira manhã chega <b>{e(SEMANA[ini.weekday()])}, {curta(ini)}, às 6h</b> (horário de Brasília), neste e-mail.</p>'
            f'<p {_P}>O seu espaço já está aberto. Você já pode escrever como está o seu dia e guardar os seus pedidos de oração.</p>') + _botao(link_de(a), "Abrir o meu espaço") + (
            f'<p {_P}>Guarde esta mensagem: o botão abre o Cada Manhã em qualquer aparelho. Na primeira vez em cada aparelho, ele pede o seu e-mail.</p>'
            f'<p {_P}>Para a mensagem não cair no spam, adicione este endereço aos seus contatos.</p>')
        previa = f"A primeira manhã chega {curta(ini)}, às 6h."
    elif tipo == "link":
        assunto = "O seu link do Cada Manhã"
        corpo = ola("aqui está o seu link") + _botao(link_de(a), "Abrir o Cada Manhã") + f'<p {_P}>Se você não pediu este link, pode ignorar. Ninguém abre o seu caderno só com ele.</p>'
        previa = "O botão abre o seu espaço em qualquer aparelho."
    elif tipo == "atrasado":
        assunto = "O pagamento do Cada Manhã não passou"
        corpo = ola("o pagamento não passou") + (
            f'<p {_P}>A Kiwify não conseguiu fazer a cobrança da sua assinatura. Quase sempre é limite, cartão vencido ou segurança do banco.</p>'
            f'<p {_P}>Procure no seu e-mail a mensagem da Kiwify sobre essa cobrança: por ela você paga ou troca o cartão. Se não achar, responda aqui que a gente ajuda.</p>'
            f'<p {_P}>As mensagens continuam chegando por mais alguns dias, e o seu caderno está guardado.</p>')
        previa = "Veja como resolver. O seu caderno está guardado."
    else:  # cancelado
        ate = _data(a["acesso_ate"])
        assunto = "A sua assinatura foi cancelada"
        corpo = ola("cancelamento feito") + (
            f'<p {_P}>Não haverá nova cobrança. {f"As mensagens continuam chegando até {curta(ate)}, o fim do período pago." if ate and ate >= hoje() else "As mensagens param por aqui."}</p>'
            f'<p {_P}>O seu caderno fica guardado por mais 90 dias, para você reler ou apagar.</p>'
            f'<p {_P}>Se puder, responda contando o que faltou. A gente lê tudo.</p>') + _botao(link_de(a), "Abrir o meu caderno")
        previa = "Não haverá nova cobrança."
    return assunto, _moldura(corpo, previa, _rodape())


def avisar(aid, tipo, chave):
    """Coloca um e-mail na fila. A mesma chave não repete: a Kiwify pode mandar o mesmo aviso várias vezes."""
    with S._lock, S.db() as c:
        c.execute("INSERT OR IGNORE INTO manha_avisos(assinante_id,tipo,chave,criado) VALUES(?,?,?,?)", (aid, tipo, chave, agora()))


def mandar_avisos():
    for w in _todos("SELECT * FROM manha_avisos WHERE enviado IS NULL AND tentativas<8 ORDER BY criado LIMIT 50"):
        if w["tentado"] and w["tentado"] > _antes(minutes=2 ** w["tentativas"]):
            continue
        a = _um("SELECT * FROM manha_assinantes WHERE id=?", w["assinante_id"])
        # o que mudou enquanto o e-mail esperava na fila: pagamento resolvido, compra reembolsada
        ok = not a or (w["tipo"] == "atrasado" and a["status"] != "atrasado") or (w["tipo"] == "boas_vindas" and not tem_acesso(a))
        if not ok:
            try:
                assunto, html = email_aviso(a, w["tipo"])
                _mandar(a["email"], assunto, html); ok = True
            except Exception as x:
                log.exception("manha: aviso %s falhou", w["tipo"])
                S.alerta_admin("Cada Manhã: e-mail não saiu", f"{w['tipo']}: {type(x).__name__} {str(x)[:300]}")
        with S._lock, S.db() as c:
            c.execute("UPDATE manha_avisos SET enviado=?, tentativas=tentativas+1, tentado=? WHERE assinante_id=? AND tipo=? AND chave=?",
                      (agora() if ok else None, agora(), w["assinante_id"], w["tipo"], w["chave"]))
        _respiro()


def _respiro():
    time.sleep(int(cfg("MANHA_INTERVALO_MS", "600")) / 1000)  # a Resend limita os envios por segundo


# ------------------------------------------------------------------ envio das 6h
def enviar_manhas(limite=200):
    """Manda a mensagem do dia para quem ainda não recebeu. Pode rodar quantas vezes quiser: cada pessoa recebe uma por dia."""
    r = _relogio()
    if not int(cfg("MANHA_HORA", "6")) <= r.hour < 21:  # se o servidor voltou tarde, ainda manda; de noite, não
        return 0
    d = r.date().isoformat()
    fila = _todos("""SELECT a.* FROM manha_assinantes a LEFT JOIN manha_dias x ON x.assinante_id=a.id AND x.data=?
        WHERE a.emails=1 AND a.acesso_ate IS NOT NULL AND a.inicio<=? AND (x.envio IS NULL OR (x.envio='erro' AND x.tentativas<8 AND x.envio_em<?) OR (x.envio='enviando' AND x.envio_em<?))
        ORDER BY a.id""", d, d, _antes(minutes=5), _antes(minutes=15))
    n = 0
    for a in [x for x in fila if tem_acesso(x)][:limite]:
        with S._lock, S.db() as c:
            dia = _garantir_dia(c, a, r.date())
            minha = c.execute("UPDATE manha_dias SET envio='enviando', envio_em=?, tentativas=tentativas+1 WHERE assinante_id=? AND data=? AND (envio IS NULL OR envio='erro' OR (envio='enviando' AND envio_em<?))",
                              (agora(), a["id"], d, _antes(minutes=15))).rowcount
            pergunta = c.execute("SELECT 1 FROM manha_pedidos WHERE assinante_id=? AND estado='orando' AND lembrar<=?", (a["id"], d)).fetchone() is not None
        if not minha:
            continue
        ok = False
        try:
            assunto, html = email_manha(a, dia["n"], pergunta)
            _mandar(a["email"], assunto, html, sair=a["sair"]); ok = True; n += 1
        except Exception as x:
            log.warning("manha: envio falhou para a assinante %s: %s %s", a["id"], type(x).__name__, str(x)[:200])
            S.alerta_admin("Cada Manhã: a mensagem da manhã não saiu", f"{type(x).__name__} {str(x)[:300]}\nO servidor tenta de novo a cada 5 minutos. Confira: manha.py status")
        with S._lock, S.db() as c:
            c.execute("UPDATE manha_dias SET envio=?, envio_em=? WHERE assinante_id=? AND data=?", ("enviado" if ok else "erro", agora(), a["id"], d))
        _respiro()
    if n:
        log.info("manha: %s mensagens do dia enviadas", n)
    return n


# ------------------------------------------------------------------ recuperação (Pix não pago, cartão recusado, carrinho abandonado): 1 e-mail
def _registrar_recup(tipo, email, nome, link, plano):
    if cfg("MANHA_RECUPERACAO", "1") != "1":
        return
    a = _um("SELECT * FROM manha_assinantes WHERE email=?", email)
    if a and tem_acesso(a):  # cartão recusado na renovação: um checkout novo criaria uma segunda assinatura. Quem cuida é o aviso de atraso
        return
    link = link if isinstance(link, str) and link.startswith("https://") else None
    with S._lock, S.db() as c:
        if tipo == "carrinho" and c.execute("SELECT 1 FROM manha_recup WHERE email=? AND status='pendente' AND tipo<>'carrinho'", (email,)).fetchone():
            return
        c.execute("UPDATE manha_recup SET status='substituido' WHERE email=? AND status='pendente'", (email,))
        c.execute("INSERT INTO manha_recup(email,nome,tipo,link,plano,status,criado) VALUES(?,?,?,?,?,'pendente',?)", (email, _nome(nome), tipo, link, plano, agora()))


def email_recuperacao(r):
    base = r["link"] or f"{site()}/#assinar"
    antes, _, ancora = base.partition("#")
    url = antes + ("&" if "?" in antes else "?") + f"utm_source=email&utm_medium=recuperacao&utm_campaign=manha_{r['tipo']}" + (f"#{ancora}" if ancora else "")
    assunto, t1, t2, botao = {
        "pix": ("O Pix do Cada Manhã ficou pendente", "Você gerou o Pix da assinatura, mas o pagamento ainda não chegou para nós. Às vezes o código expira ou o aplicativo do banco fecha no meio do caminho.",
                "Se ainda quiser receber uma mensagem toda manhã, é só gerar um código novo.", "Gerar um novo Pix"),
        "recusado": ("O pagamento do Cada Manhã não foi aprovado", "O banco não aprovou o cartão. Isso acontece bastante em compra pela internet, por limite ou segurança.",
                     "Se quiser, tente de novo ou use outro cartão.", "Tentar de novo"),
        "carrinho": ("A sua assinatura ficou pela metade", "Você começou a assinatura do Cada Manhã e não chegou a terminar.",
                     "Se ficou alguma dúvida, responda este e-mail. Para concluir, o botão leva direto ao pagamento.", "Terminar a assinatura")}[r["tipo"]]
    corpo = f'<p style="margin:0 0 14px;font:400 26px/1.25 Georgia,serif;color:{TINTA}">{H.escape(r["nome"] or "Olá")}, tudo bem?</p><p {_P}>{t1}</p><p {_P}>{t2}</p>{_botao(url, botao)}'
    corpo += f'<p {_P}>Se você já pagou ou mudou de ideia, pode ignorar esta mensagem. Não vamos insistir.</p>'
    _mandar(r["email"], assunto, _moldura(corpo, t2, _rodape()))


def recuperar():
    espera = {"pix": 60, "recusado": 15, "carrinho": 90}
    fora = S._nao_enviar() if hasattr(S, "_nao_enviar") else set()
    for r in _todos("SELECT * FROM manha_recup WHERE status='pendente' ORDER BY id"):
        if r["criado"] > _antes(minutes=espera[r["tipo"]]):
            continue
        a = _um("SELECT * FROM manha_assinantes WHERE email=?", r["email"])
        recente = _um("SELECT 1 FROM manha_recup WHERE email=? AND status IN ('enviado','recuperado') AND enviado>=?", r["email"], _antes(days=3))
        novo = "pago" if a and tem_acesso(a) else "ignorado" if recente or r["email"] in fora else "velho" if r["criado"] < _antes(days=2) else None
        if not novo:
            try:
                email_recuperacao(r); novo = "enviado"
            except Exception:
                log.exception("manha: recuperação falhou"); novo = "erro"
            _respiro()
        with S._lock, S.db() as c:
            c.execute("UPDATE manha_recup SET status=?, enviado=? WHERE id=?", (novo, agora() if novo == "enviado" else None, r["id"]))


# ------------------------------------------------------------------ limpeza (o que a política de privacidade promete)
def limpar():
    n = {}
    with S._lock, S.db() as c:
        n["amostras"] = c.execute("DELETE FROM manha_amostras WHERE criado<?", (_antes(days=29),)).rowcount
        n["recup"] = c.execute("DELETE FROM manha_recup WHERE criado<?", (_antes(days=60),)).rowcount
        c.execute("DELETE FROM manha_avisos WHERE tipo='link' AND criado<?", (_antes(days=7),))
    n["cadernos"] = 0
    for a in _todos("SELECT * FROM manha_assinantes WHERE fim<?", (hoje() - dt.timedelta(days=90)).isoformat()):
        if tem_acesso(a) or not _um("SELECT 1 FROM manha_entradas WHERE assinante_id=? UNION SELECT 1 FROM manha_pedidos WHERE assinante_id=?", a["id"], a["id"]):
            continue
        _apagar_escritos(a["id"]); _mudar(a, aceite=None); n["cadernos"] += 1
    if any(n.values()):
        log.info("manha: limpeza %s", n)
    return n


def faltam_mensagens():
    """Quantas manhãs prontas restam para a assinante mais adiantada."""
    maior = _um("SELECT MAX(n) m FROM manha_dias WHERE data>=?", (hoje() - dt.timedelta(days=2)).isoformat())["m"]
    return len(T["dias"]) - 1 - (maior if maior is not None else -1)


def _trabalhador():
    while True:
        try:
            mandar_avisos(); enviar_manhas(); recuperar()
            if _trab["limpeza"] != hoje().isoformat():
                _trab["limpeza"] = hoje().isoformat(); limpar()
                f = faltam_mensagens()
                if f <= 10:
                    S.alerta_admin("Cada Manhã: as mensagens prontas estão acabando",
                                   f"Restam {max(f, 0)} manhãs escritas para quem está mais adiantado. Depois disso entram os textos dos temas. Escreva o próximo propósito em prototipo/dias.js.")
        except Exception:
            log.exception("manha: erro no trabalhador")
        time.sleep(15)


# ------------------------------------------------------------------ Kiwify (chamado pelo webhook do servidor.py)
def eh_manha(nomes):
    trechos = [S._sem_acento(t.strip()) for t in cfg("PRODUTO_MANHA", "cada manha").split("|") if t.strip()]
    return any(t in S._sem_acento(n) for n in nomes for t in trechos)


def _tipo(p, status):
    """O evento manda mais que o status: num aviso de cancelamento, o order_status costuma vir "paid"."""
    ev, st = str(p.get("webhook_event_type") or "").lower(), (status or "").lower()
    for tem, tipo in (("abandon", "carrinho"), ("refund", "reembolsada"), ("reembols", "reembolsada"), ("chargeback", "reembolsada"), ("cancel", "cancelada"), ("late", "atrasada"),
                      ("atrasad", "atrasada"), ("renew", "renovada"), ("renovad", "renovada"), ("approved", "paga"), ("aprovad", "paga"), ("reject", "recusado"), ("refus", "recusado"),
                      ("recusad", "recusado"), ("pix", "pix"), ("billet", "boleto"), ("boleto", "boleto")):
        if tem in ev:
            return tipo
    return {"paid": "paga", "approved": "paga", "order_approved": "paga", "compra_aprovada": "paga", "refunded": "reembolsada", "chargedback": "reembolsada", "chargeback": "reembolsada",
            "refused": "recusado", "rejected": "recusado", "waiting_payment": "pix" if str(p.get("payment_method") or "pix").lower() == "pix" else "boleto",
            "abandoned": "carrinho", "abandoned_cart": "carrinho", "canceled": "cancelada", "cancelled": "cancelada", "subscription_canceled": "cancelada",
            "subscription_late": "atrasada", "subscription_renewed": "renovada"}.get(st, "outro")


def _plano(p, sub, valor):
    """(plano, meses). A Kiwify manda a frequência no plano; sem ela, decide pelo nome e pelo valor."""
    pl = sub.get("plan") if isinstance(sub.get("plan"), dict) else {}
    f = str(pl.get("frequency") or "").lower()
    meses = next((m for k, m in (("year", 12), ("annual", 12), ("anual", 12), ("semi", 6), ("semes", 6), ("quarter", 3), ("trimes", 3), ("month", 1), ("mensal", 1)) if k in f), None)
    if meses == 12 and "semi" in f:
        meses = 6
    if not meses:
        nomes = S._sem_acento(f"{pl.get('name') or ''} {(p.get('Product') or {}).get('product_name') or ''} {(p.get('Product') or {}).get('product_offer_name') or ''}")
        meses = 12 if "anual" in nomes or (valor or 0) >= 8000 else 1
    return ("anual" if meses == 12 else "mensal"), meses


def evento_kiwify(p, status, email):
    """Seguro contra repetição e contra avisos fora de ordem: cada cobrança é uma linha, e o acesso é a maior data entre as pagas."""
    tabelas()
    email, tipo = email.strip().lower(), _tipo(p, status)
    dic = lambda *ks: next((p[k] for k in ks if isinstance(p.get(k), dict)), {})
    cust, tp, sub = dic("Customer", "customer"), dic("TrackingParameters", "tracking_parameters"), dic("Subscription", "subscription")
    nome = cust.get("first_name") or cust.get("full_name") or cust.get("name") or p.get("name")
    order, sub_id = _txt(p.get("order_id") or p.get("order_ref"), 80), _txt(p.get("subscription_id") or sub.get("id"), 80) or None
    v = dic("Commissions").get("charge_amount")
    valor = int(v) if str(v or "").isdigit() else None
    plano, meses = _plano(p, sub, valor)
    metodo, sck = _txt(p.get("payment_method"), 30) or None, _txt(tp.get("sck") or p.get("sck"), 60)
    acesso = sub.get("customer_access") if isinstance(sub.get("customer_access"), dict) else {}
    datas = [d for d in (_data(sub.get("next_payment")), _data(acesso.get("access_until"))) if d and d <= hoje() + dt.timedelta(days=400)]
    log.info("manha: kiwify %s pedido=%s assinatura=%s", tipo, order or "-", sub_id or "-")
    if tipo in ("pix", "recusado", "carrinho"):
        _registrar_recup(tipo, email, nome, p.get("checkout_link"), plano)
        return {"ok": True, "tipo": tipo}
    if tipo in ("boleto", "outro"):
        return {"ok": True, "tipo": tipo}

    if tipo in ("paga", "renovada"):
        order = order or f"sem-{sub_id or email}-{hoje().isoformat()}"
        novo_cliente = False
        with S._lock, S.db() as c:
            cob = c.execute("SELECT * FROM manha_cobrancas WHERE order_id=?", (order,)).fetchone()
            if cob and cob["status"] == "reembolsada":
                return {"ok": True, "tipo": tipo, "ignorado": "já reembolsada"}
            a = c.execute("SELECT * FROM manha_assinantes WHERE email=?", (email,)).fetchone()
            if not a and sub_id:  # mesma assinatura com outro e-mail: a pessoa corrigiu o cadastro na Kiwify
                a = c.execute("SELECT * FROM manha_assinantes WHERE sub_id=?", (sub_id,)).fetchone()
                if a:
                    c.execute("UPDATE manha_assinantes SET email=? WHERE id=?", (email, a["id"]))
            tinha = bool(a) and tem_acesso(a)
            # de quando conta o período: renovação conta de hoje; aviso repetido conta da primeira vez; compra nova, da data em que foi aprovada
            base = hoje() if tipo == "renovada" else _data(cob["criado"]) if cob else _aprovada(p)
            # vale a data que a Kiwify informou; data ausente ou já vencida no aviso: conta aqui
            futuras = [x for x in datas if x > hoje() + dt.timedelta(days=3)]
            ate = max([*(futuras or [_mais_meses(base, meses)]), *([_data(cob["ate"])] if cob and cob["ate"] else [])])
            if not a:
                novo_cliente = True
                c.execute("INSERT INTO manha_assinantes(email,nome,link,token,sair,inicio,criado) VALUES(?,?,?,?,?,?,?)",
                          (email, _nome(nome), secrets.token_urlsafe(18), secrets.token_urlsafe(32), secrets.token_urlsafe(18), _primeira_manha().isoformat(), agora()))
            elif not tinha:  # voltou depois de sair: continua da mensagem em que parou, a partir de amanhã
                c.execute("UPDATE manha_assinantes SET inicio=?, emails=1 WHERE id=?", (_primeira_manha().isoformat(), a["id"]))
            aid = c.execute("SELECT id FROM manha_assinantes WHERE email=?", (email,)).fetchone()["id"]
            c.execute("INSERT INTO manha_cobrancas(order_id,assinante_id,sub_id,status,plano,meses,valor,metodo,ate,criado,atualizado) VALUES(?,?,?,'paga',?,?,?,?,?,?,?) "
                      "ON CONFLICT(order_id) DO UPDATE SET assinante_id=excluded.assinante_id, sub_id=COALESCE(excluded.sub_id,sub_id), status='paga', ate=excluded.ate, "
                      "valor=COALESCE(excluded.valor,valor), atualizado=excluded.atualizado", (order, aid, sub_id, plano, meses, valor, metodo, ate.isoformat(), agora(), agora()))
            c.execute("UPDATE manha_assinantes SET status='ativo', plano=?, sub_id=COALESCE(?,sub_id), ref=COALESCE(ref,?), atualizado=? WHERE id=?",
                      (plano, sub_id, sck if _ref_ok(sck) else None, agora(), aid))
            _recalcular(c, aid)
            if _ref_ok(sck):
                _trazer_amostras(c, aid, sck)
            c.execute("UPDATE manha_recup SET status='pago' WHERE email=? AND status='pendente'", (email,))
            c.execute("UPDATE manha_recup SET status='recuperado' WHERE email=? AND status='enviado' AND enviado>=?", (email, _antes(days=3)))
        if novo_cliente or not tinha:
            avisar(aid, "boas_vindas", order)
        return {"ok": True, "tipo": tipo, "ate": ate.isoformat()}

    # reembolso, atraso e cancelamento de quem já existe
    a = _um("SELECT * FROM manha_assinantes WHERE email=?", email) or (sub_id and _um("SELECT * FROM manha_assinantes WHERE sub_id=?", sub_id))
    if tipo == "reembolsada":
        with S._lock, S.db() as c:
            if order:  # grava mesmo que a compra ainda não tenha chegado: um aviso de pagamento atrasado não reabre o acesso
                c.execute("INSERT INTO manha_cobrancas(order_id,assinante_id,sub_id,status,plano,meses,valor,metodo,criado,atualizado) VALUES(?,?,?,'reembolsada',?,?,?,?,?,?) "
                          "ON CONFLICT(order_id) DO UPDATE SET status='reembolsada', atualizado=excluded.atualizado",
                          (order, a["id"] if a else None, sub_id, plano, meses, valor, metodo, agora(), agora()))
            if a:
                _recalcular(c, a["id"])
                c.execute("UPDATE manha_assinantes SET status=CASE WHEN acesso_ate IS NULL OR acesso_ate<=? THEN 'reembolsado' ELSE status END, atualizado=? WHERE id=?",
                          (hoje().isoformat(), agora(), a["id"]))
        return {"ok": True, "tipo": tipo}
    if not a or (sub_id and a["sub_id"] and sub_id != a["sub_id"]):  # assinatura antiga de quem já trocou de plano
        return {"ok": True, "tipo": tipo, "ignorado": "outra assinatura"}
    if tipo == "atrasada" and a["status"] in ("ativo", "atrasado"):
        _mudar(a, status="atrasado"); avisar(a["id"], "atrasado", str(a["acesso_ate"]))
    elif tipo == "cancelada" and a["status"] != "reembolsado":
        if datas and a["acesso_ate"] and max(datas) > _data(a["acesso_ate"]):
            with S._lock, S.db() as c:
                c.execute("UPDATE manha_cobrancas SET ate=? WHERE order_id=(SELECT order_id FROM manha_cobrancas WHERE assinante_id=? AND status='paga' ORDER BY ate DESC LIMIT 1)",
                          (max(datas).isoformat(), a["id"]))
                _recalcular(c, a["id"])
            a = _reler(a)
        if a["status"] != "cancelado":
            _mudar(a, status="cancelado"); avisar(a["id"], "cancelado", sub_id or str(a["acesso_ate"]))
    return {"ok": True, "tipo": tipo}


def _aprovada(p):
    d = _data(p.get("approved_date"))  # data velha numa cobrança que nunca vimos: conta de hoje, para não cortar quem pagou
    return d if d and hoje() - dt.timedelta(days=20) <= d <= hoje() else hoje()


def _primeira_manha():
    return max(hoje() + dt.timedelta(days=1), _data(cfg("MANHA_INICIO", "2027-01-04")))


def _recalcular(c, aid):
    ate = c.execute("SELECT MAX(ate) FROM manha_cobrancas WHERE assinante_id=? AND status='paga'", (aid,)).fetchone()[0]
    c.execute("UPDATE manha_assinantes SET acesso_ate=?, fim=? WHERE id=?", (ate, ate or hoje().isoformat(), aid))


def _trazer_amostras(c, aid, ref):
    """A amostra grátis de quem assinou vira a primeira página do caderno."""
    inicio = _data(c.execute("SELECT inicio FROM manha_assinantes WHERE id=?", (aid,)).fetchone()[0])
    for m in c.execute("SELECT * FROM manha_amostras WHERE ref=? ORDER BY id", (ref,)).fetchall():
        r, d, pid = json.loads(m["resposta"]), _data(m["criado"]), None
        if r.get("lembrete"):
            l = r["lembrete"]
            pid = c.execute("INSERT INTO manha_pedidos(assinante_id,resumo,pergunta,criado,lembrar,estado) VALUES(?,?,?,?,?,'orando')",
                            (aid, l["resumo"], l["pergunta"], d.isoformat(), max(d + dt.timedelta(days=l["dias"]), min(inicio, d + dt.timedelta(days=14))).isoformat())).lastrowid
        c.execute("INSERT OR IGNORE INTO manha_entradas(assinante_id,chave,data,estado,origem,texto,tema,v,reflexao,passo,oracao,pedido_id,criado) VALUES(?,?,?,'pronta','amostra',?,?,?,?,?,?,?,?)",
                  (aid, f"amostra-{m['id']}", d.isoformat(), m["texto"], m["tema"], r["v"], r["reflexao"], r["passo"], r["oracao"], pid, m["criado"]))
        if m["nome"]:  # o nome que a pessoa escolheu para as orações vale mais que o do cartão
            c.execute("UPDATE manha_assinantes SET nome=? WHERE id=?", (m["nome"], aid))
    c.execute("DELETE FROM manha_amostras WHERE ref=?", (ref,))


# ------------------------------------------------------------------ comandos
def _ok(b):
    return "OK " if b else "-- "


def _diagnostico():
    tabelas()
    print(_ok(True), "site:", site(), "· API:", api(), "· contato:", contato())
    print(_ok(remetente()), "remetente:", remetente() or "FALTA: preencha MANHA_REMETENTE no .env. Sem ele nenhum e-mail sai")
    print(_ok(S.CFG.get("RESEND_API_KEY")), "RESEND_API_KEY", "configurada" if S.CFG.get("RESEND_API_KEY") else "(vazia: os e-mails vão para dados/emails_teste)")
    print(_ok(S.CFG.get("ADMIN_EMAIL")), "ADMIN_EMAIL", "configurado" if S.CFG.get("ADMIN_EMAIL") else "(vazio: você não recebe os alertas de erro)")
    print(_ok(True), "primeira manhã:", cfg("MANHA_INICIO", "2027-01-04"), "às", cfg("MANHA_HORA", "6") + "h de Brasília · agora são", _relogio().strftime("%H:%M de %d/%m/%Y"))
    print(_ok(True), "produto na Kiwify: o nome precisa ter", repr(cfg("PRODUTO_MANHA", "cada manha")), "(sem diferença de acento ou maiúscula)")
    print(_ok(len(T["dias"]) >= 21), f"textos: {len(T['dias'])} manhãs prontas, {len(TEMAS)} temas, {len(VERSOS)} versículos · restam {faltam_mensagens()} manhãs para quem está mais adiantado")
    print(_ok(_um("SELECT 1 FROM sqlite_master WHERE name='manha_assinantes'")), "tabelas manha_*")
    modelo = cfg("MANHA_MODELO")
    print(_ok(modelo), "MANHA_MODELO:", modelo or "FALTA: rode manha.py modelos e escolha um. Sem ele, quem escreve recebe só o texto pronto do tema")
    if modelo:
        t0 = time.time()
        try:
            bruto, uso = _chamar_ia({"nome": "Ana", "data": extenso(hoje()), "texto": "Amanhã começo num trabalho novo e estou com medo de não dar conta.", "tema": None, "pedidos": []}, 60)
            print(_ok(conferir(bruto)), f"IA respondeu em {time.time() - t0:.0f} s", "e passou na conferência" if conferir(bruto) else "mas NÃO passou na conferência")
            if uso:
                print("     uso:", {k: getattr(uso, k, None) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")})
        except Exception as x:
            print(_ok(False), "IA:", type(x).__name__, str(x)[:300])


def _modelos():
    print("Modelos que a sua chave pode usar (mais novos primeiro). Copie o nome exato para MANHA_MODELO no .env:\n")
    for m in _cliente_ia().models.list():
        print(f"  {m.id:32} {getattr(m, 'display_name', '')}")
    print("\nPreços: https://platform.claude.com/docs/en/about-claude/pricing")


def _mostrar(r):
    if r.get("cuidado"):
        c = T["cuidado"][r["cuidado"]]
        return print(f"[{r['cuidado']}] {c['titulo']}\n{c['texto']}\n" + "\n".join("  " + " · ".join(x) for x in c["contatos"]))
    v = VERSOS[r["v"]]
    print(f"{v['texto']}\n({v['ref']})\n\n{r['reflexao']}\n\nPasso: {r['passo']}\n\n{r['oracao']}")
    if r.get("lembrete"):
        print(f"\nLembrete: daqui a {r['lembrete']['dias']} dia(s), \"{r['lembrete']['pergunta']}\" ({r['lembrete']['resumo']})")


def _experimentar(texto):
    grave = desabafo_grave(texto)
    if grave:
        print("(o filtro do servidor pegou: não vai para a IA nem é guardado)\n")
        return _mostrar({"cuidado": grave})
    t0 = time.time()
    bruto, _ = _chamar_ia({"nome": "Ana", "data": extenso(hoje()), "texto": texto, "tema": None, "pedidos": []}, 80)
    r = conferir(bruto)
    print(f"({time.time() - t0:.0f} s)\n")
    _mostrar(r) if r else print("NÃO passou na conferência. A pessoa receberia o texto pronto do tema. Resposta crua:\n", json.dumps(bruto, ensure_ascii=False, indent=1))


def _status():
    tabelas()
    d, a7 = hoje().isoformat(), _antes(days=7)
    ass = _todos("SELECT * FROM manha_assinantes")
    com = [a for a in ass if tem_acesso(a)]
    por = {}
    for a in com:
        por[f"{a['status']} {a['plano']}"] = por.get(f"{a['status']} {a['plano']}", 0) + 1
    receita = 0
    for a in com:
        if a["status"] == "ativo":
            u = _um("SELECT valor, meses FROM manha_cobrancas WHERE assinante_id=? AND status='paga' ORDER BY ate DESC LIMIT 1", a["id"])
            receita += (u["valor"] or 0) / (u["meses"] or 1) if u else 0
    print(f"--- assinantes com acesso: {len(com)} {por}")
    print(f"    receita por mês (bruta, dos ativos): R$ {receita / 100:.2f}".replace(".", ","))
    novos = sum(a["criado"] >= a7 for a in ass)
    print(f"    últimos 7 dias: {novos} novos · cobranças {({r['status']: r['n'] for r in _todos('SELECT status, COUNT(*) n FROM manha_cobrancas WHERE atualizado>=? GROUP BY status', a7)})}")
    env = {r["e"] or "sem envio": r["n"] for r in _todos("SELECT envio e, COUNT(*) n FROM manha_dias WHERE data=? AND n IS NOT NULL GROUP BY envio", d)}
    x = _um("SELECT SUM(aberto IS NOT NULL) a, SUM(amem IS NOT NULL) o FROM manha_dias WHERE data=?", d)
    esc = {r["origem"] or "gerando": r["n"] for r in _todos("SELECT origem, COUNT(*) n FROM manha_entradas WHERE chave=? GROUP BY origem", d)}
    print(f"--- hoje: e-mails {env} · abriram a página {x['a'] or 0} · oraram {x['o'] or 0} · escreveram {esc} (reserva = a IA falhou)")
    parados = _um("SELECT COUNT(*) n FROM manha_avisos WHERE enviado IS NULL AND tentativas>=8")["n"]
    if parados:
        print(f"ATENÇÃO: {parados} e-mail(s) de aviso desistiram depois de 8 tentativas")
    for u in _todos("SELECT origem, SUM(chamadas) ch, SUM(ok) ok, SUM(entrada) e, SUM(cache_escrita) ce, SUM(cache_leitura) cl, SUM(saida) s FROM manha_uso WHERE data>=? GROUP BY origem",
                    (hoje() - dt.timedelta(days=6)).isoformat()):
        print(f"--- IA, 7 dias, {u['origem']}: {u['ch']} chamadas, {u['ok']} boas · tokens: entrada {u['e']}, cache gravado {u['ce']}, cache lido {u['cl']}, saída {u['s']}")
    print(f"--- recuperação, 7 dias: {({r['status']: r['n'] for r in _todos('SELECT status, COUNT(*) n FROM manha_recup WHERE criado>=? GROUP BY status', a7)})}")
    print(f"--- restam {faltam_mensagens()} manhãs prontas para quem está mais adiantado")


def _funil(dias):
    ini = (hoje() - dt.timedelta(days=dias - 1)).isoformat()
    n = {r["evento"]: r["n"] for r in _todos("SELECT evento, COUNT(DISTINCT sessao) n FROM eventos WHERE pagina='manha' AND quando>=? GROUP BY evento", ini)}
    pagas = _um("SELECT COUNT(*) n FROM manha_assinantes WHERE criado>=?", ini)["n"]
    base = n.get("Entrou", 0) or 1
    print(f"Funil da página do Cada Manhã, últimos {dias} dias\n")
    for ev, nome in (("Entrou", "Abriu a página"), ("Escreveu", "Começou a escrever"), ("AmostraPronta", "Recebeu a mensagem grátis"), ("ViuPlanos", "Chegou aos planos"),
                     ("CheckoutMensal", "Clicou em assinar (mensal)"), ("CheckoutAnual", "Clicou em assinar (anual)")):
        print(f"{nome:32} {n.get(ev, 0):6}   {100 * n.get(ev, 0) / base:5.1f}%")
    print(f"{'Assinantes novos (Kiwify)':32} {pagas:6}   {100 * pagas / base:5.1f}%")
    # por anúncio: o site manda o utm_content (o nome do anúncio). Os e-mails de recuperação e quem chega sem link marcado aparecem pelo nome da origem
    origens = _todos("""SELECT e.src src, COUNT(DISTINCT e.sessao) n, COUNT(DISTINCT CASE WHEN g.evento='AmostraPronta' THEN e.sessao END) gratis,
                            COUNT(DISTINCT CASE WHEN g.evento LIKE 'Checkout%' THEN e.sessao END) clique, COUNT(DISTINCT m.id) assinou
                        FROM eventos e LEFT JOIN eventos g ON g.sessao=e.sessao AND g.pagina='manha' LEFT JOIN manha_assinantes m ON m.ref=e.sessao
                        WHERE e.pagina='manha' AND e.evento='Entrou' AND e.quando>=? GROUP BY e.src ORDER BY assinou DESC, clique DESC, n DESC LIMIT 25""", ini)
    if origens:
        print(f"\n{'Por anúncio':40} {'abriu':>7} {'grátis':>7} {'clicou':>7} {'assinou':>8}")
        for r in origens:
            nome = re.sub(r"[^\w .:/|+-]", "", r["src"] or "") or "sem marcação"  # qualquer um pode mandar esse texto: tira o que não é nome
            print(f"{nome:40} {r['n']:7} {r['gratis']:7} {r['clique']:7} {r['assinou']:8}")


def _achar(email):
    tabelas()
    a = _um("SELECT * FROM manha_assinantes WHERE email=?", email.strip().lower())
    if not a:
        sys.exit("não achei assinante com esse e-mail")
    return a


def _buscar(email):
    a = _achar(email)
    n = _um("SELECT MAX(n) n FROM manha_dias WHERE assinante_id=?", a["id"])["n"]
    print(f"{'TEM acesso' if tem_acesso(a) else 'SEM acesso'} · {a['status']} · plano {a['plano']} · até {a['acesso_ate']} · primeira manhã {a['inicio']} · mensagem nº {n + 1 if n is not None else 0} · "
          f"e-mail da manhã {'ligado' if a['emails'] else 'desligado'}\nlink: {link_de(a)}")
    for r in _todos("SELECT * FROM manha_cobrancas WHERE assinante_id=? ORDER BY criado", a["id"]):
        print(f"cobrança {r['order_id']} {r['status']} {r['plano']} R$ {(r['valor'] or 0) / 100:.2f} em {r['criado'][:10]} → até {r['ate']}")
    for r in _todos("SELECT data, envio, tentativas FROM manha_dias WHERE assinante_id=? AND envio IS NOT NULL ORDER BY data DESC LIMIT 5", a["id"]):
        print(f"e-mail de {r['data']}: {r['envio']} ({r['tentativas']} tentativa(s))")


def _liberar(email, meses=1, nome=""):
    r = evento_kiwify({"order_id": f"cortesia-{secrets.token_hex(4)}", "webhook_event_type": "order_approved", "Customer": {"first_name": nome},
                       "Subscription": {"next_payment": _mais_meses(hoje(), meses).isoformat(), "plan": {"frequency": "yearly" if meses >= 12 else "monthly"}},
                       "Commissions": {"charge_amount": 0}}, "paid", email)
    print(f"acesso liberado até {r['ate']}. O e-mail de boas-vindas sai em instantes, se o serviço estiver no ar."); _buscar(email)


def _teste(email):
    a = {"nome": "Ana", "link": "teste-sem-acesso", "sair": "teste", "email": email}
    assunto, html = email_manha(a, 0, True)
    _mandar(email, assunto, html, sair="teste")
    print(f"enviado para {email}, de {remetente() or 'teste'} (os botões deste teste não abrem um caderno de verdade)")


def _trocar_link(email):
    a = _achar(email)
    _mudar(a, link=secrets.token_urlsafe(18), token=secrets.token_urlsafe(32), sair=secrets.token_urlsafe(18))
    avisar(a["id"], "link", agora())
    print("link trocado. Os aparelhos antigos saíram, e o e-mail com o link novo está na fila.")


def _apagar(email):
    a = _achar(email)
    _apagar_escritos(a["id"])
    if tem_acesso(a):
        _mudar(a, aceite=None)
        return print("caderno e textos apagados. O cadastro ficou porque a assinatura está ativa: cancele na Kiwify e rode de novo quando o acesso acabar.")
    with S._lock, S.db() as c:
        for t in ("manha_dias", "manha_avisos"):
            c.execute(f"DELETE FROM {t} WHERE assinante_id=?", (a["id"],))
        c.execute("DELETE FROM manha_recup WHERE email=?", (a["email"],))
        c.execute("DELETE FROM manha_assinantes WHERE id=?", (a["id"],))
    print("apagado: textos, caderno e cadastro. Ficou só o registro das cobranças, sem nome nem e-mail.")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    try:
        {"diagnostico": _diagnostico, "modelos": _modelos, "experimentar": lambda: _experimentar(" ".join(a[1:])), "teste": lambda: _teste(a[1]),
         "ver": lambda: print(*[f"{k}: {v}" for k, v in mensagem_pronta(int(a[1]) - 1, "Ana").items()], sep="\n"), "status": _status,
         "funil": lambda: _funil(int(a[1]) if len(a) > 1 else 7), "buscar": lambda: _buscar(a[1]),
         "liberar": lambda: _liberar(a[1], int(a[2]) if len(a) > 2 else 1, " ".join(a[3:])), "trocar-link": lambda: _trocar_link(a[1]), "apagar": lambda: _apagar(a[1])
         }.get(a[0], lambda: sys.exit(__doc__))()
    except IndexError:
        sys.exit(__doc__)
