"""Original course figures, Lydia Chheng / >_terminal_gremlin.

Graphviz draws interfaces and progress; Matplotlib draws coordinate geometry.
Run with the course export environment. No robot or network connection required.
"""
from pathlib import Path
import subprocess
import os
os.environ.setdefault('MPLCONFIGDIR', '/tmp/course-export-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle, Arc

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'figures'
STYLE = '''graph [bgcolor="white", pad="0.3", nodesep="0.35", ranksep="0.45", fontname="DejaVu Sans"];
node [shape=box, style="rounded,filled", fillcolor="#EDF2FA", color="#273B62", fontname="DejaVu Sans", fontsize=14, margin="0.18,0.13"];
edge [color="#405270", fontname="DejaVu Sans", fontsize=11, arrowsize=0.8];'''
DIAGRAMS = {
'interfaces': r'''rankdir=TB;
enc [label="Odometry-wheel encoders\nTranslation measurements"];
imu [label="IMU\nHeading measurement"];
est [label="Existing pose estimator\nPose + measured body velocity"];
tui [label="Waypoint TUI\nEditable local route"];
pad [label="Gamepad\nManual / auto / stop / confirm"];
main [label="Main node\nOne selected body-velocity command", fillcolor="#D8F0E7"];
drive [label="Existing omni kinematics\nMotor control"];
enc -> est; imu -> est;
est -> main [label="/odom"];
tui -> main [label="/waypoints\nload only while idle"];
pad -> main [label="/pad"];
main -> drive [label="/cmd_vel"];
''',
'waypoint_progress': r'''rankdir=TB;
load [label="Route accepted while IDLE\nIndex = 0; output = zero"];
nav [label="AUTO / NAVIGATING\nError → limited body velocity", fillcolor="#D8F0E7"];
settle [label="Inside position + heading tolerances\nOutput = zero; check measured motion"];
arrive [label="AUTO / ARRIVED\nOutput = zero; wait for RT", fillcolor="#D8F0E7"];
next [shape=diamond, label="Another waypoint?", fillcolor="#FFF7DD"];
end [label="IDLE / WAITING\nRoute cleared; output = zero"];
fault [label="Odometry fault → IDLE / FAULT\nPad timeout or X → ESTOP\nOutput = zero; retain current target", fillcolor="#FCE1DE"];
load -> nav [label="new B [start guards]"];
nav -> settle [label="pose in tolerance"];
settle -> nav [label="pose leaves tolerance"];
settle -> arrive [label="stationary across 0.30 s\nof advancing feedback"];
arrive -> nav [label="pose drifts / motion resumes"];
arrive -> next [label="new RT [arrival still valid]"];
next -> nav [label="yes: index + 1\nzero on confirmation tick"];
next -> end [label="no"];
nav -> fault [label="feedback fault", color="#A33D3D"];
arrive -> fault [style=dashed, color="#A33D3D"];
legend [shape=note, label="B pauses AUTO; LB selects manual.\nResume rechecks the current target.\nStop / fault checks apply throughout.", fillcolor="#FFF7DD"];
''',
}


DIAGRAMS['slide_progress'] = r'''rankdir=LR;
node [fontsize=18]; edge [fontsize=14];
nav [label="NAVIGATING\nPose error → velocity", fillcolor="#D8F0E7"];
settle [label="IN TOLERANCE\nZero; measured settling"];
arrived [label="ARRIVED\nZero; wait for RT", fillcolor="#D8F0E7"];
next [label="NEXT TARGET\nor IDLE if complete"];
nav -> settle [label="pose inside\ntolerances"];
settle -> arrived [label="0.30 s of new,\nstationary feedback"];
arrived -> next [label="new RT\n[arrival still valid]"];
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in DIAGRAMS.items():
        path = OUT / f'{name}.dot'
        path.write_text('digraph lesson {\n' + STYLE + '\n' + body + '\n}\n')
        for extension in ('svg', 'png', 'pdf'):
            subprocess.run(['dot', '-T'+extension, str(path), '-o', str(OUT/f'{name}.{extension}')], check=True)
    fig, ax = plt.subplots(figsize=(8.4, 5.0), layout='constrained')
    ax.set_aspect('equal')
    ax.set_xlim(-.68, 1.55)
    ax.set_ylim(-.38, .92)
    ax.axis('off')
    def arrow(start, end, color, label, label_pos):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', mutation_scale=16, lw=2, color=color))
        ax.text(*label_pos, label, color=color, fontsize=12)
    arrow((-.50, -.22), (.0, -.22), '#68758A', r'$x^o$', (.02, -.25))
    arrow((-.50, -.22), (-.50, .28), '#68758A', r'$y^o$', (-.55, .31))
    ax.text(-.60, -.34, 'odom axes', color='#68758A', fontsize=10)
    ax.add_patch(Rectangle((-.14, -.12), .28, .38, facecolor='#EDF2FA', edgecolor='#273B62', lw=2))
    arrow((0, 0), (0, .66), '#246B9A', r'$+x^b$ (forward)', (.04, .65))
    arrow((0, 0), (-.40, 0), '#246B9A', r'$+y^b$', (-.47, .07))
    ax.add_patch(Arc((0, 0), .65, .65, theta1=0, theta2=90, color='#68758A', linestyle='--'))
    ax.text(.24, .25, r'$\psi=90^\circ$', fontsize=12)
    ax.plot(1.12, 0, 'o', color='#D38826', markersize=10)
    ax.text(.84, -.13, 'Target (1, 0, 90°)', fontsize=12)
    arrow((.06, 0), (.90, 0), '#278062', r'$v^o=(+0.3,0)$ m/s', (.48, .15))
    ax.text(.43, -.32, r'$v^b=(0,-0.3)$ m/s'+'\nRightward motion; heading stays 90°', fontsize=12, color='#278062')
    ax.set_title('One motion, two coordinate frames', fontsize=17, loc='left', pad=10)
    fig.text(.98, .01, 'DCLab · Lydia Chheng / >_terminal_gremlin', ha='right', fontsize=8, color='#68758A')
    for extension in ('svg', 'png', 'pdf'):
        fig.savefig(OUT/f'coordinate_frames.{extension}', dpi=180)
    plt.close(fig)


if __name__ == '__main__':
    main()
