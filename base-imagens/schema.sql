CREATE TABLE especies(id INTEGER PRIMARY KEY,termo TEXT UNIQUE,nome_popular TEXT,grupo TEXT,colecao_jbr TEXT);
CREATE TABLE imagens(id INTEGER PRIMARY KEY,arquivo TEXT UNIQUE,especie_id INTEGER REFERENCES especies(id),fonte TEXT,id_fonte TEXT UNIQUE,
 nome_cientifico TEXT,autor TEXT,licenca TEXT,url_licenca TEXT,url_pagina TEXT,url_imagem TEXT,local TEXT,data_foto TEXT,largura INTEGER,altura INTEGER,bytes INTEGER,no_jbr INTEGER DEFAULT 0,baixado_em TEXT, largura_arquivo INTEGER, altura_arquivo INTEGER);
CREATE INDEX i_esp ON imagens(especie_id);
CREATE INDEX i_lic ON imagens(licenca);
CREATE VIEW v_imagens AS SELECT i.id,i.arquivo,e.grupo,e.colecao_jbr,e.termo,e.nome_popular,i.nome_cientifico,i.fonte,i.autor,i.licenca,i.url_licenca,i.url_pagina,i.local,i.data_foto,i.no_jbr,i.largura_arquivo,i.altura_arquivo,i.bytes FROM imagens i JOIN especies e ON e.id=i.especie_id;