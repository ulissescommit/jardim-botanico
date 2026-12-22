@echo off
title Chave do Assistente - Jardim Botanico
cd /d "%~dp0"
if not exist chave-anthropic.txt type nul > chave-anthropic.txt
echo.
echo  Arquivo criado: %~dp0chave-anthropic.txt
echo.
echo  1. Vou abrir a pagina de chaves da Anthropic: clique em "Create Key" e copie a chave (sk-ant-...).
echo  2. Cole a chave no Bloco de Notas que vai abrir, salve (Ctrl+S) e feche.
echo.
start "" "https://console.anthropic.com/settings/keys"
start /wait notepad chave-anthropic.txt
for %%A in (chave-anthropic.txt) do set TAM=%%~zA
findstr /b "sk-ant-" chave-anthropic.txt >nul && (echo  OK: chave salva ^(%TAM% bytes^). Publicando no ambiente da Lara... & call atualizar-lara.bat) || (echo  O arquivo ainda nao tem uma chave sk-ant-... - rode este .bat de novo quando tiver a chave. & pause)
