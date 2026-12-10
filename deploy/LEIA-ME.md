# Jardim Botânico do Recife — publicar no VPS com senha

Arquivos deste pacote:

| Arquivo | Para que serve |
|---|---|
| `index.html` | O jogo completo (página única) |
| `fotos/` | Fotos reais (licença livre) que aparecem nas galerias de cada ponto |
| `instalar.sh` | Instala o nginx, copia o jogo, as fotos e a base (se estiver na pasta), cria usuário e senha e configura o site |

## Passo a passo

| Passo | Onde | Comando ou ação |
|---|---|---|
| 1. Criar o subdomínio | Painel da Cloudflare, aba DNS | Registro **A** `jardim` apontando para o IP do VPS da Contabo. Pode deixar a nuvem laranja (proxy) ligada |
| 1b. Base de imagens (opcional) | Seu computador | Extraia `base-imagens-jardim-botanico.zip` e coloque a pasta `base-imagens` dentro de `deploy` |
| 2. Enviar os arquivos | Seu computador (PowerShell ou MobaXterm) | `scp -r deploy root@IP_DO_VPS:/root/jardim` |
| 3. Instalar | No VPS, via SSH | `cd /root/jardim && sudo bash instalar.sh jardim.olimposec.com ulisses` |
| 4. Definir a senha | No VPS, mesmo terminal | O script pede a senha duas vezes. Ela fica guardada com bcrypt, nunca em texto puro |
| 5. HTTPS | No VPS | `certbot --nginx -d jardim.olimposec.com`. Se usar o proxy da Cloudflare, deixe o SSL/TLS em **Full (strict)** |
| 6. Testar | Navegador | Abra `https://jardim.olimposec.com`. O navegador vai pedir usuário e senha |

Troque `jardim.olimposec.com` e `ulisses` pelo domínio e usuário que quiser.

## Depois de instalado

| Tarefa | Comando no VPS |
|---|---|
| Adicionar outro usuário | `htpasswd -B /etc/nginx/jardim-botanico.htpasswd nome` |
| Trocar uma senha | O mesmo comando, com o nome que já existe |
| Remover um usuário | `htpasswd -D /etc/nginx/jardim-botanico.htpasswd nome` |
| Atualizar o jogo | Envie o novo `index.html` e rode `install -m 0644 index.html /var/www/jardim-botanico/` |

## Observações

- A senha usa HTTP Basic Auth. Ela só é segura com HTTPS (passo 5).
- O jogo carrega o three.js do cdnjs e as fontes do Google Fonts, então o servidor precisa de internet para os visitantes (o navegador baixa direto desses sites).
- O site vai com `noindex`, para não aparecer em buscadores.
- O script funciona em Ubuntu/Debian (apt) e Rocky/AlmaLinux (dnf), e ajusta o SELinux e o firewall quando eles existem.
