"""A small markdown -> HTML -> PDF renderer for the report draft (headings, lists, tables, bold, code, fenced blocks in two columns, images, block quotes):
    python render_md.py REPORT.md OUT.pdf [BROWSER.exe]      (a Chromium-based browser in headless mode prints the page; A4, 14 mm margins, 9.6 pt)
Prints the number of pages of the PDF."""
import html, os, re, subprocess, sys

CSS = """@page { size: A4; margin: 13mm 14mm; } body { font: 9.6pt/1.33 'Segoe UI', Arial, sans-serif; color: #111; }
h1 { font-size: 14pt; margin: 0 0 4pt; } h2 { font-size: 11pt; margin: 8pt 0 3pt; } p { margin: 3pt 0; } ul, ol { margin: 2pt 0 2pt 0; padding-left: 15pt; } li { margin: 1.2pt 0; }
table { border-collapse: collapse; font-size: 8.8pt; margin: 4pt 0; } td, th { border: 0.5pt solid #888; padding: 1.5pt 5pt; text-align: left; } code { font: 8.8pt Consolas, monospace; background: #f1f1f1; }
img { display: block; max-width: 100%; margin: 3pt auto 1pt; } img.f1 { max-height: 35mm; } img.f2 { max-height: 88mm; } blockquote { border: 1pt solid #b00; margin: 4pt 0; padding: 3pt 8pt; background: #fff4f4; } em { color: #444; } pre { font: 6.4pt/1.12 Consolas, monospace; background: #f6f6f6; padding: 3pt 5pt; margin: 3pt 0; column-count: 2; column-gap: 10pt; white-space: pre-wrap; }"""


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'!\[(.*?)\]\((.*?)\)', lambda m: '<img class="%s" src="%s">' % (m.group(1), m.group(2)), t)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t); t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t); t = re.sub(r'(?<![\w*])\*([^*]+)\*(?![\w*])', r'<em>\1</em>', t); return t


def convert(md):
    out = []; mode = None
    def close():
        nonlocal mode
        if mode: out.append('</%s>' % mode); mode = None
    pre = None
    for line in md.split('\n'):
        if line.strip().startswith('```'):
            if pre is None: close(); pre = []
            else: out.append('<pre>%s</pre>' % html.escape('\n'.join(pre), quote=False)); pre = None
            continue
        if pre is not None: pre.append(line); continue
        s = line.strip()
        if not s: close(); continue
        m = re.match(r'(#+) (.*)', s)
        if m: close(); out.append('<h%d>%s</h%d>' % (len(m.group(1)), inline(m.group(2)), len(m.group(1)))); continue
        if s.startswith('|'):
            cells = [c.strip() for c in s.strip('|').split('|')]
            if all(re.fullmatch(r':?-+:?', c) for c in cells): continue
            if mode != 'table': close(); out.append('<table>'); mode = 'table'; out.append('<tr>' + ''.join('<th>%s</th>' % inline(c) for c in cells) + '</tr>')
            else: out.append('<tr>' + ''.join('<td>%s</td>' % inline(c) for c in cells) + '</tr>')
            continue
        m = re.match(r'(-|\d+\.) (.*)', s)
        if m:
            kind = 'ul' if m.group(1) == '-' else 'ol'
            if mode != kind: close(); out.append('<%s>' % kind); mode = kind
            out.append('<li>%s</li>' % inline(m.group(2))); continue
        close()
        if s.startswith('>'): out.append('<blockquote>%s</blockquote>' % inline(s.lstrip('> '))); continue
        out.append('<p>%s</p>' % inline(s))
    close(); return '<!DOCTYPE html><html><head><meta charset="utf-8"><style>%s</style></head><body>%s</body></html>' % (CSS, '\n'.join(out))


if __name__ == '__main__':
    src, pdf = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); exe = sys.argv[3] if len(sys.argv) > 3 else r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
    if os.path.exists(pdf): os.remove(pdf)
    h = os.path.splitext(src)[0] + '.html'; open(h, 'w', encoding='utf-8').write(convert(open(src, encoding='utf-8').read()))
    subprocess.run([exe, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--user-data-dir=' + os.path.join(os.environ.get('TEMP', '.'), 'render_md_profile'), '--print-to-pdf=' + pdf, 'file:///' + h.replace('\\', '/')], check=True, timeout=120)
    import time
    for _ in range(60):                                                                    # the browser may return before the file is written
        if os.path.exists(pdf) and os.path.getsize(pdf) > 0: break
        time.sleep(0.5)
    d = open(pdf, 'rb').read(); n = [int(x) for x in re.findall(rb'/Type\s*/Pages[^>]*?/Count\s+(\d+)', d)] or [int(x) for x in re.findall(rb'/Count\s+(\d+)', d)]
    print('pages:', max(n) if n else len(re.findall(rb'/Type\s*/Page[^s]', d)))
