"""Original signal maps for I2C, SPI, I2S and CAN; PNGs accompany editable SVGs."""
from pathlib import Path
from html import escape
import pymupdf
OUT=Path(__file__).resolve().parents[1]/'figures'
BLUE='#0C0A9E'; CYAN='#187F93'; PINK='#B04572'; INK='#21283C'
class Diagram:
 def __init__(self,title):
  self.p=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="620" viewBox="0 0 1200 620">','<rect width="1200" height="620" fill="#F5F8FF"/>']
  self.text(35,45,title,28,BLUE)
 def text(self,x,y,t,size=20,c=INK):self.p.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" fill="{c}">{escape(t)}</text>')
 def line(self,x,y,xx,yy,c=BLUE):self.p.append(f'<path d="M{x},{y} L{xx},{yy}" fill="none" stroke="{c}" stroke-width="3"/>')
 def box(self,x,y,w,h,t):
  self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#EAF0FA" stroke="{BLUE}" stroke-width="2"/>');self.text(x+15,y+32,t,22,BLUE)
 def dot(self,x,y):self.p.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{BLUE}"/>')
 def resistor(self,x,y,h=55):
  self.line(x,y,x,y+10);self.p.append(f'<rect x="{x-7}" y="{y+10}" width="14" height="{h-20}" fill="white" stroke="{BLUE}" stroke-width="2"/>');self.line(x,y+h-10,x,y+h)
 def save(self,name):
  svg=OUT/(name+'.svg');svg.write_text('\n'.join(self.p+['</svg>']))
  with pymupdf.open(svg) as d:d[0].get_pixmap(matrix=pymupdf.Matrix(1.6,1.6)).save(svg.with_suffix('.png'))

d=Diagram('I2C: shared SDA and SCL, pulled up to 3.3 V')
for x,label in [(45,'ESP32 controller'),(440,'Target A'),(830,'Target B')]:
 d.box(x,350,290,135,label);d.text(x+22,410,'SDA',20);d.text(x+205,410,'SCL',20);d.text(x+15,455,'Common reference: GND',17)
 for xx,yy in [(x+45,245),(x+230,295)]:d.line(xx,yy,xx,350);d.dot(xx,yy)
d.line(70,245,1100,245);d.line(70,295,1100,295,CYAN)
d.text(60,225,'SDA',20,BLUE);d.text(60,327,'SCL',20,CYAN)
for x,y in [(680,245),(760,295)]:
 d.text(x-30,100,'3.3 V',18);d.line(x,110,x,130);d.resistor(x,130,65);d.line(x,195,x,y);d.dot(x,y)
d.text(820,155,'One effective pull-up per net',19);d.text(820,185,'Check resistors already fitted.',17)
d.text(45,545,'Targets need distinct usable addresses on this bus.',22,CYAN)
d.text(45,585,'Signal map: verify module power and pin labels separately.',18)
d.save('i2c_bus')

d=Diagram('SPI: shared clock and data, separate chip selects')
d.box(35,100,235,410,'Controller')
for x,y,label in [(770,95,'Peripheral A'),(770,350,'Peripheral B')]:d.box(x,y,360,205,label)
for y,label in [(185,'SCK'),(245,'MOSI / COPI'),(305,'MISO / CIPO')]:
 trunk={185:470,245:535,305:600}[y]
 d.text(50,y-12,label,20);d.line(270,y,trunk,y);d.dot(trunk,y)
 # Branches to matching pins in both peripherals.
 offsets={185:55,245:100,305:145};off=offsets[y]
 d.line(trunk,y,trunk,95+off);d.line(trunk,95+off,770,95+off)
 d.line(trunk,y,trunk,350+off);d.line(trunk,350+off,770,350+off)
 d.text(790,95+off+5,label,18);d.text(790,350+off+5,label,18)
d.text(50,390,'CS A',20);d.line(270,380,710,380,PINK);d.line(710,380,710,275,PINK);d.line(710,275,770,275,PINK);d.text(790,280,'CS (active LOW)',18,PINK)
d.text(50,465,'CS B',20);d.line(270,455,720,455,CYAN);d.line(720,455,720,530,CYAN);d.line(720,530,770,530,CYAN);d.text(790,535,'CS (active LOW)',18,CYAN)
d.text(35,595,'Only the selected peripheral drives MISO. All devices share reference ground.',19,CYAN)
d.save('spi_bus')

d=Diagram('I2S: clocked stereo slots; MSB follows WS by one bit')
x0=155;step=28
for name,y in [('BCLK',155),('WS',270),('SD',405)]:d.text(35,y+8,name,22,BLUE)
# Show a small window around a right-to-left boundary; not a complete frame.
path=[]
for i in range(33):
 x=x0+i*step; y=140 if i%2 else 180
 if not path:path.append(f'M{x},{y}')
 else:path.append(f'L{x},{y}')
 path.append(f'L{x+step},{y}')
d.p.append(f'<path d="{" ".join(path)}" fill="none" stroke="{BLUE}" stroke-width="3"/>')
# WS transition on falling edge at x0+4*step; left MSB starts one period later.
boundary=x0+4*step
for a,b,c,e in [(x0,250,boundary,250),(boundary,250,boundary,290),(boundary,290,x0+33*step,290)]:d.line(a,b,c,e,CYAN)
d.text(170,235,'RIGHT',18,CYAN);d.text(570,320,'LEFT SLOT (WS LOW)',20,CYAN)
for a,b,label in [(x0,boundary,'...'),(boundary,boundary+2*step,'LSB'),(boundary+2*step,boundary+4*step,'MSB'),(boundary+4*step,boundary+6*step,'bit 14'),(boundary+6*step,x0+33*step,'... remaining left sample bits ...')]:
 d.box(a,375,b-a,58,'');d.text(a+5,412,label,16)
d.line(boundary,335,boundary+2*step,335,PINK);d.text(boundary-35,355,'1 BCLK',16,PINK)
d.text(35,515,'Timing window around a channel change; 16-bit slots in the bench example.',21)
d.text(35,565,'16,000 frames/s × 2 slots × 16 bits = 512,000 BCLK pulses/s',24,CYAN)
d.save('i2s_timing')

d=Diagram('CAN: two nodes and termination at both bus ends')
for x,label in [(35,'Node A'),(830,'Node B')]:
 d.box(x,95,320,100,label+' / ESP32');d.text(x+20,166,'TX21',19);d.text(x+235,166,'RX22',19)
 d.box(x,245,320,100,'CAN transceiver');d.text(x+20,318,'TXD',19);d.text(x+235,318,'RXD',19)
 d.line(x+45,195,x+45,245);d.line(x+260,195,x+260,245)
 d.text(x+75,385,'CANH',19);d.text(x+255,385,'CANL',19)
 d.line(x+65,345,x+65,430);d.line(x+245,345,x+245,480)
d.line(100,430,1075,430);d.line(100,480,1075,480,CYAN)
for x in (100,1075):
 d.dot(x,430);d.dot(x,480);d.resistor(x,430,50);d.text(x+15,462,'120 Ω',18,PINK)
d.text(400,412,'CANH ─ twisted pair ─ CANL',21,CYAN)
d.text(400,530,'120 Ω || 120 Ω ≈ 60 Ω',24,PINK)
d.text(35,575,'Power off for resistance checks. Share a reference; verify supply and enable pins.',19)
d.save('can_bus')
