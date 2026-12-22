# Baixa os comentarios dos testadores (ex.: Lara) e grava em opinioes.md, para o agente ler e implementar.
$tokArq = Join-Path $PSScriptRoot 'token-comentarios.txt'
if (-not (Test-Path $tokArq)) { Write-Host 'Falta token-comentarios.txt (sai na publicacao da homologacao).' -ForegroundColor Red; Start-Sleep 5; exit 1 }
$tok = (Get-Content $tokArq -Raw).Trim()
$lista = Invoke-RestMethod -Uri 'https://lara.jardimbotanicopernambuco.com/api/comentarios' -Headers @{ Authorization = "Bearer $tok" }
$md = @('# Opinioes dos testadores do Jardim Botanico', '', "Baixado em $(Get-Date -Format 'dd/MM/yyyy HH:mm')", '', '| # | Quando | Quem | Comentario | Aparelho | Lido |', '|---|---|---|---|---|---|')
foreach ($c in $lista) {
  $ctx = try { $c.contexto | ConvertFrom-Json } catch { $null }
  $ap = if ($ctx) { "$($ctx.tela) $(if ($ctx.toque) {'toque'} else {'mouse'})" } else { '' }
  $tx = ($c.texto -replace '\r?\n', ' ' -replace '\|', '/')
  $md += "| $($c.id) | $($c.ts) | $($c.testador) | $tx | $ap | $(if ($c.lido) {'sim'} else {'nao'}) |"
}
[IO.File]::WriteAllLines((Join-Path $PSScriptRoot 'opinioes.md'), $md)
Write-Host "$($lista.Count) comentario(s) gravado(s) em opinioes.md" -ForegroundColor Green
Start-Sleep 3
