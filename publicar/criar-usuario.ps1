# Cria (ou troca a senha de) um usuario da gerencia do Jardim, com senha de 40 caracteres gerada no servidor.
param([string]$Nome = 'marilia', [string]$Papel = 'equipe')
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$url = 'https://jardimbotanicopernambuco.com/gerencia/'
$pacote = Join-Path $PSScriptRoot 'pacote-gerencia'
Write-Host "=== Criando o usuario $Nome na gerencia do Jardim ===" -ForegroundColor Green
& ssh @opts $alvo 'rm -rf ~/pacote-gerencia'
& scp @opts -r $pacote "${alvo}:pacote-gerencia"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$saida = & ssh @opts $alvo $(if ($Papel -eq 'testador') { "DESTINO=homologacao TESTADOR=$Nome NOVO_USUARIO=$Nome NOVO_PAPEL=$Papel bash ~/pacote-gerencia/instalar-gerencia.sh" } else { "DESTINO=homologacao NOVO_USUARIO=$Nome NOVO_PAPEL=$Papel bash ~/pacote-gerencia/instalar-gerencia.sh" }) 2>&1 | ForEach-Object { "$_" }
$senha = $null
$link = $null
foreach ($l in $saida) { $t = $l.Trim(); if ($t -match '^SENHAUSUARIO=(.+)$') { $senha = $Matches[1] } elseif ($t -match '^TOKENCOMENT=(.+)$') { [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'token-comentarios.txt'), $Matches[1]) } elseif ($t -match '^LINKTESTE=(.+)$') { $link = $Matches[1]; Write-Host "Link do jogo: $link" -ForegroundColor Yellow } else { Write-Host $l } }
if (-not $senha) { Write-Host "`nNao consegui criar o usuario. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
$arq = Join-Path $PSScriptRoot "senha-$Nome.txt"
"Gerencia do Jardim Botanico`r`nEndereco: $url`r`nUsuario: $Nome`r`nSenha: $senha" | Set-Content -Encoding UTF8 $arq
Write-Host "`nUsuario: $Nome" -ForegroundColor Yellow
Write-Host "Senha:   $senha" -ForegroundColor Yellow
Write-Host "Salvo em $arq" -ForegroundColor Green
Read-Host 'Enter para fechar'
