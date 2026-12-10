#!/usr/bin/env bash
# Instala o jogo "Jardim Botânico do Recife" num VPS com nginx e acesso por senha (HTTP Basic Auth).
# Uso (como root, na pasta onde está o index.html):
#   sudo bash instalar.sh DOMINIO_OU_IP usuario [porta]   (porta padrão 80)
# A senha é pedida pelo htpasswd no próprio terminal e nunca fica gravada em texto puro.
set -euo pipefail

DOMINIO="${1:-}"
USUARIO="${2:-visitante}"
PORTA="${3:-80}"
PASTA=/var/www/jardim-botanico
SENHAS=/etc/nginx/jardim-botanico.htpasswd
CONF=/etc/nginx/conf.d/jardim-botanico.conf

if [[ $EUID -ne 0 ]]; then echo "Rode como root (sudo)."; exit 1; fi
if [[ -z "$DOMINIO" ]]; then DOMINIO=_; fi
if false; then echo "Informe o domínio. Ex.: sudo bash instalar.sh jardim.olimposec.com ulisses"; exit 1; fi
if [[ ! -f index.html ]]; then echo "Não achei o index.html nesta pasta."; exit 1; fi

echo "==> Instalando nginx e htpasswd (se faltar)"
if command -v apt-get >/dev/null; then
  DEBIAN_FRONTEND=noninteractive apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get install -y nginx apache2-utils openssl
elif command -v dnf >/dev/null; then
  dnf install -y nginx httpd-tools openssl
else
  echo "Gerenciador de pacotes não suportado. Instale nginx e htpasswd à mão."; exit 1
fi

echo "==> Copiando o jogo para $PASTA"
mkdir -p "$PASTA"
install -m 0644 index.html "$PASTA/index.html"
[[ -d fotos ]] && { mkdir -p "$PASTA/fotos"; cp -r fotos/. "$PASTA/fotos/"; }
[[ -d base-imagens ]] && { mkdir -p "$PASTA/base-imagens"; cp -r base-imagens/. "$PASTA/base-imagens/"; }
find "$PASTA" -type d -exec chmod 0755 {} + ; find "$PASTA" -type f -exec chmod 0644 {} +
command -v restorecon >/dev/null && restorecon -R "$PASTA" || true

echo "==> Criando o usuário '$USUARIO' (digite a senha duas vezes)"
C=; [[ -f "$SENHAS" ]] || C=-c
if [[ -n "${SENHA_JOGO:-}" ]]; then printf '%s\n' "$SENHA_JOGO" | htpasswd -B -i $C "$SENHAS" "$USUARIO"; else htpasswd -B $C "$SENHAS" "$USUARIO"; fi
if getent group www-data >/dev/null; then GRUPO_NGINX=www-data; else GRUPO_NGINX=nginx; fi
chown root:"$GRUPO_NGINX" "$SENHAS" && chmod 0640 "$SENHAS"

echo "==> Configurando o nginx em $CONF"
cat > "$CONF" <<EOF
server {
    listen $PORTA;
    listen [::]:$PORTA;
    server_name $DOMINIO;

    root $PASTA;
    index index.html;

    auth_basic "Jardim Botanico - acesso restrito";
    auth_basic_user_file $SENHAS;

    add_header X-Content-Type-Options nosniff always;
    add_header Referrer-Policy strict-origin-when-cross-origin always;
    add_header X-Robots-Tag "noindex, nofollow" always;

    location / { try_files \$uri \$uri/ =404; }
}
EOF

echo "==> Ajustando SELinux e porta"
if command -v dnf >/dev/null; then dnf install -y policycoreutils-python-utils >/dev/null 2>&1 || true; fi
if command -v getenforce >/dev/null && [[ "$(getenforce)" != Disabled ]] && command -v semanage >/dev/null; then
  for P in "$PORTA" 8099; do
    [[ "$P" == 80 ]] && continue
    semanage port -a -t http_port_t -p tcp "$P" 2>/dev/null || semanage port -m -t http_port_t -p tcp "$P" 2>/dev/null || true
    echo "    SELinux: porta $P liberada para o nginx"
  done
fi
# Se a porta 80 já é de outro programa, desliga o site padrão do nginx (o jogo usa só a $PORTA)
if [[ "$PORTA" != 80 ]] && ss -ltnp 2>/dev/null | grep -E '[:.]80[[:space:]]' | grep -vq nginx; then
  echo "    porta 80 ocupada por outro programa: desligando o site padrão do nginx"
  sed -i -E 's/^([[:space:]]*)listen[[:space:]]+80([[:space:]]+default_server)?;/\1listen 127.0.0.1:8099;/; s/^([[:space:]]*)listen[[:space:]]+\[::\]:80([[:space:]]+default_server)?;/\1# listen [::]:80;/' /etc/nginx/nginx.conf
  rm -f /etc/nginx/sites-enabled/default
fi
if ss -ltnp 2>/dev/null | grep -E "[:.]$PORTA[[:space:]]" | grep -vq nginx; then echo "A porta $PORTA já está em uso por outro programa:"; ss -ltnp | grep -E "[:.]$PORTA[[:space:]]"; exit 1; fi

nginx -t
systemctl enable nginx >/dev/null 2>&1 || true
if ! systemctl restart nginx; then
  echo "---- nginx não ligou. Últimas linhas do log:"; journalctl -u nginx --no-pager -n 25; exit 1
fi

if command -v semanage >/dev/null && [[ "$PORTA" != 80 ]]; then semanage port -a -t http_port_t -p tcp "$PORTA" 2>/dev/null || semanage port -m -t http_port_t -p tcp "$PORTA" || true; fi
if command -v firewall-cmd >/dev/null && firewall-cmd --state >/dev/null 2>&1; then
  firewall-cmd --permanent --add-port="$PORTA"/tcp && firewall-cmd --reload && echo "    firewall: porta $PORTA aberta"
elif command -v ufw >/dev/null && ufw status | grep -q active; then
  ufw allow "$PORTA"/tcp
fi

echo
echo "Pronto: http://$DOMINIO:$PORTA (vai pedir usuário e senha)."
echo "Para HTTPS com Let's Encrypt:  certbot --nginx -d $DOMINIO"
echo "Para mais usuários:            htpasswd -B $SENHAS outro_usuario"
echo "Para remover um usuário:       htpasswd -D $SENHAS usuario"
