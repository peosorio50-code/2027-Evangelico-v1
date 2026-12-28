"""Teste ponta a ponta do Cada Manhã com um servidor.py de verdade (o da VPS ou uma cópia) e os ganchos do instalar_ganchos.py.

Uso, fora da VPS:
  pip install fastapi httpx anthropic
  python servidor/teste_manha.py PASTA_COM_O_SERVIDOR_PY
  python servidor/teste_manha.py PASTA_COM_O_SERVIDOR_PY --servir 8099   → deixa no ar para o ferramentas/testar_assinante.js
Trabalha numa cópia em pasta temporária, com relógio, IA e Kiwify de mentira. Não manda e-mail: eles vão para dados/emails_teste.
Módulos que faltarem na pasta (clube.py, folego.py, santos.py) entram vazios.
"""
import datetime as dt, json, os, pathlib, re, shutil, subprocess, sys, tempfile, types

AQUI, ORIGEM = pathlib.Path(__file__).resolve().parent, pathlib.Path(sys.argv[1]).resolve()
TMP = pathlib.Path(tempfile.mkdtemp(prefix="manha-teste-"))
for f in ORIGEM.iterdir():  # o .env, o banco e as cópias antigas nunca entram no teste
    if f.is_file() and f.suffix in (".py", ".json", ".txt", ".csv") and not f.name.startswith((".", "teste", "servidor-antes")) and f.stat().st_size < 20_000_000:
        shutil.copy(f, TMP / f.name)
    elif f.is_dir() and f.name.endswith("_fontes"):
        shutil.copytree(f, TMP / f.name)
for nome in ("folego", "clube", "santos"):
    if not (TMP / f"{nome}.py").exists():
        (TMP / f"{nome}.py").write_text("from fastapi import APIRouter\nrouter = APIRouter()\nTABELA = {}\nINTENCOES = MOMENTOS = ()\n"
                                        "def tabelas(): pass\ndef iniciar(): pass\ndef eh_folego(n): return False\n")
OK = [0]


def confere(cond, msg):
    if not cond:
        print("✘", msg); raise SystemExit(f"FALHOU: {msg}\n(pasta do teste: {TMP})")
    OK[0] += 1; print("✔", msg)


# ---------------------------------------------------------------- instalador dos ganchos
def ganchos(*a):
    return subprocess.run([sys.executable, str(TMP / "instalar_ganchos.py"), *a], capture_output=True, text=True)


shutil.copy(AQUI / "instalar_ganchos.py", TMP)
ganchos("--desfazer")  # se os ganchos já estão instalados, o teste começa do arquivo sem eles
for f in [*TMP.glob("servidor-antes-da-manha-*.py"), TMP / "manha.py", TMP / "manha_textos.json"]:
    f.unlink(missing_ok=True)
original = (TMP / "servidor.py").read_text(encoding="utf-8")
confere(ganchos().returncode != 0 and (TMP / "servidor.py").read_text(encoding="utf-8") == original, "instalador para se faltar o manha.py")
for f in ("manha.py", "manha_textos.json"):
    shutil.copy(AQUI / f, TMP)
confere("dá para instalar" in ganchos("--conferir").stdout and (TMP / "servidor.py").read_text(encoding="utf-8") == original, "--conferir não mexe em nada")
r = ganchos()
com = (TMP / "servidor.py").read_text(encoding="utf-8")
confere(r.returncode == 0 and com.count(">>> cada manha") == 4 and len(list(TMP.glob("servidor-antes-da-manha-*.py"))) == 1, "instala os 4 trechos e guarda uma cópia")
confere("já estava" in ganchos().stdout and (TMP / "servidor.py").read_text(encoding="utf-8") == com, "rodar de novo não duplica")
ganchos("--desfazer")
confere((TMP / "servidor.py").read_text(encoding="utf-8") == original, "--desfazer devolve o arquivo idêntico ao original")
(TMP / "servidor.py").write_text(original.replace('log.info("servidor iniciado")', 'log.info("outra coisa")'), encoding="utf-8")
r = ganchos()
confere(r.returncode != 0 and "PAREI" in r.stderr and "cada manha" not in (TMP / "servidor.py").read_text(encoding="utf-8"), "servidor.py diferente do esperado: para sem mudar nada")
(TMP / "servidor.py").write_text(com, encoding="utf-8")

os.environ.update({"WEBHOOK_SEGREDO": "segredo", "MOCK_IA": "0", "RESEND_API_KEY": "", "KIWIFY_TOKEN": "", "ADMIN_EMAIL": "admin@teste.com", "ANTHROPIC_API_KEY": "x",
                   "EMAIL_REMETENTE_PROMESSA": "Minha Promessa <oi@meuversiculo.online>", "MANHA_INTERVALO_MS": "0", "MANHA_MODELO": "modelo-de-teste", "CASAMENTO_CHECKOUT": "AbCdEf1"})
sys.path.insert(0, str(TMP)); os.chdir(TMP)
from fastapi.testclient import TestClient  # noqa: E402
import servidor as S  # noqa: E402
import manha as M  # noqa: E402

M._trabalhador = lambda: None  # o teste chama cada etapa na mão
REL = {"t": dt.datetime(2026, 12, 28, 10, 0, tzinfo=M.FUSO)}
M._relogio = lambda: REL["t"]
CHAMOU_IA = M._chamar_ia
PEDIDOS_IA, FILA_IA = [], []
BOA = {"cuidado": "nenhum", "versiculo": 61, "reflexao": "palavra " * 40 + "fim.", "passo": "Ore por isso agora.", "oracao": "Senhor, cuida de Ana hoje. " + "palavra " * 20 + "Amém.",
       "lembrete": {"resumo": "a entrevista de quinta", "pergunta": "Como foi a entrevista?", "dias": 3}}


def ia(dados, segundos):
    PEDIDOS_IA.append(dados)
    r = FILA_IA.pop(0) if FILA_IA else BOA
    if isinstance(r, Exception):
        raise r
    return json.loads(json.dumps(r)), types.SimpleNamespace(input_tokens=10, output_tokens=20, cache_read_input_tokens=5, cache_creation_input_tokens=0)


M._chamar_ia = ia


def hora(ano, mes, dia, h=10, m=0):
    REL["t"] = dt.datetime(ano, mes, dia, h, m, tzinfo=M.FUSO)


def emails(para=None):
    r = []
    for f in sorted(S.EMAILS.glob("*.html")):
        t = f.read_text(encoding="utf-8")
        m = re.match(r"<!-- de: (.*?) \| para: (.*?) \| assunto: (.*?) \| anexo", t)
        if not para or m[2] == para:
            r.append({"de": m[1], "para": m[2], "assunto": m[3], "html": t})
    return r


def zerar_emails():
    for f in S.EMAILS.glob("*.html"):
        f.unlink()


def linha(email):
    return M._um("SELECT * FROM manha_assinantes WHERE email=?", email)


def tudo_do_banco():
    with S.db() as c:
        return "\n".join(str(tuple(r)) for t in ("amostras", "entradas", "pedidos", "dias", "assinantes", "avisos") for r in c.execute(f"SELECT * FROM manha_{t}"))


if "--servir" in sys.argv:  # só para o teste da página: rotas que mudam a hora, a resposta da IA e mostram os e-mails
    import time, uvicorn
    from fastapi import Request

    @S.app.post("/teste/{acao}")
    async def acao(acao: str, req: Request):
        j = await req.json()
        if acao == "hora":
            hora(*j)
        elif acao == "ia":
            FILA_IA.extend(RuntimeError("fora do ar") if x is None else x for x in j)
        elif acao == "demora":
            global DEMORA
            DEMORA = j[0]
        elif acao == "rodar":
            M.mandar_avisos(); M.enviar_manhas()
        return {"emails": emails(), "ia": PEDIDOS_IA, "banco": tudo_do_banco()}

    DEMORA, rapida = 0, M._chamar_ia
    M._chamar_ia = lambda *a: (time.sleep(DEMORA), rapida(*a))[1]
    print("no ar", flush=True)
    uvicorn.run(S.app, host="127.0.0.1", port=int(sys.argv[sys.argv.index("--servir") + 1]), log_level="warning")
    sys.exit()

cli = TestClient(S.app)
cli.__enter__()


def post(rota, espera=200, **j):
    r = cli.post(f"/api/manha/{rota}", json=j)
    confere(r.status_code == espera, f"{rota} → {espera}" + ("" if r.status_code == espera else f" (veio {r.status_code}: {r.text[:200]})"))
    return r.json()


def kiwify(evento, order="P1", email="ana@teste.com", status="paid", nome="Cada Manhã", valor=1990, freq="monthly", sub="SUB1", prox=None, ate=None, sck=None, espera=200, **extra):
    p = {"order_id": order, "order_status": status, "webhook_event_type": evento, "payment_method": "credit_card", "Product": {"product_id": "x", "product_name": nome},
         "Customer": {"full_name": "ANA SOUZA", "first_name": "ANA", "email": email}, "Commissions": {"charge_amount": valor}, "TrackingParameters": {"sck": sck},
         "subscription_id": sub, "Subscription": {"id": sub, "status": "active", "next_payment": prox, "plan": {"name": nome, "frequency": freq},
                                                  "customer_access": {"has_access": True, "access_until": ate}}, **extra}
    r = cli.post("/webhook/kiwify/segredo", json=p)
    confere(r.status_code == espera, f"webhook {evento} {order} → {espera}")


# ---------------------------------------------------------------- textos e datas
confere(M.remetente() == "Cada Manhã <oi@meuversiculo.online>", "remetente sai do domínio da marca evangélica")
confere(str(M._mais_meses(dt.date(2027, 1, 31), 1)) == "2027-02-28" and str(M._mais_meses(dt.date(2027, 12, 15), 1)) == "2028-01-15", "soma de meses no fim do mês e na virada do ano")
confere(str(M._data("2027-02-04T02:30:00.000Z")) == "2027-02-03" and M._data("lixo") is None and M._data(None) is None, "datas da Kiwify em UTC viram a data de Brasília")
for n in [None, *range(len(M.T["dias"]) + 15)]:
    for nome in ("Ana", ""):
        m = M.mensagem_pronta(n, nome)
        assert all(m.values()) and "{" not in "".join(m.values()) and m["oracao"].endswith("Amém."), n
confere(True, "todas as manhãs prontas montam, com e sem nome, e depois delas entram os temas")
FRASES = AQUI.parent / "ferramentas" / "frases_cuidado.json"  # só no repositório: as mesmas frases testam o site
FRASES = json.loads(FRASES.read_text(encoding="utf-8")) if FRASES.exists() else {"crise": ["não aguento mais viver"], "violencia": ["meu marido me bate"], "nenhum": ["não aguento esse trânsito"]}
errou = [(k, f) for k, l in FRASES.items() for f in l if (M.desabafo_grave(f) or "nenhum") != k]
confere(not errou, f"filtro de cuidado: {sum(map(len, FRASES.values()))} frases {errou or ''}")

# ---------------------------------------------------------------- amostra grátis
REF = "cmabcdef123456"
r = post("amostra", ref=REF, aceite=True, nome="ana maria", texto="tenho uma entrevista na quinta", tema="ansiedade")
confere(r["v"] == 61 and r["lembrete"]["dias"] == 3 and PEDIDOS_IA[-1]["nome"] == "Ana" and PEDIDOS_IA[-1]["data"] == "segunda-feira, 28 de dezembro de 2026", "amostra devolve o que o site espera; a IA recebe só o primeiro nome e a data")
post("amostra", 400, ref=REF, nome="Ana", texto="oi")
post("amostra", 400, ref="xx", aceite=True, texto="oi")
antes = len(PEDIDOS_IA)
confere(post("amostra", ref="cmcrise00000000", aceite=True, texto="quero me matar SEGREDO1") == {"cuidado": "crise"} and len(PEDIDOS_IA) == antes, "desabafo grave não vai para a IA")
FILA_IA.append({**BOA, "cuidado": "violencia"})
confere(post("amostra", ref="cmcrise00000000", aceite=True, texto="SEGREDO2 ele me trata mal") == {"cuidado": "violencia"}, "a IA também pode apontar o cuidado")
confere("SEGREDO" not in tudo_do_banco(), "texto de crise ou violência não fica no banco")
FILA_IA += [{**BOA, "reflexao": "Deus me disse que você vai vencer. " + "palavra " * 40}, BOA]
confere(post("amostra", ref=REF, aceite=True, nome="Ana", texto="segunda amostra")["v"] == 61, "resposta com profecia é recusada e a IA tenta de novo")
confere(post("amostra", 429, ref=REF, aceite=True, texto="terceira")["erro"] == "limite", "duas amostras por aparelho")
FILA_IA += [RuntimeError("fora do ar"), RuntimeError("fora do ar")]
post("amostra", 503, ref="cmoutra0000000", aceite=True, texto="oi oi")
M._limites.clear()
os.environ["MANHA_AMOSTRAS_DIA"] = "3"
confere(post("amostra", 429, ref="cmoutra0000001", aceite=True, texto="oi oi")["erro"] == "teto_do_dia", "teto de amostras do dia")
del os.environ["MANHA_AMOSTRAS_DIA"]
r = cli.options("/api/manha/amostra", headers={"Origin": "https://manha.meuversiculo.online", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
confere(r.status_code == 200 and r.headers["access-control-allow-origin"] == "https://manha.meuversiculo.online", "CORS libera o site")

# ---------------------------------------------------------------- conferência da IA
base = lambda **k: M.conferir({**BOA, **k})
confere(all(base(**k) is None for k in ({"versiculo": 9999}, {"versiculo": None}, {"versiculo": True}, {"versiculo": 61.0}, {"reflexao": "curta"}, {"passo": ""}, {"oracao": None}, {"reflexao": "x " * 200})) and M.conferir("x") is None,
        "resposta fora do combinado é descartada")
x = base(oracao="Senhor — cuida de nós " + "e " * 20, lembrete={"resumo": "a", "pergunta": "b", "dias": 99})
confere(x["oracao"].endswith(". Amém.") and "—" not in x["oracao"] and x["lembrete"]["dias"] == 14, "completa o Amém, tira travessão e limita o lembrete a 14 dias")

# ---------------------------------------------------------------- chamada de verdade do SDK, com a rede de mentira
import anthropic  # noqa: E402
try:
    import httpx2 as httpx  # SDK novo
except ImportError:
    import httpx
recebidos = []


def rede(respostas):
    fila = list(respostas)

    def atende(req):
        recebidos.append((req.url.path, dict(req.headers), json.loads(req.content)))
        st, corpo = fila.pop(0)
        return httpx.Response(st, json=corpo)
    M._cliente_ia = lambda: anthropic.Anthropic(api_key="x", max_retries=0, http_client=httpx.Client(transport=httpx.MockTransport(atende)))


def msg(texto, fim="end_turn"):
    return {"id": "m", "type": "message", "role": "assistant", "model": "x", "stop_reason": fim, "stop_sequence": None, "usage": {"input_tokens": 5, "output_tokens": 7, "cache_read_input_tokens": 3},
            "content": [{"type": "thinking", "thinking": "", "signature": "s"}, {"type": "text", "text": texto}]}


dados = {"nome": "Zuleide", "data": "hoje", "texto": 'aspas " e\nlinha', "tema": None, "pedidos": []}
rede([(200, msg(json.dumps(BOA)))])
r, uso = CHAMOU_IA(dados, 30)
cam, cab, corpo = recebidos[-1]
confere(M.conferir(r)["v"] == 61 and uso.cache_read_input_tokens == 3 and corpo["fallbacks"] == "default" and "server-side-fallback" in cab["anthropic-beta"]
        and corpo["system"][0]["cache_control"] == {"type": "ephemeral"} and corpo["output_config"]["format"]["type"] == "json_schema" and "Zuleide" not in corpo["system"][0]["text"], "chamada à API com cache, formato e modelo reserva")
confere("temperature" not in corpo and "thinking" not in corpo and "ana@" not in json.dumps(corpo), "sem parâmetro que os modelos novos recusam, e sem e-mail")
rede([(400, {"type": "error", "error": {"type": "invalid_request_error", "message": "fallbacks não"}}), (200, msg(json.dumps(BOA)))])
CHAMOU_IA(dados, 30)
confere("fallbacks" not in recebidos[-1][2] and recebidos[-1][2]["output_config"]["effort"] == "medium", "modelo sem reserva: repete a chamada simples")
for fim in ("refusal", "max_tokens", "schema_enforcement_failed"):
    rede([(200, msg(json.dumps(BOA), fim))])
    try:
        CHAMOU_IA(dados, 30); caiu = False
    except RuntimeError:
        caiu = True
    assert caiu, fim
confere(True, "resposta cortada ou recusada é descartada")

# ---------------------------------------------------------------- compra antes da primeira manhã
zerar_emails()
kiwify("order_approved", sck=REF, prox="2027-01-28T12:00:00.000Z", approved_date="2026-12-28 10:00")
a = linha("ana@teste.com")
confere(a["nome"] == "Ana" and a["status"] == "ativo" and a["plano"] == "mensal" and a["acesso_ate"] == "2027-01-28" and a["inicio"] == "2027-01-04", "assinante criada, primeira manhã em 4 de janeiro")
kiwify("order_approved", sck=REF, prox="2027-01-28T12:00:00.000Z", approved_date="2026-12-28 10:00")
M.mandar_avisos(); M.mandar_avisos()
e = emails("ana@teste.com")
confere(len(e) == 1 and "segunda-feira, 4 de janeiro" in e[0]["html"] and e[0]["de"] == "Cada Manhã <oi@meuversiculo.online>", "aviso repetido da Kiwify não repete o e-mail de boas-vindas")
LINK = re.search(r"manha#l=([\w-]+)", e[0]["html"])[1]
confere(M.enviar_manhas() == 0, "antes de 4 de janeiro não sai mensagem da manhã")

# ---------------------------------------------------------------- entrar
confere(post("entrar", 403, link=LINK, email="outra@teste.com")["erro"] == "email", "link encaminhado não abre o caderno de outra pessoa")
post("entrar", 404, link="x" * 24, email="ana@teste.com")
T1 = post("entrar", link=LINK, email=" ANA@teste.com ")["t"]
post("hoje", 401, t=LINK)
post("hoje", 401, t="x" * 40); post("hoje", 401); post("hoje", 401, t=["x"])
confere(cli.post("/api/manha/hoje", content=b"[1]").status_code == 400 and cli.post("/api/manha/hoje", content=b"x" * 9000).status_code == 413, "corpo estranho é recusado")
e = post("hoje", t=T1)
confere(e["comecou"] is False and e["dia"]["ref"].startswith("Salm") and len(e["entradas"]) == 2 and e["pedidos"][0]["resumo"] == "a entrevista de quinta" and not e["aceite"], "a amostra grátis já está no caderno")
confere(M._um("SELECT COUNT(*) n FROM manha_amostras")["n"] == 0, "e saiu da tabela de amostras")
confere("email" not in e and "token" not in json.dumps(e), "a página não recebe e-mail nem chave")

# ---------------------------------------------------------------- escrever
confere(post("escrever", 400, t=T1, texto="dia difícil")["erro"] == "autorizacao", "pede autorização antes do primeiro texto")
e = post("escrever", t=T1, tema="gratidao")
confere(e["entrada"]["origem"] == "tema" and e["pode_escrever"] and not e["aceite"], "tocar num tema não gasta a IA nem pede autorização")
antes = len(PEDIDOS_IA)
e = post("escrever", t=T1, texto="pensei em suicídio SEGREDO3", aceite=True)
confere(e["cuidado"] == "crise" and len(PEDIDOS_IA) == antes and "SEGREDO3" not in tudo_do_banco(), "desabafo grave da assinante: não guarda e não chama a IA")
FILA_IA += [RuntimeError("x"), RuntimeError("x")]
e = post("escrever", t=T1, texto="estou com medo da conversa com o meu chefe", aceite=True)
confere(e["entrada"]["origem"] == "reserva" and e["entrada"]["tema"] == "ansiedade" and e["pode_escrever"] and e["aceite"], "IA fora do ar: entra o texto pronto do tema e dá para tentar de novo")
e = post("escrever", t=T1, texto="estou com medo da conversa com o meu chefe")
confere(e["entrada"]["origem"] == "ia" and not e["pode_escrever"] and e["entrada"]["pedido"] and len(e["pedidos"]) == 3, "com a IA de volta: mensagem, lembrete no caderno e fim da vez de hoje")
confere(PEDIDOS_IA[-1]["pedidos"][0] == {"pedido": "a entrevista de quinta", "desde": "28 de dezembro"} and "ana@" not in str(PEDIDOS_IA), "a IA recebe os pedidos recentes e nunca o e-mail")
confere(post("escrever", 409, t=T1, texto="mais uma")["erro"] == "ja_escreveu", "uma adaptação por dia")
post("escrever", 409, t=T1, tema="gratidao")
e = post("amem", t=T1)
confere(e["orado"] and e["orados"] == 1 and post("amem", t=T1)["orados"] == 1, "Amém conta uma vez por dia")
kiwify("order_approved", "PB", "bia@teste.com", sub="SUBB")
TB = linha("bia@teste.com")["token"]
FILA_IA += [RuntimeError("x")] * 6
for i in range(3):
    e = post("escrever", t=TB, texto="triste", aceite=True)
confere(not e["pode_escrever"] and e["entrada"]["origem"] == "reserva", "três tentativas com IA por dia")
antes = len(PEDIDOS_IA)
post("escrever", t=TB, texto="triste de novo")
confere(len(PEDIDOS_IA) == antes, "depois disso não chama mais a IA")
hora(2026, 12, 29)
FILA_IA.append({**BOA, "cuidado": "crise"})
e = post("escrever", t=TB, texto="SEGREDO4 cansei")
confere(e["cuidado"] == "crise" and e["entrada"] is None and "SEGREDO4" not in tudo_do_banco() and e["pode_escrever"], "cuidado apontado pela IA: não guarda, e ela pode escrever de novo")
confere(M._reservar_ia(linha("bia@teste.com")) == "ok" and post("hoje", t=TB)["entrada"]["estado"] == "gerando", "enquanto prepara, a página sabe")
post("escrever", 409, t=TB, texto="toque duplo")
M._apagar_escritos(linha("bia@teste.com")["id"])
M._preparar_dia(linha("bia@teste.com")["id"], M.hoje(), "Bia", {"nome": "Bia", "data": "", "texto": "SEGREDO5", "pedidos": []}, None, __import__("time").monotonic() + 60)
confere("SEGREDO5" not in tudo_do_banco(), "apagou o caderno no meio do preparo: o texto não volta")
hora(2026, 12, 29, 11)

# ---------------------------------------------------------------- caderno
e = post("pedido", t=T1, resumo="a viagem da Júlia")
pid = e["pedidos"][-1]["id"]
confere(e["pedidos"][-1]["lembrar"] == "2027-01-05" and post("pedido", t=T1, resumo="quero morrer SEGREDO6")["cuidado"] == "crise" and "SEGREDO6" not in tudo_do_banco(), "pedido guardado; o filtro vale também aqui")
p = lambda e: next((x for x in e["pedidos"] if x["id"] == pid), None)
confere(p(post("pedido/responder", t=T1, id=pid, estado="respondido"))["fim"] == "2026-12-29", "Foi respondido")
confere(p(post("pedido/responder", t=T1, id=pid, estado="orando"))["lembrar"] == "2027-01-05", "Ainda esperando pergunta de novo em 7 dias")
confere(p(post("pedido/apagar", t=TB, id=pid)) is None and M._um("SELECT 1 FROM manha_pedidos WHERE id=?", pid), "uma assinante não apaga o pedido de outra")
confere(p(post("pedido/apagar", t=T1, id=pid)) is None, "apagar pedido")
post("pedido/responder", 400, t=T1, id=pid, estado="xx")
n = len(post("hoje", t=T1)["entradas"])
confere(len(post("entrada/apagar", t=T1, id=post("hoje", t=T1)["entradas"][-1]["id"])["entradas"]) == n - 1, "apagar um dia do caderno")
confere(post("nome", t=T1, nome="  ana  paula souza 9 ")["nome"] == "Ana Paula", "trocar o nome das orações")
post("nome", 400, t=T1, nome="   ")

# ---------------------------------------------------------------- envio das 6h
hora(2027, 1, 4, 5, 59)
confere(M.enviar_manhas() == 0, "5h59: ainda não")
hora(2027, 1, 4, 6, 1); zerar_emails()
confere(M.enviar_manhas() == 2 and M.enviar_manhas() == 0, "6h: uma mensagem para cada assinante, sem repetir")
e = emails("ana@teste.com")[0]
D = M.T["dias"]
confere(e["assunto"] == D[0]["titulo"] and "Ana Paula" in e["html"] and "Tem uma pergunta esperando" in e["html"] and "entrevista" not in e["html"], "o e-mail é a primeira manhã, avisa que há pergunta e não mostra o pedido")
confere("Biblia" not in e["html"] and "Bíblia Livre" in e["html"] and "manha#sair=" in e["html"], "crédito da Bíblia e link para parar o e-mail")
e = post("hoje", t=T1)
confere(e["comecou"] and e["dia"]["titulo"] == D[0]["titulo"] and e["dia"]["sobre"] == D[0]["sobre"], "a página mostra a mesma mensagem do e-mail")
REAL = S.enviar_email
CAB = []
S.enviar_email = lambda *a, **k: CAB.append(k) or (_ for _ in ()).throw(RuntimeError("Resend 429: limite"))
hora(2027, 1, 5, 6, 1)
confere(M.enviar_manhas() == 0 and M._um("SELECT COUNT(*) n FROM manha_dias WHERE envio='erro'")["n"] == 2, "Resend fora do ar: marca para tentar de novo")
confere(any(k.get("reply_to") == "contato@meuversiculo.online" and k.get("headers", {}).get("List-Unsubscribe-Post") == "List-Unsubscribe=One-Click" and "/api/manha/sair?t=" in k["headers"]["List-Unsubscribe"] for k in CAB if k.get("headers")),
        "resposta vai para o contato da marca, com descadastro de um clique")
S.enviar_email = REAL
confere(M.enviar_manhas() == 0, "espera 5 minutos")
hora(2027, 1, 5, 6, 8)
confere(M.enviar_manhas() == 2 and post("hoje", t=T1)["dia"]["titulo"] == D[1]["titulo"], "depois manda, e é o dia 2")
with S.db() as c:
    c.execute("UPDATE manha_dias SET envio='enviando', envio_em='2027-01-05T06:08:00' WHERE data='2027-01-05'")
hora(2027, 1, 5, 6, 12); confere(M.enviar_manhas() == 0, "envio em andamento não duplica")
hora(2027, 1, 5, 6, 30); confere(M.enviar_manhas() == 2, "servidor caiu no meio do envio: retoma")
hora(2027, 1, 7, 13)
M.enviar_manhas()
confere(post("hoje", t=T1)["dia"]["titulo"] == D[2]["titulo"], "um dia fora do ar: ninguém pula mensagem")
hora(2027, 1, 8, 21, 5); confere(M.enviar_manhas() == 0, "de noite não manda")
hora(2027, 1, 9, 6, 5); zerar_emails()
SAIR = linha("bia@teste.com")["sair"]
confere(cli.get(f"/api/manha/sair?t={SAIR}").status_code == 200 and linha("bia@teste.com")["emails"] == 1, "abrir o descadastro não desliga sozinho")
confere(cli.post(f"/api/manha/sair?t={SAIR}").status_code == 200 and linha("bia@teste.com")["emails"] == 0 and M.enviar_manhas() == 1 and not emails("bia@teste.com"), "parou o e-mail, continua assinante")
confere("<script>" not in cli.get("/api/manha/sair?t=%22%3E%3Cscript%3E").text and cli.post("/api/manha/sair?t=").status_code == 200, "a página de descadastro não aceita código na URL")
confere(post("emails", t=TB, ligado=True)["emails"], "ligar de novo")

# ---------------------------------------------------------------- renovação, atraso, cancelamento, reembolso
hora(2027, 1, 29)
confere(M.tem_acesso(linha("ana@teste.com")), "renovação atrasou um dia para chegar: não corta")
kiwify("subscription_renewed", "P2", prox="2027-02-28T12:00:00Z")
confere(linha("ana@teste.com")["acesso_ate"] == "2027-02-28", "renovada")
kiwify("subscription_renewed", "P2B", "bia@teste.com", sub="SUBB")
confere(linha("bia@teste.com")["acesso_ate"] == "2027-02-28", "renovada sem data no aviso: conta um mês")
zerar_emails(); hora(2027, 3, 1)
kiwify("subscription_late", "P3", status="waiting_payment"); kiwify("subscription_late", "P3", status="waiting_payment")
M.mandar_avisos()
confere(linha("ana@teste.com")["status"] == "atrasado" and len(emails("ana@teste.com")) == 1 and M.tem_acesso(linha("ana@teste.com")), "atraso: um e-mail e alguns dias de tolerância")
hora(2027, 3, 6)
confere(not M.tem_acesso(linha("ana@teste.com")), "passou a tolerância: para")
e = post("hoje", t=T1)
confere(not e["assinatura"]["ativa"] and e["dia"] is None and e["assinatura"]["guardado_ate"] == "2027-05-29" and e["entradas"], "sem acesso, ainda lê o caderno por 90 dias")
post("escrever", 402, t=T1, texto="oi"); post("pedido", 402, t=T1, resumo="oi")
n = M._um("SELECT MAX(n) n FROM manha_dias WHERE assinante_id=?", linha("ana@teste.com")["id"])["n"]
kiwify("subscription_renewed", "P3", prox="2027-04-01T12:00:00Z")
hora(2027, 3, 7, 7)
M.enviar_manhas()
confere(M._um("SELECT MAX(n) n FROM manha_dias WHERE assinante_id=?", linha("ana@teste.com")["id"])["n"] == n + 1, "voltou: continua da mensagem em que parou")
M.mandar_avisos()
confere("domingo, 7 de março" in emails("ana@teste.com")[-1]["html"], "quem volta recebe a confirmação com a data certa")
zerar_emails()
kiwify("subscription_canceled", "P3", status="paid"); kiwify("subscription_canceled", "P3", status="paid"); M.mandar_avisos()
a = linha("ana@teste.com")
confere(a["status"] == "cancelado" and a["acesso_ate"] == "2027-04-01" and M.tem_acesso(a) and len(emails("ana@teste.com")) == 1 and "1 de abril" in emails("ana@teste.com")[0]["html"], "cancelada: segue até o fim do período pago, e um e-mail só")
kiwify("subscription_canceled", "PV", sub="SUB-VELHA")
hora(2027, 4, 2); confere(not M.tem_acesso(linha("ana@teste.com")), "cancelada não tem tolerância")
kiwify("order_approved", "A1", "caio@teste.com", valor=12700, freq="yearly", sub="SUBC")
confere(linha("caio@teste.com")["plano"] == "anual" and linha("caio@teste.com")["acesso_ate"] == "2028-04-02", "anual vale 12 meses")
kiwify("order_refunded", "A1", "caio@teste.com", status="refunded", sub="SUBC"); kiwify("order_approved", "A1", "caio@teste.com", valor=12700, freq="yearly", sub="SUBC")
confere(linha("caio@teste.com")["status"] == "reembolsado" and not M.tem_acesso(linha("caio@teste.com")), "reembolso encerra, e o aviso de pagamento repetido não reabre")
kiwify("chargeback", "Z1", "zeca@teste.com", status="chargedback", sub="SZ"); kiwify("order_approved", "Z1", "zeca@teste.com", sub="SZ")
confere(linha("zeca@teste.com") is None, "reembolso que chega antes da compra também vale")
kiwify("subscription_canceled", "Q", "ninguem@teste.com", sub="SX")
kiwify("order_approved", "E1", "erado@teste.com", sub="SER"); tk = linha("erado@teste.com")["token"]
kiwify("subscription_renewed", "E2", "certo@teste.com", sub="SER")
confere(linha("erado@teste.com") is None and linha("certo@teste.com")["token"] == tk, "e-mail corrigido na Kiwify: a mesma assinatura continua, com o mesmo caderno")
cli2 = {"order_id": "MIN", "order_status": "paid", "Product": {"product_name": "Cada Manhã, plano anual"}, "Customer": {"email": "dri@teste.com"}}
confere(cli.post("/webhook/kiwify/segredo", json=cli2).status_code == 200 and linha("dri@teste.com")["plano"] == "anual" and linha("dri@teste.com")["nome"] == "", "aviso quase vazio ainda libera o acesso")
confere(post("hoje", t=linha("dri@teste.com")["token"])["nome"] == "" and M.com_nome("Oi. {nome} confia. Dá a {nome} paz.", "") == "Oi. Tua ovelha confia. Dá a tua ovelha paz.", "sem nome, a página abre e a oração continua certa")

# ---------------------------------------------------------------- os outros produtos continuam iguais
antes = M._um("SELECT COUNT(*) n FROM manha_cobrancas")["n"]
kiwify("order_approved", "OUTRO", "ana@teste.com", nome="Mapa Astral de Natal", freq="")
confere(M._um("SELECT COUNT(*) n FROM manha_cobrancas")["n"] == antes and M._um("SELECT COUNT(*) n FROM compras WHERE email='ana@teste.com'")["n"] == 1, "venda de outro produto segue o caminho de sempre")
velho = M.evento_kiwify
M.evento_kiwify = lambda *a: 1 / 0
kiwify("order_approved", "ERR", "eva@teste.com", sub="SE", espera=500)
M.evento_kiwify = velho
kiwify("order_approved", "ERR", "eva@teste.com", sub="SE")
confere(linha("eva@teste.com"), "erro no processamento: a Kiwify recebe 500, tenta de novo e a venda entra")
S._manha = None
kiwify("order_approved", "ERR2", "eva2@teste.com", sub="SE2", espera=500); kiwify("order_approved", "OUTRO2", "eva2@teste.com", nome="Mapa Astral de Natal", freq="")
S._manha = M
confere(True, "manha.py quebrado: só as vendas dele esperam; as dos outros produtos passam")

# ---------------------------------------------------------------- recuperação
hora(2027, 4, 3, 9); zerar_emails()
kiwify("pix_created", "R1", "leo@teste.com", status="waiting_payment", payment_method="pix", checkout_link="https://pay.kiwify.com.br/xyz")
kiwify("order_rejected", "R2", "ivo@teste.com", status="refused"); kiwify("order_rejected", "R3", "caio@teste.com", status="refused")
kiwify("order_rejected", "R4", "dri@teste.com", status="refused")
M.recuperar(); confere(not emails(), "recuperação espera antes de mandar")
hora(2027, 4, 3, 10, 30); M.recuperar(); M.recuperar()
confere(len(emails("leo@teste.com")) == 1 and "pay.kiwify.com.br/xyz?utm_source=email" in emails("leo@teste.com")[0]["html"] and "#assinar" in emails("ivo@teste.com")[0]["html"] and not emails("dri@teste.com"), "um e-mail por pessoa; quem já assina não recebe")
kiwify("order_approved", "R5", "leo@teste.com", sub="SL")
confere(M._um("SELECT status FROM manha_recup WHERE email='leo@teste.com'")["status"] == "recuperado", "venda recuperada é contada")

# ---------------------------------------------------------------- link, privacidade e limpeza
zerar_emails(); M._limites.clear()
confere(post("link", email="ANA@teste.com") == post("link", email="naoexiste@teste.com") == {"ok": True}, "pedir o link responde igual para quem assina e para quem não assina")
M.mandar_avisos(); confere(len(emails("ana@teste.com")) == 1 and not emails("naoexiste@teste.com") and not emails("caio@teste.com"), "e só manda para quem assina")
post("link", 400, email="torto")
TL = linha("leo@teste.com")["token"]
post("escrever", t=TL, texto="SEGREDO7 no caderno", aceite=True)
e = post("apagar-tudo", t=TL)
confere(not e["entrada"] and not e["pedidos"] and not e["aceite"] and "SEGREDO7" not in tudo_do_banco() and not e["pode_escrever"], "apagar tudo apaga mesmo, e não vira uma segunda vez no dia")
with S.db() as c:
    c.execute("INSERT INTO manha_amostras(ref,criado,nome,texto,resposta) VALUES('cmvelha','2027-03-01T10:00:00','X','SEGREDO8','{}')")
confere(M.limpar()["amostras"] == 1 and "SEGREDO8" not in tudo_do_banco(), "amostra some em até 30 dias")
hora(2027, 6, 29); M.limpar(); confere(post("hoje", t=T1)["entradas"], "caderno fica 90 dias depois do fim")
hora(2027, 7, 2); M.limpar(); confere(not post("hoje", t=T1)["entradas"] and not post("hoje", t=T1)["pedidos"], "e depois é apagado")

# ---------------------------------------------------------------- comandos
import contextlib, io  # noqa: E402
def saida(fn, *a):
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        fn(*a)
    return b.getvalue()


hora(2027, 7, 2, 12)
M._chamar_ia = ia
M._liberar("eli@teste.com", 1, "Eli")
confere("OK" in saida(M._diagnostico) and "@" not in saida(M._status).replace("e-mails", "") and "Abriu a página" in saida(M._funil, 7), "diagnóstico, status (sem dado pessoal) e funil")
confere("TEM acesso" in saida(M._buscar, "eli@teste.com") and "Senhor" in saida(M._experimentar, "dia bom") and "188" in saida(M._experimentar, "quero me matar"), "buscar e experimentar")
with M.S.db() as c:  # duas pessoas pelo mesmo anúncio, uma assinou; uma pelo outro, com lixo no nome
    c.executemany("INSERT INTO eventos VALUES(?,?,'manha',?,?)", [(x, e, o, "2027-07-02T10:00:00") for x, e, o in (
        ("cmfunil000000001", "Entrou", "e1-de-joelhos"), ("cmfunil000000001", "AmostraPronta", "e1-de-joelhos"), ("cmfunil000000001", "CheckoutMensal", "e1-de-joelhos"),
        ("cmfunil000000002", "Entrou", "e1-de-joelhos"), ("cmfunil000000003", "Entrou", "v1\x1b[31m<b>"))])
    c.execute("UPDATE manha_assinantes SET ref='cmfunil000000001' WHERE email='eli@teste.com'")
funil = saida(M._funil, 7); por = {x.split()[0]: x.split()[1:] for x in funil.split("Por anúncio")[1].splitlines()[1:]}
confere(por.get("e1-de-joelhos") == ["2", "1", "1", "1"] and "\x1b" not in funil and "<" not in funil and "@" not in funil, "funil por anúncio, sem dado pessoal")
velho = linha("eli@teste.com")["token"]
saida(M._trocar_link, "eli@teste.com"); post("hoje", 401, t=velho)
saida(M._apagar, "eli@teste.com"); confere(linha("eli@teste.com"), "apagar com assinatura ativa limpa só o que foi escrito")
saida(M._apagar, "ana@teste.com"); confere(linha("ana@teste.com") is None and "ana@teste.com" not in tudo_do_banco() and M._um("SELECT 1 FROM manha_cobrancas WHERE order_id='P1'"), "apagar de vez: some a pessoa, fica o valor pago")
saida(M._teste, "teste@teste.com"); confere(emails("teste@teste.com"), "comando de e-mail de teste")
log = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in TMP.rglob("*.log"))
confere("manha: kiwify paga" in log and "SEGREDO" not in log, "nada do que as pessoas escreveram foi para o log")
cli.__exit__(None, None, None)
print(f"\n{OK[0]} conferências passaram com {ORIGEM}")
shutil.rmtree(TMP, ignore_errors=True)
