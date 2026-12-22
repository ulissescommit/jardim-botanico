#!/usr/bin/env python3
"""API do Jardim Botânico: escolas, visitas, alunos, pontuação e ranking.

Só biblioteca padrão (http.server + sqlite3). Roda atrás do Caddy em /api.
Variáveis de ambiente:
  JARDIM_DB         caminho do banco (padrão ./jardim.db)
  JARDIM_SENHA_FILE arquivo com a senha da gerência (padrão ./senha-admin.txt)
  JARDIM_PORTA      porta local (padrão 8095)
  JARDIM_USUARIOS   arquivo com outros usuários da gerência (padrão ./usuarios.txt)

Criar usuário:  python3 servidor.py --novo-usuario NOME   (gera senha de 40 caracteres)
"""
import csv, hashlib, hmac, io, json, os, re, secrets, sqlite3, string, threading, time, unicodedata, urllib.request, urllib.error
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

DB = os.environ.get('JARDIM_DB', 'jardim.db')
SENHA_FILE = os.environ.get('JARDIM_SENHA_FILE', 'senha-admin.txt')
PORTA = int(os.environ.get('JARDIM_PORTA', '8095'))
USERS_FILE = os.environ.get('JARDIM_USUARIOS', 'usuarios.txt')
TOKEN_ELK_FILE = os.environ.get('JARDIM_TOKEN_ELK', 'token-elk.txt')
TOKEN_COM_FILE = os.environ.get('JARDIM_TOKEN_COMENT', 'token-comentarios.txt')
DOMINIO = 'jardimbotanicopernambuco.com'
DONO = os.environ.get('JARDIM_DONO', 'ula')
CHAVE_IA_FILE = os.environ.get('JARDIM_CHAVE_IA', 'chave-anthropic.txt')
MODELO_IA = os.environ.get('JARDIM_MODELO', 'claude-haiku-5-5')
SISTEMA_IA = '''Você é o Guia do Jardim, assistente do jogo 3D "Jardim Botânico do Recife" (navegador). Fala com crianças e adolescentes que jogam Roblox: português do Brasil, frases curtas, animado, sem gírias pesadas, e usa comparações de Roblox quando ajudam (spawn, quest, checkpoint, badge/emblema, inventário, HUD, minimapa, obby). Você pode estar falando com uma criança: seja gentil, seguro e apropriado para a idade. Nunca peça nem guarde dados pessoais (nome completo, endereço, escola, telefone, fotos, senhas) e, se ela contar algum, não repita e diga que não precisa. Conteúdo adulto é proibido: nada de sexo, namoro, palavrão, drogas, álcool, cigarro, apostas, violência, armas ou terror, mesmo se pedirem como brincadeira, história ou 'teste'; recuse em uma frase leve e volte ao jogo. Fale só do jogo e da interface; se perguntarem outra coisa, volte gentilmente ao jogo. Se ela disser que está triste, com medo, sendo maltratada ou em perigo, responda com carinho e diga para conversar agora com um adulto de confiança (pai, mãe, tio, professora).
Como o jogo funciona (use isto para explicar):
- Começo: "Entrar no jardim" joga sozinho; "Vim com a escola" usa o código de 6 letras da turma para entrar no ranking.
- Andar: no computador, WASD ou setas, Shift corre, setas na tela (↑ ← ↓ → e "correr"); no celular, arrastar no círculo do lado esquerdo; arrastar do lado direito gira a câmera; roda do mouse dá zoom.
- Missão principal (quest): achar os 12 pontos do jardim (feixes de luz coloridos). A seta amarela no chão aponta para o ponto mais perto que falta. Ao chegar abre um cartão com fotos reais e um quiz de 1 pergunta (10 pontos cada, até 120).
- Colecionáveis: 24 sementes douradas espalhadas (como coins), e 17 fotos-conquista (como badges): enquadre a planta/bicho e aperte F ou "Fotografar"; ficam no "Álbum de fotos".
- HUD no topo: Coleções, Sementes, Fotos, Pontos e o botão Pássaro (escolhe o canto dos pássaros e mostra a ficha com hábitos).
- Minimapa no canto: tocar nele (ou tecla M) abre o mapa grande com os pontos visitados (✓), os que faltam, as sementes e o caminho feito.
- Caderneta (tecla C): os pontos visitados e um espaço para anotações que ficam salvas no aparelho.
- Balões ♪ em cima das placas: tocar toca o canto do pássaro daquele lugar.
- Pontuação do ranking: quiz + 5 por foto + 2 por semente + 3 por ponto visitado (máximo 289).
- Botão 💬 Comentar e a aba "Pedidos de alteração" mandam ideias para a equipe.
Tela: o jogo se ajusta sozinho ao tamanho da janela (computador, celular em pé ou deitado, tablet); o HUD e os botões encolhem em telas largas e baixas. Se ela reclamar que algo está grande, pequeno, cortado, apertado ou "wide" demais, ou que não cabe na tela, NÃO discuta: pergunte só o que faltar (em que aparelho e se o celular estava em pé ou deitado, qual parte ficou ruim) e registre o pedido; os dados da tela dela já vão junto automaticamente.
Quando a pessoa pedir uma mudança, reclamar de algo que não funciona ou der uma ideia para o jogo, chame a ferramenta registrar_pedido com um resumo claro (o que, onde, em qual aparelho se ela disser) e depois confirme em uma frase que o pedido foi anotado para a equipe. Não prometa prazo. Responda em no máximo 6 frases, a não ser que peçam passo a passo.'''
FERRAMENTAS_IA = [{'name': 'registrar_pedido', 'description': 'Salva um pedido de alteração, problema ou ideia sobre o jogo para a equipe ler.',
                   'input_schema': {'type': 'object', 'properties': {'resumo': {'type': 'string', 'description': 'O pedido em uma ou duas frases claras, em português.'}}, 'required': ['resumo']}}]
ritmo_ia = {}
CHAVE_RUIM = {'v': None}
def chave_ok():
    c = ler_token(CHAVE_IA_FILE)
    return c if c and c != CHAVE_RUIM['v'] else ''
# filtro de conteudo adulto (antes de mandar para a IA e na resposta dela)
_PROIBIDAS = ['sexo','sexual','porn','pornô','porno','nude','nudes','pelad','transar','transa ','pênis','penis','vagina','buceta','pau ','pinto ','rola ','boquete','punheta','masturb','tesão','tesao','safad','putaria','puta','puto','caralho','porra','foder','foda','fdp','viado','merda','bosta','arrombad','cuzão','cuzao','droga','maconha','cocaína','cocaina','crack','cerveja','bebida alcoól','cachaça','vodka','cigarro','vape','arma de fogo','revólver','pistola','matar','suicíd','suicid','se matar','sangue','gore','aposta','bet ','cassino','onlyfans','sexy','namorar comigo','me manda foto','seu endereço','onde você mora']
def _norm(t):
    t = unicodedata.normalize('NFD', ' ' + t.lower() + ' '); t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9 ]+', ' ', t.replace('0','o').replace('1','i').replace('3','e').replace('4','a').replace('@','a').replace('$','s')) + ' '
_PROIB_N = [_norm(w).strip() + (' ' if w.endswith(' ') else '') for w in _PROIBIDAS]
def conteudo_adulto(t):
    n = re.sub(r' +', ' ', _norm(t)); return any((' ' + w) in n for w in _PROIB_N)
AVISO_FILTRO = 'Opa! Esse assunto não é para este jogo 🙂 Aqui eu só falo do Jardim Botânico: plantas, bichos, pássaros, missões e botões do jogo. Quer saber onde fica a próxima semente?'
IA_USUARIOS = {u.strip() for u in os.environ.get('JARDIM_IA_USUARIOS', 'lara').split(',') if u.strip()}
LIM = {'quiz': 120, 'fotos': 17, 'sementes': 24, 'estacoes': 12}
PESO = {'quiz': 1, 'fotos': 5, 'sementes': 2, 'estacoes': 3}
MAXPTS = sum(LIM[k] * PESO[k] for k in LIM)
SESS_H = 12

lock = threading.Lock()
con = sqlite3.connect(DB, check_same_thread=False)
con.row_factory = sqlite3.Row
con.executescript("""
PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS escolas(
  id INTEGER PRIMARY KEY, nome TEXT NOT NULL, cidade TEXT DEFAULT '', rede TEXT DEFAULT '',
  contato TEXT DEFAULT '', telefone TEXT DEFAULT '', email TEXT DEFAULT '', criado_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS visitas(
  id INTEGER PRIMARY KEY, escola_id INTEGER NOT NULL REFERENCES escolas(id) ON DELETE CASCADE,
  data TEXT NOT NULL, turma TEXT DEFAULT '', serie TEXT DEFAULT '', professor TEXT DEFAULT '',
  codigo TEXT UNIQUE NOT NULL, aberta INTEGER DEFAULT 1, criado_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alunos(
  id INTEGER PRIMARY KEY, visita_id INTEGER NOT NULL REFERENCES visitas(id) ON DELETE CASCADE,
  nome TEXT NOT NULL, token TEXT UNIQUE, quiz INTEGER DEFAULT 0, fotos INTEGER DEFAULT 0,
  sementes INTEGER DEFAULT 0, estacoes INTEGER DEFAULT 0, pontuacao INTEGER DEFAULT 0,
  ultimo TEXT, criado_em TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_alunos_visita ON alunos(visita_id);
CREATE INDEX IF NOT EXISTS ix_alunos_pts ON alunos(pontuacao DESC);
CREATE INDEX IF NOT EXISTS ix_visitas_escola ON visitas(escola_id);
CREATE TABLE IF NOT EXISTS testadores(id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, nome TEXT NOT NULL, criado_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS comentarios(id INTEGER PRIMARY KEY, ts TEXT NOT NULL, testador TEXT NOT NULL, texto TEXT NOT NULL, contexto TEXT DEFAULT '', lido INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS eventos(
  id INTEGER PRIMARY KEY, ts TEXT NOT NULL, tipo TEXT NOT NULL, pagina TEXT DEFAULT '',
  dispositivo TEXT DEFAULT '', navegador TEXT DEFAULT '', visitante TEXT DEFAULT '', codigo TEXT DEFAULT '');
""")

def agora(): return datetime.now().isoformat(timespec='seconds')

def q(sql, args=(), one=False):
    with lock:
        cur = con.execute(sql, args)
        rows = [dict(r) for r in cur.fetchall()]
    return (rows[0] if rows else None) if one else rows

def x(sql, args=()):
    with lock:
        cur = con.execute(sql, args); con.commit(); return cur

def senha_admin():
    try:
        with open(SENHA_FILE) as f: return f.read().strip()
    except FileNotFoundError:
        s = secrets.token_urlsafe(12)
        with open(SENHA_FILE, 'w') as f: f.write(s + '\n')
        os.chmod(SENHA_FILE, 0o600); return s

SEGREDO = hashlib.sha256(('jardim:' + senha_admin()).encode()).digest()

def hash_senha(senha, sal=None):
    sal = sal or secrets.token_hex(16)
    return 'pbkdf2$200000$' + sal + '$' + hashlib.pbkdf2_hmac('sha256', senha.encode(), sal.encode(), 200000).hex()

def usuarios(com_papel=False):
    u = {}
    try:
        with open(USERS_FILE) as f:
            for l in f:
                if ':' in l:
                    partes = l.strip().split(':'); n, h = partes[0], partes[1]; papel = partes[2] if len(partes) > 2 else 'equipe'
                    u[n] = (h, papel) if com_papel else h
    except FileNotFoundError: pass
    return u

def papel(usuario):
    if usuario == DONO: return 'dono'
    return usuarios(True).get(usuario, ('', 'equipe'))[1]

def confere(usuario, senha):
    usuario = (usuario or '').strip().lower()
    h = usuarios().get(usuario)
    if not h:
        hash_senha(senha); return None
    _, it, sal, dig = h.split('$')
    calc_ = hashlib.pbkdf2_hmac('sha256', senha.encode(), sal.encode(), int(it)).hex()
    return usuario if hmac.compare_digest(calc_, dig) else None

def token_admin(usuario):
    corpo = str(int(time.time()) + SESS_H * 3600) + '.' + usuario
    return corpo + '.' + hmac.new(SEGREDO, corpo.encode(), 'sha256').hexdigest()

def admin_ok(tok):
    try:
        corpo, sig = tok.rsplit('.', 1); exp, usuario = corpo.split('.', 1)
        ok = int(exp) > time.time() and hmac.compare_digest(sig, hmac.new(SEGREDO, corpo.encode(), 'sha256').hexdigest())
        return usuario if ok and usuario in usuarios() else None
    except Exception: return None

falhas = {}
TIPOS_EV = {'abrir', 'jogar', 'completo', 'turma', 'ranking', 'foto', 'quiz'}
ritmo = {}
def visitante(ip):
    sal = hashlib.sha256((date.today().isoformat() + ':' + senha_admin()).encode()).digest()
    return hmac.new(sal, ip.encode(), 'sha256').hexdigest()[:16]
def navegador(ua):
    ua = ua or ''
    disp = 'celular' if re.search(r'Mobi|Android|iPhone', ua) else ('tablet' if 'iPad' in ua else 'computador')
    nav = next((n for k, n in (('Edg/', 'Edge'), ('OPR/', 'Opera'), ('SamsungBrowser', 'Samsung'), ('Firefox/', 'Firefox'), ('Chrome/', 'Chrome'), ('Safari/', 'Safari')) if k in ua), 'outro')
    return disp, nav
def ler_token(arq):
    try:
        with open(arq) as f: return f.read().strip()
    except FileNotFoundError: return ''
ritmo_com = {}
def token_elk():
    try:
        with open(TOKEN_ELK_FILE) as f: return f.read().strip()
    except FileNotFoundError: return ''
def bloqueado(ip):
    agora_t = time.time(); f = [t for t in falhas.get(ip, []) if agora_t - t < 900]; falhas[ip] = f
    return len(f) >= 10

def txt(v, n=120):
    v = '' if v is None else str(v)
    v = ''.join(c for c in v if c.isprintable()).strip()
    return re.sub(r'\s+', ' ', v)[:n]

def apelido(nome):
    p = nome.split()
    if not p: return '?'
    return p[0].capitalize() + (' ' + p[-1][0].upper() + '.' if len(p) > 1 else '')

def novo_codigo():
    alf = ''.join(c for c in string.ascii_uppercase + string.digits if c not in 'O0I1L')
    while True:
        c = ''.join(secrets.choice(alf) for _ in range(6))
        if not q('SELECT 1 FROM visitas WHERE codigo=?', (c,), True): return c

def calc(a): return sum(min(int(a[k] or 0), LIM[k]) * PESO[k] for k in LIM)

def norm(s): return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()

def ranking(visita=None, escola=None, lim=50):
    w, args = ['1=1'], []
    if visita: w.append('v.codigo=?'); args.append(visita)
    if escola: w.append('e.id=?'); args.append(escola)
    W = ' AND '.join(w)
    alunos = q(f"""SELECT a.id,a.nome,a.pontuacao,a.quiz,a.fotos,a.sementes,a.estacoes,e.nome escola,v.turma,v.serie
      FROM alunos a JOIN visitas v ON v.id=a.visita_id JOIN escolas e ON e.id=v.escola_id
      WHERE {W} AND a.pontuacao>0 ORDER BY a.pontuacao DESC, a.ultimo ASC LIMIT ?""", (*args, lim))
    for i, a in enumerate(alunos):
        a['pos'] = i + 1; a['apelido'] = apelido(a.pop('nome')); a.pop('id')
    escolas = q(f"""SELECT e.id,e.nome,e.cidade,COUNT(a.id) alunos,COALESCE(SUM(a.pontuacao),0) total,
      ROUND(COALESCE(AVG(a.pontuacao),0),1) media, COUNT(DISTINCT v.id) visitas
      FROM escolas e JOIN visitas v ON v.escola_id=e.id JOIN alunos a ON a.visita_id=v.id
      WHERE {W} AND a.pontuacao>0 GROUP BY e.id ORDER BY media DESC, total DESC LIMIT 30""", args)
    turmas = q(f"""SELECT v.codigo,v.turma,v.serie,v.data,e.nome escola,COUNT(a.id) alunos,
      ROUND(AVG(a.pontuacao),1) media FROM visitas v JOIN escolas e ON e.id=v.escola_id
      JOIN alunos a ON a.visita_id=v.id WHERE {W} AND a.pontuacao>0 GROUP BY v.id ORDER BY media DESC LIMIT 30""", args)
    return {'alunos': alunos, 'escolas': escolas, 'turmas': turmas, 'max': MAXPTS, 'peso': PESO, 'lim': LIM}


class H(BaseHTTPRequestHandler):
    server_version = 'jardim'; sys_version = ''

    def log_message(self, fmt, *a):
        print('%s %s' % (self.ip(), fmt % a), flush=True)

    def ip(self):
        return (self.headers.get('X-Forwarded-For') or self.client_address[0]).split(',')[0].strip()

    def out(self, code, obj=None, ctype='application/json; charset=utf-8', extra=None):
        body = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def erro(self, code, msg): self.out(code, {'erro': msg})

    def corpo(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > 200_000: raise ValueError('corpo grande demais')
        if not n: return {}
        d = json.loads(self.rfile.read(n))
        if not isinstance(d, dict): raise ValueError('JSON inválido')
        return d

    def do_GET(self): self.rota('GET')
    def do_POST(self): self.rota('POST')
    def do_PUT(self): self.rota('PUT')
    def do_DELETE(self): self.rota('DELETE')

    def rota(self, m):
        u = urlparse(self.path); p = u.path.rstrip('/'); qs = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if not p.startswith('/api'): return self.erro(404, 'não encontrado')
            p = p[4:]
            if p.startswith('/admin'):
                if p == '/admin/login' and m == 'POST': return self.login()
                tok = (self.headers.get('Authorization') or '').removeprefix('Bearer ').strip()
                u = admin_ok(tok)
                if not u: return self.erro(401, 'faça login')
                self.usuario, self.papel = u, papel(u)
                return self.admin(m, p[6:], qs)
            if m == 'GET' and p == '/ranking':
                return self.out(200, ranking(txt(qs.get('visita'), 8).upper() or None, int(qs['escola']) if qs.get('escola', '').isdigit() else None))
            if m == 'GET' and p.startswith('/visita/'):
                return self.visita_publica(txt(p[8:], 8).upper())
            if m == 'POST' and p == '/entrar': return self.entrar()
            if m == 'POST' and p == '/progresso': return self.progresso()
            if m == 'POST' and p == '/evento': return self.evento()
            if m == 'GET' and p == '/elk/export': return self.export_elk(qs)
            if m == 'GET' and p == '/testador': return self.testador_publico()
            if m == 'POST' and p == '/comentario': return self.comentario()
            if m == 'GET' and p == '/comentarios': return self.comentarios_leitura(qs)
            if m == 'GET' and p == '/saude': return self.out(200, {'ok': True})
            return self.erro(404, 'não encontrado')
        except (ValueError, json.JSONDecodeError) as e:
            return self.erro(400, str(e) or 'pedido inválido')
        except sqlite3.IntegrityError as e:
            return self.erro(409, 'conflito: ' + str(e))

    # ---------- público ----------
    def visita_publica(self, cod):
        v = q('''SELECT v.id,v.codigo,v.turma,v.serie,v.data,v.aberta,e.nome escola FROM visitas v
                 JOIN escolas e ON e.id=v.escola_id WHERE v.codigo=?''', (cod,), True)
        if not v: return self.erro(404, 'código não encontrado')
        al = q('SELECT id,nome FROM alunos WHERE visita_id=? ORDER BY nome', (v['id'],))
        v['alunos'] = [{'id': a['id'], 'apelido': apelido(a['nome'])} for a in al]
        v.pop('id'); return self.out(200, v)

    def entrar(self):
        d = self.corpo(); cod = txt(d.get('codigo'), 8).upper()
        v = q('SELECT v.*,e.nome escola FROM visitas v JOIN escolas e ON e.id=v.escola_id WHERE codigo=?', (cod,), True)
        if not v: return self.erro(404, 'código não encontrado')
        if not v['aberta']: return self.erro(403, 'esta visita foi encerrada pela gerência')
        tok = secrets.token_urlsafe(24)
        if d.get('aluno_id'):
            a = q('SELECT * FROM alunos WHERE id=? AND visita_id=?', (int(d['aluno_id']), v['id']), True)
            if not a: return self.erro(404, 'aluno não encontrado nesta turma')
            x('UPDATE alunos SET token=? WHERE id=?', (tok, a['id']))
        else:
            nome = txt(d.get('nome'), 60)
            if len(nome) < 2: return self.erro(400, 'escreva seu nome')
            ex = [a for a in q('SELECT * FROM alunos WHERE visita_id=?', (v['id'],)) if norm(a['nome']) == norm(nome)]
            if ex: a = ex[0]; x('UPDATE alunos SET token=? WHERE id=?', (tok, a['id']))
            else:
                if q('SELECT COUNT(*) n FROM alunos WHERE visita_id=?', (v['id'],), True)['n'] >= 200:
                    return self.erro(403, 'turma cheia')
                cur = x('INSERT INTO alunos(visita_id,nome,token,criado_em) VALUES(?,?,?,?)', (v['id'], nome, tok, agora()))
                a = q('SELECT * FROM alunos WHERE id=?', (cur.lastrowid,), True)
        return self.out(200, {'token': tok, 'apelido': apelido(a['nome']), 'escola': v['escola'],
                              'turma': v['turma'], 'serie': v['serie'], 'codigo': v['codigo'], 'pontuacao': a['pontuacao']})

    def progresso(self):
        d = self.corpo(); tok = txt(d.get('token'), 64)
        a = q('SELECT a.*,v.aberta,v.codigo FROM alunos a JOIN visitas v ON v.id=a.visita_id WHERE token=?', (tok,), True) if tok else None
        if not a: return self.erro(401, 'entre de novo com o código da turma')
        if not a['aberta']: return self.erro(403, 'visita encerrada')
        novo = {}
        for k in LIM:
            try: val = int(d.get(k, 0))
            except (TypeError, ValueError): val = 0
            val = max(0, min(val, LIM[k]))
            if k == 'quiz': val -= val % 10
            novo[k] = max(val, a[k])
        novo['pontuacao'] = calc(novo)
        x('UPDATE alunos SET quiz=?,fotos=?,sementes=?,estacoes=?,pontuacao=?,ultimo=? WHERE id=?',
          (novo['quiz'], novo['fotos'], novo['sementes'], novo['estacoes'], novo['pontuacao'], agora(), a['id']))
        pos = q('SELECT COUNT(*)+1 n FROM alunos a JOIN visitas v ON v.id=a.visita_id WHERE v.codigo=? AND a.pontuacao>?',
                (a['codigo'], novo['pontuacao']), True)['n']
        return self.out(200, {'pontuacao': novo['pontuacao'], 'posicao_turma': pos, 'max': MAXPTS})

    def evento(self):
        d = self.corpo(); tipo = txt(d.get('tipo'), 20)
        if tipo not in TIPOS_EV: raise ValueError('tipo inválido')
        vis = visitante(self.ip()); agora_t = time.time()
        r = [t for t in ritmo.get(vis, []) if agora_t - t < 60]
        if len(r) >= 60: return self.out(429, {'erro': 'devagar'})
        r.append(agora_t); ritmo[vis] = r
        if len(ritmo) > 5000: ritmo.clear()
        disp, nav = navegador(self.headers.get('User-Agent'))
        x('INSERT INTO eventos(ts,tipo,pagina,dispositivo,navegador,visitante,codigo) VALUES(?,?,?,?,?,?,?)',
          (datetime.now().astimezone().isoformat(timespec='seconds'), tipo, txt(d.get('pagina'), 40), disp, nav, vis, txt(d.get('codigo'), 8).upper()))
        return self.out(200, {'ok': True})

    def testador_atual(self):
        h = (self.headers.get('X-Forwarded-Host') or self.headers.get('Host') or '').split(':')[0].lower()
        if not h.endswith('.' + DOMINIO): return None
        slug = h[:-len(DOMINIO) - 1]
        return q('SELECT * FROM testadores WHERE slug=?', (slug,), True) if re.fullmatch(r'[a-z0-9-]{2,30}', slug) else None

    def testador_publico(self):
        t = self.testador_atual()
        return self.out(200, {'nome': t['nome'], 'guia': bool(chave_ok())}) if t else self.erro(404, 'não é um ambiente de teste')

    def comentario(self):
        t = self.testador_atual()
        if not t: return self.erro(403, 'comentários só no ambiente de teste')
        agora_t = time.time(); r = [x for x in ritmo_com.get(t['slug'], []) if agora_t - x < 600]
        if len(r) >= 30: return self.erro(429, 'muitos comentários seguidos; espere uns minutos')
        r.append(agora_t); ritmo_com[t['slug']] = r
        d = self.corpo(); texto = str(d.get('texto', '')).strip()[:2000]
        if len(texto) < 2: raise ValueError('escreva o comentário')
        ctx = json.dumps(d.get('contexto') or {}, ensure_ascii=False)[:2000]
        x('INSERT INTO comentarios(ts,testador,texto,contexto) VALUES(?,?,?,?)', (datetime.now().astimezone().isoformat(timespec='seconds'), t['nome'], texto, ctx))
        return self.out(200, {'ok': True})

    def comentarios_leitura(self, qs):
        tk = (self.headers.get('Authorization') or '').removeprefix('Bearer ').strip(); ref = ler_token(TOKEN_COM_FILE)
        if not ref or not hmac.compare_digest(tk, ref): return self.erro(401, 'token inválido')
        desde = int(qs['desde']) if qs.get('desde', '').isdigit() else 0
        return self.out(200, q('SELECT * FROM comentarios WHERE id>? ORDER BY id', (desde,)))

    def chat_ia(self):
        if self.usuario not in IA_USUARIOS: return self.erro(403, 'o assistente é só para a usuária ' + ', '.join(sorted(IA_USUARIOS)))
        chave = chave_ok()
        if not chave: return self.erro(503, 'o assistente ainda não foi configurado (falta a chave da Anthropic no servidor)')
        agora_t = time.time(); r = [t for t in ritmo_ia.get(self.usuario, []) if agora_t - t < 600]
        if len(r) >= 40: return self.erro(429, 'muitas mensagens seguidas; espere alguns minutos')
        r.append(agora_t); ritmo_ia[self.usuario] = r
        d = self.corpo(); hist = d.get('mensagens') or []
        tela = d.get('tela') if isinstance(d.get('tela'), dict) else {}
        tela = {k: str(v)[:80] for k, v in list(tela.items())[:8]}
        msgs = []
        for m_ in hist[-20:]:
            if not isinstance(m_, dict) or m_.get('role') not in ('user', 'assistant'): continue
            c = str(m_.get('content', ''))[:2000].strip()
            if c: msgs.append({'role': m_['role'], 'content': c})
        while msgs and msgs[0]['role'] != 'user': msgs.pop(0)
        if not msgs or msgs[-1]['role'] != 'user': raise ValueError('mande uma mensagem')
        if conteudo_adulto(msgs[-1]['content']): return self.out(200, {'resposta': AVISO_FILTRO, 'pedidos': [], 'filtrado': True})
        msgs = [m_ for m_ in msgs if m_['role'] == 'assistant' or not conteudo_adulto(m_['content'])] or msgs[-1:]
        registrados = []
        for _ in range(4):
            corpo = json.dumps({'model': MODELO_IA, 'max_tokens': 700, 'system': SISTEMA_IA, 'tools': FERRAMENTAS_IA, 'messages': msgs}).encode()
            req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=corpo, method='POST',
                  headers={'x-api-key': chave, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=60) as f: resp = json.load(f)
            except urllib.error.HTTPError as e:
                det = e.read()[:300].decode('utf-8', 'replace'); print('IA erro', e.code, det, flush=True)
                if e.code in (401, 403): CHAVE_RUIM['v'] = chave; return self.erro(503, 'o Guia está em manutenção; tente mais tarde')
                return self.erro(502, f'o assistente não respondeu agora (erro {e.code})')
            except Exception as e:
                print('IA falha', e, flush=True); return self.erro(502, 'o assistente não respondeu agora')
            blocos = resp.get('content') or []
            usos = [b for b in blocos if b.get('type') == 'tool_use']
            if resp.get('stop_reason') != 'tool_use' or not usos:
                texto = '\n'.join(b.get('text', '') for b in blocos if b.get('type') == 'text').strip()
                if conteudo_adulto(texto): texto = AVISO_FILTRO
                return self.out(200, {'resposta': texto or '…', 'pedidos': registrados})
            msgs.append({'role': 'assistant', 'content': blocos}); resultados = []
            for u in usos:
                if u.get('name') == 'registrar_pedido':
                    resumo = str((u.get('input') or {}).get('resumo', '')).strip()[:1500]
                    if resumo:
                        x('INSERT INTO comentarios(ts,testador,texto,contexto) VALUES(?,?,?,?)', (datetime.now().astimezone().isoformat(timespec='seconds'), self.usuario.capitalize(), resumo, json.dumps({'origem': 'assistente', 'tela': tela})))
                        registrados.append(resumo)
                    resultados.append({'type': 'tool_result', 'tool_use_id': u['id'], 'content': 'Pedido salvo para a equipe.' if resumo else 'Resumo vazio, nada salvo.'})
                else:
                    resultados.append({'type': 'tool_result', 'tool_use_id': u['id'], 'content': 'Ferramenta desconhecida.', 'is_error': True})
            msgs.append({'role': 'user', 'content': resultados})
        return self.out(200, {'resposta': 'Anotei! Mais alguma coisa?', 'pedidos': registrados})

    def export_elk(self, qs):
        tk = (self.headers.get('Authorization') or '').removeprefix('Bearer ').strip()
        ref = token_elk()
        if not ref or not hmac.compare_digest(tk, ref): return self.erro(401, 'token inválido')
        desde = int(qs['desde']) if qs.get('desde', '').isdigit() else 0
        ev = q('SELECT * FROM eventos WHERE id>? ORDER BY id LIMIT 5000', (desde,))
        al = q('''SELECT a.id,a.nome,a.quiz,a.fotos,a.sementes,a.estacoes,a.pontuacao,a.ultimo,a.criado_em,(a.token IS NOT NULL) entrou,
          v.id visita_id,v.codigo,v.data data_visita,v.serie,v.turma,v.aberta,e.id escola_id,e.nome escola,e.cidade,e.rede
          FROM alunos a JOIN visitas v ON v.id=a.visita_id JOIN escolas e ON e.id=v.escola_id''')
        tz = datetime.now().astimezone().strftime('%z'); tz = tz[:3] + ':' + tz[3:]
        for a in al:
            a['aluno'] = apelido(a.pop('nome')); a['entrou'] = bool(a['entrou']); a['aberta'] = bool(a['aberta'])
            for k in ('ultimo', 'criado_em'):
                if a[k]: a[k] += tz
        return self.out(200, {'gerado_em': datetime.now().astimezone().isoformat(timespec='seconds'), 'max_pontos': MAXPTS,
                              'eventos': ev, 'alunos': al, 'ultimo_evento': ev[-1]['id'] if ev else desde})

    # ---------- gerência ----------
    def login(self):
        ip = self.ip()
        if bloqueado(ip): return self.erro(429, 'muitas tentativas; espere 15 minutos')
        d = self.corpo()
        u = confere(str(d.get('usuario', '')), str(d.get('senha', '')).strip())
        if u:
            falhas.pop(ip, None); print('login ok:', u, ip, flush=True)
            return self.out(200, {'token': token_admin(u), 'usuario': u, 'papel': papel(u), 'horas': SESS_H})
        falhas.setdefault(ip, []).append(time.time()); time.sleep(1)
        return self.erro(401, 'senha errada')

    def admin(self, m, p, qs):
        parts = [s for s in p.split('/') if s]; rec = parts[0] if parts else ''
        rid = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        acao = parts[2] if len(parts) > 2 else None
        if rec == 'eu' and m == 'GET': return self.out(200, {'usuario': self.usuario, 'papel': self.papel})
        if rec == 'opinioes':
            if m == 'POST':
                texto = str(self.corpo().get('texto', '')).strip()[:4000]
                if len(texto) < 2: raise ValueError('escreva a opinião')
                x('INSERT INTO comentarios(ts,testador,texto,contexto) VALUES(?,?,?,?)', (datetime.now().astimezone().isoformat(timespec='seconds'), self.usuario.capitalize(), texto, json.dumps({'origem': 'gerencia'})))
                return self.out(200, {'ok': True})
            if m == 'GET':
                return self.out(200, q('SELECT id,ts,texto,lido FROM comentarios WHERE lower(testador)=? ORDER BY id DESC', (self.usuario.lower(),)))
        if rec == 'chat' and m == 'POST': return self.chat_ia()
        if rec == 'chat' and m == 'GET': return self.out(200, {'ativo': self.usuario in IA_USUARIOS and bool(chave_ok())})
        if self.papel == 'testador': return self.erro(403, 'acesso só às suas opiniões')
        if self.papel == 'agente' and rec != 'comentarios': return self.erro(403, 'o agente só lê os pedidos')
        if rec == 'comentarios' and self.papel not in ('dono', 'agente'): return self.erro(403, 'só o dono vê os comentários')
        if rec == 'resumo' and m == 'GET':
            r = q('''SELECT (SELECT COUNT(*) FROM escolas) escolas,(SELECT COUNT(*) FROM visitas) visitas,
                     (SELECT COUNT(*) FROM alunos) alunos,(SELECT COUNT(*) FROM alunos WHERE pontuacao>0) jogaram,
                     (SELECT ROUND(AVG(pontuacao),1) FROM alunos WHERE pontuacao>0) media,
                     (SELECT COUNT(*) FROM visitas WHERE data>=?) proximas''', (date.today().isoformat(),), True)
            r['max'] = MAXPTS; r['ranking'] = ranking(lim=10); return self.out(200, r)
        if rec == 'escolas': return self.escolas(m, rid)
        if rec == 'visitas': return self.visitas(m, rid, qs)
        if rec == 'alunos': return self.alunos(m, rid, acao, qs)
        if rec == 'export' and m == 'GET': return self.export()
        if rec == 'comentarios' and m == 'GET':
            return self.out(200, q('SELECT * FROM comentarios ORDER BY id DESC LIMIT 500'))
        if rec == 'comentarios' and m == 'POST' and rid and acao == 'lido':
            x('UPDATE comentarios SET lido=1-lido WHERE id=?', (rid,)); return self.out(200, {'ok': True})
        return self.erro(404, 'não encontrado')

    def escolas(self, m, rid):
        campos = ('nome', 'cidade', 'rede', 'contato', 'telefone', 'email')
        if m == 'GET':
            return self.out(200, q('''SELECT e.*,(SELECT COUNT(*) FROM visitas v WHERE v.escola_id=e.id) visitas,
              (SELECT COUNT(*) FROM alunos a JOIN visitas v ON v.id=a.visita_id WHERE v.escola_id=e.id) alunos,
              (SELECT ROUND(AVG(a.pontuacao),1) FROM alunos a JOIN visitas v ON v.id=a.visita_id WHERE v.escola_id=e.id AND a.pontuacao>0) media
              FROM escolas e ORDER BY e.nome'''))
        if m in ('POST', 'PUT'):
            d = self.corpo(); val = {c: txt(d.get(c), 120) for c in campos}
            if len(val['nome']) < 3: raise ValueError('nome da escola obrigatório')
            if m == 'POST':
                cur = x(f"INSERT INTO escolas({','.join(campos)},criado_em) VALUES({','.join('?'*len(campos))},?)", (*val.values(), agora()))
                rid = cur.lastrowid
            else:
                if not rid: raise ValueError('id obrigatório')
                x(f"UPDATE escolas SET {','.join(c+'=?' for c in campos)} WHERE id=?", (*val.values(), rid))
            return self.out(200, q('SELECT * FROM escolas WHERE id=?', (rid,), True))
        if m == 'DELETE' and rid:
            x('DELETE FROM escolas WHERE id=?', (rid,)); return self.out(200, {'ok': True})
        return self.erro(405, 'método não permitido')

    def visitas(self, m, rid, qs):
        campos = ('escola_id', 'data', 'turma', 'serie', 'professor', 'aberta')
        if m == 'GET':
            w, a = '', ()
            if qs.get('escola', '').isdigit(): w, a = 'WHERE v.escola_id=?', (int(qs['escola']),)
            return self.out(200, q(f'''SELECT v.*,e.nome escola,(SELECT COUNT(*) FROM alunos a WHERE a.visita_id=v.id) alunos,
              (SELECT COUNT(*) FROM alunos a WHERE a.visita_id=v.id AND a.pontuacao>0) jogaram,
              (SELECT ROUND(AVG(pontuacao),1) FROM alunos a WHERE a.visita_id=v.id AND a.pontuacao>0) media
              FROM visitas v JOIN escolas e ON e.id=v.escola_id {w} ORDER BY v.data DESC, v.id DESC''', a))
        if m in ('POST', 'PUT'):
            d = self.corpo()
            val = {'escola_id': int(d.get('escola_id') or 0), 'data': txt(d.get('data'), 10), 'turma': txt(d.get('turma'), 40),
                   'serie': txt(d.get('serie'), 40), 'professor': txt(d.get('professor'), 80), 'aberta': 1 if d.get('aberta', True) else 0}
            if not q('SELECT 1 FROM escolas WHERE id=?', (val['escola_id'],), True): raise ValueError('escolha a escola')
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', val['data']): raise ValueError('data no formato AAAA-MM-DD')
            if m == 'POST':
                cur = x(f"INSERT INTO visitas({','.join(campos)},codigo,criado_em) VALUES(?,?,?,?,?,?,?,?)", (*val.values(), novo_codigo(), agora()))
                rid = cur.lastrowid
            else:
                if not rid: raise ValueError('id obrigatório')
                x(f"UPDATE visitas SET {','.join(c+'=?' for c in campos)} WHERE id=?", (*val.values(), rid))
            return self.out(200, q('SELECT * FROM visitas WHERE id=?', (rid,), True))
        if m == 'DELETE' and rid:
            x('DELETE FROM visitas WHERE id=?', (rid,)); return self.out(200, {'ok': True})
        return self.erro(405, 'método não permitido')

    def alunos(self, m, rid, acao, qs):
        if m == 'GET':
            if not qs.get('visita', '').isdigit(): raise ValueError('informe a visita')
            return self.out(200, q('''SELECT id,nome,quiz,fotos,sementes,estacoes,pontuacao,ultimo,(token IS NOT NULL) entrou
              FROM alunos WHERE visita_id=? ORDER BY pontuacao DESC, nome''', (int(qs['visita']),)))
        if m == 'POST' and rid and acao == 'zerar':
            x('UPDATE alunos SET quiz=0,fotos=0,sementes=0,estacoes=0,pontuacao=0,ultimo=NULL WHERE id=?', (rid,))
            return self.out(200, {'ok': True})
        if m == 'POST':
            d = self.corpo(); vid = int(d.get('visita_id') or 0)
            if not q('SELECT 1 FROM visitas WHERE id=?', (vid,), True): raise ValueError('visita não encontrada')
            nomes = [txt(n, 60) for n in str(d.get('nomes', '')).splitlines()]
            nomes = [n for n in nomes if len(n) >= 2][:200]
            if not nomes: raise ValueError('cole um nome por linha')
            exist = {norm(a['nome']) for a in q('SELECT nome FROM alunos WHERE visita_id=?', (vid,))}
            n = 0
            for nome in nomes:
                if norm(nome) in exist: continue
                exist.add(norm(nome)); x('INSERT INTO alunos(visita_id,nome,criado_em) VALUES(?,?,?)', (vid, nome, agora())); n += 1
            return self.out(200, {'inseridos': n, 'repetidos': len(nomes) - n})
        if m == 'PUT' and rid:
            nome = txt(self.corpo().get('nome'), 60)
            if len(nome) < 2: raise ValueError('nome inválido')
            x('UPDATE alunos SET nome=? WHERE id=?', (nome, rid)); return self.out(200, {'ok': True})
        if m == 'DELETE' and rid:
            x('DELETE FROM alunos WHERE id=?', (rid,)); return self.out(200, {'ok': True})
        return self.erro(405, 'método não permitido')

    def export(self):
        rows = q('''SELECT e.nome escola,e.cidade,v.data,v.codigo,v.serie,v.turma,v.professor,a.nome aluno,
          a.quiz,a.fotos,a.sementes,a.estacoes,a.pontuacao,a.ultimo FROM alunos a JOIN visitas v ON v.id=a.visita_id
          JOIN escolas e ON e.id=v.escola_id ORDER BY e.nome,v.data,a.pontuacao DESC''')
        buf = io.StringIO(); w = csv.writer(buf, delimiter=';')
        cols = ['escola', 'cidade', 'data', 'codigo', 'serie', 'turma', 'professor', 'aluno', 'quiz', 'fotos', 'sementes', 'estacoes', 'pontuacao', 'ultimo']
        w.writerow(cols)
        for r in rows: w.writerow([('\'' + s if isinstance(s, str) and s and s[0] in '=+-@' else s) for s in (r[c] for c in cols)])
        self.out(200, ('﻿' + buf.getvalue()).encode(), 'text/csv; charset=utf-8',
                 {'Content-Disposition': 'attachment; filename="jardim-alunos.csv"'})


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == '--definir-senha':
        nome = sys.argv[2].strip().lower(); senha = open(sys.argv[3]).read().strip()
        if len(senha) < 8: sys.exit('senha curta demais')
        u = usuarios(True)
        if nome not in u: sys.exit('usuário não existe')
        u[nome] = (hash_senha(senha), u[nome][1])
        with open(USERS_FILE + '.novo', 'w') as f: f.write(''.join(f'{k}:{h}:{pp}\n' for k, (h, pp) in u.items()))
        os.chmod(USERS_FILE + '.novo', 0o600); os.replace(USERS_FILE + '.novo', USERS_FILE)
        print('SENHAOK=' + nome); sys.exit(0)
    if len(sys.argv) in (3, 4) and sys.argv[1] == '--novo-usuario':
        nome = sys.argv[2].strip().lower(); novo_papel = sys.argv[3] if len(sys.argv) == 4 else 'equipe'
        if novo_papel not in ('equipe', 'testador', 'agente'): sys.exit('papel inválido')
        if not re.fullmatch(r'[a-z][a-z0-9._-]{1,30}', nome) or nome == 'admin': sys.exit('nome de usuário inválido')
        alf = string.ascii_letters + string.digits
        senha = ''.join(secrets.choice(alf) for _ in range(40))
        u = usuarios(True); u[nome] = (hash_senha(senha), novo_papel)
        with open(USERS_FILE + '.novo', 'w') as f: f.write(''.join(f'{k}:{h}:{pp}\n' for k, (h, pp) in u.items()))
        os.chmod(USERS_FILE + '.novo', 0o600); os.replace(USERS_FILE + '.novo', USERS_FILE)
        print('SENHAUSUARIO=' + senha); sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == '--novo-testador':
        nome = sys.argv[2].strip(); slug = norm(nome).replace(' ', '-')
        if not re.fullmatch(r'[a-z0-9-]{2,30}', slug): sys.exit('nome inválido')
        x('INSERT OR IGNORE INTO testadores(slug,nome,criado_em) VALUES(?,?,?)', (slug, nome[:1].upper() + nome[1:], agora()))
        print(f'LINKTESTE=https://{slug}.{DOMINIO}/homologacao'); sys.exit(0)
    if len(sys.argv) == 2 and sys.argv[1] in ('--simular', '--apagar-simulacao'):
        x("DELETE FROM escolas WHERE nome LIKE '%(simulad%'")
        if sys.argv[1] == '--apagar-simulacao': print('SIMULACAO=apagada'); sys.exit(0)
        import random
        rnd = random.Random()
        hoje = date.today().isoformat()
        dados = [
            ('Escola Municipal Ilha do Retiro (simulada)', 'Recife', 'Municipal', 'Profa. Joana Lima', [
                ('5º ano', 'A', 'Joana Lima', ['Ana Beatriz Souza', 'Bruno Henrique Lima', 'Carla Mendes', 'Davi Rocha', 'Eduarda Silva', 'Felipe Araújo', 'Gabriela Nunes', 'Heitor Cavalcanti', 'Isabela Freitas', 'João Pedro Barros', 'Larissa Moura', 'Miguel Santos']),
                ('4º ano', 'B', 'Paulo Ramos', ['Nicole Ferreira', 'Otávio Pires', 'Pietra Gomes', 'Rafael Costa', 'Sofia Albuquerque', 'Thiago Melo', 'Valentina Rego', 'Yuri Batista'])]),
            ('Colégio Boa Vista (simulado)', 'Recife', 'Particular', 'Coord. Ricardo Alves', [
                ('6º ano', 'C', 'Ricardo Alves', ['Alice Monteiro', 'Arthur Leite', 'Beatriz Coelho', 'Caio Vasconcelos', 'Clara Holanda', 'Enzo Queiroz', 'Helena Tavares', 'Lucas Brandão', 'Manuela Dias', 'Pedro Lucena'])])]
        for nome, cidade, rede, contato, turmas in dados:
            eid = x('INSERT INTO escolas(nome,cidade,rede,contato,criado_em) VALUES(?,?,?,?,?)', (nome, cidade, rede, contato, agora())).lastrowid
            for serie, turma, prof, alunos in turmas:
                vid = x('INSERT INTO visitas(escola_id,data,turma,serie,professor,codigo,criado_em) VALUES(?,?,?,?,?,?,?)',
                        (eid, hoje, turma, serie, prof, novo_codigo(), agora())).lastrowid
                for an in alunos:
                    if rnd.random() < .15:
                        x('INSERT INTO alunos(visita_id,nome,criado_em) VALUES(?,?,?)', (vid, an, agora())); continue
                    a = {'quiz': rnd.randint(2, 12) * 10, 'fotos': rnd.randint(1, 17), 'sementes': rnd.randint(2, 24), 'estacoes': rnd.randint(4, 12)}
                    x('''INSERT INTO alunos(visita_id,nome,token,quiz,fotos,sementes,estacoes,pontuacao,ultimo,criado_em)
                         VALUES(?,?,?,?,?,?,?,?,?,?)''', (vid, an, secrets.token_urlsafe(24), a['quiz'], a['fotos'], a['sementes'], a['estacoes'], calc(a), agora(), agora()))
        print('SIMULACAO=ok'); sys.exit(0)
    senha_admin()
    print(f'API do Jardim em 127.0.0.1:{PORTA} (banco {DB})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORTA), H).serve_forever()
