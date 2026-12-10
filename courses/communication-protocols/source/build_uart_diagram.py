"""Draw the UART 8-N-1 frame used by the communication and scheduler slides."""
from pathlib import Path
from html import escape
import pymupdf

out = Path(__file__).resolve().parents[1] / 'figures' / 'uart_8n1.svg'
# Idle, start, eight data bits (0x55, least significant bit first), stop, idle.
levels = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1]
labels = ['IDLE', 'START', 'D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'STOP', 'IDLE']
x0, step, high, low = 76, 83, 160, 275
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="430" viewBox="0 0 1160 430">',
         '<rect width="1160" height="430" fill="#F5F8FF"/>']
def text(x, y, value, size=20, color='#21283C', anchor='start'):
 parts.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>')
text(40, 46, 'UART 8-N-1: one byte, ten transmitted bits', 28, '#0C0A9E')
text(40, 88, 'Example byte 0x55 = 01010101; data is sent least significant bit first.', 20)
text(28, high+6, '1', 20);text(28, low+6, '0', 20)
path=[]
for i,(bit,label) in enumerate(zip(levels,labels)):
 x=x0+i*step; y=high if bit else low
 parts.append(f'<line x1="{x}" y1="130" x2="{x}" y2="310" stroke="#CCD4E4" stroke-dasharray="4 5"/>')
 if not i:path.append(f'M {x},{y}')
 else:path.append(f'L {x},{y}')
 path.append(f'L {x+step},{y}')
 text(x+step/2, 125, label, 17, '#187F93', 'middle')
 text(x+step/2, 335, str(bit) if 1<=i<=10 else '', 20, '#21283C', 'middle')
parts.append(f'<path d="{" ".join(path)}" fill="none" stroke="#0C0A9E" stroke-width="4"/>')
text(40, 393, '1 start bit + 8 data bits + no parity + 1 stop bit. There is no separate clock wire.', 21, '#187F93')
parts.append('</svg>')
out.write_text('\n'.join(parts))
with pymupdf.open(out) as doc:
 doc[0].get_pixmap(matrix=pymupdf.Matrix(2, 2)).save(out.with_suffix('.png'))
print(out)
