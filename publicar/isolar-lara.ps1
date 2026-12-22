# Isola o ambiente da Lara: clona os dados da producao para uma API separada (porta 8096), publica teste/homologacao
# (sem tocar na producao) e cria o usuario "agente" (so no ambiente da Lara) para ler os pedidos de alteracao.
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$pacote = Join-Path $PSScriptRoot 'pacote-gerencia'
Write-Host '=== Isolando o ambiente da Lara (clone dos dados) ===' -ForegroundColor Green
& ssh @opts $alvo 'rm -rf ~/pacote-gerencia'
& scp @opts -r $pacote "${alvo}:pacote-gerencia"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$saida = & ssh @opts $alvo 'DESTINO=homologacao CLONE=1 NOVO_AGENTE=1 TESTADOR=lara bash ~/pacote-gerencia/instalar-gerencia.sh' 2>&1 | ForEach-Object { "$_" }
$senha = $null
foreach ($l in $saida) { $t = $l.Trim()
  if ($t -match '^SENHAAGENTE=(.+)$') { $senha = $Matches[1] }
  elseif ($t -match '^TOKENCOMENT=(.+)$') { [IO.File]::WriteAllText((Join-Path $PSScriptRoot 'token-comentarios.txt'), $Matches[1]) }
  else { Write-Host $l } }
if (-not $senha) { Write-Host "`nAlgo falhou. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
$arq = Join-Path $PSScriptRoot 'senha-agente.txt'
"Gerencia do ambiente da Lara (agente)`r`nEndereco: https://lara.jardimbotanicopernambuco.com/gerencia/`r`nUsuario: agente`r`nSenha: $senha" | Set-Content -Encoding UTF8 $arq
Write-Host "`nUsuario do agente: agente  (senha salva em $arq)" -ForegroundColor Yellow
Read-Host 'Enter para fechar'
