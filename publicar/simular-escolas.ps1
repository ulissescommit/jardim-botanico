# Cria (ou apaga) duas escolas simuladas na gerencia do Jardim, com visitas, alunos e pontos de exemplo.
param([string]$Acao = '--simular')
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$pacote = Join-Path $PSScriptRoot 'pacote-gerencia'
Write-Host "=== Escolas simuladas ($Acao) ===" -ForegroundColor Green
& ssh @opts $alvo 'rm -rf ~/pacote-gerencia'
& scp @opts -r $pacote "${alvo}:pacote-gerencia"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$saida = & ssh @opts $alvo "SIMULAR=$Acao bash ~/pacote-gerencia/instalar-gerencia.sh" 2>&1 | ForEach-Object { "$_" }
$ok = $false
foreach ($l in $saida) { $t = $l.Trim(); if ($t -match '^SENHAGERENCIA=') { continue }; if ($t -match '^SIMULACAO=') { $ok = $true; Write-Host $l -ForegroundColor Yellow } else { Write-Host $l } }
if (-not $ok) { Write-Host "`nAlgo falhou. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
Write-Host "`nPronto! Veja em https://jardimbotanicopernambuco.com/ranking/" -ForegroundColor Green
Read-Host 'Enter para fechar'
