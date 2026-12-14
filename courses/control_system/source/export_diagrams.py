"""Export native slide diagrams for reuse in the Markdown/PDF handout."""
from pathlib import Path
import pymupdf
from .slides import SPEC


def export_diagrams(pdf, destination):
    names = {'feedback': 'feedback_loop', 'architecture': 'system_architecture',
             'watchdog': 'command_watchdog'}
    destination = Path(destination)
    destination.mkdir(exist_ok=True, parents=True)
    with pymupdf.open(pdf) as source:
        for index, item in enumerate(SPEC['slides'], 1):
            if item['layout'] != 'control_diagram':
                continue
            name = names[item['diagram']]
            clip = pymupdf.Rect(.68*72, 2.23*72, 12.65*72, 6.42*72)
            document = pymupdf.open()
            page = document.new_page(width=clip.width, height=clip.height)
            page.show_pdf_page(page.rect, source, index, clip=clip)
            document.save(destination / (name+'.pdf'))
            page.get_pixmap(matrix=pymupdf.Matrix(2,2)).save(destination/(name+'.png'))
            (destination/(name+'.svg')).write_text(page.get_svg_image())
            document.close()
