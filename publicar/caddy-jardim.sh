#!/usr/bin/env bash
# Publica o jogo Jardim Botanico via Caddy (HTTPS automatico), aberto; /api vai para a API local (porta 8095).
set -euo pipefail
SITE=jardim.161-97-112-52.sslip.io
CF=/etc/caddy/Caddyfile
PASTA=/var/www/jardim-botanico
USUARIO=ulisses
[[ -f $PASTA/index.html ]] || { echo "Jogo nao encontrado em $PASTA"; exit 1; }
mkdir -p /var/www/jardim-teste /var/www/jardim-homologacao
command -v caddy >/dev/null || { echo "caddy nao encontrado"; exit 1; }
BK=$CF.bak.jardim.$(date +%Y%m%d%H%M%S)
cp -a "$CF" "$BK"; echo "==> backup do Caddyfile: $BK"
# remove bloco antigo do jardim (entre marcadores) e acrescenta o novo
awk '/^# jardim-botanico inicio/{skip=1} !skip{print} /^# jardim-botanico fim/{skip=0}' "$BK" > "$CF.novo"
LARAAUTH=""
if [[ -s /etc/caddy/lara-site.hash ]]; then
  LARAAUTH="	@protegido not path /api/*
	basicauth @protegido {
		lara $(tr -d '\r\n' < /etc/caddy/lara-site.hash)
	}"
fi
cat >> "$CF.novo" <<BLOCO

# jardim-botanico inicio
$SITE, jardim.olimposec.com, jardimbotanicopernambuco.com, www.jardimbotanicopernambuco.com {
	header {
		-Server
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options nosniff
	}
	encode gzip
	redir /opinioes /gerencia/#comentarios 302
	handle /api/* {
		reverse_proxy 127.0.0.1:8095
	}
	handle {
		root * $PASTA
		file_server
	}
}

# ambiente da Lara (API e dados clonados da producao, porta 8096): https://lara.jardimbotanicopernambuco.com/homologacao e /gerencia (sem cache, fora do Google)
lara.jardimbotanicopernambuco.com {
	header {
		-Server
		Cache-Control "no-store, max-age=0"
		X-Robots-Tag "noindex, nofollow"
		X-Content-Type-Options nosniff
	}
	encode gzip
$LARAAUTH
	handle /api/* {
		reverse_proxy 127.0.0.1:8096
	}
	redir /opinioes /gerencia/#assistente 302
	redir /homologacao /homologacao/ 302
	redir /gerencia /gerencia/ 302
	redir /ranking* /homologacao/ranking/ 302
	# so homologacao e gerencia (dados e API do clone); nada aponta para a producao
	handle_path /homologacao/* {
		root * /var/www/jardim-homologacao
		file_server
	}
	handle /gerencia/* {
		root * /var/www/jardim-homologacao
		file_server
	}
	handle {
		redir * /homologacao/ 302
	}
}
# jardim-botanico fim
BLOCO
if caddy validate --config "$CF.novo" --adapter caddyfile >/tmp/caddy-validate.log 2>&1; then
  cp "$CF.novo" "$CF"; rm -f "$CF.novo"
  chown -R root:root "$PASTA" /var/www/jardim-teste; chmod -R a+rX "$PASTA" /var/www/jardim-teste
  command -v restorecon >/dev/null && restorecon -R "$PASTA" /var/www/jardim-teste || true
  systemctl reload caddy && echo "==> Caddy recarregado"
else
  echo "Configuracao invalida, nada foi alterado:"; tail -20 /tmp/caddy-validate.log; rm -f "$CF.novo"; exit 1
fi
echo "==> testando https://$SITE (o certificado pode levar alguns segundos)"
for i in 1 2 3 4 5 6 7 8 9 10; do
  C=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve "$SITE:443:127.0.0.1" "https://$SITE/" || true)
  echo "    tentativa $i: HTTP $C"; [[ "$C" == 200 ]] && break; sleep 3
done
[[ "${C:-}" == 200 ]] && echo "SITEOK=1"
