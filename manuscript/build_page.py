#!/usr/bin/env python3
"""Build manuscript/index.html, the manuscript as a static project page.

    .venv/bin/python manuscript/build_page.py

The page follows the layout of an academic project page (static/css/template.css):
a header with links, the contribution in the light band where an abstract would
stand, the argument map of results, claims and figures, a strip of all figures,
and REPORT.md as cards. SKELETON.md is the article; each figure of
figures/FIGURES.md, with its caption, follows the section that first cites it.
EVIDENCE.md and the rest of FIGURES.md follow as appendices. Claim (C1), result
(R1) and figure references become links, and each claim lists where it is cited.
The page loads only files next to it, so it opens from disk or any static host.
Edit the Markdown and rebuild; never edit the page.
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
ANCHOR = {'SKELETON': 'article', 'EVIDENCE': 'evidence', 'FIGURES': 'figure-notes', 'REPORT': 'report'}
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
    h = re.sub(r'href="(?:\.\./)?(?:figures/)?(SKELETON|EVIDENCE|FIGURES|REPORT)\.md"',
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
    report_md = (HERE / 'REPORT.md').read_text()

    (_, _), (h1, sk_body) = sections(skeleton, 1)
    title = h1.split(':')[0]
    sk = sections(sk_body, 2)
    preamble, sk = sk[0][1], sk[1:]
    (_, ev_body), = sections(evidence, 1)[1:]
    ev = sections(ev_body, 2)
    (_, fig_body), = sections(figures_md, 1)[1:]
    fg = sections(fig_body, 2)
    (rp_title, rp_body), = sections(report_md, 1)[1:]
    rp = sections(rp_body, 2)

    figs = {}
    for head, body in fg[1:]:
        n, ftitle = re.match(r'Figure (\d+)\. (.+)', head).groups()
        img = re.search(r'^!\[[^\]]*\]\(([^)]+)\)\s*$', body, re.M)
        figs[int(n)] = (ftitle, img[1], body[:img.start()] + body[img.end():])

    def img(n: int, alt: str = '') -> str:
        src = figs[n][1]
        w, h = png_size(HERE / 'figures' / src)
        return f'<img src="figures/{src}" alt="{alt}" width="{w}" height="{h}" loading="lazy">'

    def figure(n: int) -> str:
        ftitle, src, caption = figs[n]
        where = (f'fig-{n}', f'Figure {n}')
        alt = html.escape(f'Figure {n}. {ftitle}')
        return (f'<figure class="plate" id="fig-{n}"><a class="zoom" href="figures/{src}" data-t="{alt}">{img(n, alt)}</a>'
                f'<figcaption><p class="ft"><b>Figure {n}.</b> {render(ftitle, where, inline=True)}</p>'
                f'{render(caption, where)}</figcaption></figure>')

    contribution = next(body for head, body in sk if head == 'Contribution')
    band_html = render(contribution, ('contribution', 'Contribution'))
    date = re.search(r'^Draft, ([^.]+)\.\s*(?:This is the argument[^.]*\.\s*)?', preamble.strip())
    deck = render(preamble.strip()[date.end():] if date else preamble)   # the date goes to the venue chip

    # The article: SKELETON.md, each figure after the section that first cites it.
    nav, article, placed, rows = [], [], set(), []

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

    # REPORT.md as cards; its last section ends with the ledger's open work.
    open_work = next(body for head, body in ev if head == 'Open work')
    cards = []
    for head, body in rp[1:]:
        inner = render(body, ('report', 'Report'))
        full = head == 'Open'
        if full:
            inner += render(open_work) + '<p><a href="#open-work">Open work in the evidence ledger</a></p>'
        cards.append(f'<div class="card{" full" if full else ""}"><h3>{html.escape(head)}</h3>{inner}</div>')

    # Appendices: EVIDENCE.md, then the rest of FIGURES.md.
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
        return f'<a href="#fig-{n}">{img(n)}Figure {n}</a>'

    map_rows = ''.join(
        f'<div class="row"><a class="rt" href="#{r}"><span class="rn">{rid}</span> {render(rtitle, inline=True)}</a>'
        '<ul class="cl">' + ''.join(
            f'<li><a href="#c{c}"><span class="rn">C{c}</span> {render(claims[c][0], inline=True)}</a>'
            f'<p>{render(claims[c][1], inline=True)}</p></li>' for c in cl) + '</ul>'
        f'<div class="th">{"".join(thumb(n) for n in figs_in.get(r, []))}</div></div>'
        for r, rid, rtitle, cl in rows)
    strip = ''.join(
        f'<a class="item" href="#fig-{n}">{img(n)}<p class="subtitle"><b>Figure {n}.</b> '
        f'{re.sub(r"</?a[^>]*>", "", render(figs[n][0], inline=True))}</p></a>' for n in sorted(figs))
    page = Template(PAGE).substitute(
        title=html.escape(title), venue=f'Draft manuscript · {date[1]}' if date else 'Draft manuscript',
        deck=deck, contribution=band_html, rows=map_rows, strip=strip,
        report_title=html.escape(rp_title), report_lede=render(rp[0][1]), cards=''.join(cards),
        nav=''.join(f'<a href="#{a}">{html.escape(label)}</a>' for a, label in nav),
        article=''.join(article), ledger=''.join(ledger))
    (HERE / 'index.html').write_text(page)
    print(f'wrote {HERE / "index.html"}: {len(figs)} figures, {len(claims)} claims, {len(page) // 1024} KiB')


PAGE = """<!DOCTYPE html>
<!-- Generated by manuscript/build_page.py from SKELETON.md, EVIDENCE.md, REPORT.md and
     figures/FIGURES.md. Do not edit by hand; rebuild with: .venv/bin/python manuscript/build_page.py -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$title</title>
<meta name="description" content="$title: a draft manuscript on language-model coding agents that write standalone programs to play Atari games, with its argument map, figures and evidence ledger.">
<link rel="stylesheet" href="static/css/bulma.min.css">
<link rel="stylesheet" href="static/css/template.css">
<link rel="stylesheet" href="static/css/manuscript.css">
</head>
<body id="top">
<button class="scroll-to-top" type="button" title="Back to the top" aria-label="Back to the top">↑</button>
<header class="hero publication-header"><div class="hero-body"><div class="container is-max-desktop has-text-centered">
<p class="publication-venue">$venue</p>
<h1 class="title is-1 publication-title">$title</h1>
<p class="publication-authors">Atari Policy Foundry</p>
<div class="deck">$deck</div>
<nav class="publication-links" aria-label="Parts of the page">
<a class="button" href="#map">Argument map</a><a class="button" href="#figures">Figures</a><a class="button" href="#report">Report</a><a class="button" href="#article">Article</a><a class="button" href="#evidence">Evidence ledger</a><button class="button is-outlined theme" type="button">Colours: auto</button>
</nav>
</div></div></header>
<section id="contribution" class="hero is-light band"><div class="narrow">
<h2 class="title is-3 has-text-centered">Contribution</h2>
<div class="contrib">$contribution</div>
</div></section>
<section id="map" class="band"><div class="in">
<h2 class="title is-3 has-text-centered">Argument map</h2>
<p class="lede">Each result, the claims it rests on with their status in the evidence ledger, and its figures.</p>
<div class="map"><div class="row hd"><span>Result</span><span>Claims, with their status in the evidence ledger</span><span>Figures</span></div>$rows</div>
</div></section>
<section id="figures" class="hero is-light band"><div class="in">
<h2 class="title is-3 has-text-centered">Figures</h2>
<p class="lede">Numbered in the order the text cites them; each stands, with its caption, after the section that first cites it.</p>
<div class="results-carousel">$strip</div>
</div></section>
<section id="report" class="band"><div class="in">
<h2 class="title is-3 has-text-centered">$report_title</h2>
<div class="lede">$report_lede</div>
<div class="report">$cards</div>
</div></section>
<nav class="toc" aria-label="Sections of the article"><div class="in">$nav</div></nav>
<main id="article">$article$ledger</main>
<footer class="footer">
<p>Built by <code>manuscript/build_page.py</code> from <code>SKELETON.md</code>, <code>EVIDENCE.md</code>, <code>REPORT.md</code> and <code>figures/FIGURES.md</code>. All runs are exploratory; this is a draft, not peer reviewed.</p>
<p>Layout adapted from the <a href="https://github.com/eliahuhorwitz/Academic-project-page-template">Academic Project Page Template</a> by Eliahu Horwitz, itself adapted from the <a href="https://nerfies.github.io">Nerfies</a> project page. The adapted stylesheet, <code>static/css/template.css</code>, is licensed <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. Styles by <a href="https://bulma.io">Bulma</a> 0.9.1, MIT License.</p>
</footer>
<dialog id="lb" aria-label="Figure at full size"><div class="bar"><p></p><button class="x" type="button">Close</button></div><div class="pic"><img alt=""></div></dialog>
<script src="static/js/page.js"></script>
</body>
</html>
"""

if __name__ == '__main__':
    main()
