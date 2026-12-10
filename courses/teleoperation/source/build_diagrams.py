"""Generate editable DOT and vector SVG diagrams with Graphviz."""

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1] / 'figures'
STYLE = '''
graph [bgcolor="#F5F8FF", pad="0.3", nodesep="0.35", ranksep="0.5",
       fontname="DejaVu Sans", fontsize=18, fontcolor="#0C0A9E", labelloc=t];
node [shape=box, style="rounded,filled", fillcolor="#E4EAF8", color="#CCD4E4",
      fontname="DejaVu Sans", fontsize=12, fontcolor="#21283C", margin="0.18,0.12"];
edge [color="#187F93", fontname="DejaVu Sans", fontsize=10, fontcolor="#57627B", arrowsize=0.75];
'''

DIAGRAMS = {
    'architecture': r'''
rankdir=TB;
label="Teleoperation command architecture";
app [label="Android controller\nAnalog sticks + X stop toggle"];
bridge [label="dc_controller_legacy\nUDP receiver / decoder"];
teleop [label="omni_robot / main_node\nMapping + stop toggle + 0.50 s watchdog", fillcolor="#0C0A9E", fontcolor=white];
kin [label="Existing inverse kinematics\nChassis twist → wheel targets"];
can [label="Existing can_drive_c + STM32\nCAN transport + local motor control"];
physical [label="Independent physical stop circuit\nDrive enable / power path\nRobot-specific implementation", color="#B43177"];
app -> bridge [label="UDP port 55555 · nominal 50 Hz"];
bridge -> teleop [label="/pad · custom_messages/msg/BetterGamePad"];
teleop -> kin [label="/cmd_vel · geometry_msgs/msg/Twist\n20 Hz timer + zero on stopped input callbacks"];
kin -> can [label="/publish_motor · custom_messages/msg/MotorCommand"];
physical -> can [style=dashed, color="#B43177", label="Independent of ROS / Wi-Fi"];
{rank=same; physical; kin;}
''',
    'logic_flow': r'''
label="Callback logic and periodic output";
subgraph cluster_pad {
  label="On each /pad message"; color="#CCD4E4";
  receive [label="Check old timestamp\nSet estop if gap ≥ 0.50 s\nRecord arrival time"];
  x [label="New X press?\nPrevious=false, current=true", shape=diamond];
  toggle [label="estop = not estop\nClear stored target"];
  remember [label="Remember current X button value"];
  stop [label="Set estop = True\nClear target; require X release", color="#B43177"];
  map [label="Normalize → deadzones → scale\nClamp translation magnitude"];
  latch [label="estop is True?", shape=diamond];
  target [label="Store mapped target"];
  zero [label="If still stopped: publish zero now"];
  receive -> x;
  x -> toggle [label="Yes"];
  x -> remember [label="No"];
  toggle -> remember;
  remember -> latch;
  latch -> zero [label="Yes"];
  latch -> map [label="No"];
  map -> stop [label="Invalid byte", color="#B43177"];
  map -> target;
  stop -> zero;
}
subgraph cluster_timer {
  label="Every 0.05 s (steady clock)"; color="#CCD4E4";
  tick [label="No input yet OR age ≥ 0.50 s?", shape=diamond];
  timeout [label="Set estop = True\nClear target; require X release", color="#B43177"];
  select [label="estop is True?", shape=diamond];
  pubzero [label="Publish zero Twist"];
  pubtarget [label="Publish stored target Twist"];
  tick -> timeout [label="Yes"];
  tick -> select [label="No"];
  timeout -> select;
  select -> pubzero [label="Yes"];
  select -> pubtarget [label="No"];
}
zero -> tick [style=invis];
''',

}


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    for name, body in DIAGRAMS.items():
        dot = ROOT / f'{name}.dot'
        dot.write_text('digraph G {\n' + STYLE + body + '\n}\n')
        subprocess.run(['dot', '-Tsvg', str(dot), '-o', str(ROOT / f'{name}.svg')], check=True)


if __name__ == '__main__':
    main()
