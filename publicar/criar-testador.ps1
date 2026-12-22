# Publica a versao nova em /teste e /homologacao e cria o testador (lara -> https://lara.jardimbotanicopernambuco.com/homologacao).
param([string]$Nome = 'lara')
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$pacote = Join-Path $PSScriptRoot 'pacote-gerencia'
Write-Host "=== Teste + homologacao de $Nome ===" -ForegroundColor Green
& ssh @opts $alvo 'rm -rf ~/pacote-gerencia'
& scp @opts -r $pacote "${alvo}:pacote-gerencia"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$saida = & ssh @opts $alvo "DESTINO=homologacao TESTADOR=$Nome bash ~/pacote-gerencia/instalar-gerencia.sh" 2>&1 | ForEach-Object { "$_" }
$link = $null; $tok = $null
foreach ($l in $saida) { $t = $l.Trim(); if ($t -match '^LINKTESTE=(.+)$') { $link = $Matches[1] } elseif ($t -match '^TOKENCOMENT=(.+)$') { $tok = $Matches[1] } else { Write-Host $l } }
if ($tok) { [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'token-comentarios.txt'), $tok) }
if (-not $link) { Write-Host "`nAlgo falhou. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
[IO.File]::WriteAllText((Join-Path $PSScriptRoot "link-$Nome.txt"), $link)
Write-Host "`nLink de teste: $link" -ForegroundColor Yellow
Start-Process $link
Start-Sleep 4
