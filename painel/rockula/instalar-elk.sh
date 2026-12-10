#!/usr/bin/env bash
# Instala/atualiza o painel do Jardim no RockUla: Elasticsearch + Kibana (docker), usuarios, coleta, dashboard e HTTPS no Caddy.
# Nao mexe nos outros containers; so acrescenta um bloco no Caddyfile (com backup). Nao imprime senhas.
set -euo pipefail
D=/root/jardim-elk; cd "$D"; umask 077
CADDYF=/opt/servidorula/Caddyfile; CADDYC=servidorula-caddy-1; HOST=painel.jardimbotanicopernambuco.com
[[ -s credenciais.env ]] || { echo "falta credenciais.env"; exit 1; }
set -a; . ./credenciais.env; set +a
gera() { openssl rand -hex 24; }
if [[ ! -s .env ]]; then
  { echo "ELASTIC_PASSWORD=$(gera)"; echo "KIBANA_SYSTEM_PASSWORD=$(gera)"; echo "COLETOR_PASSWORD=$(gera)"; echo "PUBLICO_PASSWORD=$(gera)"
    echo "KIBANA_KEY1=$(gera)$(gera)"; echo "KIBANA_KEY2=$(gera)$(gera)"; echo "KIBANA_KEY3=$(gera)$(gera)"; } > .env
fi
chmod 600 .env credenciais.env; set -a; . ./.env; set +a
chmod 644 kibana.yml
echo "==> 1/8 sistema"
echo 'vm.max_map_count=262144' > /etc/sysctl.d/99-jardim-elk.conf; sysctl -q -w vm.max_map_count=262144
echo "==> 2/8 subindo Elasticsearch (a primeira vez baixa ~1 GB)"
docker compose up -d es
for i in $(seq 1 90); do curl -fs -u "elastic:$ELASTIC_PASSWORD" http://127.0.0.1:9200/_cluster/health >/dev/null 2>&1 && break; sleep 3; done
curl -fs -u "elastic:$ELASTIC_PASSWORD" 'http://127.0.0.1:9200/_cluster/health?wait_for_status=yellow&timeout=60s' | grep -o '"status":"[a-z]*"'
esapi() { curl -fsS -u "elastic:$ELASTIC_PASSWORD" -H 'Content-Type: application/json' -X "$1" "http://127.0.0.1:9200$2" -d "$3" >/dev/null; }
echo "==> 3/8 usuarios do Elastic"
esapi POST /_security/user/kibana_system/_password "{\"password\":\"$KIBANA_SYSTEM_PASSWORD\"}"
esapi PUT /_security/role/jardim_coletor '{"cluster":["manage_index_templates","monitor"],"indices":[{"names":["jardim-*"],"privileges":["all"]}]}'
esapi PUT /_security/user/jardim_coletor "{\"password\":\"$COLETOR_PASSWORD\",\"roles\":[\"jardim_coletor\"]}"
esapi PUT /_security/user/painel_publico "{\"password\":\"$PUBLICO_PASSWORD\",\"roles\":[\"jardim_publico\"],\"full_name\":\"Visitante\"}"
esapi PUT /_security/user/ula "{\"password\":\"$ULA_SENHA\",\"roles\":[\"jardim_admin\"],\"full_name\":\"Ula\"}"
esapi PUT /_security/user/marilia "{\"password\":\"$MARILIA_SENHA\",\"roles\":[\"jardim_equipe\"],\"full_name\":\"Marilia\"}"
echo "==> 4/8 coleta dos dados do jogo"
python3 coletar.py
cat > /etc/systemd/system/jardim-coleta.service <<U
[Unit]
Description=Coleta dos dados do jogo do Jardim para o Elasticsearch
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 $D/coletar.py
U
cat > /etc/systemd/system/jardim-coleta.timer <<U
[Unit]
Description=Coleta do Jardim a cada 5 minutos
[Timer]
OnBootSec=2min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
U
systemctl daemon-reload; systemctl enable --now jardim-coleta.timer >/dev/null 2>&1
echo "==> 5/8 subindo Kibana"
docker compose up -d kibana
for i in $(seq 1 100); do S=$(curl -s -u "elastic:$ELASTIC_PASSWORD" http://127.0.0.1:5601/api/status | grep -o '"level":"[a-z]*"' | head -1 || true); [[ $S == '"level":"available"' ]] && break; sleep 3; done
echo "    kibana: ${S:-sem resposta}"
kb() { curl -sS -u "elastic:$ELASTIC_PASSWORD" -H 'kbn-xsrf: true' -H 'Content-Type: application/json' -X "$1" "http://127.0.0.1:5601$2" "${@:3}"; }
echo "==> 6/8 espaco, papeis e painel"
kb POST /api/spaces/space -d '{"id":"jardim","name":"Jardim Botânico","description":"Painel do jogo do Jardim Botânico","color":"#f08a3c","initials":"JB","disabledFeatures":[]}' >/dev/null || true
kb PUT /api/security/role/jardim_publico -d '{"elasticsearch":{"indices":[{"names":["jardim-alunos","jardim-eventos"],"privileges":["read","view_index_metadata"]}]},"kibana":[{"base":[],"feature":{"dashboard":["read"]},"spaces":["jardim"]}]}' -o /dev/null -w '    papel publico: %{http_code}\n'
kb PUT /api/security/role/jardim_equipe -d '{"elasticsearch":{"indices":[{"names":["jardim-*"],"privileges":["read","view_index_metadata"]}]},"kibana":[{"base":["read"],"feature":{},"spaces":["jardim"]}]}' -o /dev/null -w '    papel equipe: %{http_code}\n'
kb PUT /api/security/role/jardim_admin -d '{"elasticsearch":{"indices":[{"names":["jardim-*"],"privileges":["read","view_index_metadata"]}]},"kibana":[{"base":["all"],"feature":{},"spaces":["jardim"]}]}' -o /dev/null -w '    papel admin: %{http_code}\n'
curl -sS -u "elastic:$ELASTIC_PASSWORD" -H 'kbn-xsrf: true' -X POST 'http://127.0.0.1:5601/s/jardim/api/saved_objects/_import?overwrite=true' -F file=@painel.ndjson > importacao.json || true
grep -o '"success":[a-z]*,"successCount":[0-9]*' importacao.json || { echo "    importacao:"; head -c 1500 importacao.json; echo; }
kb POST /s/jardim/api/kibana/settings -d '{"changes":{"defaultRoute":"/app/dashboards#/view/jardim-painel","theme:darkMode":false,"dateFormat:tz":"America/Recife"}}' -o /dev/null -w '    rota inicial: %{http_code}\n'
kb POST /api/kibana/settings -d '{"changes":{"defaultRoute":"/s/jardim/app/dashboards#/view/jardim-painel"}}' -o /dev/null -w '    rota padrao: %{http_code}\n'
echo "==> 7/8 HTTPS no Caddy ($HOST)"
NET=$( { docker inspect $CADDYC --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' | tr ' ' '\n' | grep -m1 -E '^web$' || docker inspect $CADDYC --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' | awk '{print $1}'; } || true)
docker network connect "$NET" jardim-kibana 2>/dev/null || true
cp -a "$CADDYF" "$D/Caddyfile.bak.$(date +%Y%m%d%H%M%S)"
ORIG=$(cat "$CADDYF")
NOVO=$(printf '%s\n' "$ORIG" | awk '/^# jardim-painel inicio/{s=1} !s{print} /^# jardim-painel fim/{s=0}')
mkdir -p /opt/servidorula/sites/jardim-painel && chmod 755 /opt/servidorula/sites/jardim-painel && install -m 644 "$D/painel-index.html" /opt/servidorula/sites/jardim-painel/index.html
{ printf '%s\n\n' "$NOVO"; cat <<'BLOCO'
# jardim-painel inicio
painel.jardimbotanicopernambuco.com {
	encode gzip
	handle / {
		root * /srv/jardim-painel
		rewrite * /index.html
		file_server
	}
	handle {
		reverse_proxy jardim-kibana:5601
	}
}
# jardim-painel fim
BLOCO
} > "$CADDYF"
if docker exec $CADDYC caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile >/dev/null 2>&1; then
  docker exec $CADDYC caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile && echo "    caddy recarregado (rede $NET)"
else
  printf '%s\n' "$ORIG" > "$CADDYF"; echo "    Caddyfile invalido, restaurado"; docker exec $CADDYC caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile 2>&1 | tail -5; exit 1
fi
echo "==> 8/8 teste"
for i in $(seq 1 20); do C=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve "$HOST:443:127.0.0.1" "https://$HOST/api/status" || true); [[ $C =~ ^(200|401)$ ]] && break; sleep 3; done
echo "    https://$HOST -> HTTP $C"
P=$(curl -s -m 15 --resolve "$HOST:443:127.0.0.1" -c /tmp/jk.txt -L "https://$HOST/s/jardim/app/dashboards" -o /dev/null -w '%{http_code}' || true)
echo "    acesso publico ao painel: HTTP $P"
[[ $C =~ ^(200|401)$ ]] && echo "PAINELOK=https://$HOST"
