$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
Write-Host '=== 1. Do seu PC: portas 22, 80 e 8088 do contabo1 ===' -ForegroundColor Cyan
foreach ($p in 22, 80, 8088) { $r = Test-NetConnection 161.97.112.52 -Port $p -WarningAction SilentlyContinue; Write-Host ("porta {0}: {1}" -f $p, $(if ($r.TcpTestSucceeded) { 'ABERTA' } else { 'sem resposta' })) }
Write-Host "`n=== 2. Dentro do servidor ===" -ForegroundColor Cyan
$cmd = 'echo --- escuta; ss -ltnp | grep -E '':(80|8088) ''; echo --- curl local; curl -s -o /dev/null -w ''%{http_code}\n'' -m 5 http://127.0.0.1:8088/; echo --- firewalld; systemctl is-active firewalld; firewall-cmd --get-active-zones; firewall-cmd --list-all; echo --- docker; docker ps --format ''{{.Names}} {{.Ports}}'' 2>/dev/null | head; echo --- nft; nft list ruleset 2>/dev/null | grep -n -i -E ''drop|reject|8088|policy'' | head -40; echo --- iptables; iptables -S 2>/dev/null | head -30'
& ssh @opts root@161.97.112.52 $cmd
Read-Host "`nEnter para fechar"
