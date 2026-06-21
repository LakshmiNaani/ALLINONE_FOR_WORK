#!/usr/bin/env python3
"""
md2html/build.py — Convert a folder of .md files into:
  1. <output>/images/      PNG for every mermaid block
  2. <output>/index.html   Single-page HTML with inline SVGs + search + nav
  3. <output>/confluence_wiki.md   Combined MD for Confluence copy-paste

Usage:
  python build.py PLI_USA
  python build.py PLI_USA --output my_output_dir
  python build.py PLI_USA --title "PLI USA Project Docs"
"""

import re
import os
import sys
import shutil
import subprocess
import tempfile
import base64
import pathlib
import argparse
import urllib.request
import json
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
# Mermaid tooling
# ─────────────────────────────────────────────────────────────────────────────

def _find_mmdc():
    for name in ('mmdc', 'mmdc.cmd', 'mmdc.ps1'):
        path = shutil.which(name)
        if path:
            return path
    return None

_MMDC = _find_mmdc()


def _sanitize_mermaid(code):
    """Fix common mermaid syntax errors before rendering."""
    # Fix backslash typo: <br\> → <br/>
    code = code.replace('<br\\>', '<br/>')
    # Normalize <br/> → <br> (mermaid v10 prefers <br>)
    code = re.sub(r'<br\s*/>', '<br>', code)

    # Fix quoted label issues (brackets inside quotes, numbered lists)
    def fix_quoted(m):
        s = m.group(0)
        s = s.replace('[', '&#91;').replace(']', '&#93;')
        s = re.sub(r'(\d+)\. ', r'\1\\. ', s)
        return s
    code = re.sub(r'"[^"]*"', fix_quoted, code)

    # Fix unquoted [label] nodes with special chars inside
    def fix_unquoted(m):
        node_id, label = m.group(1), m.group(2)
        if any(c in label for c in '()[]'):
            safe = (label
                    .replace('[', '&#91;').replace(']', '&#93;')
                    .replace('(', '&#40;').replace(')', '&#41;'))
            return '{}[{}]'.format(node_id, safe)
        return m.group(0)
    code = re.sub(
        r'(\w+)\[(?!["(\[])([^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*)\]',
        fix_unquoted, code
    )
    return code


def _clean_svg(svg):
    svg = re.sub(r'<\?xml[^?]*\?>', '', svg)
    svg = re.sub(r'<!DOCTYPE[^>]*>', '', svg)
    return svg.strip()


def _run_mmdc(code, out_path, fmt='svg', bg='transparent', width=1400):
    """Run mmdc to render mermaid code. Returns True on success."""
    fd_in = tmp_in = None
    try:
        fd_in, tmp_in = tempfile.mkstemp(suffix='.mmd')
        with os.fdopen(fd_in, 'w', encoding='utf-8') as f:
            f.write(code)
        fd_in = None

        cmd = [_MMDC, '-i', tmp_in, '-o', str(out_path), '-b', bg]
        if fmt == 'png':
            cmd += ['--width', str(width)]

        result = subprocess.run(cmd, capture_output=True, timeout=60)
        return result.returncode == 0 and pathlib.Path(out_path).exists()
    except Exception as exc:
        print(f'    mmdc error: {exc}', file=sys.stderr)
        return False
    finally:
        if fd_in is not None:
            try: os.close(fd_in)
            except: pass
        if tmp_in and pathlib.Path(tmp_in).exists():
            try: os.unlink(tmp_in)
            except: pass


def render_mermaid(code, png_path=None):
    """
    Render mermaid code to SVG string and optionally PNG file.
    Tries sanitized variant first, falls back to mermaid.ink API.
    Returns (svg_str_or_None, png_ok: bool)
    """
    sanitized = _sanitize_mermaid(code)
    variants = [sanitized, code] if sanitized != code else [code]

    svg_result = None
    png_ok = False
    last_err_variant = None

    if _MMDC:
        for attempt, variant in enumerate(variants):
            # SVG
            if svg_result is None:
                fd, tmp_svg = tempfile.mkstemp(suffix='.svg')
                os.close(fd)
                try:
                    if _run_mmdc(variant, tmp_svg, fmt='svg'):
                        raw = pathlib.Path(tmp_svg).read_text(encoding='utf-8')
                        svg = _clean_svg(raw)
                        if 'Unsupported markdown' in svg:
                            print(f'    mmdc SVG: "Unsupported markdown" (attempt {attempt+1})', file=sys.stderr)
                            last_err_variant = variant
                        else:
                            svg_result = svg
                    else:
                        last_err_variant = variant
                finally:
                    try: os.unlink(tmp_svg)
                    except: pass

            # PNG
            if png_path and not png_ok:
                fd, tmp_png = tempfile.mkstemp(suffix='.png')
                os.close(fd)
                try:
                    if _run_mmdc(variant, tmp_png, fmt='png', bg='white'):
                        shutil.copy(tmp_png, str(png_path))
                        png_ok = True
                finally:
                    try: os.unlink(tmp_png)
                    except: pass

            if svg_result and (not png_path or png_ok):
                break

        if svg_result is None and last_err_variant is not None:
            lines = last_err_variant.strip().splitlines()
            print('    ── failing mermaid ──', file=sys.stderr)
            for i, ln in enumerate(lines, 1):
                print(f'    {i:3}: {ln}', file=sys.stderr)
            print('    ── end ──', file=sys.stderr)

    # mermaid.ink SVG fallback
    if svg_result is None:
        try:
            encoded = base64.urlsafe_b64encode(code.encode('utf-8')).decode()
            req = urllib.request.Request(
                'https://mermaid.ink/svg/' + encoded,
                headers={'User-Agent': 'md2html-build/1.0'}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status == 200:
                    svg_result = _clean_svg(resp.read().decode('utf-8'))
                    print('    used mermaid.ink SVG fallback', file=sys.stderr)
        except Exception as exc:
            print(f'    mermaid.ink SVG failed: {exc}', file=sys.stderr)

    # mermaid.ink PNG fallback
    if png_path and not png_ok:
        try:
            encoded = base64.urlsafe_b64encode(code.encode('utf-8')).decode()
            req = urllib.request.Request(
                'https://mermaid.ink/img/' + encoded,
                headers={'User-Agent': 'md2html-build/1.0'}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status == 200:
                    pathlib.Path(png_path).write_bytes(resp.read())
                    png_ok = True
                    print('    used mermaid.ink PNG fallback', file=sys.stderr)
        except Exception as exc:
            print(f'    mermaid.ink PNG failed: {exc}', file=sys.stderr)

    return svg_result, png_ok


# ─────────────────────────────────────────────────────────────────────────────
# Markdown utilities
# ─────────────────────────────────────────────────────────────────────────────

MERMAID_FENCE = re.compile(r'```mermaid\s*\n(.*?)```', re.DOTALL)
HEADING_RE    = re.compile(r'^(#{1,6})\s+(.+)', re.MULTILINE)


def slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def first_heading(content):
    m = HEADING_RE.search(content)
    return m.group(2).strip() if m else None


def diagram_label(code, block_num, file_stem):
    first_line = code.strip().splitlines()[0].strip() if code.strip() else ''
    diagram_type = first_line.split()[0] if first_line else 'diagram'
    return f'Diagram {block_num} ({diagram_type}) — {file_stem}'


# ─────────────────────────────────────────────────────────────────────────────
# File processing
# ─────────────────────────────────────────────────────────────────────────────

def process_file(md_path, images_dir, file_slug):
    """
    Process one .md file: render mermaid blocks, build html_md and conf_md variants.
    Returns dict: stem, slug, title, html_md, conf_md, blocks[]
    """
    content = md_path.read_text(encoding='utf-8')
    title = first_heading(content) or md_path.stem

    html_parts = []
    conf_parts = []
    blocks = []
    last_end = 0
    block_num = 0

    for m in MERMAID_FENCE.finditer(content):
        block_num += 1
        pre = content[last_end:m.start()]
        mermaid_code = m.group(1)
        last_end = m.end()

        img_stem = f'{file_slug}_block{block_num}'
        png_path = images_dir / f'{img_stem}.png'
        label = diagram_label(mermaid_code, block_num, md_path.stem)
        first_line = mermaid_code.strip().splitlines()[0][:60] if mermaid_code.strip() else ''

        print(f'  [{md_path.name}] block {block_num}: {first_line}', file=sys.stderr)

        svg, png_ok = render_mermaid(mermaid_code, png_path=str(png_path))

        # html_md: embed SVG inline inside a <figure> (passed through by markdown-it html:true)
        html_parts.append(pre)
        if svg:
            html_parts.append(
                f'\n<figure class="mermaid-block" aria-label="{label}">\n{svg}\n</figure>\n\n'
            )
        else:
            html_parts.append(f'\n```\n{mermaid_code}```\n\n')

        # conf_md: relative image reference for Confluence attachment upload
        conf_parts.append(pre)
        if png_ok:
            conf_parts.append(f'\n![{label}](images/{img_stem}.png)\n\n')
        else:
            conf_parts.append(
                f'\n> **[{label}]** — image at `images/{img_stem}.png` (open index.html to view)\n\n'
            )

        blocks.append({
            'num': block_num,
            'stem': img_stem,
            'label': label,
            'png_ok': png_ok,
            'svg_ok': svg is not None,
        })

    html_parts.append(content[last_end:])
    conf_parts.append(content[last_end:])

    return {
        'stem': md_path.stem,
        'slug': file_slug,
        'title': title,
        'html_md': ''.join(html_parts),
        'conf_md': ''.join(conf_parts),
        'blocks': blocks,
    }


# ─────────────────────────────────────────────────────────────────────────────
# HTML template  (uses __TOKENS__ — NOT Python .format() — to avoid conflicts
# with curly braces in CSS, JS, and embedded SVG content)
# ─────────────────────────────────────────────────────────────────────────────

_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__</title>
<script src="https://cdn.jsdelivr.net/npm/markdown-it@14/dist/markdown-it.min.js"></script>
<style>
  *,*::before,*::after { box-sizing:border-box; margin:0; padding:0; }
  :root {
    --nav-w:240px; --header-h:52px;
    --accent:#2563eb; --bg:#f8fafc; --card:#fff;
    --text:#1e293b; --muted:#64748b; --border:#e2e8f0; --mark:#fef08a;
  }
  body { font-family:system-ui,sans-serif; background:var(--bg); color:var(--text); }

  header {
    position:fixed; top:0; left:0; right:0; height:var(--header-h);
    background:var(--card); border-bottom:1px solid var(--border);
    display:flex; align-items:center; gap:12px; padding:0 16px; z-index:100;
  }
  header h1 { font-size:.95rem; font-weight:700; color:var(--accent); white-space:nowrap; }
  header .gen-date { font-size:.75rem; color:var(--muted); margin-left:auto; white-space:nowrap; }

  #search-wrap { flex:1; position:relative; max-width:400px; }
  #search {
    width:100%; padding:7px 12px; border:1px solid var(--border); border-radius:8px;
    font-size:.85rem; background:var(--bg); outline:none;
  }
  #search:focus { border-color:var(--accent); }
  #results {
    display:none; position:absolute; top:calc(100% + 4px); left:0; right:0;
    background:var(--card); border:1px solid var(--border); border-radius:8px;
    box-shadow:0 8px 24px rgba(0,0,0,.1); max-height:340px; overflow-y:auto; z-index:200;
  }
  .result-item { padding:9px 14px; cursor:pointer; border-bottom:1px solid var(--border); font-size:.82rem; }
  .result-item:last-child { border-bottom:none; }
  .result-item:hover { background:var(--bg); }
  .result-item strong { color:var(--accent); display:block; margin-bottom:2px; }
  .result-item span { color:var(--muted); }

  nav {
    position:fixed; top:var(--header-h); left:0; width:var(--nav-w);
    height:calc(100vh - var(--header-h)); overflow-y:auto;
    border-right:1px solid var(--border); background:var(--card); padding:12px 0;
  }
  nav a {
    display:block; padding:6px 18px; font-size:.8rem; color:var(--muted);
    text-decoration:none; border-left:3px solid transparent; transition:all .12s;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  }
  nav a:hover,nav a.active { color:var(--accent); border-left-color:var(--accent); background:var(--bg); }

  main {
    margin-left:var(--nav-w);
    padding:calc(var(--header-h) + 32px) 52px 80px 52px;
    max-width:calc(var(--nav-w) + 860px);
  }
  section { margin-bottom:72px; scroll-margin-top:68px; }
  .file-badge {
    display:inline-block; font-size:.65rem; font-weight:600; letter-spacing:.06em;
    text-transform:uppercase; color:var(--muted); background:var(--bg);
    border:1px solid var(--border); border-radius:4px; padding:2px 7px; margin-bottom:10px;
  }

  /* Markdown body */
  .md-body h1,.md-body h2,.md-body h3,.md-body h4 { margin:1.2em 0 .45em; line-height:1.3; }
  .md-body h1 { font-size:1.75rem; border-bottom:2px solid var(--border); padding-bottom:.3em; }
  .md-body h2 { font-size:1.3rem; color:#1d4ed8; border-bottom:1px solid var(--border); padding-bottom:.2em; }
  .md-body h3 { font-size:1.05rem; }
  .md-body h4 { font-size:.95rem; color:var(--muted); }
  .md-body p { margin:.7em 0; line-height:1.75; }
  .md-body ul,.md-body ol { margin:.65em 0 .65em 1.6em; }
  .md-body li { margin:.25em 0; line-height:1.65; }
  .md-body code {
    background:#f1f5f9; border:1px solid var(--border); border-radius:4px;
    padding:1px 5px; font-size:.83em; font-family:"Fira Code",monospace;
  }
  .md-body pre {
    background:#1e293b; color:#e2e8f0; border-radius:10px;
    padding:16px 18px; overflow-x:auto; margin:1em 0;
  }
  .md-body pre code { background:none; border:none; color:inherit; padding:0; font-size:.86em; }
  .md-body blockquote {
    border-left:4px solid var(--accent); padding:8px 16px; margin:1em 0;
    color:var(--muted); background:#eff6ff; border-radius:0 6px 6px 0;
  }
  .md-body table { border-collapse:collapse; width:100%; margin:1em 0; font-size:.87em; }
  .md-body th,.md-body td { border:1px solid var(--border); padding:7px 11px; text-align:left; }
  .md-body th { background:#f1f5f9; font-weight:600; color:#334155; }
  .md-body tr:nth-child(even) td { background:#fafafa; }
  .md-body a { color:var(--accent); }
  .md-body hr { border:none; border-top:2px solid var(--border); margin:1.8em 0; }
  .md-body img { max-width:100%; height:auto; border-radius:6px; border:1px solid var(--border); }

  /* Inline mermaid SVG figures */
  figure.mermaid-block {
    margin:1.5em 0; padding:1em; border:1px solid var(--border);
    border-radius:10px; background:#fafafa; overflow-x:auto; text-align:center;
  }
  figure.mermaid-block svg { max-width:100%; height:auto; }

  mark { background:var(--mark); border-radius:2px; padding:0 1px; }

  @media(max-width:720px) {
    nav { display:none; }
    main { margin-left:0; padding-left:16px; padding-right:16px; }
  }
</style>
</head>
<body>

<header>
  <h1>__TITLE__</h1>
  <div id="search-wrap">
    <input id="search" type="search" placeholder="Search\\u2026" autocomplete="off">
    <div id="results"></div>
  </div>
  <span class="gen-date">Generated __DATE__</span>
</header>

<nav>
__NAV_LINKS__
</nav>

<main id="main-content"></main>

<script>
const SECTIONS = __SECTIONS_JSON__;

const md = window.markdownit({ html: true, linkify: true, typographer: true });

const main = document.getElementById('main-content');
const sectionEls = {};

SECTIONS.forEach((s, i) => {
  const sec = document.createElement('section');
  sec.id = s.slug;
  sec.dataset.rendered = '0';
  sec.innerHTML = `<div class="file-badge">${s.stem}.md</div><div class="md-body"></div>`;
  main.appendChild(sec);
  sectionEls[s.slug] = sec;
  if (i === 0) {
    sec.querySelector('.md-body').innerHTML = md.render(s.html_md);
    sec.dataset.rendered = '1';
  }
});

// Lazy-render sections as they approach the viewport
const renderObs = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (e.isIntersecting && e.target.dataset.rendered === '0') {
      const s = SECTIONS.find(x => x.slug === e.target.id);
      if (s) { e.target.querySelector('.md-body').innerHTML = md.render(s.html_md); e.target.dataset.rendered = '1'; }
    }
  });
}, { rootMargin: '200px' });
document.querySelectorAll('section').forEach(s => renderObs.observe(s));

// Search index (uses raw markdown text, not SVG)
const idx = SECTIONS.map(s => ({ slug:s.slug, title:s.title, stem:s.stem, text:s.raw_md }));

const searchEl = document.getElementById('search');
const resultsEl = document.getElementById('results');
let debounce = null, hlTimeout = null;

function clearHL() {
  document.querySelectorAll('mark.s-hl').forEach(m => {
    const p = m.parentNode; p.replaceChild(document.createTextNode(m.textContent), m); p.normalize();
  });
}
function highlight(id, term) {
  clearTimeout(hlTimeout); clearHL();
  const body = document.querySelector('#' + id + ' .md-body');
  if (!body || !term) return;
  const walk = node => {
    if (node.nodeType === 3) {
      const lo = node.textContent.toLowerCase(), ti = lo.indexOf(term.toLowerCase());
      if (ti === -1) return;
      const mark = document.createElement('mark'); mark.className = 's-hl';
      mark.textContent = node.textContent.slice(ti, ti + term.length);
      const frag = document.createDocumentFragment();
      frag.appendChild(document.createTextNode(node.textContent.slice(0, ti)));
      frag.appendChild(mark);
      frag.appendChild(document.createTextNode(node.textContent.slice(ti + term.length)));
      node.parentNode.replaceChild(frag, node);
    } else if (node.nodeType === 1 && !['SCRIPT','STYLE','FIGURE'].includes(node.tagName)) {
      [...node.childNodes].forEach(walk);
    }
  };
  walk(body);
  hlTimeout = setTimeout(clearHL, 5000);
}

searchEl.addEventListener('input', () => {
  clearTimeout(debounce);
  debounce = setTimeout(() => runSearch(searchEl.value.trim()), 150);
});

function runSearch(q) {
  if (q.length < 2) { resultsEl.style.display='none'; return; }
  const hits = [];
  idx.forEach(item => {
    const i = item.text.toLowerCase().indexOf(q.toLowerCase());
    if (i !== -1) {
      hits.push({ ...item, snippet: item.text.slice(Math.max(0,i-25), i+80).replace(/\\n/g,' '), term: q });
    }
  });
  if (!hits.length) {
    resultsEl.innerHTML = '<div style="padding:10px 14px;color:var(--muted);font-size:.82rem">No results.</div>';
  } else {
    resultsEl.innerHTML = hits.map(h =>
      '<div class="result-item" data-id="' + h.slug + '" data-term="' + h.term.replace(/"/g,'&quot;') + '">' +
      '<strong>' + h.title + '</strong><span>\\u2026' + h.snippet + '\\u2026</span></div>'
    ).join('');
    resultsEl.querySelectorAll('.result-item').forEach(el => el.addEventListener('click', () => {
      resultsEl.style.display = 'none'; searchEl.value = '';
      const id = el.dataset.id, term = el.dataset.term;
      const sec = document.getElementById(id);
      if (!sec) return;
      if (sec.dataset.rendered === '0') {
        const s = SECTIONS.find(x => x.slug === id);
        if (s) { sec.querySelector('.md-body').innerHTML = md.render(s.html_md); sec.dataset.rendered = '1'; }
      }
      highlight(id, term);
      const mk = sec.querySelector('mark.s-hl') || sec;
      window.scrollTo(0, mk.getBoundingClientRect().top + window.scrollY
                         - document.querySelector('header').offsetHeight - 16);
    }));
  }
  resultsEl.style.display = 'block';
}
document.addEventListener('click', e => { if (!e.target.closest('#search-wrap')) resultsEl.style.display='none'; });

// Active nav link on scroll
const navLinks = document.querySelectorAll('nav a');
const navObs = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      navLinks.forEach(a => a.classList.remove('active'));
      const lnk = document.querySelector('nav a[href="#' + e.target.id + '"]');
      if (lnk) lnk.classList.add('active');
    }
  });
}, { rootMargin:'-15% 0px -75% 0px' });
document.querySelectorAll('section').forEach(s => navObs.observe(s));
</script>
</body>
</html>"""


def build_html(sections, title, date_str):
    nav_links = '\n'.join(
        f'<a href="#{s["slug"]}">{s["title"]}</a>' for s in sections
    )
    sections_json = json.dumps(
        [
            {
                'slug': s['slug'],
                'stem': s['stem'],
                'title': s['title'],
                'html_md': s['html_md'],
                # Strip figure/SVG blocks from the search text
                'raw_md': re.sub(r'<figure[^>]*>.*?</figure>', '[diagram]',
                                 s['html_md'], flags=re.DOTALL),
            }
            for s in sections
        ],
        ensure_ascii=False,
    )

    # Token replacement avoids conflicts with CSS/JS/SVG curly braces
    html = _HTML_TEMPLATE
    html = html.replace('__TITLE__', title)
    html = html.replace('__DATE__', date_str)
    html = html.replace('__NAV_LINKS__', nav_links)
    html = html.replace('__SECTIONS_JSON__', sections_json)
    return html


# ─────────────────────────────────────────────────────────────────────────────
# Confluence markdown output
# ─────────────────────────────────────────────────────────────────────────────

def build_confluence_md(sections, page_title, date_str):
    """
    Combine all .md files into a single Confluence-friendly markdown document.

    Structure:
      # Page Title
      ## Table of Contents
      ---
      ## Section (each file)
         content with heading levels shifted and mermaid → image refs
      ---
    """
    lines = [
        f'# {page_title}',
        '',
        f'> Generated: {date_str}  ',
        f'> Files: {len(sections)}',
        '',
        '---',
        '',
        '## Table of Contents',
        '',
    ]

    for s in sections:
        lines.append(f'- [{s["title"]}](#{s["slug"]})')
    lines += ['', '---', '']

    for s in sections:
        lines.append(f'## {s["title"]}')
        lines.append('')
        lines.append(f'*Source: `{s["stem"]}.md`*')
        lines.append('')

        content = s['conf_md']

        # Remove the file's own H1 (already used as the ## heading above)
        content = re.sub(r'^#\s+[^\n]+\n?', '', content, count=1)

        # Shift remaining headings one level deeper (##→###, ###→####, etc.)
        def _shift(m):
            new_level = min(len(m.group(1)) + 1, 6)
            return '#' * new_level + ' ' + m.group(2)
        content = re.sub(r'^(#{1,5})\s+(.+)', _shift, content, flags=re.MULTILINE)

        lines.append(content.strip())
        lines += ['', '---', '']

    lines.append(f'*Combined by md2html/build.py · {date_str}*')
    return '\n'.join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description='Render mermaid diagrams and combine .md files for Confluence.')
    ap.add_argument('folder', help='Folder containing *.md files')
    ap.add_argument('--output', default=None,
                    help='Output directory (default: <folder>_wiki alongside input)')
    ap.add_argument('--title', default=None,
                    help='Page title (default: folder name)')
    ap.add_argument('--quiet', action='store_true', help='Suppress progress output')
    args = ap.parse_args()

    folder = pathlib.Path(args.folder).resolve()
    if not folder.is_dir():
        print(f'Error: not a directory: {folder}', file=sys.stderr)
        sys.exit(1)

    output_dir = (pathlib.Path(args.output).resolve()
                  if args.output
                  else folder.parent / (folder.name + '_wiki'))
    images_dir = output_dir / 'images'
    images_dir.mkdir(parents=True, exist_ok=True)

    md_files = sorted(folder.glob('*.md'))
    if not md_files:
        print(f'No .md files found in {folder}', file=sys.stderr)
        sys.exit(1)

    page_title = args.title or folder.name.replace('_', ' ')
    date_str = datetime.now().strftime('%Y-%m-%d %H:%M')

    if not args.quiet:
        mmdc_status = _MMDC or 'not found — using mermaid.ink API'
        print(f'mmdc  : {mmdc_status}')
        print(f'Input : {folder}  ({len(md_files)} files)')
        print(f'Output: {output_dir}')
        print()

    # Process files
    sections = []
    seen_slugs = set()

    for md_path in md_files:
        raw_slug = slugify(md_path.stem)
        slug = raw_slug
        n = 2
        while slug in seen_slugs:
            slug = f'{raw_slug}-{n}'; n += 1
        seen_slugs.add(slug)

        if not args.quiet:
            print(f'Processing {md_path.name}...', file=sys.stderr)

        data = process_file(md_path, images_dir, slug)
        data['slug'] = slug
        sections.append(data)

    # Write outputs
    html_path = output_dir / 'index.html'
    html_path.write_text(build_html(sections, page_title, date_str), encoding='utf-8')

    conf_path = output_dir / 'confluence_wiki.md'
    conf_path.write_text(build_confluence_md(sections, page_title, date_str), encoding='utf-8')

    total_blocks = sum(len(s['blocks']) for s in sections)
    total_png    = sum(b['png_ok'] for s in sections for b in s['blocks'])
    total_svg    = sum(b['svg_ok'] for s in sections for b in s['blocks'])

    print()
    print('Done.')
    print(f'  Files processed : {len(md_files)}')
    print(f'  Mermaid blocks  : {total_blocks}')
    print(f'  PNGs generated  : {total_png}/{total_blocks}')
    print(f'  SVGs embedded   : {total_svg}/{total_blocks}')
    print(f'  HTML            : {html_path}')
    print(f'  Confluence MD   : {conf_path}')
    print(f'  Images folder   : {images_dir}')

    if total_blocks and total_png < total_blocks:
        print(f'\n  Warning: {total_blocks - total_png} PNG(s) failed — see stderr above.')


if __name__ == '__main__':
    main()
