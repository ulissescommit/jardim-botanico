#!/usr/bin/env bash
# Instala/atualiza a API de escolas e ranking + gerencia do Jardim Botanico (roda como root no servidor).
set -euo pipefail
cd "$(dirname "$0")"
APP=/opt/jardim-api; DADOS=/var/lib/jardim-api; WWW=/var/www/jardim-botanico; PORTA=8095
command -v python3 >/dev/null || dnf -y install python3
id jardimapi >/dev/null 2>&1 || useradd --system --home-dir "$DADOS" --shell /sbin/nologin jardimapi
mkdir -p "$APP" "$DADOS"
install -m 0644 servidor.py "$APP/servidor.py"
chown -R jardimapi:jardimapi "$DADOS"; chmod 700 "$DADOS"
if [[ ! -s $DADOS/senha-admin.txt ]]; then
  openssl rand -base64 18 | tr -d '/+=' | cut -c1-16 > "$DADOS/senha-admin.txt"
  chown jardimapi:jardimapi "$DADOS/senha-admin.txt"; chmod 600 "$DADOS/senha-admin.txt"
fi
if [[ ! -s $DADOS/token-comentarios.txt ]]; then
  openssl rand -hex 32 > "$DADOS/token-comentarios.txt"; chown jardimapi:jardimapi "$DADOS/token-comentarios.txt"; chmod 600 "$DADOS/token-comentarios.txt"
fi
if [[ ! -s $DADOS/token-elk.txt ]]; then
  openssl rand -hex 32 > "$DADOS/token-elk.txt"
  chown jardimapi:jardimapi "$DADOS/token-elk.txt"; chmod 600 "$DADOS/token-elk.txt"
fi
cat > /etc/systemd/system/jardim-api.service <<UNIT
[Unit]
Description=API do Jardim Botanico (escolas, alunos, ranking)
After=network.target

[Service]
User=jardimapi
Group=jardimapi
Environment=JARDIM_DB=$DADOS/jardim.db
Environment=JARDIM_SENHA_FILE=$DADOS/senha-admin.txt
Environment=JARDIM_PORTA=$PORTA
Environment=JARDIM_USUARIOS=$DADOS/usuarios.txt
Environment=JARDIM_TOKEN_ELK=$DADOS/token-elk.txt
Environment=JARDIM_TOKEN_COMENT=$DADOS/token-comentarios.txt
ExecStart=/usr/bin/python3 $APP/servidor.py
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=$DADOS

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable jardim-api >/dev/null 2>&1
systemctl restart jardim-api
for i in $(seq 1 15); do curl -fs "http://127.0.0.1:$PORTA/api/saude" >/dev/null && break; sleep 1; done
curl -fs "http://127.0.0.1:$PORTA/api/saude" >/dev/null || { echo "A API nao subiu:"; journalctl -u jardim-api -n 30 --no-pager; exit 1; }
echo "==> API no ar em 127.0.0.1:$PORTA"
# SELinux: deixa o Caddy falar com a API local
if command -v getenforce >/dev/null && [[ $(getenforce) != Disabled ]]; then
  CTX=$(ps -eZ | awk '/caddy/{print $1; exit}')
  echo "==> contexto do Caddy: ${CTX:-?}"
  if [[ $CTX == *httpd_t* ]]; then
    semanage port -a -t http_port_t -p tcp $PORTA 2>/dev/null || semanage port -m -t http_port_t -p tcp $PORTA
    setsebool -P httpd_can_network_relay 1
    echo "==> SELinux: porta $PORTA liberada para o Caddy"
  fi
fi
# paginas: DESTINO=teste (so /teste), DESTINO=homologacao (/teste e /homologacao), sem DESTINO (todos + site oficial)
copia() { local D=$1; mkdir -p "$D/gerencia" "$D/ranking"; install -m 0644 site/index.html "$D/index.html"; install -m 0644 site/gerencia/index.html "$D/gerencia/index.html"; install -m 0644 site/ranking/index.html "$D/ranking/index.html"; [[ -d $WWW/fotos && $D != $WWW ]] && cp -a "$WWW/fotos" "$D/" ; true; }
copia /var/www/jardim-teste; echo "    teste atualizado"
if [[ ${DESTINO:-} != teste ]]; then copia /var/www/jardim-homologacao; echo "    homologacao atualizada"; fi
if [[ -z ${DESTINO:-} ]]; then
install -m 0644 site/index.html "$WWW/index.html"
mkdir -p "$WWW/gerencia" "$WWW/ranking"
install -m 0644 site/gerencia/index.html "$WWW/gerencia/index.html"
install -m 0644 site/ranking/index.html "$WWW/ranking/index.html"
fi
command -v restorecon >/dev/null && restorecon -R "$WWW" || true
echo "==> paginas copiadas"
bash ./caddy-jardim.sh
for H in jardimbotanicopernambuco.com jardim.olimposec.com; do
  C=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve "$H:443:127.0.0.1" "https://$H/api/saude" || true)
  G=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve "$H:443:127.0.0.1" "https://$H/gerencia/" || true)
  echo "    $H: api $C, gerencia $G"
done
[[ $C == 200 && $G == 200 ]] && echo "GERENCIAOK=1"
if [[ -n ${SIMULAR:-} ]]; then
  runuser -u jardimapi -- env JARDIM_USUARIOS=$DADOS/usuarios.txt JARDIM_DB=$DADOS/jardim.db JARDIM_SENHA_FILE=$DADOS/senha-admin.txt python3 $APP/servidor.py "$SIMULAR"
fi
if [[ -n ${ELK:-} ]]; then echo "TOKENELK=$(cat $DADOS/token-elk.txt)"; fi
if [[ -n ${TESTADOR:-} ]]; then
  runuser -u jardimapi -- env JARDIM_USUARIOS=$DADOS/usuarios.txt JARDIM_DB=$DADOS/jardim.db JARDIM_SENHA_FILE=$DADOS/senha-admin.txt python3 $APP/servidor.py --novo-testador "$TESTADOR"
  echo "TOKENCOMENT=$(cat $DADOS/token-comentarios.txt)"
  C=$(curl -s -o /dev/null -w '%{http_code}' -m 10 --resolve "lara.jardimbotanicopernambuco.com:443:127.0.0.1" https://lara.jardimbotanicopernambuco.com/api/testador || true); echo "    testador na api: HTTP $C"
fi
if [[ -n ${NOVO_USUARIO:-} ]]; then
  runuser -u jardimapi -- env JARDIM_USUARIOS=$DADOS/usuarios.txt JARDIM_DB=$DADOS/jardim.db JARDIM_SENHA_FILE=$DADOS/senha-admin.txt python3 $APP/servidor.py --novo-usuario "$NOVO_USUARIO" ${NOVO_PAPEL:-equipe}
  echo "==> usuario $NOVO_USUARIO criado (senha nova de 40 caracteres)"
fi
