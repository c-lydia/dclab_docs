"""Typeset LaTeX consistently in handouts and slides using local MathJax.

Math remains vector SVG in PDFs and PPTX (with a high-resolution PNG fallback).
The original LaTeX is stored in each equation picture's alternative text.
"""
import atexit
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
ET.register_namespace('', 'http://www.w3.org/2000/svg')
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')

import cairosvg
from PIL import ImageFont
from pptx.util import Inches
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.xmlchemy import OxmlElement

_worker = None


def close_worker():
    global _worker
    if _worker is not None:
        _worker.terminate()
        _worker.wait(timeout=5)
        _worker = None


atexit.register(close_worker)


@lru_cache(maxsize=2048)
def equation_svg(tex, size=20, color='21283C', display=True):
    global _worker
    if _worker is None:
        _worker = subprocess.Popen(['node', str(Path(__file__).with_name('render_math.cjs'))],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    _worker.stdin.write(json.dumps({'tex': tex, 'display': display}) + '\n')
    _worker.stdin.flush()
    result = _worker.stdout.readline()
    if not result:
        raise RuntimeError('MathJax worker failed. Run npm ci in courses/ (or set NODE_PATH to its node_modules).')
    result = json.loads(result)
    if 'error' in result:
        raise ValueError(result['error'])
    root = ET.fromstring(result['svg'])
    _, y, width, height = map(float, root.attrib['viewBox'].split())
    width_pt, height_pt = width * size / 1000, height * size / 1000
    depth_pt = max(0, (y + height) * size / 1000)
    root.set('width', f'{width_pt}pt'); root.set('height', f'{height_pt}pt')
    root.attrib.pop('style', None)
    svg = ET.tostring(root).replace(b'currentColor', ('#'+color).encode())
    return svg, width_pt, height_pt, depth_pt


def add_equation(slide, tex, x, y, size, color, max_width=None, max_height=None, display=True):
    svg, w, h, _ = equation_svg(tex, size, color, display)
    scale = min(1, max_width*72/w if max_width else 1,
                max_height*72/h if max_height else 1)
    png = cairosvg.svg2png(bytestring=svg, scale=4)
    sh = slide.shapes.add_picture(io.BytesIO(png), Inches(x), Inches(y),
                                  Inches(w*scale/72), Inches(h*scale/72))
    sh.name = 'LATEX / ' + tex
    sh._element.nvPicPr.cNvPr.set('descr', '$' + tex + '$')
    package = slide.part.package
    if not hasattr(package, '_latex_parts'):
        package._latex_parts = {}
    key = hashlib.sha256(svg).hexdigest()[:20]
    if key not in package._latex_parts:
        package._latex_parts[key] = Part(PackURI(f'/ppt/media/latex-{key}.svg'),
                                           'image/svg+xml', package, svg)
    rid = slide.part.relate_to(package._latex_parts[key], RT.IMAGE)
    ext_list = OxmlElement('a:extLst')
    ext = OxmlElement('a:ext'); ext.set('uri', '{96DAC541-7B7A-43D3-8B79-37D633B846F1}')
    from lxml import etree
    svg_blip = etree.SubElement(ext, '{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip')
    svg_blip.set('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed', rid)
    ext_list.append(ext); sh._element.blipFill.blip.append(ext_list)
    return sh


@lru_cache(maxsize=32)
def font_path(font, bold):
    pattern = font + (':style=Bold' if bold else '')
    return subprocess.check_output(['fc-match', '-f', '%{file}', pattern], text=True)


def math_text(slide, x, y, w, h, value, size, color, bold, font, template):
    """Lay out native prose and LaTeX inline, with baseline alignment and wrapping."""
    measure = ImageFont.truetype(font_path(font, bold), round(size*4))
    cursor_y = y
    last_shape = None
    for paragraph in value.split('\n'):
        tokens = re.findall(r'\$[^$]+\$|[^$\s]+\s*|\s+', paragraph)
        lines, line, width = [], [], 0
        for token in tokens:
            is_math = token.startswith('$') and token.endswith('$')
            if is_math:
                _, tw, th, depth = equation_svg(token[1:-1], size, color, False)
                tw += size*.15
            else:
                tw, th, depth = measure.getlength(token)/4, size, size*.20
            if line and width+tw > w*72:
                lines.append(line); line, width = [], 0
            line.append((token, tw, th, depth, is_math)); width += tw
        if line:
            lines.append(line)
        for line in lines:
            ascent = max([size*.85]+[th-depth for _,_,th,depth,m in line if m])
            descent = max([size*.25]+[depth for _,_,th,depth,m in line if m])
            cursor_x = x
            for token, tw, th, depth, is_math in line:
                if is_math:
                    last_shape = add_equation(slide, token[1:-1], cursor_x,
                        cursor_y+(ascent-(th-depth))/72, size, color, display=False)
                else:
                    last_shape = template.txt(slide, cursor_x, cursor_y+(ascent-size*.85)/72,
                        tw/72+.025, size*1.3/72, token.rstrip(), size, color, bold, font=font)
                cursor_x += tw/72
            cursor_y += max(size*1.22, ascent+descent+size*.10)/72
        cursor_y += 4/72
    if cursor_y > y+h+.12:
        raise ValueError(f'LaTeX text exceeds its box: {value!r} ({cursor_y-y:.2f} > {h:.2f} in)')
    return last_shape
