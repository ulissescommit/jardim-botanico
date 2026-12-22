# Atualiza o ambiente da Lara (teste + homologacao) SEM tocar na producao e SEM refazer o clone dos dados.
# Se existirem na pasta: nova-senha-lara.txt (uma linha com a senha) e chave-anthropic.txt (chave da API), envia e o servidor apaga depois.
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$aqui = $PSScriptRoot
Write-Host '=== Atualizando o ambiente da Lara ===' -ForegroundColor Green
& ssh @opts $alvo 'rm -rf ~/pacote-gerencia'
& scp @opts -r (Join-Path $aqui 'pacote-gerencia') "${alvo}:pacote-gerencia"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$ns = Join-Path $aqui 'nova-senha-lara.txt'
if (Test-Path $ns) { & scp @opts $ns "${alvo}:pacote-gerencia/senha-lara.tmp"; Remove-Item $ns -Force; Write-Host 'Senha nova da lara enviada.' }
$ss = Join-Path $aqui 'senha-site-lara.txt'
if (Test-Path $ss) { & scp @opts $ss "${alvo}:pacote-gerencia/senha-site-lara.tmp"; Remove-Item $ss -Force; Write-Host 'Senha de entrada do site da Lara enviada.' }
$ck = Join-Path $aqui 'chave-anthropic.txt'
if (Test-Path $ck) { & scp @opts $ck "${alvo}:pacote-gerencia/chave-anthropic.txt"; Write-Host 'Chave do assistente enviada (pode apagar chave-anthropic.txt daqui se quiser).' }
& ssh @opts $alvo 'DESTINO=homologacao bash ~/pacote-gerencia/instalar-gerencia.sh' 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch '^TOKEN|^SENHA' }
Write-Host "`nPronto. Ambiente da Lara: https://lara.jardimbotanicopernambuco.com" -ForegroundColor Green
Read-Host 'Enter para fechar'
