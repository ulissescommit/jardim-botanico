# Base de imagens — projeto Jardim Botânico do Recife

São 4340 imagens com licença livre de plantas, bichos e paisagens ligados às coleções do Jardim Botânico do Recife. Todas estão catalogadas em SQLite e em JSON.

## Conteúdo

| Arquivo | O que é |
|---|---|
| `imagens/` | 4340 fotos JPEG, até 640 px no lado maior (cerca de 160 MB) |
| `base.db` | Banco SQLite com as tabelas `especies` e `imagens` e a visão `v_imagens` |
| `base.json` | O mesmo catálogo em JSON, pronto para o jogo ou para páginas web |
| `schema.sql` | Estrutura do banco |
| `galeria.html` | Página para navegar e filtrar a base (precisa rodar num servidor, junto com `base.json`) |
| `scripts/coletar.py` | Script que montou a base. Pode rodar de novo para ampliar: `python3 coletar.py PASTA META` |

## Por grupo

| Grupo | Espécies ou termos | Imagens |
|---|---|---|
| fauna | 16 | 750 |
| tropicais | 12 | 624 |
| árvores | 11 | 565 |
| bromélias | 10 | 484 |
| medicinais | 12 | 480 |
| orquídeas | 10 | 470 |
| palmeiras | 12 | 425 |
| cactos | 9 | 417 |
| lugar | 1 | 73 |
| suculentas | 1 | 52 |

553 imagens foram tiradas em Pernambuco, e 73 são do próprio Jardim Botânico do Recife (Wikimedia Commons).

## Licenças

| Licença | Imagens |
|---|---|
| CC BY 4.0 | 3108 |
| CC BY-SA 4.0 | 626 |
| CC0 | 603 |
| CC BY-SA 2.0 | 3 |

Todas permitem reutilização. CC BY e CC BY-SA exigem **crédito ao autor com link para a licença**, e CC BY-SA exige que adaptações saiam com a mesma licença. Os campos `autor`, `licenca`, `url_licenca` e `url_pagina` de cada imagem trazem o necessário.

## Fontes

| Fonte | Critério |
|---|---|
| iNaturalist (4267) | Observações de "qualidade de pesquisa" (espécie confirmada pela comunidade), só fotos CC0, CC BY ou CC BY-SA, priorizando Pernambuco, depois o Brasil |
| Wikimedia Commons (73) | Fotos do Jardim Botânico do Recife com licença livre |

As fotos de espécies servem como **referência da espécie**. Com exceção das marcadas `no_jbr = 1`, elas não mostram os exemplares do próprio jardim.

## Consultas úteis

```sql
-- quantas imagens por coleção do jardim
SELECT colecao_jbr, COUNT(*) FROM v_imagens GROUP BY colecao_jbr ORDER BY 2 DESC;
-- orquídeas fotografadas em Pernambuco
SELECT arquivo, nome_cientifico, autor, licenca FROM v_imagens WHERE grupo='orquídeas' AND local LIKE '%Pernambuco%';
-- só as fotos do próprio jardim
SELECT arquivo, autor, url_pagina FROM v_imagens WHERE no_jbr = 1;
```

## No servidor

Extraia a pasta `base-imagens` dentro de `/var/www/jardim-botanico/` (ao lado do `index.html`). A galeria fica em `https://SEU-DOMINIO/base-imagens/galeria.html`, protegida pela mesma senha do jogo.
