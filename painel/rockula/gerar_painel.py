#!/usr/bin/env python3
"""Gera painel.ndjson: data views, visualizações (agregação), busca do ranking e o dashboard do Jardim."""
import json
AL, EV = 'jardim-alunos-dv', 'jardim-eventos-dv'
objs = [
 {'type': 'index-pattern', 'id': AL, 'attributes': {'title': 'jardim-alunos', 'name': 'Jardim · alunos'}, 'references': []},
 {'type': 'index-pattern', 'id': EV, 'attributes': {'title': 'jardim-eventos', 'name': 'Jardim · uso do site', 'timeFieldName': '@timestamp'}, 'references': []},
]
def ss(dv, q=''):
    return json.dumps({'query': {'query': q, 'language': 'kuery'}, 'filter': [], 'indexRefName': 'kibanaSavedObjectMeta.searchSourceJSON.index'})
def ref(dv): return [{'name': 'kibanaSavedObjectMeta.searchSourceJSON.index', 'type': 'index-pattern', 'id': dv}]
def vis(id, title, tipo, aggs, params, dv, q=''):
    objs.append({'type': 'visualization', 'id': id, 'attributes': {'title': title, 'description': '', 'uiStateJSON': '{}', 'version': 1,
        'visState': json.dumps({'title': title, 'type': tipo, 'aggs': aggs, 'params': params}),
        'kibanaSavedObjectMeta': {'searchSourceJSON': ss(dv, q)}}, 'references': ref(dv)})
def m(i, t, field=None, label=''):
    p = {'customLabel': label}
    if field: p['field'] = field
    return {'id': str(i), 'enabled': True, 'type': t, 'schema': 'metric', 'params': p}
def terms(i, field, label, order='1', size=30, schema='bucket'):
    return {'id': str(i), 'enabled': True, 'type': 'terms', 'schema': schema, 'params': {'field': field, 'orderBy': order, 'order': 'desc', 'size': size,
        'otherBucket': False, 'otherBucketLabel': 'Outros', 'missingBucket': False, 'missingBucketLabel': 'Sem valor', 'customLabel': label}}
def dia(i, label='Dia'):
    return {'id': str(i), 'enabled': True, 'type': 'date_histogram', 'schema': 'segment', 'params': {'field': '@timestamp', 'useNormalizedEsInterval': True,
        'scaleMetricValues': False, 'interval': 'd', 'drop_partials': False, 'min_doc_count': 1, 'extended_bounds': {}, 'customLabel': label}}
METRIC = {'addTooltip': True, 'addLegend': False, 'type': 'metric', 'metric': {'percentageMode': False, 'useRanges': False, 'colorSchema': 'Green to Red',
    'metricColorMode': 'None', 'colorsRange': [{'from': 0, 'to': 100000}], 'labels': {'show': True}, 'invertColors': False,
    'style': {'bgFill': '#000', 'bgColor': False, 'labelColor': False, 'subText': '', 'fontSize': 36}}}
TABLE = {'perPage': 10, 'showPartialRows': False, 'showMetricsAtAllLevels': False, 'showTotal': False, 'totalFunc': 'sum', 'percentageCol': '', 'autoFitRowToContent': False, 'row': True}
def xy(tipo, label, mode='normal'):
    return {'type': tipo, 'grid': {'categoryLines': False},
        'categoryAxes': [{'id': 'CategoryAxis-1', 'type': 'category', 'position': 'bottom', 'show': True, 'style': {}, 'scale': {'type': 'linear'}, 'labels': {'show': True, 'filter': True, 'truncate': 100}, 'title': {}}],
        'valueAxes': [{'id': 'ValueAxis-1', 'name': 'LeftAxis-1', 'type': 'value', 'position': 'left', 'show': True, 'style': {}, 'scale': {'type': 'linear', 'mode': 'normal'}, 'labels': {'show': True, 'rotate': 0, 'filter': False, 'truncate': 100}, 'title': {'text': label}}],
        'seriesParams': [{'show': True, 'type': tipo, 'mode': mode, 'data': {'label': label, 'id': '1'}, 'valueAxis': 'ValueAxis-1', 'drawLinesBetweenPoints': True, 'lineWidth': 2, 'interpolate': 'linear', 'showCircles': True}],
        'addTooltip': True, 'addLegend': True, 'legendPosition': 'right', 'times': [], 'addTimeMarker': False, 'labels': {'show': False},
        'thresholdLine': {'show': False, 'value': 10, 'width': 1, 'style': 'full', 'color': '#E7664C'}, 'detailedTooltip': True,
        'palette': {'type': 'palette', 'name': 'default'}, 'fittingFunction': 'linear', 'radiusRatio': 9}

objs.append({'type': 'visualization', 'id': 'jardim-titulo', 'attributes': {'title': 'Sobre o painel', 'description': '', 'uiStateJSON': '{}', 'version': 1,
    'visState': json.dumps({'title': 'Sobre o painel', 'type': 'markdown', 'aggs': [], 'params': {'fontSize': 12, 'openLinksInNewTab': True,
        'markdown': '## Jardim Botânico do Recife — o jogo\nPontos de escolas e alunos que visitam o parque e uso do site [jardimbotanicopernambuco.com](https://jardimbotanicopernambuco.com). '
                    'Pontos = quiz (até 120) + 5 por foto + 2 por semente + 3 por ponto visitado (máx. 289). Alunos aparecem só com o primeiro nome e a inicial. Atualiza a cada 5 minutos.'}}),
    'kibanaSavedObjectMeta': {'searchSourceJSON': json.dumps({'query': {'query': '', 'language': 'kuery'}, 'filter': []})}}, 'references': []})
vis('jardim-numeros', 'Números gerais', 'metric', [m(1, 'count', label='Alunos cadastrados'), m(2, 'cardinality', 'escola', 'Escolas'), m(3, 'cardinality', 'turma_completa', 'Turmas')], METRIC, AL)
vis('jardim-jogaram', 'Quem já jogou', 'metric', [m(1, 'count', label='Alunos que jogaram'), m(2, 'avg', 'pontuacao', 'Média de pontos (de 289)'), m(3, 'max', 'pontuacao', 'Maior pontuação')], METRIC, AL, 'pontuacao > 0')
vis('jardim-componentes', 'Média por parte do jogo', 'metric', [m(1, 'avg', 'quiz', 'Quiz (até 120)'), m(2, 'avg', 'fotos', 'Fotos (de 17)'), m(3, 'avg', 'sementes', 'Sementes (de 24)'), m(4, 'avg', 'estacoes', 'Pontos visitados (de 12)')], METRIC, AL, 'pontuacao > 0')
vis('jardim-escolas', 'Média por escola', 'table', [m(1, 'avg', 'pontuacao', 'Média'), m(2, 'count', label='Alunos'), m(3, 'max', 'pontuacao', 'Melhor'), terms(4, 'escola', 'Escola')], TABLE, AL, 'pontuacao > 0')
vis('jardim-turmas', 'Média por turma', 'table', [m(1, 'avg', 'pontuacao', 'Média'), m(2, 'count', label='Alunos'), terms(3, 'turma_completa', 'Turma', size=50)], TABLE, AL, 'pontuacao > 0')
vis('jardim-distribuicao', 'Distribuição dos pontos', 'histogram', [m(1, 'count', label='Alunos'),
    {'id': '2', 'enabled': True, 'type': 'histogram', 'schema': 'segment', 'params': {'field': 'pontuacao', 'interval': 25, 'min_doc_count': False, 'has_extended_bounds': False, 'extended_bounds': {}, 'customLabel': 'Pontos'}}],
    xy('histogram', 'Alunos', 'stacked'), AL, 'pontuacao > 0')
vis('jardim-uso-dia', 'Uso do site por dia', 'line', [m(1, 'count', label='Eventos'), dia(2), terms(3, 'tipo', 'Tipo', size=10, schema='group')], xy('line', 'Eventos'), EV)
vis('jardim-visitantes', 'Visitantes únicos por dia', 'histogram', [m(1, 'cardinality', 'visitante', 'Visitantes'), dia(2)], xy('histogram', 'Visitantes', 'stacked'), EV, 'tipo : "abrir"')
vis('jardim-aparelho', 'Celular × computador', 'pie', [m(1, 'cardinality', 'visitante', 'Visitantes'), terms(2, 'dispositivo', 'Aparelho', size=5, schema='segment')],
    {'type': 'pie', 'addTooltip': True, 'addLegend': True, 'legendDisplay': 'show', 'legendPosition': 'right', 'isDonut': True, 'distinctColors': True,
     'labels': {'show': True, 'values': True, 'last_level': True, 'truncate': 100}, 'palette': {'type': 'palette', 'name': 'default'}}, EV, 'tipo : "abrir"')
vis('jardim-funil', 'Funil: abriu → jogou → completou', 'table', [m(1, 'cardinality', 'visitante', 'Visitantes'), m(2, 'count', label='Eventos'), terms(3, 'tipo', 'Etapa', size=10)], TABLE, EV, 'tipo : ("abrir" or "jogar" or "completo")')
vis('jardim-navegadores', 'Navegadores', 'table', [m(1, 'cardinality', 'visitante', 'Visitantes'), terms(2, 'navegador', 'Navegador', size=10)], TABLE, EV, 'tipo : "abrir"')
vis('jardim-codigos', 'Entradas de turma por código', 'table', [m(1, 'count', label='Entradas'), terms(2, 'codigo', 'Código da turma', size=30)], TABLE, EV, 'tipo : "turma"')
objs.append({'type': 'search', 'id': 'jardim-ranking', 'attributes': {'title': 'Ranking dos alunos', 'description': '',
    'columns': ['aluno', 'escola', 'turma_completa', 'pontuacao', 'quiz', 'fotos', 'sementes', 'estacoes'], 'sort': [['pontuacao', 'desc']],
    'kibanaSavedObjectMeta': {'searchSourceJSON': ss(AL, 'pontuacao > 0')}}, 'references': ref(AL)})
lay = [('jardim-titulo', 0, 0, 48, 5), ('jardim-numeros', 0, 5, 24, 7), ('jardim-jogaram', 24, 5, 24, 7),
       ('jardim-ranking', 0, 12, 30, 18, 'search'), ('jardim-escolas', 30, 12, 18, 18), ('jardim-componentes', 0, 30, 48, 6),
       ('jardim-turmas', 0, 36, 24, 13), ('jardim-distribuicao', 24, 36, 24, 13),
       ('jardim-uso-dia', 0, 49, 32, 13), ('jardim-aparelho', 32, 49, 16, 13),
       ('jardim-visitantes', 0, 62, 24, 12), ('jardim-funil', 24, 62, 12, 12), ('jardim-navegadores', 36, 62, 12, 12), ('jardim-codigos', 0, 74, 24, 10)]
panels, refs = [], []
for n, (id, x, y, w, h, *t) in enumerate(lay):
    pi = f'p{n}'
    panels.append({'type': t[0] if t else 'visualization', 'gridData': {'x': x, 'y': y, 'w': w, 'h': h, 'i': pi}, 'panelIndex': pi, 'embeddableConfig': {'enhancements': {}}, 'panelRefName': 'panel_' + pi})
    refs.append({'name': 'panel_' + pi, 'type': t[0] if t else 'visualization', 'id': id})
objs.append({'type': 'dashboard', 'id': 'jardim-painel', 'attributes': {'title': 'Jardim Botânico — Painel', 'description': 'Pontos das escolas e uso do site do jogo',
    'panelsJSON': json.dumps(panels), 'optionsJSON': json.dumps({'useMargins': True, 'syncColors': False, 'syncCursor': True, 'syncTooltips': False, 'hidePanelTitles': False}),
    'timeRestore': True, 'timeFrom': 'now-30d', 'timeTo': 'now', 'refreshInterval': {'pause': False, 'value': 300000},
    'kibanaSavedObjectMeta': {'searchSourceJSON': json.dumps({'query': {'query': '', 'language': 'kuery'}, 'filter': []})}}, 'references': refs})
with open('painel.ndjson', 'w') as f:
    for o in objs: f.write(json.dumps(o, ensure_ascii=False) + '\n')
print(len(objs), 'objetos')
