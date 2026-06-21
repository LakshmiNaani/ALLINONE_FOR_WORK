#!/usr/bin/env python3
"""
workflow_builder/build.py
Usage: python build.py <folder_path> [--output output.html] [--param KEY=VALUE ...]
"""
import re
import os
import sys
import json
import base64
import argparse
import pathlib
import shutil
import subprocess
import tempfile
import urllib.request
import html as html_mod
from collections import OrderedDict

PARAM_RE = re.compile(r'\{\{(\w+)(?:=([^}]*))?\}\}')

# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def slugify(text, seen=None):
    slug = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    if seen is None:
        return slug
    base = slug
    count = 2
    while slug in seen:
        slug = '{}-{}'.format(base, count)
        count += 1
    seen.add(slug)
    return slug


def extract_params(text):
    """Return list of (name, default_or_empty) from {{NAME}} / {{NAME=default}} patterns."""
    return [(m.group(1), m.group(2) or '') for m in PARAM_RE.finditer(text)]


def parse_md_file(path):
    """Parse a single stage .md file into a Stage dict."""
    lines = pathlib.Path(path).read_text(encoding='utf-8').splitlines()

    stage_title = ''
    stage_desc_lines = []
    steps = []

    # parser state
    STATE_STAGE_DESC = 'stage_desc'
    STATE_STEP_BODY = 'step_body'
    STATE_CODE_BLOCK = 'code_block'

    state = STATE_STAGE_DESC
    current_step = None
    current_body_lines = []  # text lines in current step before a block
    current_code_lines = []
    current_code_lang = ''

    def flush_text(target_blocks, lines_buf):
        text = '\n'.join(lines_buf).strip()
        if text:
            target_blocks.append({'type': 'text', 'raw': text})
        lines_buf.clear()

    def flush_code(target_blocks, code_lines, lang):
        raw = '\n'.join(code_lines)
        target_blocks.append({'type': lang if lang == 'mermaid' else 'code',
                               'raw': raw, 'lang': lang})
        code_lines.clear()

    for line in lines:
        if state == STATE_STAGE_DESC:
            if line.startswith('# Stage:'):
                stage_title = line[len('# Stage:'):].strip()
            elif line.startswith('### '):
                # start first step
                if current_step is not None:
                    steps.append(current_step)
                flush_text([], stage_desc_lines)  # desc lines already collected
                current_step = {'title': line[4:].strip(), 'blocks': []}
                current_body_lines = []
                state = STATE_STEP_BODY
            else:
                stage_desc_lines.append(line)

        elif state == STATE_STEP_BODY:
            fence_match = re.match(r'^```(\w*)', line)
            if fence_match:
                flush_text(current_step['blocks'], current_body_lines)
                current_code_lang = fence_match.group(1).lower()
                current_code_lines = []
                state = STATE_CODE_BLOCK
            elif line.startswith('### '):
                flush_text(current_step['blocks'], current_body_lines)
                steps.append(current_step)
                current_step = {'title': line[4:].strip(), 'blocks': []}
                current_body_lines = []
            else:
                current_body_lines.append(line)

        elif state == STATE_CODE_BLOCK:
            if line.strip() == '```':
                flush_code(current_step['blocks'], current_code_lines, current_code_lang)
                state = STATE_STEP_BODY
            else:
                current_code_lines.append(line)

    # flush final step
    if current_step is not None:
        if state == STATE_STEP_BODY:
            flush_text(current_step['blocks'], current_body_lines)
        elif state == STATE_CODE_BLOCK:
            flush_code(current_step['blocks'], current_code_lines, current_code_lang)
        steps.append(current_step)

    desc_text = '\n'.join(stage_desc_lines).strip()
    return {
        'title': stage_title or pathlib.Path(path).stem,
        'description': desc_text,
        'steps': steps,
    }


def parse_folder(folder, cli_params):
    """Read all *.md files from folder (sorted), return WorkflowData dict."""
    folder = pathlib.Path(folder)
    md_files = sorted(folder.glob('*.md'))
    if not md_files:
        print('Warning: no .md files found in {}'.format(folder), file=sys.stderr)

    seen_ids = set()
    stages = []
    params = OrderedDict()

    for md_path in md_files:
        stage = parse_md_file(md_path)
        stage['id'] = slugify(stage['title'], seen_ids)

        # collect params from code blocks
        for step in stage['steps']:
            for block in step['blocks']:
                if block['type'] == 'code':
                    for name, default in extract_params(block['raw']):
                        if name not in params:
                            params[name] = default

        stages.append(stage)

    # CLI overrides
    for k, v in cli_params.items():
        params[k] = v

    return {'stages': stages, 'params': params}


def parse_general_md_file(path):
    """Parse a general markdown file: ## headings → stages, ### headings → steps."""
    lines = pathlib.Path(path).read_text(encoding='utf-8').splitlines()
    seen_ids = set()
    stages = []

    current_stage = None
    current_step = None
    stage_blocks = []   # blocks accumulated at stage level (before any ###)
    body_lines = []     # text lines accumulating for current context
    code_lines = []
    code_lang = ''
    state = 'preamble'  # preamble | stage | step | code
    pre_code_state = None

    def flush_text(target):
        text = '\n'.join(body_lines).strip()
        if text:
            target.append({'type': 'text', 'raw': text})
        body_lines.clear()

    def flush_code(target):
        raw = '\n'.join(code_lines)
        target.append({'type': 'mermaid' if code_lang == 'mermaid' else 'code',
                        'raw': raw, 'lang': code_lang})
        code_lines.clear()

    def current_target():
        return current_step['blocks'] if current_step is not None else stage_blocks

    def finalize_step():
        nonlocal current_step
        if current_step is None:
            return
        flush_text(current_step['blocks'])
        current_stage['steps'].append(current_step)
        current_step = None

    def finalize_stage():
        nonlocal current_stage, stage_blocks
        if current_stage is None:
            return
        finalize_step()
        flush_text(stage_blocks)
        if stage_blocks:
            # stage-level blocks (no ### parent) become a synthetic unnamed step
            current_stage['steps'].insert(0, {'title': '', 'blocks': list(stage_blocks)})
            stage_blocks = []
        stages.append(current_stage)
        current_stage = None

    for line in lines:
        if state == 'code':
            if line.strip() == '```':
                flush_code(current_target())
                state = pre_code_state
            else:
                code_lines.append(line)
            continue

        fence = re.match(r'^```(\w*)', line)

        if line.startswith('## ') and not line.startswith('### '):
            finalize_stage()
            title = line[3:].strip()
            current_stage = {
                'title': title,
                'id': slugify(title, seen_ids),
                'description': '',
                'steps': [],
            }
            stage_blocks = []
            body_lines.clear()
            state = 'stage'

        elif line.startswith('### ') and current_stage:
            if current_step is not None:
                finalize_step()
            else:
                flush_text(stage_blocks)
            current_step = {'title': line[4:].strip(), 'blocks': []}
            body_lines.clear()
            state = 'step'

        elif fence and current_stage:
            flush_text(current_target())
            code_lang = fence.group(1).lower()
            code_lines.clear()
            pre_code_state = state
            state = 'code'

        elif line.startswith('# ') or line.strip() == '---':
            pass  # skip H1 headings and horizontal rules

        elif current_stage:
            body_lines.append(line)

    # flush any trailing code block (missing closing ```)
    if state == 'code' and current_stage:
        flush_code(current_target())

    finalize_stage()
    return stages


def parse_single_md(path, cli_params):
    """Parse a single general markdown file into WorkflowData dict."""
    stages = parse_general_md_file(path)
    params = OrderedDict()
    for stage in stages:
        for step in stage['steps']:
            for block in step['blocks']:
                if block['type'] == 'code':
                    for name, default in extract_params(block['raw']):
                        if name not in params:
                            params[name] = default
    for k, v in cli_params.items():
        params[k] = v
    return {'stages': stages, 'params': params}


# ---------------------------------------------------------------------------
# Mermaid → SVG rendering
# ---------------------------------------------------------------------------

def _clean_svg(svg):
    """Strip XML/DOCTYPE preamble so SVG is safe to embed inline."""
    svg = re.sub(r'<\?xml[^?]*\?>', '', svg)
    svg = re.sub(r'<!DOCTYPE[^>]*>', '', svg)
    return svg.strip()


def _sanitize_mermaid(code):
    """Fix common mermaid syntax issues so mmdc can parse the diagram."""
    # 1. Fix issues inside already-quoted labels "..."
    def fix_quoted(m):
        s = m.group(0)
        s = s.replace('[', '&#91;').replace(']', '&#93;')
        # Mermaid v10 parses quoted labels as markdown; "1. text" triggers ordered-list
        # parser and renders as "Unsupported markdown: list". Escape the dot with
        # markdown backslash so mermaid doesn't treat it as a list item.
        s = re.sub(r'(\d+)\. ', r'\1\\. ', s)
        return s
    code = re.sub(r'"[^"]*"', fix_quoted, code)

    # 2. For unquoted [label] nodes, escape ( ) [ ] inside the label in-place.
    #    Pattern handles one level of nested brackets, e.g. NODE[text [TAG] more]
    #    Skips cylinder shapes  NODE[(label)]  and already-quoted  NODE["label"]
    #    and subroutine shapes  NODE[[label]]
    def fix_unquoted(m):
        node_id, label = m.group(1), m.group(2)
        if any(c in label for c in '()[]'):
            safe = (label
                    .replace('[', '&#91;').replace(']', '&#93;')
                    .replace('(', '&#40;').replace(')', '&#41;'))
            return '{}[{}]'.format(node_id, safe)
        return m.group(0)

    # Captures label including one level of inner [brackets]
    # Excludes: [( cylinder, [" quoted, [[ subroutine
    code = re.sub(
        r'(\w+)\[(?!["(\[])([^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*)\]',
        fix_unquoted, code
    )

    return code


def _find_mmdc():
    """Locate mmdc executable, including Windows .cmd wrapper."""
    for name in ('mmdc', 'mmdc.cmd', 'mmdc.ps1'):
        path = shutil.which(name)
        if path:
            return path
    return None


_MMDC = _find_mmdc()


def render_mermaid_to_svg(mermaid_code):
    """Return inline SVG string for mermaid_code, or None on failure.

    Tries mmdc (local) first, then mermaid.ink API as fallback.
    """
    # --- mmdc (local, preferred) ---
    if _MMDC:
        # Always sanitize first; sanitizer is safe for all valid mermaid code.
        # Original is kept as fallback in case sanitizer changes break a diagram.
        sanitized = _sanitize_mermaid(mermaid_code)
        codes = [sanitized, mermaid_code] if sanitized != mermaid_code else [mermaid_code]
        attempt0_err = None
        for attempt, code in enumerate(codes):
            fd_in = tmp_in = tmp_out = None
            try:
                fd_in, tmp_in = tempfile.mkstemp(suffix='.mmd')
                tmp_out = tmp_in[:-4] + '.svg'
                with os.fdopen(fd_in, 'w', encoding='utf-8') as f:
                    f.write(code)
                fd_in = None
                result = subprocess.run(
                    [_MMDC, '-i', tmp_in, '-o', tmp_out, '-b', 'transparent'],
                    capture_output=True, timeout=60
                )
                if result.returncode == 0 and os.path.exists(tmp_out):
                    svg = _clean_svg(pathlib.Path(tmp_out).read_text(encoding='utf-8'))
                    # mmdc exits 0 but may still produce bad output for unsupported markdown
                    if 'Unsupported markdown' not in svg:
                        return svg
                    if attempt == 0:
                        attempt0_err = 'mmdc produced "Unsupported markdown" in SVG output'
                        continue  # try fallback code
                    # both attempts produced bad SVG — fall through to mermaid.ink
                    print('  mmdc SVG contains "Unsupported markdown" for both code variants', file=sys.stderr)
                    break
                err = result.stderr.decode('utf-8', errors='replace').strip()
                if attempt == 0:
                    attempt0_err = err  # hold — only print if retry also fails
                else:
                    print('  mmdc failed (sanitized): {}'.format(attempt0_err[:300]), file=sys.stderr)
                    print('  mmdc failed (original): {}'.format(err[:300]), file=sys.stderr)
                    print('  --- failing mermaid code ---', file=sys.stderr)
                    for i, ln in enumerate(code.splitlines(), 1):
                        print('  {:3}: {}'.format(i, ln), file=sys.stderr)
                    print('  --- end mermaid code ---', file=sys.stderr)
            except Exception as exc:
                print('  mmdc failed: {}'.format(exc), file=sys.stderr)
            finally:
                if fd_in is not None:
                    try: os.close(fd_in)
                    except Exception: pass
                for p in [tmp_in, tmp_out]:
                    if p:
                        try: os.unlink(p)
                        except Exception: pass

    # --- mermaid.ink API (fallback) ---
    try:
        encoded = base64.urlsafe_b64encode(mermaid_code.encode('utf-8')).decode('ascii')
        req = urllib.request.Request(
            'https://mermaid.ink/svg/' + encoded,
            headers={'User-Agent': 'build.py/1.0'}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status == 200:
                return _clean_svg(resp.read().decode('utf-8'))
    except Exception as exc:
        print('  mermaid.ink failed: {}'.format(exc), file=sys.stderr)

    return None


# ---------------------------------------------------------------------------
# HTML rendering (Python side)
# ---------------------------------------------------------------------------

def escape(text):
    return html_mod.escape(text, quote=True)


def escape_preserving_params(text):
    """HTML-escape text but keep {{PARAM}} / {{PARAM=default}} placeholders intact."""
    # Split on param placeholders, escape the non-placeholder parts
    parts = PARAM_RE.split(text)
    # PARAM_RE has 2 groups so split gives: [before, name, default_or_None, after, ...]
    result = []
    i = 0
    last = 0
    for m in PARAM_RE.finditer(text):
        result.append(escape(text[last:m.start()]))
        # Reconstruct placeholder exactly as-is
        result.append(m.group(0))
        last = m.end()
    result.append(escape(text[last:]))
    return ''.join(result)


def apply_inline(text):
    """Apply bold and inline-code markdown to already-HTML-escaped text."""
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    return text


def is_table_separator(line):
    """True if line is a markdown table separator row (---|--- style)."""
    return '-' in line and bool(re.match(r'^\s*\|?[\s\-\|:]+\|?\s*$', line))


def split_table_row(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def render_table(lines):
    """Convert markdown table lines into an HTML <table>."""
    header = split_table_row(lines[0])
    # lines[1] is the separator — skip it
    data_rows = [split_table_row(l) for l in lines[2:] if l.strip()]

    th = ''.join('<th>{}</th>'.format(apply_inline(escape(c))) for c in header)
    rows = ''.join(
        '<tr>{}</tr>'.format(''.join('<td>{}</td>'.format(apply_inline(escape(c))) for c in row))
        for row in data_rows
    )
    return '<table><thead><tr>{}</tr></thead><tbody>{}</tbody></table>'.format(th, rows)


_LIST_RE = re.compile(r'^\s*[-*]\s+|^\s*\d+\.\s+')


def _is_list_line(line):
    return bool(_LIST_RE.match(line))


def render_list_block(lines):
    """Convert a block of indented markdown list lines into nested <ul>/<ol>/<li>."""
    html = []
    # stack entries: (tag, indent)
    stack = []

    for line in lines:
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        stripped = line.lstrip()
        ul_m = re.match(r'^[-*]\s+(.*)', stripped)
        ol_m = re.match(r'^\d+\.\s+(.*)', stripped)
        if not ul_m and not ol_m:
            continue
        tag = 'ul' if ul_m else 'ol'
        raw_content = (ul_m or ol_m).group(1)
        # Task list: - [ ] or - [x]
        task_m = re.match(r'^\[( |x|X)\]\s+(.*)', raw_content)
        if task_m:
            checked = ' checked' if task_m.group(1).lower() == 'x' else ''
            content = '<input type="checkbox" disabled{}> {}'.format(
                checked, apply_inline(escape(task_m.group(2))))
        else:
            content = apply_inline(escape(raw_content))

        if not stack:
            html.append('<{}>'.format(tag))
            stack.append((tag, indent))
        elif indent > stack[-1][1]:
            html.append('<{}>'.format(tag))
            stack.append((tag, indent))
        else:
            while len(stack) > 1 and indent < stack[-1][1]:
                html.append('</{}>'.format(stack.pop()[0]))
            if stack and tag != stack[-1][0] and indent == stack[-1][1]:
                html.append('</{}>'.format(stack.pop()[0]))
                html.append('<{}>'.format(tag))
                stack.append((tag, indent))

        html.append('<li>{}</li>'.format(content))

    while stack:
        html.append('</{}>'.format(stack.pop()[0]))

    return '\n'.join(html)


def render_text_block(raw):
    """Render markdown: tables, bullet/ordered lists, bold, inline code, paragraphs."""
    lines = raw.strip().splitlines()
    out = []
    i = 0

    while i < len(lines):
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        # Table: current line has | and next non-blank line is a separator row
        if '|' in line:
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and is_table_separator(lines[j]):
                tbl = []
                while i < len(lines) and lines[i].strip() and ('|' in lines[i] or is_table_separator(lines[i])):
                    tbl.append(lines[i])
                    i += 1
                out.append(render_table(tbl))
                continue

        # List block
        if _is_list_line(line):
            lst = []
            while i < len(lines):
                l = lines[i]
                if not l.strip():
                    i += 1
                    # keep going if next line is still a list item
                    if i < len(lines) and _is_list_line(lines[i]):
                        continue
                    break
                if _is_list_line(l):
                    lst.append(l)
                    i += 1
                else:
                    break
            if lst:
                out.append(render_list_block(lst))
            continue

        # Paragraph: collect until blank line, list start, or table start
        para = []
        while i < len(lines):
            l = lines[i]
            if not l.strip():
                i += 1
                break
            if _is_list_line(l):
                break
            if '|' in l and i + 1 < len(lines) and is_table_separator(lines[i + 1]):
                break
            para.append(l)
            i += 1

        if para:
            out.append('<p>{}</p>'.format(apply_inline(escape(' '.join(para)))))

    return '\n'.join(out)


def render_stages_html(workflow):
    parts = []
    for stage in workflow['stages']:
        sid = stage['id']
        title_esc = escape(stage['title'])
        desc_html = render_text_block(stage['description']) if stage['description'] else ''

        steps_html = []
        for step in stage['steps']:
            step_title_esc = escape(step['title'])
            blocks_html = []
            for block in step['blocks']:
                if block['type'] == 'code':
                    raw_attr = escape_preserving_params(block['raw'])
                    display = escape_preserving_params(block['raw'])
                    blocks_html.append(
                        '<div class="code-block-wrap">'
                        '<button class="copy-btn" onclick="copyCode(this)">Copy</button>'
                        '<pre><code data-raw-command="{raw}">{display}</code></pre>'
                        '</div>'.format(raw=raw_attr, display=display)
                    )
                elif block['type'] == 'mermaid':
                    print('  Rendering mermaid diagram [{} / {}]...'.format(
                        stage['title'], step['title'] or '(unnamed)'), file=sys.stderr)
                    svg = render_mermaid_to_svg(block['raw'])
                    if svg:
                        blocks_html.append(
                            '<div class="mermaid-wrap">'
                            '{}'
                            '</div>'.format(svg)
                        )
                    else:
                        # fallback: client-side mermaid.js
                        blocks_html.append(
                            '<div class="mermaid-wrap">'
                            '<div class="mermaid">{}</div>'
                            '</div>'.format(block['raw'])
                        )
                elif block['type'] == 'text':
                    blocks_html.append(render_text_block(block['raw']))

            title_html = '<h3 class="step-title">{}</h3>'.format(step_title_esc) if step['title'] else ''
            steps_html.append(
                '<div class="step">'
                '{title}'
                '{blocks}'
                '</div>'.format(title=title_html, blocks='\n'.join(blocks_html))
            )

        parts.append(
            '<section class="stage-section" id="{sid}">'
            '<h2 class="stage-title">{title}</h2>'
            '<div class="stage-desc">{desc}</div>'
            '{steps}'
            '<button class="mark-done-btn" data-stage="{sid}" onclick="toggleDone(this)">Mark Complete</button>'
            '</section>'.format(
                sid=sid, title=title_esc, desc=desc_html,
                steps='\n'.join(steps_html)
            )
        )

    return '\n'.join(parts)


# ---------------------------------------------------------------------------
# Template rendering
# ---------------------------------------------------------------------------

def render_html(workflow):
    stages_html = render_stages_html(workflow)
    workflow_json = json.dumps({
        'stages': [{'id': s['id'], 'title': s['title']} for s in workflow['stages']],
        'params': dict(workflow['params']),
    }, ensure_ascii=False)

    template_path = pathlib.Path(__file__).parent / 'template.html'
    template_src = template_path.read_text(encoding='utf-8')
    result = template_src.replace('STAGES_HTML_PLACEHOLDER', stages_html)
    result = result.replace('WORKFLOW_JSON_PLACEHOLDER', workflow_json)
    return result


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(
        description='Convert a folder of Markdown stage files into a workflow HTML page.')
    ap.add_argument('folder', help='Folder containing *.md stage files')
    ap.add_argument('--output', default='output.html', help='Output HTML file path')
    ap.add_argument('--param', action='append', default=[], metavar='KEY=VALUE',
                    help='Pre-seed a parameter default, e.g. --param INPUT_DIR=C:\\data')
    args = ap.parse_args()

    cli_params = {}
    for p in args.param:
        k, _, v = p.partition('=')
        cli_params[k.strip()] = v.strip()

    folder = pathlib.Path(args.folder)
    if folder.is_file() and folder.suffix.lower() == '.md':
        workflow = parse_single_md(folder, cli_params)
    elif folder.is_dir():
        workflow = parse_folder(folder, cli_params)
    else:
        print('Error: not a .md file or folder: {}'.format(folder), file=sys.stderr)
        sys.exit(1)
    html_content = render_html(workflow)

    out = pathlib.Path(args.output)
    out.write_text(html_content, encoding='utf-8')
    print('Written: {}'.format(out.resolve()))


if __name__ == '__main__':
    main()
