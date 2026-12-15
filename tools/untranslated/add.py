# add.py <ts> <json of [[context, source, translation], ...]> : 訳を足す（すでにあれば飛ばす）
import json, sys
from xml.sax.saxutils import escape
p, items = sys.argv[1], json.load(open(sys.argv[2]))
s = open(p, newline='', encoding='utf-8').read()
nl = '\r\n' if '\r\n' in s else '\n'
esc = lambda t: escape(t, {"'": "&apos;", '"': "&quot;"})
added = 0
for ctx, src, tr in items:
    msg = '    <message>' + nl + '        <source>' + esc(src) + '</source>' + nl + '        <translation>' + esc(tr) + '</translation>' + nl + '    </message>' + nl
    head = '<context>' + nl + '    <name>' + esc(ctx) + '</name>' + nl
    i = s.find(head)
    if i < 0:
        j = s.rfind('</TS>')
        s = s[:j] + head + msg + '</context>' + nl + s[j:]
        added += 1
        continue
    end = s.find('</context>', i)
    if '<source>' + esc(src) + '</source>' in s[i:end]:
        continue
    s = s[:end] + msg + s[end:]
    added += 1
open(p, 'w', newline='', encoding='utf-8').write(s)
import xml.dom.minidom
xml.dom.minidom.parse(p)
print(p.split('/')[-1], 'added', added)
