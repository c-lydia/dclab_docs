"""Export the course contents with the shared handout typography."""
from pathlib import Path
import subprocess
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent


def main():
    body = subprocess.run(
        ['pandoc', '-f', 'markdown', '-t', 'html5', '--section-divs'],
        input=(ROOT / 'COURSE_FLOW.md').read_text(), capture_output=True,
        text=True, check=True).stdout
    css = (ROOT / 'course_notes.css').read_text()
    css += '\nsection.level3 { break-inside: avoid; }\n'
    css += 'section.level2 > p:first-of-type { break-after: avoid; }\n'
    document = ('<!doctype html><html><head><meta charset="utf-8">'
                '<title>Course Flow — Embedded Control and Mobile Robotics</title>'
                '<style>' + css + '</style></head><body>' + body + '</body></html>')
    destination = ROOT / 'COURSE_FLOW.pdf'
    HTML(string=document, base_url=str(ROOT) + '/').write_pdf(destination)
    print(destination)


if __name__ == '__main__':
    main()
