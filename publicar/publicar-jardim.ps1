# Publica o jogo Jardim Botanico no VPS contabo1 usando a chave SSH (sem senha).
$zip = Join-Path $PSScriptRoot 'jardim-botanico-servidor.zip'
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'; $porta = '8088'; $usuario = 'ulisses'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'StrictHostKeyChecking=accept-new')
Write-Host '=== Jardim Botanico do Recife: publicando no contabo1 (161.97.112.52) ===' -ForegroundColor Green
if (-not (Test-Path $chave)) { Write-Host "Chave nao encontrada: $chave" -ForegroundColor Red; Read-Host 'Enter para sair'; exit 1 }

Write-Host "`n1/2 Enviando o pacote..." -ForegroundColor Cyan
& scp @opts $zip "${alvo}:jardim-botanico-servidor.zip"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio (scp). Confira a mensagem acima.' -ForegroundColor Red; Read-Host 'Enter para sair'; exit 1 }

Write-Host "`n2/2 Instalando no servidor (1 a 3 minutos)..." -ForegroundColor Cyan
$cmd = 'P=$(openssl rand -base64 24 | tr -dc A-Za-z0-9 | cut -c1-16); cd ~ && (command -v unzip >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y unzip || dnf install -y unzip) && rm -rf deploy && unzip -oq jardim-botanico-servidor.zip && cd deploy && SENHA_JOGO=$P bash instalar.sh _ USUARIO PORTA && echo SENHAJOGO=$P'
$cmd = $cmd.Replace('USUARIO', $usuario).Replace('PORTA', $porta)
$senha = $null
$saida = & ssh @opts $alvo $cmd 2>&1 | ForEach-Object { "$_" }
foreach ($l in $saida) { $t = $l.Trim(); if ($t -match '^SENHAJOGO=(\S+)') { $senha = $Matches[1] } else { Write-Host $l } }
if (-not $senha) { Write-Host "`nA instalacao deu erro. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para sair'; exit 1 }

$arq = Join-Path $PSScriptRoot 'senha-do-jogo.txt'
"Jogo: http://161.97.112.52:$porta`r`nUsuario: $usuario`r`nSenha: $senha" | Set-Content -Path $arq -Encoding UTF8
Write-Host "`nPronto! Jogo no ar em http://161.97.112.52:$porta" -ForegroundColor Green
Write-Host "Usuario e senha foram salvos em: $arq" -ForegroundColor Green
Start-Process notepad.exe $arq
Start-Process "http://161.97.112.52:$porta"
Read-Host 'Enter para fechar'
