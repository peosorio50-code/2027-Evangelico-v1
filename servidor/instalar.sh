#!/usr/bin/env bash
# Instala ou atualiza o Cada Manhã na VPS, com um comando. Rode como root, de fora da pasta do servidor:
#   bash instalar.sh NOME_DO_MODELO      (na primeira vez)
#   bash instalar.sh                     (para atualizar: usa o que já está no .env)
# Antes de mexer, testa tudo numa cópia. Se o servidor não voltar depois do reinício, desfaz sozinho.
# Só reinicia o serviço mapadaalma. Não mexe no Docker nem na máquina, e nunca mostra o conteúdo do .env.
set -euo pipefail
AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PASTA=${MANHA_PASTA:-/opt/mapadaalma}; SAUDE=${MANHA_SAUDE:-http://localhost:8010}; REINICIAR=${MANHA_REINICIAR:-systemctl restart mapadaalma}
PY=${MANHA_PYTHON:-$PASTA/venv/bin/python}; COPIAS=${MANHA_COPIAS:-/root}; MODELO=${1:-}
ARQUIVOS=(manha.py manha_textos.json instalar_ganchos.py teste_manha.py)
export PYTHONDONTWRITEBYTECODE=1

passo() { printf '\n\033[1m%s\033[0m\n' "$*"; }
parei() { printf '\nPAREI: %s\n' "$*" >&2; exit 1; }
no_env() { grep -qE "^[[:space:]]*$1=[^[:space:]]" "$PASTA/.env"; }
por_no_env() { no_env "$1" || { sed -i "/^[[:space:]]*$1=[[:space:]]*$/d" "$PASTA/.env"; printf '%s=%s\n' "$1" "$2" >> "$PASTA/.env"; echo "  acrescentei $1"; }; }
no_ar() { local i; for i in $(seq 1 "${MANHA_ESPERA:-30}"); do curl -fsS -m 4 "$SAUDE/health" 2>/dev/null | grep -q '"ok" *: *true' && return 0; sleep 1; done; return 1; }

passo "1. Conferindo a pasta"
[ -f "$PASTA/servidor.py" ] || parei "não achei o servidor.py em $PASTA"
[ -f "$PASTA/.env" ] || parei "não achei o .env em $PASTA"
[ -x "$PY" ] || parei "não achei o Python em $PY"
[ "$AQUI" != "$PASTA" ] || parei "descompacte o zip em outra pasta, por exemplo /root/manha-novo"
for f in "${ARQUIVOS[@]}"; do [ -f "$AQUI/$f" ] || parei "falta o $f ao lado deste arquivo"; done
no_ar || parei "o servidor já não estava respondendo em $SAUDE antes de eu começar. Resolva isso primeiro."
echo "  servidor no ar"

passo "2. Testando numa cópia (sem e-mail, sem IA e sem encostar no banco)"
if "$PY" -c 'import fastapi.testclient' 2>/dev/null; then
  T=$(mktemp); (cd / && "$PY" "$AQUI/teste_manha.py" "$PASTA") > "$T" 2>&1 || { tail -n 4 "$T"; parei "o teste falhou e nada foi mudado. Mande essas linhas para o Claude."; }
  tail -n 1 "$T" | sed 's/^/  /'; rm -f "$T"
else
  echo "  AVISO: falta uma biblioteca de teste neste Python, então pulei o teste completo. Vou conferir só o encaixe."
  T=$(mktemp -d); cp "$PASTA/servidor.py" "$AQUI/manha.py" "$AQUI/manha_textos.json" "$AQUI/instalar_ganchos.py" "$T"
  "$PY" "$T/instalar_ganchos.py" --conferir || parei "o encaixe não serve neste servidor.py e nada foi mudado."; rm -rf "$T"
fi

passo "3. Guardando uma cópia de antes"
COPIA="$COPIAS/manha-antes-$(date +%Y%m%d-%H%M%S)"; (umask 077; mkdir -p "$COPIA"); cp -p "$PASTA/servidor.py" "$PASTA/.env" "$COPIA/"
for f in "${ARQUIVOS[@]}"; do [ -f "$PASTA/$f" ] && cp -p "$PASTA/$f" "$COPIA/"; done
echo "  $COPIA"
desfazer() {
  trap - ERR INT TERM
  echo; echo "Desfazendo..."; for f in "${ARQUIVOS[@]}"; do rm -f "$PASTA/$f"; done
  cp -p "$COPIA/servidor.py" "$COPIA/.env" "$PASTA/"; for f in "${ARQUIVOS[@]}"; do [ -f "$COPIA/$f" ] && cp -p "$COPIA/$f" "$PASTA/"; done
  $REINICIAR || true
  if no_ar; then parei "$1 Voltei tudo como estava, e os outros produtos estão no ar."; else parei "$1 Voltei os arquivos, mas o servidor não respondeu. Veja: systemctl status mapadaalma"; fi
}
trap 'desfazer "Algo falhou no meio da instalação."' ERR INT TERM

passo "4. Copiando os arquivos"
for f in "${ARQUIVOS[@]}"; do install -m 644 "$AQUI/$f" "$PASTA/$f"; chown --reference="$PASTA/servidor.py" "$PASTA/$f"; done
echo "  ${ARQUIVOS[*]}"

passo "5. Configuração"
[ -z "$(tail -c 1 "$PASTA/.env")" ] || echo >> "$PASTA/.env"   # sem isto, a linha nova grudaria na última
if [ -n "$MODELO" ] && ! grep -qxF "MANHA_MODELO=$MODELO" "$PASTA/.env"; then sed -i '/^[[:space:]]*MANHA_MODELO=/d' "$PASTA/.env"; fi
if ! no_env MANHA_MODELO; then
  if [ -z "$MODELO" ]; then
    LISTA=$(cd "$PASTA" && "$PY" manha.py modelos 2>&1) || { tail -n 1 <<< "$LISTA"; desfazer "A chave da Anthropic não funcionou. Crie outra sem validade e troque no .env."; }
    echo "$LISTA"
    read -rp "Cole aqui o nome do modelo: " MODELO; [ -n "$MODELO" ] || desfazer "Faltou o nome do modelo."
  fi
  por_no_env MANHA_MODELO "$MODELO"
fi
por_no_env MANHA_SITE "https://manha.meuversiculo.online"
por_no_env MANHA_REMETENTE "Cada Manhã <manha@meuversiculo.online>"
por_no_env MANHA_CONTATO "contato@meuversiculo.online"
echo "  .env completo"

passo "6. Ligando no servidor e reiniciando só o mapadaalma"
(cd "$PASTA" && "$PY" instalar_ganchos.py | sed -n 1p | sed 's/^/  /')
$REINICIAR; sleep 2
no_ar || desfazer "O servidor não respondeu depois do reinício."
R=$(curl -s -o /dev/null -m 8 -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{}' "$SAUDE/api/manha/hoje" || true)
[ "$R" = 401 ] || desfazer "O servidor voltou, mas o Cada Manhã não carregou (resposta $R)."
trap - ERR INT TERM
echo "  no ar"

passo "7. Diagnóstico, com uma chamada de verdade à IA"
(cd "$PASTA" && "$PY" manha.py diagnostico) || echo "  O diagnóstico parou no meio. O que já vendia continua no ar. Mande a última linha para o Claude."
cat <<F

PRONTO. As linhas que começam com -- dizem o que falta.
Agora mande para você a mensagem da primeira manhã (troque SEU_EMAIL):

  cd $PASTA && ./venv/bin/python manha.py teste SEU_EMAIL

Para desligar o Cada Manhã sem mexer nos outros produtos:

  cd $PASTA && ./venv/bin/python instalar_ganchos.py --desfazer && $REINICIAR
F
