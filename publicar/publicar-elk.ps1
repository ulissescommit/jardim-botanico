# Instala/atualiza o painel do Jardim (Elasticsearch + Kibana) no RockUla e publica em https://painel.jardimbotanicopernambuco.com
$o2 = @('-i', (Join-Path $env:USERPROFILE '.ssh\contabo_rockula'), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=30')
$c2 = 'root@169.58.5.121'
$pasta = Join-Path $PSScriptRoot 'painel\rockula'
$out = Join-Path $PSScriptRoot 'resultado-elk.txt'
Write-Host '=== Painel do Jardim no RockUla (pode levar uns 10 minutos na primeira vez) ===' -ForegroundColor Green
$arqs = @('docker-compose.yml', 'kibana.yml', 'instalar-elk.sh', 'coletar.py', 'painel.ndjson', 'painel-index.html') | ForEach-Object { Join-Path $pasta $_ }
& scp @o2 $arqs "${c2}:/root/jardim-elk/"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
& ssh @o2 $c2 'bash /root/jardim-elk/instalar-elk.sh' 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $out
if (Select-String -Path $out -Pattern '^PAINELOK=' -Quiet) {
  Write-Host "`nPronto! Painel publico em https://painel.jardimbotanicopernambuco.com" -ForegroundColor Green
  Start-Process 'https://painel.jardimbotanicopernambuco.com'
} else { Write-Host "`nAlgo falhou. Confira acima (salvo em resultado-elk.txt)." -ForegroundColor Red }
Start-Sleep 5
