"""Native PowerPoint diagrams using the shared template's editable shapes."""
from latex_math import math_text


def render(slide, item, t):
    def text(x, y, w, h, value, size=18, color=None, bold=False):
        if '$' in value:
            return math_text(slide,x,y,w,h,value,size,color or t.INK,bold,t.SANS,t)
        return t.txt(slide, x, y, w, h, value, size, color or t.INK, bold)

    def box(x, y, w, title, detail, dark=False):
        t.rect(slide, x, y, w, 1.05, t.NAVY if dark else 'EAF0FA', t.RULE)
        text(x+.15, y+.13, w-.3, .35, title, 19, t.PALE if dark else t.BLUE, True)
        text(x+.15, y+.58, w-.3, .35, detail, 14, '48CAE4' if dark else t.CYAN)

    def arrow(x1, y1, x2, y2, color=None):
        t.line(slide, x1, y1, x2, y2, color or t.CYAN, 2, True)

    kind = item['diagram']
    if kind == 'feedback':
        text(.8, 2.35, 3, .4, 'TARGET → ERROR → EFFORT', 14, t.CYAN, True)
        box(.8, 3.2, 1.85, 'Target', '$\\omega^{*}\\;(\\mathrm{rad/s})$')
        box(3.25, 3.2, 1.85, 'Compare', '$e=\\omega^{*}-\\hat{\\omega}$')
        box(5.7, 3.2, 2, 'PI + limit', '$-255\\leq u\\leq255$', True)
        box(8.3, 3.2, 3.5, 'Driver + wheel', 'actual speed $\\omega\\;(\\mathrm{rad/s})$')
        for start, end in [(2.65, 3.25), (5.1, 5.7), (7.7, 8.3)]:
            arrow(start, 3.72, end, 3.72)
        box(6.25, 5.05, 3.6, 'Encoder + estimate', 'measured speed $\\hat{\\omega}$')
        t.line(slide, 11.8, 3.72, 12.25, 3.72, t.CYAN, 2)
        t.line(slide, 12.25, 3.72, 12.25, 5.57, t.CYAN, 2)
        arrow(12.25, 5.57, 9.85, 5.57)
        t.line(slide, 6.25, 5.57, 4.18, 5.57, t.PINK, 2)
        arrow(4.18, 5.57, 4.18, 4.25, t.PINK)
        text(1, 5.1, 2.8, .8, 'Negative feedback\nreduces speed error.', 20, t.PINK)
        text(9.25, 2.35, 3.2, .4, 'LOAD / FRICTION', 14, t.PINK, True)
        arrow(10.05, 2.8, 10.05, 3.2, t.PINK)
    elif kind == 'architecture':
        text(.85, 2.3, 4, .35, 'HOST COMPUTER', 14, t.CYAN, True)
        text(7.05, 2.3, 5, .35, 'ESP32 / LOCAL CONTROL', 14, t.CYAN, True)
        t.line(slide, 6.65, 2.25, 6.65, 6.15, t.PINK, 1.5)
        box(.85, 2.95, 2.5, 'ROS 2 node', 'wheel targets • 20 Hz')
        box(3.85, 2.95, 2.25, 'Agent', 'DDS ↔ XRCE-DDS', True)
        box(7.1, 2.95, 2.3, 'micro-ROS', 'validate + timestamp')
        box(10.05, 2.95, 2.5, 'PI task', '100 Hz • both wheels', True)
        arrow(3.35, 3.48, 3.85, 3.48)
        arrow(6.1, 3.48, 7.1, 3.48)
        arrow(9.4, 3.48, 10.05, 3.48)
        text(5.95, 4.15, 1.5, .5, 'Serial / USB', 13, t.PINK)
        box(10.05, 5.1, 2.5, 'Motor + encoder', 'PWM out / ticks in')
        arrow(11.3, 4, 11.3, 5.1)
        box(7.1, 5.1, 2.3, 'Telemetry', 'speed • 20 Hz')
        arrow(10.05, 5.63, 9.4, 5.63)
        arrow(7.1, 5.63, 1.9, 5.63)
        arrow(1.9, 5.63, 1.9, 4)
        text(2.65, 5.05, 3.8, .35, 'MEASURED WHEEL SPEEDS', 13, t.CYAN)
    elif kind == 'watchdog':
        box(.85, 3.1, 3.25, 'WAIT / STOP', '$u=0;\\quad I=0$')
        box(5, 3.1, 3.25, 'RUN', 'both commands fresh', True)
        box(9.15, 3.1, 3.25, 'FAULT STOP', 'disable motor output')
        arrow(4.1, 3.62, 5, 3.62)
        arrow(8.25, 3.62, 9.15, 3.62, t.PINK)
        text(1, 2.32, 3.5, .55, 'BOOT / DISCONNECTED', 13, t.CYAN, True)
        text(4.65, 4.4, 3.8, .65, 'Fresh, finite commands\n+ explicit enable', 18, t.CYAN)
        text(8.9, 4.4, 3.65, .8, 'Either command stale >500 ms,\nlow battery, or control fault', 17, t.PINK)
        t.line(slide, 10.78, 4.15, 10.78, 5.85, t.PINK, 2)
        t.line(slide, 10.78, 5.85, 2.48, 5.85, t.PINK, 2)
        arrow(2.48, 5.85, 2.48, 4.15, t.PINK)
        text(4.1, 6.0, 5.2, .4, 'Clear fault; require fresh commands before re-enable', 14, t.PINK)
    else:
        raise ValueError(kind)
    text(.72, 6.52, 11.85, .35, item.get('takeaway', ''), 15, t.CYAN)
