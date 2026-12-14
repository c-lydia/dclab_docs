"""Generate illustrative control plots in the shared DCLab palette.

Run from any directory. PNGs feed PowerPoint; SVG/PDF preserve vector artwork.
All curves are synthetic, not measurements of the course robot.
"""
from pathlib import Path
import os

os.environ.setdefault('MPLCONFIGDIR', '/tmp/control-system-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / 'figures'
BG, BLUE, CYAN, PINK, INK = '#F5F8FF', '#0C0A9E', '#187F93', '#B43177', '#21283C'
plt.rcParams.update({
    'font.family': 'Ubuntu Sans', 'font.size': 15, 'axes.labelsize': 16,
    'axes.titlesize': 17, 'text.color': INK, 'axes.labelcolor': INK,
    'axes.edgecolor': '#57627B', 'xtick.color': INK, 'ytick.color': INK,
    'figure.facecolor': BG, 'axes.facecolor': BG, 'grid.color': '#CCD4E4',
    'axes.spines.top': False, 'axes.spines.right': False,
    'svg.fonttype': 'none', 'pdf.fonttype': 42, 'lines.linewidth': 2.8,
})


def finish(fig, name, assumption):
    fig.text(.5, .015, 'ILLUSTRATIVE MODEL  /  ' + assumption,
             ha='center', fontsize=11, color='#57627B')
    fig.tight_layout(rect=(0, .07, 1, 1))
    ROOT.mkdir(exist_ok=True)
    for ext in ('png', 'svg', 'pdf'):
        fig.savefig(ROOT / f'{name}.{ext}', dpi=200)
    plt.close(fig)


def axes_pair():
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 4.6))
    for ax in axes:
        ax.grid(alpha=.6)
        ax.set_axisbelow(True)
    return fig, axes


def simulate(kp, ki, antiwindup=True, scenario='load'):
    """Euler simulation: tau*w_dot + w = K*u - load; dt=10 ms.

    Direction-aware conditional integration matches the slide pseudocode.
    Saturation scenario holds an unreachable reference, then lowers it.
    """
    dt, gain, tau = .01, .08, .25
    ts = np.arange(0, 8 + dt / 2, dt)
    w, integral = 0., 0.
    speed, effort, stored = [], [], []
    ref = np.where(ts < 3, 30., 10.) if scenario == 'saturation' else np.full_like(ts, 10.)
    for time, target in zip(ts, ref):
        e = target - w
        raw = kp * e + integral
        if not antiwindup or abs(raw) <= 255 or (raw > 255 and e < 0) or (raw < -255 and e > 0):
            integral += ki * e * dt
        u = np.clip(kp * e + integral, -255, 255)
        speed.append(w)
        effort.append(u)
        stored.append(integral)
        load = 3. if scenario == 'load' and time >= 3 else 0.
        w += dt / tau * (gain * u - load - w)
    return ts, ref, np.array(speed), np.array(effort), np.array(stored)


def main():
    fig, a = plt.subplots(figsize=(13.8, 4.6))
    a.grid(alpha=.6)
    a.set_axisbelow(True)
    ts = np.linspace(0, 4, 401)
    a.plot(ts, 12 * (1 - np.exp(-ts/.25)), color=CYAN, label='Left wheel')
    a.plot(ts, 10.8 * (1 - np.exp(-ts/.3)), color=PINK, label='Right wheel')
    a.set(xlabel='Time (s)', ylabel='Wheel speed (rad/s)', title='Same PWM command, different speeds')
    a.legend(frameon=False)
    finish(fig, 'open_loop_drift', 'same PWM input; different motor gains and time constants; example wheel speeds')

    fig, (a, b) = axes_pair()
    ts = np.linspace(0, 1.5, 301); tau = .25; final = 12.
    a.step([0, .1, 1.5], [0, 180, 180], where='post', color=CYAN)
    a.set(xlabel='Time (s)', ylabel='PWM command (count)', ylim=(-5, 210), title='Input step: 0 to 180')
    y = final*(1-np.exp(-np.maximum(ts-.1, 0)/tau))
    b.plot(ts, y, color=BLUE)
    b.axhline(final, color=CYAN, linestyle='--', linewidth=1.5)
    b.axhline(.632*final, color=PINK, linestyle=':', linewidth=1.5)
    b.plot(.1+tau, .632*final, 'o', color=PINK)
    b.annotate('63.2% = 7.58 rad/s\n$\\tau = 0.25\\,\\mathrm{s}$ after step', (.35, 7.58), (.55, 4),
               arrowprops={'arrowstyle': '->', 'color': PINK}, fontsize=13)
    b.set(xlabel='Time (s)', ylabel='Wheel speed (rad/s)', title='First-order response')
    finish(fig, 'step_response', '$K=\\frac{12}{180}=0.0667$ (rad/s)/count; no deadzone in this model')

    fig, (a, b) = axes_pair()
    u = np.linspace(-255, 255, 511)
    y = .075*np.sign(u)*np.maximum(np.abs(u)-45, 0)
    a.plot(u, y, color=BLUE)
    a.axvspan(-45, 45, color=PINK, alpha=.13)
    a.text(0, 5, 'Deadzone', color=PINK, ha='center')
    a.set(xlabel='PWM command (count)', ylabel='Steady speed (rad/s)', title='Static friction creates a threshold')
    b.plot(u, np.clip(u, -255, 255), color=CYAN)
    raw = np.linspace(-450, 450, 301)
    b.clear(); b.grid(alpha=.6); b.plot(raw, np.clip(raw, -255, 255), color=CYAN)
    b.set(xlabel='Requested effort (count)', ylabel='Applied PWM (count)', title='The driver also has a hard limit', yticks=[-255, 0, 255])
    finish(fig, 'deadzone_saturation', 'example deadzone ±45 counts; real thresholds vary by wheel and direction')

    fig, (a, b) = axes_pair()
    ts = np.arange(0, 1, .01); cpr = 350.; true = 10.
    ticks = np.floor(true*ts*cpr/(2*np.pi))
    raw = np.diff(ticks, prepend=0)*2*np.pi/(cpr*.01)
    filt = []; previous = 0.
    for value in raw:
        previous = .25*value + .75*previous; filt.append(previous)
    a.step(ts, raw, where='post', color=PINK, label='10 ms count window', alpha=.8)
    a.plot(ts, filt, color=BLUE, label='Filtered, $\\alpha = 0.25$')
    a.axhline(true, color=CYAN, linestyle='--', label='True model speed')
    a.set(xlabel='Time (s)', ylabel='Speed (rad/s)', title='Counting creates quantization'); a.legend(fontsize=11, frameon=False)
    deriv = np.diff(raw, prepend=raw[0])/.01
    b.step(ts, deriv, where='post', color=PINK)
    b.set(xlabel='Time (s)', ylabel='Speed difference / Δt (rad/s²)', title='Differentiation magnifies each count')
    finish(fig, 'encoder_quantization', '350 counts/wheel revolution; x1 example only; calibrate actual CPR')

    fig, (a, b) = axes_pair()
    for kp, ki, color, label in [(25, 0, PINK, 'P only'), (25, 100, BLUE, 'PI')]:
        ts, ref, speed, effort, _ = simulate(kp, ki)
        a.plot(ts, speed, color=color, label=label)
        b.plot(ts, effort, color=color, label=label)
    a.plot(ts, ref, '--', color=CYAN, label='Target')
    for ax in (a, b):
        ax.axvline(3, color='#57627B', linestyle=':', linewidth=1.4)
        ax.legend(frameon=False, fontsize=12)
        ax.set_xlabel('Time (s)')
    a.set(ylabel='Wheel speed (rad/s)', title='PI recovers from a load disturbance')
    b.set(ylabel='PWM command (count)', title='Integral action supplies extra effort')
    finish(fig, 'pi_load_response', '$K=0.08$; $\\tau=0.25\\,\\mathrm{s}$; load subtracts 3 rad/s from t = 3 s; synthetic gains')

    fig, (a, b) = axes_pair()
    for aw, color, label in [(False, PINK, 'No anti-windup'), (True, BLUE, 'Conditional integration')]:
        ts, ref, speed, _, stored = simulate(25, 100, aw, 'saturation')
        a.plot(ts, speed, color=color, label=label)
        b.plot(ts, stored, color=color, label=label)
    a.plot(ts, ref, '--', color=CYAN, label='Target')
    for ax in (a, b):
        ax.set_xlabel('Time (s)'); ax.legend(frameon=False, fontsize=11)
        ax.axvline(3, color='#57627B', linestyle=':', linewidth=1.4)
    a.set(ylabel='Wheel speed (rad/s)', title='Unreachable target, then command reduction')
    b.set(ylabel='Integral contribution (PWM counts)', title='Stored error delays recovery')
    finish(fig, 'anti_windup', '$K=0.08$; $\\tau=0.25\\,\\mathrm{s}$; maximum model speed = 20.4 rad/s at 255 counts')

    fig, ax = plt.subplots(figsize=(13.8, 4.6))
    ax.eventplot([np.arange(0, 101, 10), np.arange(0, 101, 50), np.arange(0, 101, 50)],
                 lineoffsets=[3, 2, 1], linelengths=.55, colors=[BLUE, CYAN, PINK], linewidths=3)
    ax.set(xlim=(-3, 105), ylim=(.4, 3.65), xlabel='Time (ms)',
           yticks=[1, 2, 3], yticklabels=['Telemetry • 20 Hz', 'Host target • 20 Hz', 'Local control • 100 Hz'])
    ax.grid(axis='x', alpha=.7)
    ax.text(16, 3.35, 'Five local updates per 50 ms host interval', color=BLUE)
    ax.text(16, 1.35, 'Hold the latest valid target between messages', color=PINK)
    finish(fig, 'loop_timing', 'design schedule; communication arrival times can jitter')
    print('Generated 7 graphs (PNG, SVG, PDF).')


if __name__ == '__main__':
    main()
