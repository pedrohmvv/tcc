#!/usr/bin/env bash
# medir_energia.sh — estima a energia de uma inferência local com `powermetrics` (estimativa, não
# tomada). Roda no SEU terminal, porque o powermetrics exige sudo; o Claude nunca roda sudo.
#
# Uso (na raiz do repositório):
#   bash scripts/medir_energia.sh --teste-rapido
#       3 s de amostragem só para conferir o formato do plist (rode antes de tudo).
#   bash scripts/medir_energia.sh <conjunto> <variante> [argumentos de `inferir`, ex.: --mlx-dir DIR]
#       60 s de repouso, a inferência, 60 s de repouso; depois calcula W e Wh por par.
#
# Condições: tomada ligada, nada mais rodando (feche navegador, Slack, Docker, builds; não use o
# Mac durante a medição), tela como estiver, sem mexer no mouse. Uma variante por vez.
set -euo pipefail

PASTA="resultados/inferencia_local/energia"
SCRIPT="scripts/inferencia_local_pxp.py"
REPOUSO_S=60
mkdir -p "$PASTA"

if [[ "${1:-}" == "--teste-rapido" ]]; then
  sudo -v
  sudo powermetrics -f plist --samplers cpu_power,gpu_power -i 1000 -n 3 > "$PASTA/pm_teste_rapido.plist"
  echo "ok: $PASTA/pm_teste_rapido.plist ($(wc -c < "$PASTA/pm_teste_rapido.plist") bytes)"
  exit 0
fi

CONJUNTO="${1:?uso: medir_energia.sh <conjunto> <variante> [extras]}"
VARIANTE="${2:?uso: medir_energia.sh <conjunto> <variante> [extras]}"
shift 2
PM="$PASTA/pm_${CONJUNTO}_${VARIANTE}.plist"
JANELA="$PASTA/janela_${CONJUNTO}_${VARIANTE}.json"

if [[ -e "$PM" || -e "$JANELA" ]]; then
  echo "ERRO: já existe medição de $CONJUNTO/$VARIANTE em $PASTA (não sobrescrevo)." >&2
  exit 1
fi
if pmset -g batt | grep -q "Battery Power"; then
  echo "ERRO: o Mac está na bateria; ligue na tomada." >&2
  exit 1
fi

sudo -v
parar() { sudo pkill -INT -x powermetrics 2>/dev/null || true; }
trap parar EXIT

# o redirecionamento é do seu shell (o arquivo fica seu, não de root)
sudo powermetrics -f plist --samplers cpu_power,gpu_power -i 1000 > "$PM" &
echo "repouso de ${REPOUSO_S} s (não mexa no Mac)..."
sleep "$REPOUSO_S"

echo "inferência $CONJUNTO/$VARIANTE..."
uv run python "$SCRIPT" inferir --conjunto "$CONJUNTO" --variante "$VARIANTE" "$@"

echo "repouso de ${REPOUSO_S} s..."
sleep "$REPOUSO_S"
parar
sleep 2
trap - EXIT

uv run python "$SCRIPT" energia --powermetrics "$PM" --janela "$JANELA"
