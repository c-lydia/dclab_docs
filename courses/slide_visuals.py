"""Content-led layouts that retain the DC Lab template's typography and palette."""
from pptx.util import Inches, Pt
from latex_math import add_equation, math_text, font_path
from functools import lru_cache
from PIL import ImageFont



@lru_cache(maxsize=64)
def _measure_font(font, size, bold):
    measure = ImageFont.truetype(font_path(font, bold), round(size * 4))
    try:
        axes = measure.get_variation_axes()
        values = [700 if bold and axis['name'] == b'Weight' else axis['default'] for axis in axes]
        measure.set_variation_by_axes(values)
    except (OSError, AttributeError):
        pass
    return measure


def _cell_height(value, width, size, font, bold=False):
    """Estimate wrapped text with the same font and line spacing as the deck."""
    measure = _measure_font(font, size, bold)
    limit = width * 72 * .96
    lines = 0
    for paragraph in value.split('\n'):
        line = ''
        lines += 1
        for word in paragraph.split():
            candidate = (line + ' ' + word).strip()
            if measure.getlength(candidate) / 4 <= limit:
                line = candidate
                continue
            if line:
                lines += 1
            line = ''
            for character in word:
                if measure.getlength(line + character) / 4 > limit:
                    lines += 1
                    line = ''
                line += character
    return (lines * size * 1.22 + 4) / 72


def matrix_geometry(item, font):
    """Allocate space for wrapped cells; fail instead of exporting overlap."""
    widths = item.get('column_widths', [2.8, 3.0, 5.4])
    if len(widths) != 3 or any(width <= 0 for width in widths) or sum(widths) > 11.21:
        raise ValueError('Matrix needs three positive widths totalling at most 11.2 inches')
    x = .75
    columns = []
    for width in widths:
        columns.append((x, width))
        x += width + .3
    for size in (18, 17, 16):
        heights = [max(.52, max(_cell_height(str(value), width, size, font, k == 0)
                               for k, (value, width) in enumerate(zip(row, widths))) + .12)
                   for row in item['rows']]
        if sum(heights) <= 3.30:
            return columns, size, heights
    raise ValueError(f"Split the table across slides: {item['title']}")

def render(slide, item, root, t, add_image):
    kind = item['layout']
    points = item.get('bullets', [])
    takeaway = item.get('takeaway', '')

    def text(x,y,w,h,value,size=22,color=None,bold=False,font=None):
        if '$' in value:
            return math_text(slide,x,y,w,h,value,size,color or t.INK,bold,font or t.SANS,t)
        sh = t.txt(slide,x,y,w,h,value,size,color or t.INK,bold,font=font or t.SANS)
        for p in sh.text_frame.paragraphs:
            p.space_after = Pt(4)
        return sh

    def picture(x,y,w,h):
        if item.get('image'):
            add_image(slide,root/item['image'],x,y,w,h)

    def note(value=takeaway):
        if value:
            text(.72,6.43,11.85,.43,value,15,t.CYAN)

    if kind == 'control_diagram':
        from control_system.source.slide_diagrams import render as render_control_diagram
        render_control_diagram(slide, item, t)
    elif kind == 'image':
        # Large evidence on the left; a short interpretation on the right.
        picture(.68,2.23,7.15,4.05)
        t.line(slide,8.12,2.3,8.12,6.25,t.PINK,1.6)
        if points:
            text(8.42,2.32,4.15,1.35,points[0],23,t.BLUE,True)
        if len(points)>1:
            text(8.42,3.95,4.23,1.04,points[1],19)
        if len(points)>2:
            text(8.42,5.22,4.23,1.04,'\n'.join(points[2:]),19)
        note()
    elif kind == 'image_right':
        if points:
            text(.78,2.35,5.7,1.4,points[0],25,t.BLUE,True)
        if len(points)>1:
            text(.8,4.0,5.65,1.0,points[1],22)
        if len(points)>2:
            text(.8,5.3,5.65,1.0,'\n'.join(points[2:]),22)
        picture(6.95,2.25,5.65,4.0)
        note()
    elif kind == 'image_band':
        if points:
            text(.78,2.35,6.05,2.05,points[0],30,t.BLUE,True)
        picture(7.28,2.2,5.32,2.95)
        for j,point in enumerate(points[1:3]):
            x=.8+j*6.1
            t.line(slide,x,5.1,x+5.55,5.1,t.CYAN if j==0 else t.PINK,2)
            text(x,5.33,5.55,1.1,point,21)
        if takeaway:
            text(.8,6.65,11.7,.3,takeaway,12.5,t.CYAN)
    elif kind == 'wide_figure':
        if points:
            text(.8,2.18,11.7,1.02,points[0],25,t.BLUE,True)
        picture(.8,3.3,11.7,2.25)
        for j,point in enumerate(points[1:3]):
            x=.8+j*6.1
            text(x,5.65,5.55,.85,point,18 if len(point)>80 else 19)
        if takeaway:
            text(.8,6.65,11.7,.3,takeaway,12.5,t.CYAN)
    elif kind == 'figure':
        picture(.68,2.16,11.98,4.05)
        caption = ' '.join(points + ([takeaway] if takeaway else []))
        text(.72,6.38,11.8,.55,caption,13,t.MUTED)
    elif kind == 'comparison':
        for j,(label,main,detail) in enumerate(item['panels']):
            x=.7+j*6.1
            dark=j==1
            t.rect(slide,x,2.3,5.8,3.75,t.NAVY if dark else 'EAF0FA')
            text(x+.28,2.6,5.2,.4,label,13,'48CAE4' if dark else t.CYAN,True,t.MONO)
            text(x+.28,3.38,5.2,1.05,main,24 if len(main)>14 else 34,t.PALE if dark else t.BLUE,True,t.MONO)
            text(x+.28,4.85,5.2,.95,detail,21,t.PALE if dark else t.INK)
        note()
    elif kind == 'sequence':
        for j,(value,label,detail) in enumerate(item['steps']):
            x=.75+j*4.13
            t.line(slide,x,3.05,x+3.52,3.05,t.CYAN if j!=1 else t.PINK,2)
            text(x,2.25,3.52,.7,value,26 if len(value)>10 else 35,t.BLUE,True,t.MONO)
            text(x,3.45,3.52,.55,label,17,t.CYAN,True,t.MONO)
            text(x,4.25,3.52,1.5,detail,24)
            if j<2:
                t.line(slide,x+3.58,3.04,x+4.0,3.04,t.PINK,1.6,True)
        note()
    elif kind == 'calculation':
        add_equation(slide,item['formula'].strip('$'),.8,2.25,27,t.CYAN,11.7,.85)
        add_equation(slide,item['result'].strip('$'),.8,3.35,48,t.BLUE,11.7,.9)
        text(.84,4.43,11.7,.35,item['result_label'],12,t.PINK,True,t.MONO)
        t.line(slide,.82,5.0,12.5,5.0,t.PINK,1.5)
        text(.82,5.36,11.75,1.4,'\n'.join(points),18.5)
    elif kind == 'lab':
        for j,body in enumerate(points[:3]):
            y=2.38+j*1.4
            text(.75,y,.5,.5,f'{j+1:02}',24,t.PINK,True,t.MONO)
            text(1.5,y,6.2,1.12,body,21)
        if item.get('image'):
            picture(8.05,2.25,4.55,2.65)
        result_y=5.08 if item.get('image') else 3.0
        t.line(slide,8.08,result_y,12.6,result_y,t.PINK,1.5)
        text(8.12,result_y+.22,4.35,.35,'DONE WHEN',12,t.CYAN,True,t.MONO)
        text(8.12,result_y+.64,4.35,1.8,item['done'],22,t.BLUE,True)
    elif kind == 'matrix':
        columns, size, heights = matrix_geometry(item, t.SANS)
        for (x,w),label in zip(columns,item['headers']):
            text(x,2.28,w,.4,label,13,t.CYAN,True,t.MONO)
        y = 2.95
        for row, height in zip(item['rows'], heights):
            for k,((x,w),value) in enumerate(zip(columns,row)):
                text(x,y,w,height-.10,value,size,t.BLUE if k==0 else t.INK,k==0)
            t.line(slide,.75,y+height-.04,12.55,y+height-.04,t.RULE,.75)
            y += height
        note()
    elif kind == 'diagnostic':
        for x,w,label in [(.72,3.05,'YOU SEE'),(4.1,3.85,'PROBE NEXT'),(8.45,4.1,'WHAT IT TELLS YOU')]:
            text(x,2.28,w,.4,label,13,t.CYAN,True,t.MONO)
        for j,row in enumerate(item['rows']):
            y=3.0+j*1.18
            for k,(x,w,value) in enumerate(zip([.72,4.1,8.45],[3.05,3.85,4.1],row)):
                text(x,y,w,.97,value,20,t.PINK if k==0 else t.INK,k==0)
            t.line(slide,.72,y+1.03,12.6,y+1.03,t.RULE,.75)
    elif kind == 'challenge':
        text(.8,2.4,11.7,2.35,item['prompt'],38,t.PALE,True,t.MONO)
        text(.85,5.3,5.9,1.05,'Make a prediction.\nThen test it on the bench.',22,'48CAE4')
        text(.85,6.48,11.7,.4,item.get('experiment', 'Compare the result with your prediction.'),14,'A9B1D6')
    elif kind == 'focus':
        if points:
            text(.8,2.45,5.5,3.7,points[0],32,t.BLUE,True)
        t.line(slide,6.75,2.4,6.75,6.1,t.PINK,2)
        for j,point in enumerate(points[1:]):
            text(7.15,2.6+j*1.9,5.4,1.65,point,24)
        note()
    elif kind == 'checklist':
        for j,point in enumerate(points):
            y=2.35+j*1.25
            text(.8,y,.65,.45,f'{j+1:02}',24,t.CYAN,True,t.MONO)
            text(1.8,y,10.5,1.05,point,25,t.BLUE if j==0 else t.INK,j==0)
            if j<len(points)-1:
                t.line(slide,1.8,y+1.05,12.3,y+1.05,t.RULE,1)
        note()
    elif kind == 'story':
        if points:
            text(.78,2.35,11.8,1.35,points[0],30,t.BLUE,True)
        for j,point in enumerate(points[1:3]):
            x=.8+j*6.13
            t.line(slide,x,4.12,x+5.5,4.12,t.CYAN if j==0 else t.PINK,2)
            text(x,4.43,5.5,1.65,point,23)
        note()
    else:
        raise ValueError(f'Unknown visual layout: {kind}')
