#!/usr/bin/env python3
"""Coleta imagens com licença livre do Wikimedia Commons para a base do projeto Jardim Botânico do Recife.
Uso: python3 coletar.py DESTINO [META]   (retomável: pula o que já baixou)"""
import json,subprocess,urllib.parse,re,html,time,os,sys,sqlite3,hashlib,datetime
from concurrent.futures import ThreadPoolExecutor
DEST=sys.argv[1];META=int(sys.argv[2]) if len(sys.argv)>2 else 4200
UA='JardimBotanicoGame/1.0 (https://github.com/ulissescommit; base educativa)'
os.makedirs(DEST+'/imagens',exist_ok=True)
# (nome científico ou termo, nome popular, grupo, coleção do JBR)
TAXA=[
 ('Jardim Botânico do Recife','Jardim Botânico do Recife','lugar','todas'),
 ('Vriesea','vríesea','bromélias','Bromeliário'),('Aechmea','équimea','bromélias','Bromeliário'),('Guzmania','guzmânia','bromélias','Bromeliário'),
 ('Billbergia','bilbérgia','bromélias','Bromeliário'),('Neoregelia','neorregélia','bromélias','Bromeliário'),('Tillandsia','tilândsia','bromélias','Bromeliário'),
 ('Cryptanthus','criptanto','bromélias','Bromeliário'),('Hohenbergia','hoenbérgia','bromélias','Bromeliário'),('Ananas comosus','abacaxi','bromélias','Bromeliário'),('Stigmatodon','Vriesea limae e afins','bromélias','Bromeliário'),
 ('Cattleya labiata','catleia-labiata','orquídeas','Orquidário'),('Cattleya','catleia','orquídeas','Orquidário'),('Phalaenopsis','orquídea-borboleta','orquídeas','Orquidário'),
 ('Oncidium','chuva-de-ouro','orquídeas','Orquidário'),('Epidendrum','epidendro','orquídeas','Orquidário'),('Catasetum','catasseto','orquídeas','Orquidário'),
 ('Vanilla orchid','baunilha','orquídeas','Orquidário'),('Dendrobium','dendróbio','orquídeas','Orquidário'),('Brassavola','brassavola','orquídeas','Orquidário'),('Encyclia','encíclia','orquídeas','Orquidário'),
 ('Melocactus','coroa-de-frade','cactos','Cactário'),('Cereus jamacaru','mandacaru','cactos','Cactário'),('Pilosocereus','facheiro','cactos','Cactário'),('Arrojadoa','rabo-de-raposa','cactos','Cactário'),
 ('Opuntia','palma','cactos','Cactário'),('Echinocactus grusonii','cadeira-de-sogra','cactos','Cactário'),('Mammillaria','mamilária','cactos','Cactário'),('Tacinga','quipá','cactos','Cactário'),
 ('Discocactus','discocacto','cactos','Cactário'),('Euphorbia milii','coroa-de-cristo','suculentas','Cactário'),
 ('Bismarckia nobilis','palmeira-azul','palmeiras','Jardim das Palmeiras'),('Cocos nucifera','coqueiro','palmeiras','Jardim das Palmeiras'),('Dypsis lutescens','areca-bambu','palmeiras','Jardim das Palmeiras'),
 ('Roystonea oleracea','palmeira-imperial','palmeiras','Jardim das Palmeiras'),('Euterpe edulis','juçara','palmeiras','Jardim das Palmeiras'),('Syagrus coronata','licuri','palmeiras','Jardim das Palmeiras'),
 ('Licuala grandis','palmeira-leque','palmeiras','Jardim das Palmeiras'),('Livistona chinensis','palmeira-leque-da-china','palmeiras','Jardim das Palmeiras'),('Copernicia prunifera','carnaúba','palmeiras','Jardim das Palmeiras'),
 ('Acrocomia aculeata','macaúba','palmeiras','Jardim das Palmeiras'),('Attalea speciosa','babaçu','palmeiras','Jardim das Palmeiras'),('Phoenix roebelenii','tamareira-anã','palmeiras','Jardim das Palmeiras'),
 ('Lippia alba','erva-cidreira','medicinais','Plantas Medicinais'),('Plectranthus barbatus','boldo','medicinais','Plantas Medicinais'),('Cymbopogon citratus','capim-santo','medicinais','Plantas Medicinais'),
 ('Aloe vera','babosa','medicinais','Plantas Medicinais'),('Ocimum basilicum','manjericão','medicinais','Plantas Medicinais'),('Mentha','hortelã','medicinais','Plantas Medicinais'),
 ('Matricaria chamomilla','camomila','medicinais','Plantas Medicinais'),('Melissa officinalis','melissa','medicinais','Plantas Medicinais'),('Zingiber officinale','gengibre','medicinais','Plantas Medicinais'),
 ('Curcuma longa','açafrão-da-terra','medicinais','Plantas Medicinais'),('Mikania glomerata','guaco','medicinais','Plantas Medicinais'),('Bidens pilosa','picão','medicinais','Plantas Medicinais'),
 ('Heliconia','helicônia','tropicais','Flores Tropicais'),('Alpinia purpurata','alpínia','tropicais','Flores Tropicais'),('Cordyline fruticosa','dracena-vermelha','tropicais','Flores Tropicais'),
 ('Etlingera elatior','bastão-do-imperador','tropicais','Flores Tropicais'),('Strelitzia reginae','ave-do-paraíso','tropicais','Flores Tropicais'),('Costus','cana-do-brejo','tropicais','Flores Tropicais'),
 ('Ruellia simplex','petúnia-mexicana','tropicais','Jardim Sensorial'),('Calathea','calateia','tropicais','Jardim Sensorial'),('Anthurium','antúrio','tropicais','Flores Tropicais'),
 ('Ixora coccinea','ixora','tropicais','Flores Tropicais'),('Hibiscus rosa-sinensis','hibisco','tropicais','Flores Tropicais'),('Bougainvillea','buganvília','tropicais','Flores Tropicais'),
 ('Paubrasilia echinata','pau-brasil','árvores','Trilha da Mata'),('Handroanthus','ipê','árvores','Trilha da Mata'),('Ficus','gameleira','árvores','Trilha da Mata'),
 ('Hymenaea courbaril','jatobá','árvores','Trilha da Mata'),('Cecropia','embaúba','árvores','Trilha da Mata'),('Inga','ingá','árvores','Trilha da Mata'),
 ('Genipa americana','jenipapo','árvores','Trilha da Mata'),('Tapirira guianensis','cupiúba','árvores','Trilha da Mata'),('Schinus terebinthifolia','aroeira','árvores','Trilha da Mata'),
 ('Anacardium occidentale','cajueiro','árvores','Trilha da Mata'),('Mangifera indica tree','mangueira','árvores','Trilha da Mata'),('Atlantic Forest Brazil','Mata Atlântica','paisagem','Trilha da Mata'),
 ('Callithrix jacchus','sagui-de-tufos-brancos','fauna','Trilha da Mata'),('Melipona scutellaris','uruçu-nordestina','fauna','Meliponário'),('Tetragonisca angustula','jataí','fauna','Meliponário'),
 ('Stingless bee','abelha sem ferrão','fauna','Meliponário'),('Bradypus variegatus','preguiça-comum','fauna','Trilha da Mata'),('Iguana iguana','iguana','fauna','Trilha da Mata'),
 ('Pitangus sulphuratus','bem-te-vi','fauna','todas'),('Coereba flaveola','cambacica','fauna','todas'),('Thraupis sayaca','sanhaço','fauna','todas'),('Turdus rufiventris','sabiá-laranjeira','fauna','todas'),
 ('Ramphastos','tucano','fauna','Trilha da Mata'),('Morpho butterfly','borboleta-azul','fauna','todas'),('Heliconius','borboleta-heliconius','fauna','todas'),('Tropidurus hispidus','calango','fauna','todas'),
 ('Amazona aestiva','papagaio','fauna','todas'),('Nasutitermes','cupim-arborícola','fauna','Trilha da Mata'),('Hummingbird Brazil','beija-flor','fauna','todas'),
]
PER=max(30,META//len(TAXA)+8)
LIC={'cc0':'CC0','cc-by':'CC BY 4.0','cc-by-sa':'CC BY-SA 4.0'}
LICURL={'cc0':'https://creativecommons.org/publicdomain/zero/1.0/','cc-by':'https://creativecommons.org/licenses/by/4.0/','cc-by-sa':'https://creativecommons.org/licenses/by-sa/4.0/'}
def inat(params):
    url='https://api.inaturalist.org/v1/observations?'+urllib.parse.urlencode(params)
    for i in range(5):
        r=subprocess.run(['curl','-s','-m','60','-A',UA,url],capture_output=True)
        try:return json.loads(r.stdout)
        except Exception:time.sleep(5+i*5)
    return {}
def clean(s):return re.sub(r'\s+',' ',re.sub('<[^>]+>','',html.unescape(s or ''))).strip()
db=sqlite3.connect(DEST+'/base.db')
db.executescript("""CREATE TABLE IF NOT EXISTS especies(id INTEGER PRIMARY KEY,termo TEXT UNIQUE,nome_popular TEXT,grupo TEXT,colecao_jbr TEXT);
CREATE TABLE IF NOT EXISTS imagens(id INTEGER PRIMARY KEY,arquivo TEXT UNIQUE,especie_id INTEGER REFERENCES especies(id),fonte TEXT,id_fonte TEXT UNIQUE,
 nome_cientifico TEXT,autor TEXT,licenca TEXT,url_licenca TEXT,url_pagina TEXT,url_imagem TEXT,local TEXT,data_foto TEXT,largura INTEGER,altura INTEGER,bytes INTEGER,no_jbr INTEGER DEFAULT 0,baixado_em TEXT);
CREATE INDEX IF NOT EXISTS i_esp ON imagens(especie_id);CREATE INDEX IF NOT EXISTS i_lic ON imagens(licenca);""")
def total():return db.execute('select count(*) from imagens').fetchone()[0]
def dl(job):
    fn,url=job;path=DEST+'/imagens/'+fn
    if os.path.exists(path) and os.path.getsize(path)>2000:return fn,True
    for i in range(3):
        r=subprocess.run(['curl','-s','-f','-m','60','-A',UA,'-o',path,url],capture_output=True)
        if r.returncode==0 and os.path.exists(path) and os.path.getsize(path)>2000:return fn,True
        time.sleep(2+i*3)
    if os.path.exists(path):os.remove(path)
    return fn,False
pool=ThreadPoolExecutor(4)
# 1) fotos do próprio JBR já levantadas no Commons
try:
    import shutil
    jbr=json.load(open('/tmp/jbr.json'))
    db.execute("insert or ignore into especies(termo,nome_popular,grupo,colecao_jbr) values('Jardim Botânico do Recife','Jardim Botânico do Recife','lugar','todas')")
    eid=db.execute("select id from especies where termo='Jardim Botânico do Recife'").fetchone()[0]
    for i,r in enumerate(jbr):
        src=f'/tmp/jbr/{i:02d}.jpg'
        if not os.path.exists(src):continue
        fn='jbr-commons-%02d.jpg'%i;shutil.copy(src,DEST+'/imagens/'+fn)
        db.execute('insert or ignore into imagens(arquivo,especie_id,fonte,id_fonte,nome_cientifico,autor,licenca,url_licenca,url_pagina,url_imagem,local,no_jbr,bytes,baixado_em) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
          (fn,eid,'Wikimedia Commons',r['title'],'',r['artist'] or 'desconhecido',r['lic'],'',r['page'],r['thumb'],'Jardim Botânico do Recife, Recife, PE',1,os.path.getsize(DEST+'/imagens/'+fn),datetime.datetime.utcnow().isoformat(timespec='seconds')))
    db.commit();print('JBR Commons:',total(),flush=True)
except Exception as e:print('JBR erro',e,flush=True)
# 2) espécies via iNaturalist (observações de qualidade de pesquisa, licença livre), priorizando PE e Brasil
for termo,pop,grupo,col in TAXA:
    if grupo=='lugar':continue
    db.execute('insert or ignore into especies(termo,nome_popular,grupo,colecao_jbr) values(?,?,?,?)',(termo,pop,grupo,col));db.commit()
    eid=db.execute('select id from especies where termo=?',(termo,)).fetchone()[0]
    have=db.execute('select count(*) from imagens where especie_id=?',(eid,)).fetchone()[0]
    if have>=PER:continue
    nome=termo.replace(' orchid','').replace(' butterfly','').replace(' tree','').replace(' Brazil','')
    alias={'Stingless bee':'Meliponini','Hummingbird':'Trochilidae','Atlantic Forest':None}
    if nome in alias:nome=alias[nome]
    jobs=[];meta=[]
    for place in ([7293,6878,None] if nome else []):
        if len(jobs)>=PER-have:break
        p={'taxon_name':nome,'photo_license':'cc-by,cc-by-sa,cc0','quality_grade':'research','photos':'true','per_page':100,'order_by':'votes'}
        if place:p['place_id']=place
        d=inat(p);time.sleep(1.2)
        for o in d.get('results',[]):
            for ph in o.get('photos',[])[:1]:
                if ph.get('license_code') not in LIC:continue
                idf='inat-photo-%s'%ph['id']
                if any(m[1]==idf for m in meta) or db.execute('select 1 from imagens where id_fonte=?',(idf,)).fetchone():continue
                url=(ph.get('url') or '').replace('/square.','/medium.')
                if not url:continue
                fn=f"{re.sub('[^a-z0-9]+','-',termo.lower()).strip('-')}-inat-{ph['id']}.jpg"
                dims=ph.get('original_dimensions') or {}
                jobs.append((fn,url));meta.append((fn,idf,o,ph,url,dims))
                if len(jobs)>=PER-have:break
            if len(jobs)>=PER-have:break
    res=dict(pool.map(dl,jobs))
    for fn,idf,o,ph,url,dims in meta:
        if not res.get(fn):continue
        tx=(o.get('taxon') or {})
        db.execute('insert or ignore into imagens(arquivo,especie_id,fonte,id_fonte,nome_cientifico,autor,licenca,url_licenca,url_pagina,url_imagem,local,data_foto,largura,altura,bytes,no_jbr,baixado_em) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
          (fn,eid,'iNaturalist',idf,tx.get('name',''),clean(ph.get('attribution')).replace('(c) ','© ')[:200],LIC[ph['license_code']],LICURL[ph['license_code']],
           'https://www.inaturalist.org/observations/%s'%o['id'],url,clean(o.get('place_guess'))[:160],o.get('observed_on') or '',dims.get('width'),dims.get('height'),os.path.getsize(DEST+'/imagens/'+fn),0,datetime.datetime.utcnow().isoformat(timespec='seconds')))
    db.commit()
    print(f'{termo}: +{sum(1 for v in res.values() if v)} (total {total()})',flush=True)
print('FIM total',total(),flush=True)
