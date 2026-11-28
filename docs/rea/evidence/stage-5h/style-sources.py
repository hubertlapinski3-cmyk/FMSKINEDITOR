import sys, json
from pathlib import Path
sys.path.insert(0, r"%USERPROFILE%\Downloads\fm27-skin-editor")
from skin_editor import inspector

base = 'P3/0/4/0/0/0/0/0/0/0/1/0/0/0/0'
# Tactics base container under host 1
matches = inspector.call('find', {'query': 'layout-tile-base-container', 'visibleOnly': True, 'max': 20}, 8.0).get('matches', [])
tactics = next((m['path'] for m in matches if m['path'].startswith(base + '/1/')), None)
row = 'P3/0/4/0/0/0/0/0/0/0/1/0/0/0/0/4/0/0/0/0/0/4/2/0/0/0/0/0/0/0/1/3/0/0/0/1/0/0/0/0/0/1/0/0/0'
human = base + '/3'

def chain(path):
    parts = path.split('/')
    return ['/'.join(parts[:i]) for i in range(1, len(parts) + 1)]

out = {'elements': {}, 'common_sheets_found': []}
for name, path in (('tactics_base_container', tactics), ('firstteam_row_kobel', row), ('human_actions', human)):
    if not path:
        out['elements'][name] = {'error': 'not found'}
        continue
    levels = []
    for anc in chain(path):
        try:
            r = inspector.call('get_styles', {'path': anc}, 8.0)
        except Exception as e:
            levels.append({'path': anc, 'error': str(e)[:120]})
            continue
        sheets = []
        for s in r.get('sheets') or []:
            sheets += [x for x in (s.get('sheets') or []) if x not in sheets]
        levels.append({'path': anc, 'level': r.get('levelsUp'), 'label': r.get('label'), 'sheets': sheets})
        for bad in ('FigmaStyleVariables', 'SIStyles', 'IGEStyles'):
            if bad in sheets and bad not in out['common_sheets_found']:
                out['common_sheets_found'].append(bad)
    out['elements'][name] = {'path': path, 'levels': levels}
out['panel'] = 'P3/0/4/0 Panel#SquadScreen'
Path(r"%USERPROFILE%\Downloads\fm27-skin-editor\docs\rea\evidence\stage-5h\style-sources-squad.json").write_text(json.dumps(out, indent=1), encoding='utf-8')
print('common sheets found:', out['common_sheets_found'])
print('tactics:', tactics)
for k, v in out['elements'].items():
    names = []
    for l in v.get('levels', []):
        for s in l.get('sheets', []):
            if s not in names:
                names.append(s)
    print(k, 'sheets:', names)
