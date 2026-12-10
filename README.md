# Jardim Botânico do Recife — o jogo

Jogo 3D de navegador (three.js) para explorar o Jardim Botânico do Recife.

> **Inspiração:** este projeto foi criado pensando no [Gêteá Recife](https://emilianoabad.com/getea-recife/), de Emiliano Abad, um jogo 3D de navegador ambientado no Recife. A ideia foi levar a mesma proposta (explorar um lugar real da cidade, direto no navegador) para o Jardim Botânico do Recife e a Mata Atlântica do Curado. Não é afiliado ao Gêteá Recife nem usa código ou arte dele.

**No ar:** https://jardimbotanicopernambuco.com (também em https://jardim.olimposec.com)

## O que tem no jogo

| Parte | Detalhe |
|---|---|
| 12 pontos | Portão da BR-232, Econúcleo, Meliponário, Flores Tropicais (espelho d'água), Jardim das Palmeiras, Plantas Medicinais, Jardim Sensorial, Bromeliário, Cactário, Orquidário, Lago da Mata e Trilha da Mata |
| Galerias | Cada ponto mostra fotos reais com licença livre e crédito (Wikimedia Commons) |
| Quiz | Uma pergunta por ponto (12 no total), 10 pontos cada, placar de até 120 |
| Conquistas | 17 fotos para tirar dentro do jogo (tecla F), salvas no navegador |
| Extras | Cantos de pássaros do Nordeste que mudam com o tempo e o lugar, 24 sementes, placas de direção, saguis, borboletas, sons de mata gerados no navegador, minimapa e caderneta |

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `site/` | O jogo: `index.html` (página única) e `fotos/` com `creditos.json` |
| `deploy/` | `instalar.sh`: instala nginx, copia o site e configura SELinux e firewall (AlmaLinux/Rocky/Ubuntu) |
| `publicar/` | Scripts de Windows que publicam no VPS via SSH por chave. `caddy-jardim.sh` cria o bloco do Caddy com HTTPS automático |
| `base-imagens/` | Catálogo SQLite/JSON com 4340 imagens de espécies com licença livre (iNaturalist e Commons), galeria e o coletor. As imagens em si (~160 MB) ficam fora do git: rode `scripts/coletar.py` para baixá-las de novo |

## Publicar uma atualização

1. Gere o pacote: `zip -r jardim-botanico-servidor.zip deploy` com o `site/` copiado para dentro de `deploy/`.
2. No Windows, rode `publicar/publicar-jardim.bat` (copia os arquivos) e depois `publicar/publicar-https.bat` (Caddy + HTTPS).
3. Confira com `publicar/verificar-https.bat`.

Servidor: contabo1 (AlmaLinux 10). O Caddy atende a porta 443, e o bloco do site fica entre os marcadores `# jardim-botanico inicio` e `fim` no `/etc/caddy/Caddyfile`.

## Gerência de escolas e ranking

| Endereço | Para quê |
|---|---|
| `/gerencia/` | Equipe do parque (com senha): cadastra escolas, visitas e alunos, vê pontuação e baixa planilha CSV |
| `/ranking/` | Ranking público (serve de telão): alunos, turmas e escolas, atualiza a cada 15 s |
| `/api/` | API em Python (só biblioteca padrão) + SQLite, em `api/servidor.py`, atrás do Caddy |

Cada visita recebe um código de 6 letras. No jogo, o aluno toca em **Vim com a escola**, digita o código e escolhe o nome (ou se cadastra). Pontos: quiz (até 120) + 5 por foto + 2 por semente + 3 por ponto visitado (máx. 289). O ranking público mostra só o primeiro nome e a inicial do sobrenome.

Instalação no servidor: `publicar/instalar-gerencia.sh` (cria o serviço `jardim-api`, a senha da gerência em `/var/lib/jardim-api/senha-admin.txt` e o bloco do Caddy).

## Licença

O código está sob a [licença MIT](LICENSE).

As fotos em `site/fotos/` e as imagens catalogadas em `base-imagens/` **não** entram na MIT: cada uma mantém a licença do seu autor (CC0, CC BY ou CC BY-SA), indicada em `site/fotos/creditos.json` e em `base-imagens/base.db`. Ao reutilizar, mantenha o crédito e a licença de cada imagem.

## Créditos

Projeto independente, sem vínculo com a Prefeitura do Recife. Fotos: autores e licenças em `site/fotos/creditos.json` e na caderneta do jogo. Textos das coleções baseados no site oficial do Jardim Botânico do Recife.
