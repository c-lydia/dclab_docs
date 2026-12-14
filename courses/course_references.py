"""Build linked reference slides from the handout's References section."""
import json
import re
import subprocess

from pptx.util import Pt


def inline_runs(nodes, bold=False, italic=False, url=None):
    """Keep citation emphasis and link targets from Pandoc's Markdown AST."""
    for node in nodes:
        kind, value = node['t'], node.get('c')
        if kind == 'Str':
            yield value, bold, italic, url
        elif kind in ('Space', 'SoftBreak', 'LineBreak'):
            yield ' ', bold, italic, url
        elif kind in ('Strong', 'Emph'):
            yield from inline_runs(value, bold or kind == 'Strong',
                                   italic or kind == 'Emph', url)
        elif kind == 'Link':
            yield from inline_runs(value[1], bold, italic, value[2][0])
        elif kind in ('Code', 'Math'):
            yield value[1], bold, italic, url
        elif kind in ('Span', 'Quoted'):
            yield from inline_runs(value[1], bold, italic, url)
        else:
            raise ValueError(f'Unsupported reference inline: {kind}')


def plain(nodes):
    return ''.join(run[0] for run in inline_runs(nodes))


def block_text(block):
    if block['t'] in ('Para', 'Plain'):
        return plain(block['c'])
    if block['t'] == 'BulletList':
        return ' '.join(block_text(child) for item in block['c'] for child in item)
    raise ValueError(f'Unsupported reference detail: {block["t"]}')


def reference_slides(md):
    match = re.search(r'^## References?\s*$', md.read_text(), re.M)
    if not match:
        return []
    source = md.read_text()[match.end():]
    source = re.split(r'^## ', source, maxsplit=1, flags=re.M)[0]
    ast = json.loads(subprocess.run(
        ['pandoc', '-f', 'markdown', '-t', 'json'], input=source,
        capture_output=True, text=True, check=True).stdout)
    pages, category = [], 'Sources'
    for block in ast['blocks']:
        if block['t'] == 'Header':
            category = plain(block['c'][2])
        elif block['t'] == 'OrderedList':
            entries = []
            start, items = block['c'][0][0], block['c'][1]
            for number, item in enumerate(items, start):
                citation = list(inline_runs(item[0]['c']))
                detail = ' '.join(block_text(part) for part in item[1:])
                urls = list(dict.fromkeys(run[3] for run in citation if run[3]))
                # A local source distribution can have provenance without a
                # public URL. Preserve its citation instead of inventing a link.
                local_source = 'Local source distribution:' in plain(item[0]['c'])
                if not urls and not local_source:
                    raise ValueError(f'Unlinked reference in {md}: {citation}')
                entries.append(dict(number=number, citation=citation, detail=detail,
                                    urls=urls))
            for offset in range(0, len(entries), 2):
                pair = entries[offset:offset + 2]
                notes = '\n\n'.join(
                    ''.join(run[0] for run in entry['citation']) + '\n'
                    + entry['detail'] + '\n' + '\n'.join(entry['urls'])
                    for entry in pair)
                pages.append(dict(layout='references', category=category,
                                  entries=pair, notes=notes))
        else:
            raise ValueError(f'Unsupported reference block: {block["t"]}')
    for index, page in enumerate(pages, 1):
        page['title'] = f'References · {index}/{len(pages)}'
    return pages


def render_references(slide, item, theme):
    theme.txt(slide, .85, 2.13, 11.6, .3, item['category'],
              13, theme.CYAN, True, theme.MONO, name='Reference category')
    for index, entry in enumerate(item['entries']):
        y = 2.65 + index * 1.85
        shape = theme.txt(slide, .85, y, 11.6, .8, '', 16,
                          name='Reference citation')
        paragraph = shape.text_frame.paragraphs[0]
        paragraph.text = f'{entry["number"]}. '
        for value, bold, italic, url in entry['citation']:
            run = paragraph.add_run()
            run.text = value
            run.font.bold, run.font.italic = bold, italic
            if url:
                run.hyperlink.address = url
                run.font.color.rgb = theme.rgb(theme.CYAN)
                run.font.underline = True
        paragraph.space_after = Pt(0)
        detail_size = 12 if len(entry['detail']) > 360 else 14
        detail_height = 2.3 if len(item['entries']) == 1 else .85
        theme.txt(slide, 1.12, y + .82, 11.3, detail_height,
                  '• ' + entry['detail'], detail_size, theme.MUTED,
                  name='Reference details')
        if index == 0 and len(item['entries']) > 1:
            theme.line(slide, .85, y + 1.7, 12.45, y + 1.7, theme.RULE)
