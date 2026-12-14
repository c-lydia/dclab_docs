"""Landscape teaching figures derived from the teleop equations and callbacks."""
from pathlib import Path
import os
import subprocess

os.environ.setdefault('MPLCONFIGDIR', '/tmp/teleop-export-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'figures'
BG, BLUE, CYAN, PINK, INK = '#F5F8FF', '#0C0A9E', '#187F93', '#B43177', '#21283C'
plt.rcParams.update({'font.family': ['Ubuntu Sans', 'DejaVu Sans'],
                     'font.size': 15, 'figure.facecolor': BG, 'axes.facecolor': BG,
                     'text.color': INK, 'axes.labelcolor': INK,
                     'svg.fonttype': 'none', 'pdf.fonttype': 42,
                     'axes.spines.top': False, 'axes.spines.right': False})
STYLE = r'''
graph [bgcolor="#F5F8FF", pad="0.25", nodesep="0.4", ranksep="0.55"];
node [shape=box, style="rounded,filled", fillcolor="#E4EAF8", color="#CCD4E4",
      fontname="DejaVu Sans", fontsize=18, fontcolor="#21283C", margin="0.18,0.15"];
edge [color="#187F93", fontname="DejaVu Sans", fontsize=15, fontcolor="#57627B", arrowsize=0.8];
'''
DIAGRAMS = {
    'slide_architecture': r'''
rankdir=LR;
app [label="Android\ncontroller"];
bridge [label="UDP\nreceiver"];
teleop [label="main.py\nTeleop + stop", fillcolor="#0C0A9E", fontcolor=white];
kin [label="Inverse\nkinematics"];
drive [label="CAN + motor\ncontroller"];
app -> bridge [label="UDP\n55555"];
bridge -> teleop [label="/pad"];
teleop -> kin [label="/cmd_vel"];
kin -> drive [label="/publish_motor"];
''',
    'slide_pad_flow': r'''
rankdir=LR;
age [label="Check old input age\nThen save arrival time"];
x [label="New X press?", shape=diamond];
toggle [label="Toggle estop\nClear target"];
remember [label="Remember X\nCheck estop"];
zero [label="Stopped:\npublish zero", color="#B43177"];
map [label="Enabled:\nmap sticks\nand store target"];
age -> x;
x -> toggle [label="Yes"];
x -> remember [label="No"];
toggle -> remember;
remember -> zero;
remember -> map;
{rank=same;zero;map;}
''',
    'slide_timer_flow': r'''
rankdir=LR;
age [label="Missing input or\nage ≥ 0.50 s?", shape=diamond];
stop [label="Set estop = True\nClear target\nRequire X release", color="#B43177"];
choose [label="estop is True?", shape=diamond];
zero [label="Publish\nzero Twist", color="#B43177"];
command [label="Publish\nstored Twist"];
age -> stop [label="Yes"];
age -> choose [label="No"];
stop -> choose;
choose -> zero [label="Yes"];
choose -> command [label="No"];
{rank=same;zero;command;}
''',
}


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    for name, body in DIAGRAMS.items():
        dot = ROOT / f'{name}.dot'
        dot.write_text('digraph G {\n' + STYLE + body + '\n}\n')
        subprocess.run(['dot', '-Tsvg', str(dot), '-o', str(ROOT / f'{name}.svg')], check=True)

    r = np.linspace(0, np.sqrt(2), 1200)
    d = 0.1
    hard = np.where(r <= d, 0, r)
    filtered = np.where(r <= d, 0, (np.minimum(r, 1)-d)/(1-d))
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.4))
    fig.subplots_adjust(left=.07, right=.98, bottom=.18, top=.84, wspace=.27)
    for ax in axes:
        ax.plot(r, hard, '--', color=PINK, linewidth=2.2, label='Basic threshold')
        ax.plot(r, filtered, color=BLUE, linewidth=3, label='Rescaled + clamped')
        ax.grid(alpha=.2)
        ax.set_xlabel('Input radius')
        ax.set_ylabel('Output magnitude')
    axes[0].set(xlim=(0, .25), ylim=(0, .27), title='Near neutral: remove the jump')
    axes[0].axvline(d, color=CYAN, linewidth=1.3)
    axes[0].text(.104, .24, 'd = 0.10', color=CYAN, fontsize=12)
    axes[1].set(xlim=(0, 1.42), ylim=(0, 1.45), title='At a diagonal: cap the magnitude')
    axes[1].axhline(1, color=CYAN, linewidth=1.3)
    axes[1].legend(loc='upper left', fontsize=11, frameon=False)
    for ext in ('svg', 'png'):
        fig.savefig(ROOT / f'deadzone_response.{ext}', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
