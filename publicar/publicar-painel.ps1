# 1) Atualiza o jogo/API no contabo1 e pega o token de exportacao.
# 2) Manda o pedido + credenciais para o RockUla e poe o Claude de la para montar o painel no Elastic.
$o1 = @('-i', (Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$o2 = @('-i', (Join-Path $env:USERPROFILE '.ssh\contabo_rockula'), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$c1 = 'root@161.97.112.52'; $c2 = 'root@169.58.5.121'
$aqui = $PSScriptRoot
Write-Host '=== 1/3 Atualizando o jogo e a API no contabo1 ===' -ForegroundColor Green
& ssh @o1 $c1 'rm -rf ~/pacote-gerencia'
& scp @o1 -r (Join-Path $aqui 'pacote-gerencia') "${c1}:pacote-gerencia"
$saida = & ssh @o1 $c1 'ELK=1 bash ~/pacote-gerencia/instalar-gerencia.sh' 2>&1 | ForEach-Object { "$_" }
$token = $null
foreach ($l in $saida) { $t = $l.Trim(); if ($t -match '^TOKENELK=(.+)$') { $token = $Matches[1] } else { Write-Host $l } }
if (-not $token) { Write-Host 'Nao veio o token de exportacao. Confira acima.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
function Senha($n) { $l = Get-Content (Join-Path $aqui "senha-$n.txt") | Where-Object { $_ -match '^Senha: ' }; return ($l -replace '^Senha: ', '').Trim() }
$su = Senha 'ula'; $sm = Senha 'marilia'
if (-not $su -or -not $sm) { Write-Host 'Faltam senha-ula.txt ou senha-marilia.txt.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
Write-Host '=== 2/3 Enviando o pedido para o RockUla ===' -ForegroundColor Green
$tmp = Join-Path $env:TEMP 'credenciais.env'
[IO.File]::WriteAllText($tmp, "EXPORT_TOKEN=$token`nULA_SENHA=$su`nMARILIA_SENHA=$sm`n")
& ssh @o2 $c2 'mkdir -p /root/jardim-elk && chmod 700 /root/jardim-elk'
& scp @o2 $tmp (Join-Path $aqui 'painel\PEDIDO.md') (Join-Path $aqui 'painel\iniciar.sh') (Join-Path $aqui 'painel\acompanhar.py') "${c2}:/root/jardim-elk/"
$ok = $LASTEXITCODE -eq 0
Remove-Item $tmp -Force
if (-not $ok) { Write-Host 'Falhou o envio para o RockUla.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
Write-Host '=== 3/3 Chamando o Claude do RockUla ===' -ForegroundColor Green
& ssh @o2 $c2 'bash /root/jardim-elk/iniciar.sh'
Write-Host "`nO Claude do RockUla esta montando o painel (leva uns 15 a 30 minutos)." -ForegroundColor Yellow
Write-Host 'Para acompanhar: ver-painel.bat' -ForegroundColor Yellow
Read-Host 'Enter para fechar'
