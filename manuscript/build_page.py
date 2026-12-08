#!/usr/bin/env python3
"""Build manuscript/index.html, the manuscript as one page.

    .venv/bin/python manuscript/build_page.py

SKELETON.md becomes the article, with its contribution and a map of results, claims
and figures at the top. Each figure of figures/FIGURES.md, with its caption, follows
the section that first cites it. EVIDENCE.md and the rest of FIGURES.md follow as
appendices. Claim (C1), result (R1) and figure references become links, and each
claim lists where it is cited. Edit the Markdown and rebuild; never edit the page.
"""
from __future__ import annotations

import html
import re
import struct
from pathlib import Path
from string import Template

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
MD = MarkdownIt('commonmark').enable('table')
ANCHOR = {'SKELETON': 'top', 'EVIDENCE': 'evidence', 'FIGURES': 'figure-notes'}
SHORT = {'claims-we-do-not-make': 'Not claimed'}
SKIP = {'a', 'code', 'pre', 'h1', 'h2', 'h3', 'h4'}
NUM = r'\d+[a-f]?(?:–[a-f])?'
REF = re.compile(rf'(?P<fig>\bFigures?\s+{NUM}(?:(?:,\s*|\s+and\s+|–){NUM})*)'
                 r'|\bC(?P<c1>\d{1,2})–C(?P<c2>\d{1,2})\b|\bC(?P<c>\d{1,2})\b|\bR(?P<r>[0-5])\b')

cites: dict[str, list[tuple[str, str]]] = {}   # 'c3' or 'fig-4' -> [(anchor, label)], page order
figs_in: dict[str, list[int]] = {}             # anchor -> figures it cites, in order


def sections(text: str, level: int) -> list[tuple[str | None, str]]:
    """Split Markdown at headings of exactly this level, outside code fences."""
    out, head, buf, fence = [], None, [], False
    for line in text.splitlines():
        fence ^= line.startswith('```')
        if not fence and line.startswith('#' * level + ' '):
            out.append((head, '\n'.join(buf)))
            head, buf = line[level + 1:].strip(), []
        else:
            buf.append(line)
    return out + [(head, '\n'.join(buf))]


def field(body: str, name: str) -> str:
    """The text of a top-level '- **Name.**' bullet, its nested items joined."""
    m = re.search(rf'^- \*\*{name}\.\*\*(.*?)(?=^- \*\*|\Z)', body, re.S | re.M)
    lines = m[1].splitlines() if m else []
    return ' '.join(re.sub(r'^\s*- ', '', line).strip() for line in lines if line.strip())


def cite(key: str, where: tuple[str, str] | None) -> None:
    if where and where not in cites.setdefault(key, []):
        cites[key].append(where)
        if key.startswith('fig-'):
            figs_in.setdefault(where[0], []).append(int(key[4:]))


def refs(text: str, where: tuple[str, str] | None) -> str:
    def fig(m: re.Match) -> str:
        cite(f'fig-{m[1]}', where)
        return f'<a href="#fig-{m[1]}">{m[0]}</a>'

    def sub(m: re.Match) -> str:
        if m['fig']:
            numbers = re.findall(r'\d+', m['fig'])
            if len(numbers) == 1:                    # link "Figure 5" as a whole
                cite(f'fig-{numbers[0]}', where)
                return f'<a href="#fig-{numbers[0]}">{m[0]}</a>'
            return re.sub(r'(\d+)(?:[a-f](?:–[a-f])?)?', fig, m['fig'])
        if m['c1']:
            a, b = int(m['c1']), int(m['c2'])
            for k in range(a, b + 1):
                cite(f'c{k}', where)
            return f'<a href="#c{a}">C{a}</a>–<a href="#c{b}">C{b}</a>'
        if m['c']:
            cite(f'c{m["c"]}', where)
            return f'<a href="#c{m["c"]}">{m[0]}</a>'
        return f'<a href="#r{m["r"]}">{m[0]}</a>'
    return REF.sub(sub, text)


def table(m: re.Match) -> str:
    """Wrap a table to scroll; tables of four or more columns stack on phones."""
    t = m[0]
    heads = [html.unescape(re.sub(r'<[^>]+>', '', h)).strip() for h in re.findall(r'<th(?:\s[^>]*)?>(.*?)</th>', t, re.S)]
    if len(heads) < 4:
        return f'<div class="scroll">{t}</div>'

    def row(r: re.Match) -> str:
        it = iter(heads)
        return re.sub(r'<td', lambda _: f'<td data-l="{html.escape(next(it, ""))}"', r[0])
    t = re.sub(r'<tr>.*?</tr>', row, t, flags=re.S).replace('<table>', '<table class="stack">', 1)
    return f'<div class="scroll wide">{t}</div>'


def render(md: str, where: tuple[str, str] | None = None, inline: bool = False) -> str:
    h = MD.renderInline(md) if inline else MD.render(md)
    h = re.sub(r'href="(?:\.\./)?(?:figures/)?(SKELETON|EVIDENCE|FIGURES)\.md"',
               lambda m: f'href="#{ANCHOR[m[1]]}"', h)
    out, stack = [], []
    for part in re.split(r'(<[^>]+>)', h):
        tag = re.match(r'<(/?)([a-z0-9]+)', part)
        if tag and tag[2] in SKIP:
            stack.pop() if tag[1] else stack.append(tag[2])
        elif not part.startswith('<') and not stack:
            part = refs(part, where)
        out.append(part)
    h = re.sub(r'<table>.*?</table>', table, ''.join(out), flags=re.S)
    return (h.replace('<pre>', '<div class="code"><button class="copy" type="button">Copy</button><pre>')
             .replace('</pre>', '</pre></div>'))


def png_size(path: Path) -> tuple[int, int]:
    return struct.unpack('>II', path.read_bytes()[16:24])


def join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' and ' + items[-1]


def main() -> None:
    skeleton = (HERE / 'SKELETON.md').read_text()
    evidence = (HERE / 'EVIDENCE.md').read_text()
    figures_md = (HERE / 'figures' / 'FIGURES.md').read_text()

    (_, _), (h1, sk_body) = sections(skeleton, 1)
    title = h1.split(':')[0]
    sk = sections(sk_body, 2)
    preamble, sk = sk[0][1], sk[1:]
    (_, ev_body), = sections(evidence, 1)[1:]
    ev = sections(ev_body, 2)
    (_, fig_body), = sections(figures_md, 1)[1:]
    fg = sections(fig_body, 2)

    figs = {}
    for head, body in fg[1:]:
        n, ftitle = re.match(r'Figure (\d+)\. (.+)', head).groups()
        img = re.search(r'^!\[[^\]]*\]\(([^)]+)\)\s*$', body, re.M)
        figs[int(n)] = (ftitle, img[1], body[:img.start()] + body[img.end():])

    def figure(n: int) -> str:
        ftitle, src, caption = figs[n]
        where = (f'fig-{n}', f'Figure {n}')
        w, h = png_size(HERE / 'figures' / src)
        alt = html.escape(f'Figure {n}. {ftitle}')
        return (f'<figure class="plate" id="fig-{n}"><a class="zoom" href="figures/{src}" data-t="{alt}">'
                f'<img src="figures/{src}" alt="{alt}" width="{w}" height="{h}" loading="lazy"></a>'
                f'<figcaption><p class="ft"><b>Figure {n}.</b> {render(ftitle, where, inline=True)}</p>'
                f'{render(caption, where)}</figcaption></figure>')

    contribution = next(body for head, body in sk if head == 'Contribution')
    band_html = render(contribution, ('contribution', 'Contribution'))

    nav, article, placed, rows = [('contribution', 'Contribution')], [], set(), []

    def section(sid: str, heading: str, body: str, nav_to: str, level: int = 2, lab: bool = False,
                label: str | None = None) -> None:
        where = (sid, label or heading)
        inner = render(body, where)
        if lab:
            inner = f'<div class="lab">{inner}</div>'
        for n in figs_in.get(sid, []):
            if n not in placed:
                placed.add(n)
                inner += figure(n)
        article.append(f'<section id="{sid}" data-nav="{nav_to}"><h{level}>{heading}</h{level}>{inner}</section>')

    for head, body in sk:
        sid = re.sub(r'[^a-z0-9]+', '-', head.lower()).strip('-')
        if head == 'Contribution':
            continue
        if head != 'Results':
            nav.append((sid, SHORT.get(sid, head)))
            section(sid, html.escape(head), body, sid, lab=head == 'Terms')
            continue
        parts = sections(body, 3)
        section(sid, 'Results', parts[0][1], 'r0')
        for rhead, rbody in parts[1:]:
            rid, rtitle = rhead.split(' ', 1)
            r = rid.lower()
            nav.append((r, rid))
            section(r, f'<span class="rn">{rid}</span> {render(rtitle, inline=True)}', rbody, r, level=3,
                    lab=True, label=rid)
            claims = list(dict.fromkeys(int(c) for c in re.findall(r'\bC(\d+)\b', field(rbody, 'Evidence'))))
            rows.append((r, rid, rtitle, claims))
    missing = set(figs) - placed
    assert not missing, f'figures never cited in the article: {sorted(missing)}'

    claims, ledger = {}, []
    ev_pre, ev = ev[0][1], ev[1:]
    nav.append(('evidence', 'Evidence'))
    ledger.append(f'<section id="evidence" data-nav="evidence"><h2>Appendix A. Evidence ledger '
                  f'(EVIDENCE.md)</h2>{render(ev_pre)}</section>')
    for head, body in ev:
        cid, ctitle = head.split(' ', 1)
        if re.fullmatch(r'C\d+', cid):
            c = cid.lower()
            claims[int(cid[1:])] = (ctitle, field(body, 'Status'))
            at = cites.get(c, [])
            secs = [f'<a href="#{a}">{label}</a>' for a, label in at if not a.startswith('fig-')]
            fnums = [f'<a href="#{a}">{a[4:]}</a>' for a, _ in at if a.startswith('fig-')]
            parts = ([join(secs)] if secs else []) + (
                [('Figure ' if len(fnums) == 1 else 'Figures ') + join(fnums)] if fnums else [])
            cited = f'<p class="cited">Cited in {"; ".join(parts)}.</p>' if parts else ''
            ledger.append(f'<section id="{c}" data-nav="evidence"><h3><span class="rn">{cid}</span> '
                          f'{render(ctitle, inline=True)}</h3>{cited}<div class="lab">{render(body)}</div></section>')
        else:
            sid = re.sub(r'[^a-z0-9]+', '-', head.lower()).strip('-')
            nav.append((sid, head))
            ledger.append(f'<section id="{sid}" data-nav="{sid}"><h3>{html.escape(head)}</h3>{render(body)}</section>')
    nav.append(('figure-notes', 'Figure notes'))
    ledger.append('<section id="figure-notes" data-nav="figure-notes"><h2>Appendix B. Figure notes '
                  '(figures/FIGURES.md)</h2><p>The captions of Figures 1–8 stand with the figures in the text. '
                  'This appendix holds the rest of the file: how the figures are built, their conventions '
                  f'and their sources.</p>{render(fg[0][1])}</section>')

    def thumb(n: int) -> str:
        src = figs[n][1]
        w, h = png_size(HERE / 'figures' / src)
        return f'<a href="#fig-{n}"><img src="figures/{src}" alt="" width="{w}" height="{h}">Figure {n}</a>'

    map_rows = ''.join(
        f'<div class="row"><a class="rt" href="#{r}"><span class="rn">{rid}</span> {render(rtitle, inline=True)}</a>'
        '<ul class="cl">' + ''.join(
            f'<li><a href="#c{c}"><span class="rn">C{c}</span> {render(claims[c][0], inline=True)}</a>'
            f'<p>{render(claims[c][1], inline=True)}</p></li>' for c in cl) + '</ul>'
        f'<div class="th">{"".join(thumb(n) for n in figs_in.get(r, []))}</div></div>'
        for r, rid, rtitle, cl in rows)
    date = re.search(r'Draft, ([^.]+)\.', preamble)
    page = Template(PAGE).substitute(
        title=html.escape(title), h1=html.escape(title), deck=render(preamble), contribution=band_html,
        rows=map_rows, nav=''.join(f'<a href="#{a}">{html.escape(label)}</a>' for a, label in nav),
        article=''.join(article), ledger=''.join(ledger),
        date=f', draft of {date[1]}' if date else '')
    (HERE / 'index.html').write_text(page)
    print(f'wrote {HERE / "index.html"}: {len(figs)} figures, {len(claims)} claims, {len(page) // 1024} KiB')


PAGE = """<!DOCTYPE html>
<!-- Generated by manuscript/build_page.py from SKELETON.md, EVIDENCE.md and figures/FIGURES.md.
     Do not edit by hand; rebuild with: .venv/bin/python manuscript/build_page.py -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$title</title>
<meta name="claude:search" content="A draft research manuscript on language-model coding agents that write standalone programs to play Atari games, set as one long page. A deep-blue title band holds the contribution and an argument map of results, claims with their status, and figure thumbnails; the article follows with figure plates where they are first cited, then an evidence ledger and figure notes as appendices. Readers jump between results, claims and figures and open each figure full size. A preprint, paper skeleton or graphical abstract.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap">
<style>
/* VOICE work: a research draft, read closely and checked; calm, exact, nothing added
   IDEA a typeset preprint: figures as plates, every claim linked to its ledger entry and back
   PICTURE the argument map: results R0-R5, the claims each rests on with their status as written, thumbnails of their figures
   COLOUR white paper and near-black ink; the figures' deep blue #0e3d7e as title band and links, their blue #257de0 for marks
   TYPE Source Serif 4 for title and text; Inter for labels, captions, tables and the map
   LAYOUT laptop: band with title, contribution in two columns and the map across; a 38rem column with labels hanging left and figures breaking out to 68rem. Phone: one column, title, contribution, map, text */
:root{color-scheme:light dark;--bg:light-dark(#fff,#0f1419);--ink:light-dark(#191919,#e8ebee);--ink2:light-dark(#595959,#a7b0ba);--rule:light-dark(#dcdcdc,#2a323c);--pale:light-dark(#f1f5fb,#17202b);--link:light-dark(#0e3d7e,#9cc7f6);--mark:light-dark(#257de0,#5fa2ec);--band:light-dark(#0e3d7e,#0a1f3d);--panel:light-dark(#fff,#121a24);--serif:"Source Serif 4",Georgia,serif;--sans:Inter,system-ui,-apple-system,"Segoe UI",Arial,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;--m:38rem;--g:max(5vw,16px)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 var(--serif);overflow-x:clip}
a{color:var(--link);text-decoration-thickness:1px;text-underline-offset:2px;text-decoration-color:color-mix(in srgb,currentColor 40%,transparent)}
a:hover{text-decoration-color:currentColor}
a:focus-visible,button:focus-visible{outline:2px solid var(--mark);outline-offset:2px;border-radius:2px}
code{font:.85em/1.4 var(--mono);overflow-wrap:anywhere}
td code{overflow-wrap:normal}
img{max-width:100%;height:auto}
p{text-wrap:pretty}
.band{background:var(--band);color:#fff;padding:clamp(28px,4vw,56px) var(--g) clamp(28px,4vw,48px)}
.band .in{max-width:1240px;margin:0 auto}
.band h1{font:600 clamp(32px,5vw,48px)/1.05 var(--serif);letter-spacing:-.02em;margin:0 0 1rem;text-wrap:balance}
.deck{font:15px/1.55 var(--sans);color:#d5e4f8;max-width:60rem}
.deck p{margin:.35rem 0}
.deck a,.contrib a{color:#fff}
.band h2{font:600 15px/1.3 var(--sans);color:#d5e4f8;margin:2rem 0 .7rem}
.contrib{font:17px/1.55 var(--serif)}
.contrib>ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,24rem),1fr));gap:1rem 3rem;counter-reset:k}
.contrib>ol>li{counter-increment:k;position:relative;padding-left:1.5em}
.contrib>ol>li::before{content:counter(k) ".";position:absolute;left:0;font-weight:600}
.contrib p{margin:0 0 .5rem}
.contrib ul{margin:.3rem 0 .6rem;padding-left:1.1em}
.map{margin-top:.2rem;background:var(--panel);color:var(--ink);border-radius:8px;padding:4px 22px;font:15px/1.45 var(--sans)}
.map .row{display:grid;grid-template-columns:14rem minmax(0,1fr) 14.5rem;gap:10px 28px;padding:16px 0;border-top:1px solid var(--rule)}
.map .hd{color:var(--ink2);font-size:14px;padding:12px 0 8px;border-top:0}
.map .hd+.row{border-top:1px solid var(--ink)}
.rt{font-weight:600;color:var(--ink);text-decoration:none;text-wrap:balance}
.rt:hover{text-decoration:underline}
.rn{font-family:var(--sans);font-weight:600;color:var(--link)}
.cl{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.cl a{font-weight:600;color:var(--ink);text-decoration:none}
.cl a:hover{text-decoration:underline}
.cl p{margin:3px 0 0;color:var(--ink2);font-size:14px}
.th{display:flex;flex-wrap:wrap;gap:10px;align-content:start}
.th a{display:block;width:110px;color:var(--ink2);font-size:13px;text-decoration:none}
.th img{display:block;width:110px;height:auto;margin-bottom:3px;background:#fff;border:1px solid var(--rule);border-radius:4px;padding:3px}
.th a:hover{color:var(--link)}
nav.toc{background:var(--bg);border-bottom:1px solid var(--rule);font:500 14px/1 var(--sans)}
nav.toc .in{max-width:1240px;margin:0 auto;display:flex;gap:2px;overflow-x:auto;padding:0 var(--g);scrollbar-width:thin}
nav.toc a{flex:none;padding:15px 9px 13px;color:var(--ink2);text-decoration:none;border-bottom:2px solid transparent}
nav.toc a:hover{color:var(--ink)}
nav.toc a[aria-current]{color:var(--ink);border-bottom-color:var(--mark)}
main{padding:0 var(--g) 4rem}
main section{max-width:var(--m);margin:0 auto}
main h2{font:600 clamp(24px,3vw,28px)/1.2 var(--serif);letter-spacing:-.01em;margin:3.2rem 0 1rem;padding-top:1.1rem;border-top:1px solid var(--ink)}
main h3{font:600 20px/1.3 var(--serif);margin:2.8rem 0 .8rem;text-wrap:balance}
main ul,main ol{padding-left:1.3em}
main li{margin:.3rem 0}
.lab>ul{list-style:none;padding-left:0}
.lab>ul>li{margin:.75rem 0}
.lab>ul>li>strong:first-child,.lab>ul>li>p:first-child>strong:first-child{font:600 15px/1 var(--sans)}
.cited{font:14px/1.5 var(--sans);color:var(--ink2);margin:-.3rem 0 1rem}
table{border-collapse:collapse;width:100%;font:15px/1.4 var(--sans);font-variant-numeric:tabular-nums}
th{text-align:left;font-weight:600;border-bottom:1px solid var(--ink);padding:6px 14px 6px 0;vertical-align:bottom}
td{border-bottom:1px solid var(--rule);padding:7px 14px 7px 0;vertical-align:top}
.scroll{overflow-x:auto;margin:1rem 0}
.code{position:relative;margin:1rem 0}
pre{background:var(--pale);border-radius:6px;padding:14px 16px;overflow-x:auto;margin:0}
pre code{font-size:13.5px;overflow-wrap:normal}
.copy,#lb button{font:500 14px/1 var(--sans);min-height:44px;padding:0 16px;border:1px solid var(--rule);border-radius:6px;background:var(--bg);color:var(--ink);cursor:pointer}
.copy{display:block;margin:0 0 6px auto}
figure.plate{width:min(68rem,100vw - 2*var(--g));margin:2.6rem 0 2.6rem calc(50% - min(34rem,50vw - var(--g)))}
.plate a.zoom{display:block;background:#fff;border:1px solid var(--rule);border-radius:6px;padding:clamp(6px,1.4vw,18px);cursor:zoom-in}
.plate img{display:block;width:100%}
.plate figcaption{max-width:var(--m);margin:1rem auto 0;font:15px/1.55 var(--sans)}
.plate figcaption p{margin:.5rem 0}
.plate .ft{font-weight:600}
footer{border-top:1px solid var(--rule);padding:1.4rem var(--g) 3rem;font:14px/1.5 var(--sans);color:var(--ink2)}
footer p{max-width:1240px;margin:0 auto}
#lb{position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;background:#fff;color:#191919;overflow:hidden}
#lb .bar{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:6px 8px 6px 16px;border-bottom:1px solid #dcdcdc;font:600 15px/1.3 var(--sans)}
#lb .bar p{margin:0}
#lb button{background:#fff;color:#191919;border-color:#c9c9c9;flex:none}
#lb .pic{overflow:auto;height:calc(100% - 57px)}
#lb img{display:block;margin:0 auto;max-width:max(100%,1000px)}
@media(min-width:900px){nav.toc{position:sticky;top:0;z-index:5}html{scroll-padding-top:64px}}
@media(min-width:760px){.wide{width:min(56rem,100vw - 2*var(--g));margin-left:calc(50% - min(28rem,50vw - var(--g)))}}
@media(min-width:1060px){.lab>ul>li{position:relative}.lab>ul>li>strong:first-child,.lab>ul>li>p:first-child>strong:first-child{position:absolute;top:0;right:calc(100% + 1.2rem);width:8rem;text-align:right;line-height:1.81;color:var(--ink2)}.lab>ul>li>p:first-child{margin-top:0}}
@media(max-width:1099px){.map .row{grid-template-columns:minmax(0,1fr) 14.5rem}.map .rt{grid-column:1/-1}.map .hd{display:none}.map .hd+.row{border-top:0}}
@media(max-width:600px){body{font-size:16px}.map{padding:4px 14px}.map .row{grid-template-columns:minmax(0,1fr)}.th a,.th img{width:92px}table{font-size:14px}.stack thead{display:none}.stack tr{display:block;padding:8px 0;border-bottom:1px solid var(--rule)}.stack td{display:flow-root;border:0;padding:3px 0 3px 7.5em;text-align:left!important}.stack td::before{content:attr(data-l);float:left;width:7em;margin-left:-7.5em;color:var(--ink2)}.stack td:empty{display:none}}
</style>
</head>
<body id="top">
<header class="band"><div class="in">
<h1>$h1</h1>
<div class="deck">$deck</div>
<section id="contribution" data-nav="contribution" class="contrib"><h2>Contribution</h2>$contribution</section>
<h2>Each result, the claims it rests on and their status</h2>
<div class="map"><div class="row hd"><span>Result</span><span>Claims, with their status in the evidence ledger</span><span>Figures</span></div>$rows</div>
</div></header>
<nav class="toc" aria-label="Sections"><div class="in">$nav</div></nav>
<main>$article$ledger</main>
<footer><p>Built by <code>manuscript/build_page.py</code> from <code>SKELETON.md</code>, <code>EVIDENCE.md</code> and <code>figures/FIGURES.md</code>$date.</p></footer>
<dialog id="lb" aria-label="Figure at full size"><div class="bar"><p></p><button class="x" type="button">Close</button></div><div class="pic"><img alt=""></div></dialog>
<script>
{
const lb = document.getElementById('lb');
const pic = lb.querySelector('img');
const cap = lb.querySelector('.bar p');
document.addEventListener('click', e => {
  const a = e.target.closest('a.zoom');
  if (!a || typeof lb.showModal !== 'function') return;
  e.preventDefault();
  pic.src = a.getAttribute('href');
  pic.alt = a.dataset.t;
  cap.textContent = a.dataset.t;
  lb.showModal();
  lb.querySelector('.pic').scrollTo(0, 0);
});
lb.addEventListener('click', e => {
  if (e.target === lb || e.target.classList.contains('pic') || e.target.closest('.x')) lb.close();
});
for (const b of document.querySelectorAll('button.copy')) {
  b.addEventListener('click', () => {
    const text = b.nextElementSibling.innerText;
    Promise.resolve().then(() => navigator.clipboard.writeText(text))
      .then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'Copy failed: select the text'; });
  });
}
const links = new Map([...document.querySelectorAll('nav.toc a')].map(a => [a.getAttribute('href').slice(1), a]));
let current = null;
const spy = new IntersectionObserver(entries => {
  for (const e of entries) {
    const a = e.isIntersecting && links.get(e.target.dataset.nav);
    if (a && a !== current) {
      if (current) current.removeAttribute('aria-current');
      a.setAttribute('aria-current', 'location');
      current = a;
    }
  }
}, { rootMargin: '-30% 0px -65% 0px' });
for (const s of document.querySelectorAll('[data-nav]')) spy.observe(s);
}
</script>
</body>
</html>
"""

if __name__ == '__main__':
    main()
