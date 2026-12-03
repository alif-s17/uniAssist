import json, re, sys
from pathlib import Path

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def norm(s):
    return (s or '').lower()

def has_repeated_field_group(text):
    # detect repeated Name: ... Name: or same field label sequence repeated
    labels = re.findall(r'\b(Name|Designation|Room|Email|Phone|PABX|Initial)\s*:', text, re.I)
    if not labels:
        return False
    # simple: any label appears 3+ times or Name appears twice
    counts = {}
    for l in labels:
        k=l.lower()
        counts[k]=counts.get(k,0)+1
    if counts.get('name',0)>=2: return True
    return any(v>=3 for v in counts.values())

def check_item(item, answer, sources, route, hits_texts=None):
    text = answer or ''
    tl = norm(text)
    ok = True
    reasons = []
    for s in item.get('expect_all', []):
        if norm(s) not in tl:
            ok=False; reasons.append(f'missing expect_all:{s}')
    if 'expect_any' in item:
        if not any(norm(s) in tl for s in item['expect_any']):
            ok=False; reasons.append('missing expect_any')
    for s in item.get('must_not', []):
        if norm(s) in tl:
            ok=False; reasons.append(f'has must_not:{s}')
    if item.get('no_repeated_fields') and has_repeated_field_group(text):
        ok=False; reasons.append('repeated_fields')
    if item.get('max_chars') and len(text) > item['max_chars']:
        ok=False; reasons.append(f'too_long:{len(text)}')
    if item.get('route') and route != item['route']:
        ok=False; reasons.append(f'route:{route}!={item["route"]}')
    return ok, reasons

# minimal self-test
if __name__ == '__main__':
    print('ok')
