# Instala a gerencia (escolas, alunos, ranking) do Jardim Botanico no contabo1 (usa a chave SSH, sem senha).
$chave = Join-Path $env:USERPROFILE '.ssh\servidulas_ed25519'
$alvo = 'root@161.97.112.52'
$opts = @('-i', $chave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$url = 'https://jardimbotanicopernambuco.com'
$pacote = Join-Path $PSScriptRoot 'pacote-gerencia'
Write-Host "=== Instalando a gerencia do Jardim em $url ===" -ForegroundColor Green
& ssh @opts $alvo 'rm -rf ~/pacote-gerencia'
& scp @opts -r $pacote "${alvo}:pacote-gerencia"
if ($LASTEXITCODE -ne 0) { Write-Host 'Falhou o envio.' -ForegroundColor Red; Read-Host 'Enter'; exit 1 }
$saida = & ssh @opts $alvo 'bash ~/pacote-gerencia/instalar-gerencia.sh' 2>&1 | ForEach-Object { "$_" }
$ok = $false; $senha = $null
foreach ($l in $saida) {
  $t = $l.Trim()
  if ($t -match '^GERENCIAOK=1') { $ok = $true }
  elseif ($t -match '^SENHAGERENCIA=(.+)$') { $senha = $Matches[1] }
  else { Write-Host $l }
}
if ($senha) {
  $arq = Join-Path $PSScriptRoot 'senha-gerencia.txt'
  "Gerencia: $url/gerencia/`r`nRanking: $url/ranking/`r`nSenha: $senha" | Set-Content -Encoding UTF8 $arq
  Write-Host "`nSenha da gerencia: $senha  (salva em $arq)" -ForegroundColor Yellow
}
if (-not $ok) { Write-Host "`nAlgo falhou. Confira a mensagem acima." -ForegroundColor Red; Read-Host 'Enter para fechar'; exit 1 }
Write-Host "`nPronto! Gerencia em $url/gerencia/ e ranking em $url/ranking/" -ForegroundColor Green
Start-Process "$url/gerencia/"
Read-Host 'Enter para fechar'
