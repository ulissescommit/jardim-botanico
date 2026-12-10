$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
Write-Host '=== Verificando https://jardim.olimposec.com ===' -ForegroundColor Green
$cmd = 'systemctl reload caddy; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do C=$(curl -s -o /dev/null -w %{http_code} -m 10 https://jardim.olimposec.com/); echo tentativa $i: HTTP $C; [ $C = 200 ] && break; sleep 5; done; echo --- certificado; echo | openssl s_client -connect 127.0.0.1:443 -servername jardim.olimposec.com 2>/dev/null | openssl x509 -noout -issuer -subject -enddate; echo --- log do caddy; journalctl -u caddy --since -10min --no-pager | grep -i jardim.olimposec | tail -8 | cut -c1-220'
& ssh @opts root@161.97.112.52 $cmd
$r = Test-NetConnection jardim.olimposec.com -Port 443 -WarningAction SilentlyContinue
Write-Host ("`nDo seu PC, porta 443 de jardim.olimposec.com: {0}" -f $(if ($r.TcpTestSucceeded) { 'ABERTA' } else { 'sem resposta' }))
Start-Process 'https://jardim.olimposec.com'
Read-Host 'Enter para fechar'
