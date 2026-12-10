#!/usr/bin/env bash
# Inicia o Claude deste servidor em segundo plano com o PEDIDO.md (log em claude.jsonl).
set -euo pipefail
cd /root/jardim-elk
chmod 700 /root/jardim-elk; chmod 600 credenciais.env
CL=$(command -v claude || echo /usr/local/bin/claude)
if pgrep -f 'claude -p' >/dev/null; then echo "Ja existe um Claude trabalhando aqui."; exit 0; fi
nohup setsid bash -c "$CL -p --output-format stream-json --verbose --permission-mode acceptEdits --allowedTools 'Bash Read Write Edit Glob Grep' --max-turns 300 < PEDIDO.md > claude.jsonl 2> claude.err; echo FIM > claude.fim" >/dev/null 2>&1 &
sleep 5
if [[ -s claude.err ]]; then echo "Erro ao iniciar:"; cat claude.err; exit 1; fi
echo "INICIADO"
