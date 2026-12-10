"""Draw the GA N20 encoder lesson's schematic illustrations (not a pinout)."""
from pathlib import Path
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/course-diagram-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

ROOT = Path(__file__).resolve().parents[1]/'figures'
ROOT.mkdir(exist_ok=True)
BLUE, CYAN, PINK, INK = '#0c0a9e','#187f93','#b43177','#21283c'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'svg.fonttype':'path'})

def setup(title):
    fig, ax = plt.subplots(figsize=(12,6),layout='constrained')
    ax.set(xlim=(0,12),ylim=(0,6)); ax.axis('off')
    ax.text(.2,5.65,title,fontsize=21,weight='bold',color=BLUE)
    return fig,ax

def box(ax,x,y,w,h,label,color=CYAN):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.03,rounding_size=0.08',
        facecolor='#eef2fa',edgecolor=color,linewidth=2))
    ax.text(x+w/2,y+h/2,label,ha='center',va='center',color=INK)

def arrow(ax,a,b,label='',color=CYAN):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',color=color,lw=2))
    if label: ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.15,label,ha='center',color=color,fontsize=11)

def save(fig,name):
    fig.savefig(ROOT/(name+'.svg'),facecolor='white')
    fig.savefig(ROOT/(name+'.png'),dpi=180,facecolor='white')
    plt.close(fig)

fig,ax=setup('GA N20: the encoder measures the motor shaft')
box(ax,.4,2.1,2.0,1.7,'Rear encoder\nA / B outputs')
box(ax,3.1,2.0,3.0,1.9,'DC motor\n6 V / 300 RPM\ngearmotor rating')
box(ax,6.8,2.0,2.2,1.9,'Gearbox\nratio N : 1')
ax.add_patch(Circle((10.7,2.95),.85,facecolor='#eef2fa',edgecolor=BLUE,lw=2))
ax.text(10.7,2.95,'Wheel /\noutput shaft',ha='center',va='center')
arrow(ax,(2.4,2.95),(3.1,2.95)); arrow(ax,(6.1,2.95),(6.8,2.95)); arrow(ax,(9,2.95),(9.85,2.95))
ax.text(.6,4.6,'Rear magnet + sensors',color=CYAN)
ax.text(6.8,4.6,'Motor turns faster than the wheel',color=CYAN)
ax.text(.6,1.0,'X1 wheel counts = pulses per motor-shaft turn × actual gear ratio',color=BLUE,fontsize=16)
ax.text(.6,.35,'Conceptual layout only. The 300 RPM label does not specify encoder counts or encoder supply voltage.',fontsize=11,color=INK)
save(fig,'n20_encoder_layout')

fig,axs=plt.subplots(2,1,figsize=(12,6),layout='constrained')
for ax,rev in zip(axs,[False,True]):
    ax.set(xlim=(0,9),ylim=(-.4,3.6)); ax.set_yticks([.5,2.5],['B','A']); ax.set_xticks([])
    ax.spines[['top','right','bottom']].set_visible(False)
    a=[0,1,1,0,0,1,1,0,0,0]
    b=[1,1,0,0,1,1,0,0,1,1] if rev else [0,0,1,1,0,0,1,1,0,0]
    ax.step(range(10),[v+2 for v in a],where='post',color=BLUE,lw=2.5)
    ax.step(range(10),b,where='post',color=PINK,lw=2.5)
    for x in [1,5]:
        ax.axvline(x,color=CYAN,ls='--',alpha=.65)
        ax.plot(x,1 if rev else 0,'o',color=CYAN)
    ax.set_title('B leads A: at A rising, B is HIGH → −1' if rev else 'A leads B: at A rising, B is LOW → +1',loc='left',color=BLUE,fontsize=16)
axs[1].set_xlabel('Time →   |   X1 decoding: count only the rising edges of A',color=INK)
save(fig,'quadrature_signals')

# Two execution paths, one lock. Shade only the protected part of each path.
fig, ax = plt.subplots(figsize=(12, 4.3), layout='constrained')
ax.set(xlim=(0, 12), ylim=(0, 4.3)); ax.axis('off')
ax.text(.15, 3.94, 'Encoder updates and snapshots share encoderMux',
        fontsize=20, weight='bold', color=BLUE)
for y, label, steps in [
    (2.6, 'ISR: onEncoder()', ['Read B', 'Acquire lock', 'Update count', 'Release lock', 'Return']),
    (1.15, 'LOOP: snapshot()', ['Call snapshot', 'Acquire lock', 'Copy L, R, time', 'Release lock', 'Calculate speed'])
]:
    ax.text(.15, y + .85, label, fontsize=12, weight='bold', color=INK)
    ax.add_patch(FancyBboxPatch((2.38, y - .12), 7.01, .94,
        boxstyle='round,pad=0.03', facecolor='#e4f3f5', edgecolor=CYAN, linestyle='--'))
    for i, step in enumerate(steps):
        x = .15 + 2.38 * i
        box(ax, x, y, 2.05, .7, step, CYAN if 1 <= i <= 3 else BLUE)
        if i < 4:
            arrow(ax, (x + 2.05, y + .35), (x + 2.38, y + .35))
ax.text(.15, .48, 'Same lock: the count update and snapshot cannot overlap.',
        fontsize=15, color=BLUE, weight='bold')
ax.text(.15, .08, 'Release before division, filtering, printing, or motor commands.',
        fontsize=13, color=INK)
save(fig, 'encoder_critical_section')

