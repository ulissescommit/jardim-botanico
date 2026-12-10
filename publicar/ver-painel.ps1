# Mostra o andamento do Claude do RockUla montando o painel do Elastic (salva em andamento-painel.txt).
$o2 = @('-i', (Join-Path $env:USERPROFILE '.ssh\contabo_rockula'), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
$out = Join-Path $PSScriptRoot 'andamento-painel.txt'
& ssh @o2 'root@169.58.5.121' 'python3 /root/jardim-elk/acompanhar.py' 2>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $out
Start-Sleep 4
