# Pedido: painel Kibana do jogo Jardim Botânico (servidor RockUla)

Você é o Claude que cuida deste servidor (RockUla, 169.58.5.121, Rocky Linux 9). O Ulisses pediu um painel no Elastic
para o jogo do Jardim Botânico do Recife (https://jardimbotanicopernambuco.com). Faça tudo sozinho, sem perguntar,
e teste cada etapa. Trabalhe em `/root/jardim-elk` (já existe e tem `credenciais.env`, 0600).

## Regras
- **Não pare, não remova e não reconfigure** nada que já roda aqui (containers, sites, volumes), exceto **acrescentar**
  uma rota no proxy que já atende 80/443. Antes de mexer no proxy, faça backup da configuração dele.
- Nunca imprima senhas nem tokens no log. As senhas ficam só em arquivos 0600 dentro de `/root/jardim-elk`.
- O Elasticsearch **não** pode ficar exposto na internet; só o Kibana, com login, em HTTPS.
- Fuso horário: America/Recife.

## Credenciais (em /root/jardim-elk/credenciais.env)
- `EXPORT_TOKEN`: token Bearer para ler os dados do jogo.
- `ULA_SENHA` e `MARILIA_SENHA`: senhas dos usuários do Kibana `ula` e `marilia` (use exatamente essas).

## Etapas
1. Descubra o que atende as portas 80/443 (`docker ps`, compose, labels) e como acrescentar um site com certificado Let's Encrypt.
2. Suba Elasticsearch 8.19.x e Kibana 8.19.x com docker compose em `/root/jardim-elk` (single-node, segurança ligada,
   heap 1 GB, volume persistente, restart unless-stopped, portas só em 127.0.0.1 ou rede interna do docker).
   A senha do usuário `elastic` e a do `kibana_system`: gere fortes e guarde em `/root/jardim-elk/.env` (0600).
3. Publique o Kibana em **https://painel.jardimbotanicopernambuco.com** pelo proxy existente (o DNS já aponta para este IP).
   Configure `server.publicBaseUrl` e `i18n.locale: pt-BR` se disponível.
4. Crie o espaço do Kibana **"Jardim Botânico"**, a role `jardim_painel` (leitura em `jardim-*`, acesso ao espaço) e os
   usuários `ula` (com privilégio de administrar o espaço) e `marilia` (leitura do painel), com as senhas do credenciais.env.
5. Coleta: escreva `/root/jardim-elk/coletar.py` (python3, só biblioteca padrão) e um timer systemd a cada 5 minutos:
   - `GET https://jardimbotanicopernambuco.com/api/elk/export?desde=<ultimo_evento>` com `Authorization: Bearer $EXPORT_TOKEN`.
     A resposta tem `eventos` (no máximo 5000 por vez; repita enquanto vier cheio), `alunos` (foto completa), `ultimo_evento`, `max_pontos`.
   - Índice `jardim-eventos`: um documento por evento, `_id` = id do evento, `@timestamp` = campo `ts`.
     Campos keyword: tipo, pagina, dispositivo, navegador, visitante (hash diário do visitante), codigo.
   - Índice `jardim-alunos`: um documento por aluno, `_id` = id, substituído a cada coleta; apague os ids que sumiram.
     Campos keyword: aluno (só primeiro nome + inicial), escola, cidade, rede, serie, turma, codigo; inteiros: quiz, fotos,
     sementes, estacoes, pontuacao, escola_id, visita_id; boolean: entrou, aberta; datas: data_visita, ultimo, criado_em;
     `@timestamp` = ultimo (ou criado_em se vazio). Acrescente `turma_completa` = "serie turma · escola".
   - Guarde o estado em `/root/jardim-elk/estado.json`. Rode uma vez na hora e confira as contagens.
6. Crie as data views e o dashboard **"Jardim Botânico — Painel"** no espaço Jardim Botânico (Lens), com:
   - Números: alunos cadastrados, alunos que jogaram (pontuacao > 0), média de pontos (de 289), escolas, turmas.
   - Ranking: tabela top 20 alunos (aluno, escola, turma, pontos, quiz, fotos, sementes, estações).
   - Média de pontos por escola (barras) e por turma (tabela).
   - Distribuição dos pontos (histograma) e média de cada componente (quiz, fotos×5, sementes×2, estações×3).
   - Uso do site: eventos por dia e por tipo (linha), visitantes únicos por dia, celular × computador × tablet (rosca),
     navegadores, funil abrir → jogar → completo, entradas de turma por código.
   Confira que o dashboard abre sem erro (API de saved objects / `_find`) e que os painéis têm dados.
7. Teste de fora: `curl -I https://painel.jardimbotanicopernambuco.com` deve responder com o login do Kibana e certificado válido.
8. Escreva `/root/jardim-elk/RESULTADO.md` (o que foi feito, onde ficam os arquivos, como reiniciar) e termine a resposta
   com uma linha exatamente assim: `PAINELOK=https://painel.jardimbotanicopernambuco.com`.
   Se algo não der certo, termine com `PAINELERRO=<motivo curto>`.
