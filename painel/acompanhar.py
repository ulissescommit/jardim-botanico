#!/usr/bin/env python3
"""Mostra o andamento do Claude do RockUla (lê claude.jsonl). Não mostra segredos: só textos e comandos curtos."""
import json, os, re
D = '/root/jardim-elk'
linhas = []
try:
    with open(f'{D}/claude.jsonl') as f:
        for l in f:
            try: j = json.loads(l)
            except Exception: continue
            if j.get('type') == 'assistant':
                for c in j.get('message', {}).get('content', []):
                    if c.get('type') == 'text' and c['text'].strip(): linhas.append('CLAUDE: ' + c['text'].strip().replace('\n', ' ')[:300])
                    elif c.get('type') == 'tool_use':
                        cmd = c.get('input', {}).get('command') or c.get('input', {}).get('file_path') or ''
                        cmd = re.sub(r'(?i)(senha|password|token|pass)[=: ]+\S+', r'\1=***', str(cmd))
                        linhas.append(f"  > {c.get('name')}: {cmd.splitlines()[0][:150] if cmd else ''}")
            elif j.get('type') == 'result':
                linhas.append(f"RESULTADO ({j.get('subtype')}): " + str(j.get('result', ''))[-600:].replace('\n', ' '))
except FileNotFoundError:
    print('Ainda sem log.')
print('\n'.join(linhas[-40:]))
print('\nSITUACAO:', 'TERMINOU' if os.path.exists(f'{D}/claude.fim') else 'TRABALHANDO')
if os.path.exists(f'{D}/claude.err') and os.path.getsize(f'{D}/claude.err'): print('ERROS:', open(f'{D}/claude.err').read()[-500:])
