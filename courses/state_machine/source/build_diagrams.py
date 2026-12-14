"""Original DCLab teaching diagrams for the state-machine lesson.

Course author: Lydia Chheng. Figures depict the course adaptation, not a copied
textbook or production state graph. Requires Graphviz dot; no robot dependencies.
"""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / 'figures'
STYLE = '''graph [bgcolor="white", pad="0.3", nodesep="0.5", ranksep="0.65", fontname="DejaVu Sans"];
node [shape=box, style="rounded,filled", fillcolor="#EDF2FA", color="#273B62", fontname="DejaVu Sans", fontsize=15, margin="0.22,0.15"];
edge [color="#405270", fontname="DejaVu Sans", fontsize=12, arrowsize=0.8];'''
DIAGRAMS = {
    'state_transitions': r'''rankdir=TB;
start [shape=circle, label="", width=0.15, fillcolor="#273B62"];
idle [label="IDLE\nOutput: zero"];
manual [label="TELEOP\nOutput: mapped velocity", fillcolor="#D8F0E7"];
stop [label="ESTOP\nOutput: zero\nFault / stop latched", fillcolor="#FCE1DE", color="#A33D3D"];
start -> idle [label="startup"];
idle -> manual [label="new X press\n[valid, fresh, neutral;\nA released]"];
manual -> stop [label="new X press\nOR input fault", color="#A33D3D"];
idle -> stop [label="invalid input / timeout*", color="#A33D3D"];
stop -> idle [label="new A press\n[valid, fresh, neutral;\nX released]"];
legend [shape=note, fillcolor="#FFF7DD", label="[ ] = guard condition\nFaults take priority over reset / enable.\n* Timeout begins after first valid sample."];
''',
    'command_ownership': r'''rankdir=TB;
pad [label="Gamepad + UDP receiver\n/pad: BetterGamePad"];
subgraph cluster_node {
label="Teleop(Node) — ordinary ROS node"; color="#98A8C4"; style=rounded; fontsize=18;
input [label="Input callback\nValidate axes + detect button edges\nCheck reception gap"];
state [label="State + target + input timestamp\nTransition table / entry actions"];
timer [label="20 Hz timer\nCheck watchdog + choose command"];
gate [label="Final output decision\nTELEOP + fresh input?\nOtherwise ZERO", fillcolor="#D8F0E7"];
input -> state; state -> timer; timer -> gate;
input -> gate [label="stop event:\npublish zero now", color="#A33D3D"];
}
kin [label="/cmd_vel: Twist\nExisting inverse kinematics"];
drive [label="Motor-command topic -> CAN driver\nMotor controller with its own watchdog"];
pad -> input; gate -> kin; kin -> drive;
''',
    'recovery_sequence': r'''rankdir=TB;
node [fontsize=14];
boot [label="1. Startup / held X\nIDLE: zero; held button is not an edge"];
enable [label="2. Release buttons, center sticks, new X press\nTELEOP: zero on entry", fillcolor="#D8F0E7"];
move [label="3. Subsequent valid stick sample\nTELEOP: mapped velocity", fillcolor="#D8F0E7"];
fault [label="4. Input age reaches 0.50 s\nESTOP: clear target; publish zero", fillcolor="#FCE1DE"];
reconnect [label="5. Packets return / buttons held\nESTOP remains latched: zero", fillcolor="#FCE1DE"];
reset [label="6. Release buttons, center sticks, new A press\nIDLE: zero; reset does not enable"];
again [label="7. Release A, new X press with neutral input\nTELEOP: wait for subsequent motion sample", fillcolor="#D8F0E7"];
boot -> enable -> move -> fault -> reconnect -> reset -> again;
''',
}


# Compact landscape variants for the classroom deck.
DIAGRAMS.update({
    'slide_transitions': r"""rankdir=LR;
node [fontsize=20]; edge [fontsize=16];
idle [label="IDLE\nzero output"];
manual [label="TELEOP\nmapped velocity", fillcolor="#D8F0E7"];
stop [label="ESTOP\nlatched zero", fillcolor="#FCE1DE"];
idle -> manual [label="new X\n[enable guards]"];
manual -> stop [label="new X / fault", color="#A33D3D"];
idle -> stop [label="input fault", color="#A33D3D"];
stop -> idle [label="new A [reset guards]"];
""",
    'slide_command_path': r"""rankdir=LR;
node [fontsize=19]; edge [fontsize=14];
pad [label="UDP receiver\n/pad"];
state [label="Manual node\nValidate + transition"];
gate [label="Final output gate\nPermitted target or ZERO",fillcolor="#D8F0E7"];
drive [label="Kinematics + CAN\nMotor watchdog"];
pad -> state -> gate;
gate -> drive [label="/cmd_vel"];
""",
})

def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    for name, body in DIAGRAMS.items():
        source = FIGURES / (name + '.dot')
        source.write_text('digraph lesson {\n' + STYLE + '\n' + body + '\n}\n')
        for extension in ('svg', 'png', 'pdf'):
            subprocess.run(['dot', '-T' + extension, str(source), '-o', str(FIGURES / (name + '.' + extension))], check=True)
        print(name)

if __name__ == '__main__':
    main()
