# Aplica as atualizacoes de seguranca no servidor contabo1 (AlmaLinux) e diz se precisa reiniciar. NAO reinicia sozinho.
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$log = Join-Path $PSScriptRoot 'seguranca-servidor.txt'
Write-Host '=== Atualizacoes de seguranca do servidor ===' -ForegroundColor Green
$cmd = @'
set -o pipefail
echo "== antes"; dnf -q updateinfo summary --security 2>/dev/null || true
dnf -y upgrade --security --refresh 2>&1 | tail -n 40
echo "== depois"; dnf -q updateinfo list --security 2>/dev/null | wc -l | xargs echo "pendentes de seguranca:"
command -v needs-restarting >/dev/null || dnf -y -q install dnf-utils >/dev/null 2>&1
needs-restarting -r >/dev/null 2>&1 && echo "REINICIO=nao" || echo "REINICIO=sim (kernel/glibc/systemd atualizados)"
needs-restarting -s 2>/dev/null | head -n 30 | sed 's/^/servico a reiniciar: /'
for s in caddy jardim-api jardim-api-teste; do systemctl is-active --quiet $s && echo "$s: ativo" || echo "$s: PARADO"; done
'@
& ssh @opts $alvo $cmd 2>&1 | Tee-Object -FilePath $log
Write-Host "`nRelatorio salvo em seguranca-servidor.txt" -ForegroundColor Green
Read-Host 'Enter para fechar'
