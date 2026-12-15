# 訳の無い文を列挙する（~/freecad-src/src に対して）: lupdate が拾う C++ と .ui、定数を経て tr() に渡る文字列、Python の translate。
# 出たものは add.py で UnifiedWording_ja.ts（本家の名前のまま）か Unified_ja.ts に足す。リリースの前に 0 件（名前だけの 3 件を除く）を確かめる。
import ast, glob, json, os, re, sys
import xml.etree.ElementTree as ET
os.chdir(os.path.expanduser('~/freecad-src/src'))
have = {}
for p in glob.glob('**/*_ja.ts', recursive=True):
    try: root = ET.parse(p).getroot()
    except Exception: continue
    for c in root.iter('context'):
        n = c.findtext('name')
        for m in c.iter('message'):
            t = m.find('translation'); s = m.findtext('source')
            ok = t is not None and ((t.text or '').strip() or t.find('numerusform') is not None)
            if ok: have[(n, s)] = t.text or 'numerus'
miss = []  # (kind, context, source, where)
# what lupdate finds in the C++ and .ui sources of the modules a person meets
import subprocess, tempfile
LUPDATE = os.environ.get('LUPDATE') or os.path.expanduser('~/freecad-src/.pixi/envs/default/lib/qt6/bin/lupdate')
tmp = tempfile.mkdtemp()
for name, dirs in [('FreeCAD', ['Gui', 'App', 'Base'])] + [(m, ['Mod/' + m]) for m in (
        'Sketcher', 'PartDesign', 'Part', 'Assembly', 'TechDraw', 'Measure', 'Unified', 'Spreadsheet', 'Material', 'Import', 'Mesh', 'MeshPart', 'Start')]:
    ts = os.path.join(tmp, name + '.ts')
    subprocess.run([LUPDATE, '-silent', '-no-obsolete', '-locations', 'none', '-extensions', 'cpp,h,ui'] + dirs + ['-ts', ts],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.path.exists(ts): continue
    for c in ET.parse(ts).getroot().iter('context'):
        ctx = c.findtext('name')
        for m in c.iter('message'):
            s = m.findtext('source')
            if s and (ctx, s) not in have: miss.append(('cpp', ctx, s, name))
# constexpr strings handed to tr()
for p in glob.glob('Mod/**/*.cpp', recursive=True) + glob.glob('Mod/**/*.h', recursive=True) + glob.glob('Gui/**/*.cpp', recursive=True) + glob.glob('Gui/**/*.h', recursive=True):
    if '/Unified/' not in p and not re.search(r'^(Gui|Mod/(Sketcher|Part|PartDesign|Assembly|TechDraw|Measure))/', p): continue
    try: text = open(p, encoding='utf-8', errors='replace').read()
    except Exception: continue
    for m in re.finditer(r'char\s*\*\s*(?:const\s+)?(\w+)\s*=\s*((?:"(?:[^"\\]|\\.)*"\s*)+);', text):
        var = m.group(1); s = ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(2)))
        if len(re.findall('[A-Za-z]{3,}', s)) < 2 or ' ' not in s: continue
        # anywhere among the arguments of tr() or translate(), also behind "a ? b : c"
        used = re.search(r'\btr\([^;]*\b' + var + r'\b', text) or re.search(r'translate\([^;]*\b' + var + r'\b', text)
        if used and not any(k[1] == s for k in have):
            miss.append(('constexpr', 'QObject', s, p))
# Python
def walk(p):
    try: tree = ast.parse(open(p, encoding='utf-8').read())
    except Exception as e: return
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ''
            if name in ('translate', 'QT_TRANSLATE_NOOP', 'T', 'tr') and len(node.args) >= 2 and all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in node.args[:2]):
                yield node.args[0].value, node.args[1].value, node.lineno
def walk1(p):
    """one-argument aliases (tr, T, _tr): the context is fixed in the file"""
    try: tree = ast.parse(open(p, encoding='utf-8').read())
    except Exception: return
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ('tr', 'T', '_tr', '_t') \
                and len(node.args) == 1 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            yield node.args[0].value, node.lineno
have_src = {k[1] for k in have}
for p in glob.glob('Mod/Unified/*.py'):
    if '/Test' in p: continue
    for s, line in walk1(p):
        if s not in have_src and re.search('[A-Za-z]{2}', s):
            miss.append(('py1', '?', s, '%s:%d' % (p, line)))
mods = sys.argv[1:] or ['Unified', 'Assembly', 'Measure', 'TechDraw', 'Part', 'PartDesign', 'Sketcher']
for mod in mods:
    for p in glob.glob('Mod/%s/**/*.py' % mod, recursive=True):
        if '/Test' in p or 'test' in os.path.basename(p).lower() or '/App/' in p and mod != 'Unified': continue
        for c, s, line in walk(p):
            if (c, s) not in have and s.strip() and re.search('[A-Za-z]{2}', s):
                miss.append(('py', c, s, '%s:%d' % (p, line)))
seen = set(); out = []
for k in miss:
    if (k[1], k[2]) in seen: continue
    seen.add((k[1], k[2])); out.append(k)
json.dump(out, open(os.environ.get('OUT', '/tmp/untranslated.json'), 'w'), ensure_ascii=False, indent=0)
from collections import Counter
print(len(out), Counter((k[0], k[3].split('/')[1] if '/' in k[3] else k[3]) for k in out).most_common(30))
