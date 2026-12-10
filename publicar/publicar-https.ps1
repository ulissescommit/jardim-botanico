# Publica o jogo com HTTPS via Caddy no contabo1 (sem senha de SSH, usa a chave).
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$url = 'https://jardim.161-97-112-52.sslip.io'
Write-Host "=== Publicando o Jardim Botanico com HTTPS em $url ===" -ForegroundColor Green
& scp @opts (Join-Path $PSScriptRoot 'caddy-jardim.sh') "${alvo}:caddy-jardim.sh"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$saida = & ssh @opts $alvo 'bash ~/caddy-jardim.sh' 2>&1 | ForEach-Object { "$_" }
$senha = $null
foreach ($l in $saida) { if ($l.Trim() -match '^SITEOK=1') { $senha = 'ok' } else { Write-Host $l } }
if (-not $senha) { Write-Host "`nDeu erro. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
Write-Host "`nPronto! Jogo no ar, aberto e com HTTPS, em $url" -ForegroundColor Green
Start-Process $url
Read-Host 'Enter para fechar'
