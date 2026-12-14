"""Rebuild course handouts, editable slides, and slide PDFs.

Requires pandoc, LibreOffice, Node.js/MathJax (npm ci), and the packages in
requirements-exports.txt. Uses the original Underlight handout style and the shared
../templates/slides/DCLab_Crash_Course_Editable.potx slide template.
Run: python3 build_exports.py [--course folder] [--output /tmp/preview]
"""
from pathlib import Path
import argparse
import base64
import html
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from copy import deepcopy
from zipfile import ZipFile

os.environ.setdefault('MPLCONFIGDIR', '/tmp/course-export-matplotlib')
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'templates' / 'slides'))
import build_template as t
from export_slides import COURSES
from slide_visuals import render as render_visual
from latex_math import equation_svg, math_text
from course_references import reference_slides, render_references
from course_exercises import implementation_slides

CSS = (ROOT / 'course_notes.css').read_text()

def render_math(source):
    """Embed vector equations without changing fenced firmware."""
    def equation(match):
        display = match.group(1) is not None
        tex = match.group(1) if display else match.group(2)
        svg, w, h, depth = equation_svg(tex.strip(), 14 if display else 12, '000000', display)
        align = '' if display else f';vertical-align:-{depth}pt'
        style = f' style="width:{w}pt;height:{h}pt{align}"'
        cls = 'math-display' if display else 'math-inline'
        data = base64.b64encode(svg).decode()
        return f'<img class="{cls}" alt="{html.escape(tex, quote=True)}"{style} src="data:image/svg+xml;base64,{data}">'
    parts = re.split(r'(```.*?```|`[^`\n]*`)', source, flags=re.S)
    return ''.join(p if p.startswith('`') else re.sub(r'\$\$(.*?)\$\$|\$([^$\n]+)\$', equation, p, flags=re.S) for p in parts)

def handout(md, out):
    source = render_math(md.read_text())
    body = subprocess.run(['pandoc', '-f', 'markdown+raw_html', '-t', 'html5',
                           '--highlight-style=pygments'], input=source,
                          capture_output=True, text=True, check=True).stdout
    doc = f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(md.stem)}</title><style>{CSS}</style></head><body>'
    doc += f'<h1>{html.escape(md.stem)}</h1>{body}</body></html>'
    HTML(string=doc, base_url=str(md.parent) + '/').write_pdf(out)

def add_image(slide, path, x, y, w, h):
    """Fit artwork without stretching; convert SVG/WebP for PowerPoint."""
    if path.suffix.lower() == '.svg':
        import cairosvg
        raw = io.BytesIO(cairosvg.svg2png(url=str(path), output_width=1800))
    elif path.suffix.lower() in ('.webp', '.gif'):
        raw = io.BytesIO()
        with Image.open(path) as im:
            im.convert('RGB').save(raw, 'PNG')
        raw.seek(0)
    else:
        raw = str(path)
    with Image.open(raw) as im:
        ratio = min(w/im.width, h/im.height)
        iw, ih = im.width*ratio, im.height*ratio
    if hasattr(raw, 'seek'):
        raw.seek(0)
    slide.shapes.add_picture(raw, Inches(x+(w-iw)/2), Inches(y+(h-ih)/2), Inches(iw), Inches(ih))

TEMPLATE = ROOT.parent / 'templates/slides/DCLab_Crash_Course_Editable.potx'


def load_slide_template():
    # python-pptx accepts presentations, so change only the package content type
    # in memory. The original template, theme, layouts and artwork are preserved.
    buf = io.BytesIO()
    with ZipFile(TEMPLATE) as src, ZipFile(buf, 'w') as dst:
        for entry in src.infolist():
            data = src.read(entry.filename)
            if entry.filename == '[Content_Types].xml':
                data = data.replace(
                    b'application/vnd.openxmlformats-officedocument.presentationml.template.main+xml',
                    b'application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml')
            dst.writestr(entry, data)
    buf.seek(0)
    return Presentation(buf)


def replace_text(shape, value, size=None):
    """Keep the template's paragraph/run styling when replacing its examples."""
    paragraph = shape.text_frame.paragraphs[0]
    style = deepcopy(paragraph._p.pPr) if paragraph._p.pPr is not None else None
    run_style = deepcopy(paragraph.runs[0]._r.rPr) if paragraph.runs and paragraph.runs[0]._r.rPr is not None else None
    shape.text_frame.clear()
    for i, line in enumerate(value.split('\n')):
        p = shape.text_frame.paragraphs[0] if i == 0 else shape.text_frame.add_paragraph()
        if p._p.pPr is not None:
            p._p.remove(p._p.pPr)
        if style is not None:
            p._p.insert(0, deepcopy(style))
        r = p.add_run()
        r.text = line
        if run_style is not None:
            r._r.insert(0, deepcopy(run_style))
        if size is not None:
            p.font.size = Pt(size)
            p.line_spacing = Pt(size * 1.22)
            r.font.size = Pt(size)


def deck(md, spec, out):
    p = load_slide_template()
    gallery = list(p.slides)
    # The editable POTX is the unmodified 18-layout gallery. The adjacent PPTX
    # has been used for a lesson, so it is deliberately not the template source.
    assert len(gallery) == 18, 'The editable template gallery has changed.'

    def clone(index):
        source = gallery[index]
        slide = p.slides.add_slide(source.slide_layout)
        for sh in list(slide.shapes):
            sh._element.getparent().remove(sh._element)
        for sh in source.shapes:
            el = deepcopy(sh._element)
            for node in el.iter():
                for attr, value in list(node.attrib.items()):
                    if attr.startswith('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'):
                        rel = source.part.rels[value]
                        target = rel.target_ref if rel.is_external else rel.target_part
                        node.set(attr, slide.part.relate_to(target, rel.reltype, rel.is_external))
            slide.shapes._spTree.insert_element_before(el, 'p:extLst')
        bg = source._element.cSld.bg
        if bg is not None:
            slide._element.cSld.insert(0, deepcopy(bg))
        for shape in slide.shapes:
            if shape.has_text_frame and 'terminal gremlin' in shape.text:
                replace_text(shape, '>_terminal_gremlin (c-lydia ^_^)', 8)
        return slide

    def named(slide, prefix):
        return next(sh for sh in slide.shapes if sh.name.startswith(prefix))

    def remove(sh):
        sh._element.getparent().remove(sh._element)

    def picture(slide, path):
        slot = named(slide, 'PICTURE SLOT /')
        geometry = [v / 914400 for v in (slot.left, slot.top, slot.width, slot.height)]
        remove(slot)
        add_image(slide, path, *geometry)

    def heading(slide, number, title):
        # The first two text boxes are the section label and the title in every
        # content layout. Both retain the template's actual geometry and styles.
        boxes = [sh for sh in slide.shapes if sh.has_text_frame and sh.text]
        replace_text(boxes[0], f'{spec["label"]} / {number:02}')
        title_size = 26 if len(title) > 48 else 29
        if '$' in title:
            sh = boxes[1]
            replace_text(sh, '')
            dark = slide.background.fill.fore_color.rgb == t.rgb(t.NAVY)
            math_text(slide, sh.left/914400, sh.top/914400, sh.width/914400,
                      sh.height/914400, title, title_size, t.PALE if dark else t.BLUE, True, t.MONO, t)
        else:
            replace_text(boxes[1], title, title_size)

    s = clone(0)
    replace_text(named(s, 'TEXT / [Crash course'), spec['title'], 34)
    replace_text(named(s, 'TEXT / [A practical'), spec['subtitle'])
    replace_text(named(s, 'TEXT / [Session 01]'), spec['label'])
    t.txt(s, .67, 6.5, 6.5, .3, 'Lydia Chheng / >_terminal_gremlin / c-lydia',
          11, t.MUTED, name='Course author')
    cover = spec.get('cover_image')
    if cover:
        picture(s, md.parent / cover)
    else:
        remove(named(s, 'PICTURE SLOT /'))
        for j, word in enumerate(spec['focus'].splitlines()):
            y = 2.25 + j * 1.2
            t.txt(s,7.5,y,.65,.4,f'{j+1:02}',16,t.CYAN,font=t.MONO)
            t.txt(s,8.3,y,4.4,.65,word,28,t.BLUE,True,font=t.MONO)
            t.line(s,8.3,y+.83,12.5,y+.83,t.RULE,1)
    s.notes_slide.notes_text_frame.text = f'Source: {md.name}\n' + spec.get(
        'cover_notes', 'Focused implementation logic and credited references are in the handout. Complete code stays in source/ or firmware/.')

    def canvas(dark=False):
        slide = clone(7 if dark else 17)
        # Preserve template title, logos, rules and footer. Replace its sample
        # content with the layout appropriate to this particular teaching idea.
        for sh in list(slide.shapes):
            if Inches(2.1) <= sh.top < Inches(7.0):
                remove(sh)
        return slide

    # References are derived from Markdown so citations, links, and reading
    # details stay synchronized with the handout on every rebuild.
    lesson_slides = [item for item in spec['slides']
                     if item['title'].strip().lower() not in ('reference', 'references')]
    folder = md.relative_to(ROOT).parts[0]
    lesson_slides += implementation_slides(folder)
    for i, item in enumerate(lesson_slides + reference_slides(md), 1):
        kind = item.get('layout', 'story')
        if kind == 'references':
            s = canvas()
            render_references(s, item, t)
        elif kind == 'code':
            s = clone(7)
            t.highlight(named(s, 'CODE'), item['code'], language=item.get('language', 'cpp'),
                        size=item.get('code_size', 19))
            caption = named(s, 'TEXT / [Ask: what')
            caption.top, caption.height = Inches(6.32), Inches(.58)
            takeaway = item.get('takeaway', '')
            if '$' in takeaway:
                replace_text(caption, '')
                math_text(s, caption.left/914400, caption.top/914400,
                          caption.width/914400, caption.height/914400,
                          takeaway, 17, '48CAE4', False, t.SANS, t)
            else:
                replace_text(caption, takeaway, 17)
        else:
            s = canvas(kind == 'challenge')
            render_visual(s, item, md.parent, t, add_image)
        heading(s, i, item['title'])
        t.txt(s, 12.1, 6.86, .5, .13, str(i+1), 8, t.MUTED, font=t.MONO)
        s.notes_slide.notes_text_frame.text = (
            f'Source: {md.name}\nSection: {item["title"]}\n'
            + '\n'.join(item.get('bullets', [])) + '\n' + item.get('takeaway', '')
            + '\n' + item.get('notes', '')
            + ('\nDiscussion answer: ' + item['answer'] if 'answer' in item else ''))

    # Close with a discussion prompt, without repeating lesson artwork.
    # Keep the gallery's dark chapter treatment and original branding.
    s = clone(2)
    for sh in list(s.shapes):
        if sh.top < Inches(7.0):
            remove(sh)
    t.logos(s)
    _, prompt = spec['closing']
    t.txt(s,.8,.75,8.9,.4,'DC LAB / SESSION COMPLETE',12,'48CAE4',font=t.MONO)
    t.txt(s,.8,2.1,6.3,1.2,'Thank you.',48,t.PALE,True,font=t.MONO)
    t.txt(s,.85,3.6,6.0,.6,'Questions & discussion',24,'48CAE4')
    t.txt(s,.85,4.65,5.9,1.1,prompt,25,t.PALE)
    t.txt(s,.85,6.33,11.6,.4,spec['title'].replace('\n',' '),16,'A9B1D6')
    t.line(s,7.35,2.2,7.35,5.9,t.PINK,2)
    for j, word in enumerate(spec['focus'].splitlines()):
        t.txt(s,8.0,2.35+j*1.1,4.5,.65,word,27,'48CAE4' if j==1 else t.PALE,True,font=t.MONO)
    s.notes_slide.notes_text_frame.text = 'Thank the group. Invite questions and discussion of the bench results.\n'+prompt

    for slide_id in list(p.slides._sldIdLst)[:len(gallery)]:
        p.part.drop_rel(slide_id.rId)
        p.slides._sldIdLst.remove(slide_id)
    p.core_properties.title = md.stem
    p.core_properties.subject = 'DC Lab / Control System Crash Course'
    p.save(out)
    return len(p.slides)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--course', choices=list(COURSES))
    ap.add_argument('--output',type=Path,default=ROOT)
    ap.add_argument('--skip-slide-pdf', action='store_true')
    ap.add_argument('--slides-only', action='store_true', help='Rebuild decks without changing handouts')
    args = ap.parse_args()
    for folder,spec in COURSES.items():
        if args.course and folder != args.course:
            continue
        md = (ROOT/folder/spec['source'] if 'source' in spec
              else next((ROOT/folder/'notes').glob('*.md')))
        dest = args.output/folder
        slide_dest = dest/spec.get('slides_dir', 'slides')
        handout_dest = dest/spec.get('handout_dir', 'notes')
        slide_dest.mkdir(parents=True,exist_ok=True)
        make_handout = not args.slides_only and spec.get('handout', True)
        pptx = slide_dest/(md.stem+'.pptx')
        n = deck(md,spec,pptx)
        if not args.skip_slide_pdf:
            with tempfile.TemporaryDirectory(prefix='course-slides-') as temp:
                tmp = Path(temp)
                result = subprocess.run(['libreoffice','--headless',f'-env:UserInstallation={(tmp/"profile").as_uri()}',
                    '--convert-to','pdf','--outdir',str(tmp),str(pptx.resolve())],capture_output=True,text=True,timeout=120)
                generated = tmp/(md.stem+'.pdf')
                if result.returncode or not generated.exists():
                    raise RuntimeError(f'LibreOffice failed: {result.stdout}\n{result.stderr}')
                suffix = ' Slide.pdf' if folder == 'microcontrollers-and-pwm' else ' - Slides.pdf'
                # Temporary files and the checkout can be on different mounts.
                shutil.copyfile(generated, slide_dest/(md.stem+suffix))
            if folder == 'control_system':
                from control_system.source.export_diagrams import export_diagrams
                export_diagrams(slide_dest/(md.stem+suffix), ROOT/folder/'figures')
        if make_handout:
            handout_dest.mkdir(parents=True,exist_ok=True)
            handout(md,handout_dest/(md.stem+'.pdf'))
        kind = 'handout and slides' if make_handout else 'slides'
        print(f'{folder}: {kind} exported ({n} slides) to {dest}',flush=True)

if __name__ == '__main__':
    main()
