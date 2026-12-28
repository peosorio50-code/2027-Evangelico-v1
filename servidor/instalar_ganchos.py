"""Liga o Cada Manhã no servidor.py que já está na VPS, sem trocar o arquivo.

São quatro trechos, todos entre as marcas ">>> cada manha" e "<<< cada manha":
  1. CORS: libera o endereço do site
  2. rotas: importa o manha.py (se ele falhar, os outros produtos continuam no ar)
  3. início: cria as tabelas e liga o envio das 6h
  4. webhook: as vendas com "Cada Manhã" no nome vão para o manha.py

Uso (na VPS, em /opt/mapadaalma):
  ./venv/bin/python instalar_ganchos.py             → instala (faz uma cópia antes; pode rodar de novo sem duplicar)
  ./venv/bin/python instalar_ganchos.py --conferir  → só diz se dá para instalar, sem mexer em nada
  ./venv/bin/python instalar_ganchos.py --desfazer  → tira os quatro trechos
Se o servidor.py estiver diferente do esperado, ele para e não muda nada.
"""
import datetime as dt, pathlib, re, shutil, sys

INI, FIM = "# >>> cada manha", "# <<< cada manha"
GANCHOS = [  # (linha que serve de âncora, antes ou depois dela, trecho)
    (r'^app\.add_middleware\(CORSMiddleware', "antes", '''
origens.add((os.environ.get("MANHA_SITE") or "https://manha.meuversiculo.online").rstrip("/"))
'''),
    (r'^@app\.on_event\("startup"\)', "antes", '''
try:
    import manha as _manha  # Cada Manhã: manha.py, tabelas manha_*
    app.include_router(_manha.router)
except Exception:  # um erro aqui não pode derrubar os outros produtos
    _manha = None
    log.exception("manha: não carregou")
'''),
    (r'^    log\.info\("servidor iniciado"\)', "antes", '''
    try:
        if _manha:
            _manha.iniciar()
    except Exception:
        log.exception("manha: não iniciou")
'''),
    (r'^    nomes_produtos = _produtos_no_payload\(p\)', "depois", '''
    if any("cada manha" in _sem_acento(n) for n in nomes_produtos) if _manha is None else _manha.eh_manha(nomes_produtos):
        try:
            _manha.evento_kiwify(p, status, email)
        except Exception as x:
            log.exception("manha: webhook falhou"); alerta_admin("Cada Manhã: webhook falhou", f"{type(x).__name__}: {x}")
            raise HTTPException(500)  # a Kiwify manda de novo; o evento_kiwify pode repetir sem duplicar
        nomes_produtos = [n for n in nomes_produtos if _manha and not _manha.eh_manha([n])]
        if not nomes_produtos:
            return {"ok": True}
'''),
]


def tirar(s):
    return re.sub(rf"^[ ]*{re.escape(INI)}.*?^[ ]*{re.escape(FIM)}\n", "", s, flags=re.S | re.M)


def colocar(s):
    s = tirar(s)
    for i, (ancora, onde, trecho) in enumerate(GANCHOS, 1):
        achados = list(re.finditer(ancora + r"[^\n]*\n", s, flags=re.M))
        if len(achados) != 1:
            raise SystemExit(f"PAREI sem mudar nada: esperava achar uma vez no servidor.py a linha\n  {ancora}\ne achei {len(achados)}. Mande o servidor.py para o Claude (nunca o .env).")
        recuo = re.match(r" *", achados[0][0])[0]
        bloco = f"{recuo}{INI} ({i} de {len(GANCHOS)})\n{trecho.strip(chr(10))}\n{recuo}{FIM}\n"
        p = achados[0].start() if onde == "antes" else achados[0].end()
        s = s[:p] + bloco + s[p:]
    compile(s, "servidor.py", "exec")
    return s


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    arq = pathlib.Path(args[0] if args else pathlib.Path(__file__).with_name("servidor.py"))
    antes = arq.read_text(encoding="utf-8")
    if "--desfazer" in sys.argv:
        depois = tirar(antes)
    else:
        for f in ("manha.py", "manha_textos.json"):
            if not arq.with_name(f).exists():
                raise SystemExit(f"PAREI sem mudar nada: falta o {f} na mesma pasta do servidor.py")
        depois = colocar(antes)
    if "--conferir" in sys.argv:
        print("dá para instalar" if depois != antes else "já está instalado e em dia")
    elif depois == antes:
        print("nada para mudar: já estava assim")
    else:
        copia = arq.with_name(f"servidor-antes-da-manha-{dt.datetime.now():%Y%m%d-%H%M%S}.py")
        shutil.copy2(arq, copia)
        arq.write_text(depois, encoding="utf-8")  # mantém dono e permissões
        print(f"pronto. Cópia de antes: {copia}\nAgora reinicie: systemctl restart mapadaalma")
