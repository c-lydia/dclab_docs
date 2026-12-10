"""Render course illustrations from the KiCad-exported PDF, without redrawing nets."""
from pathlib import Path
import io
import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / 'figures'
doc = pymupdf.open(ROOT / 'course_robot.pdf')
page = doc[0]

def crop(mm):
    rect = pymupdf.Rect(*(v * 72 / 25.4 for v in mm))
    pix = page.get_pixmap(clip=rect, matrix=pymupdf.Matrix(4,4), alpha=False)
    return Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')

crop((14,79,225,173)).save(OUT/'course_control.png')
crop((236,79,405,187)).save(OUT/'course_motors.png')
power = crop((14,28,199,74))
sensing = crop((14,189,174,263))
width = 1800
def fit(im):
    return im.resize((width,round(im.height*width/im.width)),Image.Resampling.LANCZOS)
power,sensing=fit(power),fit(sensing)
combined=Image.new('RGB',(width,power.height+sensing.height+45),'white')
combined.paste(power,(0,0));combined.paste(sensing,(0,power.height+45))
combined.save(OUT/'course_power_sensing.png')
print('Rendered three illustrations directly from the KiCad PDF')
