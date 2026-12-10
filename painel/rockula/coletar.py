#!/usr/bin/env python3
"""Coleta os dados do jogo (API do contabo1) e grava no Elasticsearch local (jardim-alunos, jardim-eventos)."""
import base64, json, os, time, urllib.request, urllib.error
D = '/root/jardim-elk'
def env(arq):
    v = {}
    for l in open(arq):
        if '=' in l and not l.startswith('#'): k, x = l.strip().split('=', 1); v[k] = x
    return v
C = env(f'{D}/credenciais.env'); E = env(f'{D}/.env')
API = 'https://jardimbotanicopernambuco.com/api/elk/export'
ES = 'http://127.0.0.1:9200'
AUTH = 'Basic ' + base64.b64encode(('jardim_coletor:' + E['COLETOR_PASSWORD']).encode()).decode()

def es(met, path, corpo=None, nd=False):
    data = None if corpo is None else (corpo.encode() if isinstance(corpo, str) else json.dumps(corpo).encode())
    r = urllib.request.Request(ES + path, data=data, method=met, headers={'Authorization': AUTH, 'Content-Type': 'application/x-ndjson' if nd else 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=60) as f: return json.load(f)
    except urllib.error.HTTPError as e: raise SystemExit(f'ES {met} {path}: {e.code} {e.read()[:300]}')

KW = {'type': 'keyword'}; INT = {'type': 'integer'}; DT = {'type': 'date'}
es('PUT', '/_index_template/jardim-alunos', {'index_patterns': ['jardim-alunos'], 'template': {'settings': {'number_of_replicas': 0}, 'mappings': {'properties': {
    '@timestamp': DT, 'aluno': KW, 'escola': KW, 'cidade': KW, 'rede': KW, 'serie': KW, 'turma': KW, 'turma_completa': KW, 'codigo': KW,
    'quiz': INT, 'fotos': INT, 'sementes': INT, 'estacoes': INT, 'pontuacao': INT, 'escola_id': INT, 'visita_id': INT, 'id': INT,
    'entrou': {'type': 'boolean'}, 'aberta': {'type': 'boolean'}, 'jogou': {'type': 'boolean'}, 'data_visita': DT, 'ultimo': DT, 'criado_em': DT, 'coleta': {'type': 'long'}}}}})
es('PUT', '/_index_template/jardim-eventos', {'index_patterns': ['jardim-eventos'], 'template': {'settings': {'number_of_replicas': 0}, 'mappings': {'properties': {
    '@timestamp': DT, 'id': INT, 'tipo': KW, 'pagina': KW, 'dispositivo': KW, 'navegador': KW, 'visitante': KW, 'codigo': KW}}}})

est_f = f'{D}/estado.json'
try: est = json.load(open(est_f))
except Exception: est = {'ultimo_evento': 0}
run = int(time.time()); n_ev = 0; alunos = None
while True:
    r = urllib.request.Request(f"{API}?desde={est['ultimo_evento']}", headers={'Authorization': 'Bearer ' + C['EXPORT_TOKEN'], 'User-Agent': 'jardim-elk-coletor'})
    with urllib.request.urlopen(r, timeout=60) as f: j = json.load(f)
    if alunos is None: alunos = j['alunos']
    ev = j['eventos']
    if ev:
        linhas = []
        for e in ev:
            e['@timestamp'] = e.pop('ts')
            linhas += [json.dumps({'index': {'_index': 'jardim-eventos', '_id': e['id']}}), json.dumps(e)]
        res = es('POST', '/_bulk', '\n'.join(linhas) + '\n', nd=True)
        if res.get('errors'): raise SystemExit('erro no bulk de eventos: ' + json.dumps(res)[:500])
        n_ev += len(ev); est['ultimo_evento'] = j['ultimo_evento']
        json.dump(est, open(est_f, 'w'))
    if len(ev) < 5000: break
linhas = []
for a in alunos:
    a['turma_completa'] = (' '.join(x for x in (a.get('serie'), a.get('turma')) if x) + ' · ' + a['escola']).strip(' ·')
    a['@timestamp'] = a.get('ultimo') or a.get('criado_em'); a['coleta'] = run; a['jogou'] = (a.get('pontuacao') or 0) > 0
    linhas += [json.dumps({'index': {'_index': 'jardim-alunos', '_id': a['id']}}), json.dumps(a, ensure_ascii=False)]
if linhas:
    res = es('POST', '/_bulk?refresh=true', '\n'.join(linhas) + '\n', nd=True)
    if res.get('errors'): raise SystemExit('erro no bulk de alunos: ' + json.dumps(res)[:500])
try: es('POST', '/jardim-alunos/_delete_by_query?refresh=true', {'query': {'bool': {'must_not': {'term': {'coleta': run}}}}})
except SystemExit: pass
print(f'COLETA ok: {len(alunos)} alunos, {n_ev} eventos novos (ultimo evento {est["ultimo_evento"]})')
