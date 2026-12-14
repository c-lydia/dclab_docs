"""Draw the omni lesson's diagrams and illustrative command plots.

Run with the course export dependencies. PNG feeds the slides; SVG and PDF
retain vector artwork. Wheel IDs follow the handout equations, not an assumed
physical mounting order. Curves are command calculations, not robot telemetry.
"""
from pathlib import Path
import os

os.environ.setdefault('MPLCONFIGDIR', '/tmp/omni-figures-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'figures'
BG, BLUE, CYAN, PINK, INK = '#F5F8FF', '#0C0A9E', '#187F93', '#B43177', '#21283C'
MUTED, RULE = '#57627B', '#CCD4E4'
plt.rcParams.update({
    'font.family': ['Ubuntu Sans', 'DejaVu Sans'], 'font.size': 14, 'axes.labelsize': 14,
    'axes.titlesize': 17, 'text.color': INK, 'axes.labelcolor': INK,
    'axes.edgecolor': MUTED, 'xtick.color': INK, 'ytick.color': INK,
    'figure.facecolor': BG, 'axes.facecolor': BG, 'grid.color': RULE,
    'axes.spines.top': False, 'axes.spines.right': False,
    'svg.fonttype': 'none', 'pdf.fonttype': 42, 'lines.linewidth': 2.7,
})


def finish(fig, name, caption):
    ROOT.mkdir(parents=True, exist_ok=True)
    fig.text(.5, .025, caption, ha='center', color=MUTED, fontsize=11)
    for ext in ('png', 'svg', 'pdf'):
        fig.savefig(ROOT / f'{name}.{ext}', dpi=200)
    plt.close(fig)


def arrow(ax, start, end, color=CYAN, style='-|>', **kw):
    patch = FancyArrowPatch(start, end, arrowstyle=style,
                            mutation_scale=19, linewidth=2.5, color=color, **kw)
    ax.add_patch(patch)
    return patch


def body_frame():
    fig, ax = plt.subplots(figsize=(14, 5.2))
    fig.subplots_adjust(left=.03, right=.98, top=.98, bottom=.14)
    ax.set(xlim=(-3.2, 8.5), ylim=(-1.9, 2.2), aspect='equal')
    ax.axis('off')
    ax.add_patch(Circle((0, 0), 1.1, facecolor='#E4EAF8', edgecolor=BLUE, linewidth=2))
    ax.text(0, -.48, 'BODY\nFRAME {b}', ha='center', va='center', fontsize=13, color=BLUE)
    ax.plot(0, 0, 'o', color=INK, markersize=6)
    arrow(ax, (0, 0), (0, 1.85), BLUE)
    arrow(ax, (0, 0), (-2.25, 0), CYAN)
    ax.text(.12, 1.8, '+x / forward', fontsize=16, color=BLUE)
    ax.text(-2.85, .2, '+y / left', fontsize=16, color=CYAN)
    theta = np.linspace(-.6, 1.15, 90)
    ax.plot(1.55*np.cos(theta), 1.55*np.sin(theta), color=PINK)
    arrow(ax, (1.55*np.cos(theta[-5]), 1.55*np.sin(theta[-5])),
          (1.55*np.cos(theta[-1]), 1.55*np.sin(theta[-1])), PINK)
    ax.text(1.45, -.95, r'$+\omega_z$', fontsize=20, color=PINK)
    ax.text(-1.1, -1.65, '+z points out of the page', fontsize=12, color=MUTED)
    for y, symbol, label, color in [
        (1.35, r'$v_x$', 'Forward / backward translation', BLUE),
        (.15, r'$v_y$', 'Left / right translation', CYAN),
        (-1.05, r'$\omega_z$', 'Counterclockwise / clockwise yaw', PINK),
    ]:
        ax.text(3.3, y, symbol, color=color, fontsize=25, va='center')
        ax.text(4.2, y+.12, label, fontsize=16, va='center')
        ax.text(4.2, y-.28, 'm/s' if symbol != r'$\omega_z$' else 'rad/s',
                fontsize=12, color=MUTED)
    finish(fig, 'body_frame', 'TOP VIEW  /  ROS REP-103 body-axis convention; schematic chassis, not a mounting drawing')


def wheel_response():
    r, length = .0635, .331
    k_trans, k_rot = np.sqrt(2)/(2*r), length/r
    matrix = np.array([[k_trans, -k_trans, -k_rot],
                       [k_trans, k_trans, -k_rot],
                       [k_trans, -k_trans, k_rot],
                       [k_trans, k_trans, k_rot]])
    commands = [(np.array([.5, 0, 0]), 'FORWARD', r'$v_x=0.5\;\mathrm{m/s}$'),
                (np.array([0, .5, 0]), 'LEFT', r'$v_y=0.5\;\mathrm{m/s}$'),
                (np.array([0, 0, 1]), 'YAW', r'$\omega_z=1.0\;\mathrm{rad/s}$')]
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), sharey=True)
    fig.subplots_adjust(left=.075, right=.98, bottom=.22, top=.77, wspace=.2)
    for ax, (command, title, value) in zip(axes, commands):
        speeds = matrix @ command
        ax.bar(np.arange(4), speeds, color=[CYAN if s >= 0 else PINK for s in speeds], width=.58)
        ax.axhline(0, color=INK, linewidth=1)
        ax.grid(axis='y', alpha=.5)
        ax.set_axisbelow(True)
        ax.set(xticks=range(4), xticklabels=['1', '2', '3', '4'],
               ylim=(-7.4, 7.4), xlabel='Wheel / CAN ID')
        ax.set_title(title + '\n' + value, pad=16, color=BLUE)
        for i, speed in enumerate(speeds):
            ax.text(i, speed + (.35 if speed >= 0 else -.35), f'{speed:+.2f}',
                    ha='center', va='bottom' if speed >= 0 else 'top', fontsize=12)
    axes[0].set_ylabel('Target wheel speed (rad/s)')
    finish(fig, 'wheel_response', 'CALCULATED FROM THE HANDOUT  /  Other chassis inputs are zero; targets before limiting; IDs do not imply physical positions')


def slew_timeout():
    # Use integer ticks to make the strict >0.5 s watchdog boundary exact.
    ticks = np.arange(45)
    ts, dt, amax = ticks*.05, .05, 15.
    received = set(range(4, 21, 2))  # Every 0.10 s from 0.20 through 1.00 s.
    last, previous, desired = 0, 0., 0.
    ages, targets, limited = [], [], []
    for tick in ticks:
        if tick in received:
            last, desired = tick, 6.
        age_ticks = tick-last
        target = 0. if age_ticks > 10 else desired
        previous += np.clip(target-previous, -amax*dt, amax*dt)
        ages.append(age_ticks*dt)
        targets.append(target)
        limited.append(previous)
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 5.2))
    fig.subplots_adjust(left=.07, right=.98, bottom=.21, top=.84, wspace=.24)
    a.step(ts, targets, where='post', linestyle='--', color=CYAN, label='Wheel target')
    a.step(ts, limited, where='post', color=BLUE, label='Published command')
    a.set(xlabel='Time (s)', ylabel='Wheel speed command (rad/s)',
          ylim=(-.4, 7.5), title='A 6 rad/s target becomes a ramp')
    a.legend(loc='upper left', fontsize=11, frameon=False, ncol=2)
    a.text(.65, 2.6, 'Maximum increment\n0.75 rad/s per tick', color=BLUE, fontsize=13)
    b.step(ts, ages, where='post', color=PINK)
    b.axhline(.5, linestyle='--', color=MUTED, linewidth=1.3)
    b.text(.12, .54, 'Timeout threshold: 0.50 s', fontsize=12, color=MUTED)
    b.plot([1.55], [.55], 'o', color=PINK)
    b.annotate('First stale tick: 1.55 s', (1.55, .55), (.75, .95),
               arrowprops={'arrowstyle':'->', 'color':PINK}, color=PINK, fontsize=12)
    b.set(xlabel='Time (s)', ylabel='Age of last command (s)',
          ylim=(-.04, 1.3), title='The watchdog zeros the target')
    for ax in (a, b):
        ax.axvline(1., color=CYAN, linewidth=1.2, linestyle=':')
        ax.axvline(1.55, color=PINK, linewidth=1.2, linestyle=':')
        ax.set_xlim(0, 2.2)
        ax.grid(alpha=.4)
        ax.set_axisbelow(True)
    finish(fig, 'slew_timeout', 'ILLUSTRATIVE COMMANDS  /  20 Hz; Amax = 15 rad/s²; last message at 1.00 s; the rate-limited command reaches zero at 1.90 s')


def command_flow():
    fig, ax = plt.subplots(figsize=(14, 5.2))
    fig.subplots_adjust(left=.02, right=.98, top=.98, bottom=.13)
    ax.set(xlim=(0, 14), ylim=(0, 4.8))
    ax.axis('off')

    def box(x, y, w, title, detail, dark=False):
        ax.add_patch(FancyBboxPatch((x, y), w, 1.03,
                     boxstyle='round,pad=0.03,rounding_size=0.08',
                     facecolor=BLUE if dark else '#E4EAF8', edgecolor=RULE))
        ax.text(x+w/2, y+.72, title, ha='center', va='center', fontsize=18,
                color='white' if dark else BLUE)
        ax.text(x+w/2, y+.29, detail, ha='center', va='center', fontsize=13,
                color='white' if dark else MUTED)

    ax.text(.25, 4.4, 'HOST / ROS 2', color=CYAN, fontsize=13)
    ax.text(10.45, 4.4, 'MOTOR CONTROLLER', color=CYAN, fontsize=13)
    box(.2, 2.7, 2.05, 'Teleop / Nav', 'Body-frame Twist')
    box(3.15, 2.7, 2.45, 'Kinematics', 'Timeout → transform\n→ per-wheel rate limit', True)
    box(6.5, 2.7, 2.5, 'can_drive_c', 'ROS messages ↔ CAN')
    box(10.35, 2.7, 3.35, 'STM32 velocity PID', 'Setpoint → motor drive', True)
    for start, end in [(2.25, 3.15), (5.6, 6.5), (9., 10.35)]:
        arrow(ax, (start, 3.2), (end, 3.2))
    ax.text(2.72, 3.95, '/cmd_vel', ha='center', fontsize=11, color=CYAN)
    ax.text(6.05, 3.95, '/publish_motor', ha='center', fontsize=11, color=CYAN)
    ax.text(9.68, 3.95, 'can0 / 1 Mbps', ha='center', fontsize=11, color=CYAN)
    box(10.35, .55, 3.35, 'Wheel + encoder', 'Measured angular velocity')
    arrow(ax, (11.05, 2.7), (11.05, 1.58), BLUE)
    arrow(ax, (13., 1.58), (13., 2.7), PINK)
    ax.text(13.22, 2.1, 'Local\nfeedback', fontsize=10, color=PINK)
    box(6.5, .55, 2.5, 'CAN feedback', 'Encoder frame decoding')
    box(2., .55, 3.5, 'ROS 2 monitoring', '/encoder_feedback')
    arrow(ax, (10.35, 1.07), (9., 1.07), PINK)
    arrow(ax, (6.5, 1.07), (5.5, 1.07), PINK)
    ax.text(7.75, 1.98, 'can_drive_c receive path', ha='center', fontsize=11, color=PINK)
    ax.text(6.5, .1, 'Telemetry returns measured wheel speeds; the STM32 closes the velocity loop.',
            ha='center', fontsize=12, color=MUTED)
    finish(fig, 'command_flow', 'LOGICAL MESSAGE FLOW  /  Four MotorCommand messages per 20 Hz control cycle; encoder feedback follows the receive path')


def main():
    for draw in (body_frame, wheel_response, slew_timeout, command_flow):
        draw()
    print('Generated 4 omni figures in PNG, SVG, and PDF formats.')


if __name__ == '__main__':
    main()
