"""Build the course's integrated circuit as native, editable KiCad symbols/nets.

Run from any directory, then use KiCad 10 to export PDF/SVG and run ERC.
The small local symbol library makes this project independent of user libraries.
"""
from pathlib import Path
from copy import deepcopy
import json
import math
import re
import uuid

ROOT = Path(__file__).resolve().parent
class Atom(str): pass

def parse(text):
    stack=[]
    for token in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+',text):
        if token=='(':
            node=[]
            if stack: stack[-1].append(node)
            stack.append(node)
        elif token==')': result=stack.pop()
        else: stack[-1].append(json.loads(token) if token.startswith('"') else Atom(token))
    return result

def dump(value,level=0):
    if isinstance(value,list):
        return '('+' '.join(dump(x,level+1) for x in value)+')'
    return str(value) if isinstance(value,Atom) else json.dumps(value)

def children(node,kind):
    return [x for x in node if isinstance(x,list) and x and x[0]==kind]

def child(node,kind): return children(node,kind)[0]
def uid(): return str(uuid.uuid4())
def q(s): return json.dumps(str(s))
def number(n): return f'{n:.4f}'.rstrip('0').rstrip('.') if isinstance(n,float) else str(n)

library=parse((ROOT/'course_symbols.kicad_sym').read_text())
symbols={s[1]:s for s in children(library,'symbol')}
sheet_id=uid()
items=[]
expected={}
pinends={}
used=set()

def pins(name):
    return [p for u in children(symbols[name],'symbol') for p in children(u,'pin')]

def text(x,y,value,size=1.6):
    items.append(f'(text {q(value)} (at {x} {y} 0) (effects (font (size {size} {size})) (justify left bottom)) (uuid {q(uid())}))')

def wire(a,b):
    items.append(f'(wire (pts (xy {number(a[0])} {number(a[1])}) (xy {number(b[0])} {number(b[1])})) (stroke (width 0) (type default)) (uuid {q(uid())}))')

def label(name,pos,angle=0):
    justify='right' if angle==180 else 'left'
    items.append(f'''(global_label {q(name)} (shape bidirectional)
      (at {number(pos[0])} {number(pos[1])} {angle})
      (effects (font (size 1.0 1.0)) (justify {justify})) (uuid {q(uid())})
      (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {number(pos[0])} {number(pos[1])} 0)
        (effects (font (size 1 1)) (hide yes))))''')

def component(name,ref,value,x,y,nets,angle=0,field_offset=(0,-6),dnp=False,suppress_labels=()):
    x, y = round(round(x/1.27)*1.27,4), round(round(y/1.27)*1.27,4)
    used.add(name)
    data=f'''(symbol (lib_id "Course:{name}") (at {x} {y} {angle}) (unit 1)
      (in_bom yes) (on_board yes) (dnp {'yes' if dnp else 'no'}) (uuid {q(uid())})
      (property "Reference" {q(ref)} (at {x+field_offset[0]} {y+field_offset[1]} {angle}) (effects (font (size 1.27 1.27)) {'(hide yes)' if name=='Power_Flag' else ''}))
      (property "Value" {q(value)} (at {x+field_offset[0]} {y+field_offset[1]+2.54} {angle}) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))
    '''
    seen=set()
    connections={}
    for pin in pins(name):
        num=str(child(pin,'number')[1])
        px,py,pa=map(float,child(pin,'at')[1:])
        rad=math.radians(angle)
        pos=(round(x+px*math.cos(rad)-py*math.sin(rad),4),round(y-px*math.sin(rad)-py*math.cos(rad),4))
        data+=f'(pin {q(num)} (uuid {q(uid())}))'
        net=nets.get(num)
        expected[f'{ref}.{num}']=net
        if pos in seen: continue
        seen.add(pos)
        if net is None:
            items.append(f'(no_connect (at {pos[0]} {pos[1]}) (uuid {q(uid())}))')
        else:
            direction=math.radians(pa+angle)
            length=10.16 if name=='TB6612FNG' and net=='+3V3' else 5.08
            end=(round(pos[0]-length*math.cos(direction),4),round(pos[1]+length*math.sin(direction),4))
            wire(pos,end)
            pinends[f'{ref}.{num}']=end
            if num not in suppress_labels:
                connections.setdefault(net,[]).append((end,pa+angle))
    for net,ends in connections.items():
        # Join stacked supply/ground pins to one bus and one global label.
        if (len(ends)>1 and len({round(p[1],4) for p,a in ends})==1
                and all(abs(math.cos(math.radians(a)))<.1 for p,a in ends)):
            points=sorted(p for p,a in ends)
            for a,b in zip(points,points[1:]): wire(a,b)
            for pos in points[1:-1]:
                items.append(f'(junction (at {pos[0]} {pos[1]}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))')
            pa=ends[0][1]
            ends=[(points[0] if math.sin(math.radians(pa))<0 else points[-1],pa)]
        for end,pa in ends:
            direction=math.radians(pa)
            if abs(math.cos(direction))<.1:
                # Horizontal labels avoid vertical labels colliding with fields.
                left=math.sin(direction)<0 or name=='Motor_DC'
                target=(round(end[0]+(-5.08 if left else 5.08),4),end[1])
                wire(end,target)
                label(net,target,180 if left else 0)
            else:
                label(net,end,int((pa+180)%360))
    data+=f'(instances (project "course_robot" (path "/{sheet_id}" (reference {q(ref)}) (unit 1)))))'
    items.append(data)

# All coordinates are mm on an A3 landscape sheet.
text(15,18,'COURSE ROBOT - ESP32 / GA N20 6 V 300 RPM / TWO ENCODERS',2.4)
text(15,24,'Pin-level electrical schematic. Encoder connector numbers are course terminal assignments, not a claimed factory plug order.',1.35)
text(15,31,'1. POWER - ADJUST OUTPUTS BEFORE CONNECTING LOADS',1.8)
component('Conn_02','J1','4S protected battery',35,49,{'1':'BAT_RAW','2':'GND'})
component('Fuse','F1','2 A reference',68,44,{'1':'BAT_RAW','2':'VBAT'})
component('Buck_Module','U3','Adjustable buck: 5.0 V',103,49,{'1':'VBAT','2':'GND','3':'+5V','4':'GND'},field_offset=(0,-13))
component('Buck_Module','U4','Adjustable buck: 6.0 V',167,49,{'1':'VBAT','2':'GND','3':'+6V','4':'GND'},field_offset=(0,-13))
text(211,39,'Buck symbols represent complete regulator modules,',1.35)
text(211,44,'including their switching components. IN-/OUT- share ground.',1.35)
text(211,49,'Use modules rated for 16.8 V input and the actual load.',1.35)
text(211,54,'Do not route motor current through the breadboard.',1.35)
text(211,59,'USB/external power: follow the DevKit power-input requirements.',1.35)
text(211,64,'DNP pull-ups: fit only when the encoder requires external pulls.',1.35)
component('Power_Flag','#FLG01','PWR_FLAG',25,66,{'1':'VBAT'},field_offset=(0,-5))
component('Power_Flag','#FLG02','PWR_FLAG',58,66,{'1':'GND'},field_offset=(0,-5))

text(15,82,'2. ESP32 AND MOTOR DRIVER',1.8)
gpio={'1':'+3V3','2':'GND','29':'GND','30':'+5V','5':'HEARTBEAT',
      '6':'ENC_R_A','7':'ENC_R_B','8':'STBY','9':'PWM_L','10':'PWM_R',
      '19':'ENC_L_A','20':'ENC_L_B','21':'BAT_ADC','22':'DIR_R_2',
      '23':'DIR_L_1','24':'DIR_R_1','25':'DIR_L_2'}
component('ESP32_DevKit_V1','U1','ESP32-WROOM DevKit V1',62,124,gpio,field_offset=(0,-33))
text(17,163,'RX2 = GPIO16; TX2 = GPIO17. Keep these free of PSRAM.',1.25)
text(17,168,'Right encoder moved off GPIO36/39 to allow ADC sampling.',1.25)
driver={'1':'MOTOR_L_P','2':'MOTOR_L_P','3':'GND','4':'GND','5':'MOTOR_L_N','6':'MOTOR_L_N',
        '7':'MOTOR_R_N','8':'MOTOR_R_N','9':'GND','10':'GND','11':'MOTOR_R_P','12':'MOTOR_R_P',
        '13':'+6V','14':'+6V','15':'PWM_R','16':'DIR_R_2','17':'DIR_R_1','18':'GND',
        '19':'STBY','20':'+3V3','21':'DIR_L_1','22':'DIR_L_2','23':'PWM_L','24':'+6V'}
component('TB6612FNG','U2','TB6612FNG',167,124,driver,field_offset=(20,-34))
text(126,163,'VCC = 3.3 V logic; VM = 6 V motor power.',1.25)
text(126,168,'All duplicated output and power pins are connected.',1.25)
component('R','R4','10k',205,116,{'1':'STBY','2':'GND'},field_offset=(6,-2))

text(243,82,'3. FOUR MOTORS / TWO ENCODER INPUTS',1.8)
for ref,x,y,pair in [('M1',254,105,'L'),('M2',295,105,'L'),('M3',340,105,'R'),('M4',380,105,'R')]:
    component('Motor_DC',ref,'N20 6V 300RPM',x,y,{'1':f'MOTOR_{pair}_P','2':f'MOTOR_{pair}_N'},field_offset=(12,-2),suppress_labels=('1','2') if ref in ('M2','M4') else ())
for a,b in [('M1','M2'),('M3','M4')]:
    for pin in ['1','2']: wire(pinends[f'{a}.{pin}'],pinends[f'{b}.{pin}'])
text(243,126,'Two motors in parallel per channel: verify combined stall current.',1.25)
component('Conn_04','J2','LEFT encoder terminals',260,149,{'1':'+3V3','2':'GND','3':'ENC_L_A','4':'ENC_L_B'},field_offset=(0,-10))
component('Conn_04','J3','RIGHT encoder terminals',333,149,{'1':'+3V3','2':'GND','3':'ENC_R_A','4':'ENC_R_B'},field_offset=(0,-10))
text(243,169,'J2/J3: 1 = VCC, 2 = GND, 3 = A, 4 = B (course wiring).',1.25)
text(243,174,'Requires encoders that support 3.3 V supply and signal levels.',1.25)
text(243,179,'Verify the actual motor harness labels; never guess wire colors.',1.25)
text(243,184,'Only one encoder per side is read. Do not join encoder outputs.',1.25)

text(15,191,'4. BATTERY SENSING AND HEARTBEAT',1.8)
component('R','R1','100k 1%',36,211,{'1':'VBAT','2':'BAT_ADC'},field_offset=(8,-2),suppress_labels=('2',))
component('R','R2','22k 1%',36,237,{'1':'BAT_ADC','2':'GND'},field_offset=(8,-2))
component('C','C1','100n',80,237,{'1':'BAT_ADC','2':'GND'},field_offset=(7,-2),suppress_labels=('1',))
wire(pinends['R1.2'],pinends['R2.1'])
wire(pinends['R2.1'],pinends['C1.1'])
pos=pinends['R2.1']
items.append(f'(junction (at {pos[0]} {pos[1]}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))')
text(15,258,'BAT_ADC -> GPIO32. Expected 3.03 V at 16.8 V battery.',1.25)
component('R','R3','330R',125,211,{'1':'HEARTBEAT','2':'LED_A'},field_offset=(7,-2))
component('LED','D1','Heartbeat LED',125,237,{'1':'GND','2':'LED_A'},angle=90,field_offset=(12,-2),suppress_labels=('2',))
wire(pinends['R3.2'],pinends['D1.2'])
text(103,258,'GPIO4 toggles once per second.',1.25)

text(200,197,'5. LOCAL DECOUPLING / OPTIONAL ENCODER PULL-UPS',1.8)
for ref,x,net,val in [('C2',212,'+3V3','100n'),('C3',245,'+3V3','10u / 10V'),('C4',278,'+6V','100n'),('C5',311,'+6V','10u / 16V')]:
    component('C',ref,val,x,212,{'1':net,'2':'GND'},field_offset=(7,-2))
text(200,228,'C2/C3 at U2 VCC; C4/C5 at U2 VM. May already be on the module.',1.2)
for ref,x,net in [('R5',212,'ENC_L_A'),('R6',256,'ENC_L_B'),('R7',300,'ENC_R_A'),('R8',344,'ENC_R_B')]:
    component('R',ref,'10k DNP',x,240,{'1':'+3V3','2':net},field_offset=(9,-2),dnp=True)

embedded=[]
for name in sorted(used):
    s=deepcopy(symbols[name]);s[1]='Course:'+name;embedded.append(dump(s))
document=f'''(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")
 (uuid {q(sheet_id)}) (paper "A3")
 (title_block (title "GA N20 integrated course circuit") (rev "1")
  (company "DC Lab") (comment 1 "ESP32-WROOM / two measured encoders / four motors"))
 (lib_symbols {' '.join(embedded)})
 {' '.join(items)}
 (embedded_fonts no))'''
(ROOT/'course_robot.kicad_sch').write_text(document)
(ROOT/'course_robot.kicad_pro').write_text(json.dumps({'meta':{'filename':'course_robot.kicad_pro','version':1}},indent=2))
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Course") (type "KiCad") (uri "${KIPRJMOD}/course_symbols.kicad_sym") (options "") (descr "Course circuit symbols")))\n')
(ROOT/'expected_connections.json').write_text(json.dumps(expected,indent=2))
print('Built course_robot.kicad_sch with',len(expected),'pin assignments')
