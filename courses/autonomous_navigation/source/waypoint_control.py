"""Omni waypoint control, independent of ROS so the behavior can be tested.

Course: Lydia Chheng (>_terminal_gremlin / c-lydia).
Selected control ideas adapted from her swerve_robot main.py, commit 76ff150;
see the lesson references. No swerve kinematics or mechanism control is used.
"""
from dataclasses import dataclass, fields
from enum import Enum, auto
import math

ZERO = (0.0, 0.0, 0.0)
BUTTONS = ('x', 'a', 'lb', 'b', 'rt')
MAX_WAYPOINTS = 100


class Mode(Enum):
    IDLE = auto()
    TELEOP = auto()
    AUTO = auto()
    ESTOP = auto()


class Navigation(Enum):
    WAITING = auto()
    NAVIGATING = auto()
    ARRIVED = auto()
    FAULT = auto()


@dataclass(frozen=True)
class Settings:
    period: float = 0.05
    kp: float = 0.8
    kyaw: float = 1.0
    vmax: float = 0.3
    wmax: float = 0.4
    manual_vmax: float = 0.7
    manual_wmax: float = 0.5
    position_tolerance: float = 0.03
    heading_tolerance: float = math.radians(3)
    settle_speed: float = 0.03
    settle_yaw_speed: float = 0.05
    settle_duration: float = 0.30
    odom_timeout: float = 0.20
    pad_timeout: float = 0.50
    braking_deceleration: float = 0.4
    angular_deceleration: float = 0.5
    delay_allowance: float = 0.15

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f'{field.name} must be finite and positive')


@dataclass(frozen=True)
class Waypoint:
    x: float
    y: float
    yaw: float

    def __post_init__(self):
        if not all(math.isfinite(n) for n in (self.x, self.y, self.yaw)):
            raise ValueError('Waypoint coordinates must be finite')


@dataclass(frozen=True)
class Feedback:
    x: float
    y: float
    yaw: float
    vx: float
    vy: float
    wz: float
    stamp: float


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def quaternion_yaw(x, y, z, w, *, planar=False):
    if not all(math.isfinite(n) for n in (x, y, z, w)):
        raise ValueError('Quaternion must be finite')
    norm = math.hypot(x, y, z, w)
    if abs(norm - 1.0) > 0.01:
        raise ValueError('Quaternion must have unit norm (within 0.01)')
    if planar and (abs(x) > 1e-6 or abs(y) > 1e-6):
        raise ValueError('Waypoint orientation must be planar')
    x, y, z, w = (v / norm for v in (x, y, z, w))
    return math.atan2(2 * (w*z + x*y), 1 - 2 * (y*y + z*z))


def map_sticks(lx, ly, rx, settings):
    """Same radial deadzone and axis signs as the teleoperation main.py."""
    def normalize(raw):
        if not math.isfinite(raw) or not 0 <= raw <= 255:
            raise ValueError('Joystick axes must be bytes in [0, 255]')
        return (raw - 128) / (128.0 if raw < 128 else 127.0)
    x, y, yaw = map(normalize, (lx, ly, rx))
    radius = math.hypot(x, y)
    if radius <= 0.10:
        x = y = 0.0
    else:
        scale = (min(radius, 1.0) - 0.10) / (0.90 * radius)
        x, y = x * scale, y * scale
    yaw = 0.0 if abs(yaw) <= 0.10 else math.copysign((abs(yaw)-0.10)/0.90, yaw)
    return y * settings.manual_vmax, x * settings.manual_vmax, yaw * settings.manual_wmax


def command(goal, pose, settings, age=0.0):
    ex, ey, heading = goal.x-pose.x, goal.y-pose.y, wrap(goal.yaw-pose.yaw)
    distance = math.hypot(ex, ey)
    if not all(math.isfinite(v) for v in (ex, ey, heading, distance)):
        raise ValueError("Pose error exceeds numeric range")
    # Equivalent to sqrt((a*tau)^2 + 2*a*d) - a*tau; avoids cancellation.
    def braking_cap(error, deceleration):
        delay = settings.delay_allowance + max(0.0, age)
        ad = deceleration * delay
        return 2 * deceleration * error / (math.sqrt(ad*ad + 2*deceleration*error) + ad)
    speed = min(settings.kp*distance, settings.vmax,
                braking_cap(distance, settings.braking_deceleration))
    vx, vy = (speed*ex/distance, speed*ey/distance) if distance else (0.0, 0.0)
    wz = math.copysign(min(settings.kyaw*abs(heading), settings.wmax,
                         braking_cap(abs(heading), settings.angular_deceleration)), heading)
    c, s = math.cos(pose.yaw), math.sin(pose.yaw)
    return c*vx+s*vy, -s*vx+c*vy, wz


class Controller:
    """Callbacks provide monotonic time; feedback stamps use the estimator clock.

    Events are consumed when received. A transition blocks all further progress
    events until a timer tick has emitted zero. X/faults always override that gate.
    """
    def __init__(self, settings=None):
        self.settings = settings or Settings()
        self.mode = Mode.IDLE
        self.navigation = Navigation.WAITING
        self.route = []
        self.index = 0
        self.pose = None
        self.pose_received = None
        self.pose_initial_age = 0.0
        self.last_stamp = None
        self.last_pad = None
        self.previous = dict.fromkeys(BUTTONS, True)
        self.manual = ZERO
        self.zero_tick = False
        self.pending_confirmation = False
        self.settle_start = None
        self.evaluated_stamp = None
        self.reason = 'Idle; release buttons before selecting a mode'

    def stop(self, reason):
        self.mode = Mode.ESTOP
        self.manual = ZERO
        self.previous = dict.fromkeys(BUTTONS, True)
        self._clear_progress()
        self.reason = reason

    def _clear_progress(self):
        self.zero_tick = True
        self.pending_confirmation = False
        self.settle_start = None
        self.evaluated_stamp = None

    def feedback_age(self, now):
        return math.inf if self.pose_received is None else self.pose_initial_age + now-self.pose_received

    def fresh_pose(self, now):
        return self.pose is not None and 0 <= self.feedback_age(now) < self.settings.odom_timeout

    def stationary(self):
        return (self.pose is not None and
                math.hypot(self.pose.vx, self.pose.vy) <= self.settings.settle_speed and
                abs(self.pose.wz) <= self.settings.settle_yaw_speed)

    def invalidate_pose(self, reason):
        self.pose = None
        self.settle_start = None
        if self.mode is Mode.AUTO:
            self.mode = Mode.IDLE
            self.navigation = Navigation.FAULT
            self.manual = ZERO
            self._clear_progress()
            self.previous = dict.fromkeys(BUTTONS, True)
        self.reason = reason

    def receive_pose(self, pose, now, header_age=0.0):
        values = tuple(getattr(pose, f.name) for f in fields(pose))
        if (not all(math.isfinite(v) for v in (*values, header_age)) or
                not 0 <= header_age < self.settings.odom_timeout or
                (self.last_stamp is not None and pose.stamp <= self.last_stamp)):
            self.invalidate_pose('Invalid, stale, or non-advancing odometry')
            return False
        if self.mode is Mode.AUTO and not self.fresh_pose(now):
            self.invalidate_pose("Odometry reception gap; retry requires a new B press")
        self.pose, self.pose_received = pose, now
        self.pose_initial_age, self.last_stamp = header_age, pose.stamp
        # Evaluate every actual measurement, including a brief excursion between ticks.
        if self.mode is Mode.AUTO:
            self._arrival()
        return True

    def load_route(self, route, now):
        if self.mode is not Mode.IDLE or not self.fresh_pose(now) or not self.stationary():
            return False, 'Route rejected: requires IDLE and fresh stationary odometry'
        if len(route) > MAX_WAYPOINTS or not all(isinstance(p, Waypoint) for p in route):
            return False, 'Route rejected: invalid route or more than 100 waypoints'
        self.route, self.index = list(route), 0
        self.navigation = Navigation.WAITING
        self._clear_progress()
        self.reason = f'Route accepted: {len(route)} waypoints'
        return True, self.reason

    def cancel_for_origin_reset(self):
        """Call BEFORE a known estimator reset; coordinates cannot be reused."""
        self.route, self.index = [], 0
        self.navigation = Navigation.WAITING
        if self.mode is not Mode.ESTOP:
            self.mode = Mode.IDLE
        self.pose = None
        self.last_stamp = None
        self.manual = ZERO
        self._clear_progress()
        self.previous = dict.fromkeys(BUTTONS, True)
        self.reason = 'Route cancelled for odometry origin reset'

    def watchdogs(self, now):
        if self.last_pad is not None and now-self.last_pad >= self.settings.pad_timeout:
            self.stop('Gamepad timeout')
        if self.mode is Mode.AUTO and not self.fresh_pose(now):
            self.invalidate_pose('Odometry timeout; retry requires a new B press')

    def receive_pad(self, axes, buttons, now):
        self.watchdogs(now)  # A resumed stream must not hide a reception gap.
        try:
            manual = map_sticks(*axes[:3], self.settings)
            if len(axes) != 4 or not math.isfinite(axes[3]) or not 0 <= axes[3] <= 255:
                raise ValueError('Invalid fourth joystick axis')
        except (ValueError, TypeError):
            self.stop('Invalid gamepad input')
            return
        self.last_pad = now
        current = {key: bool(buttons.get(key, False)) for key in BUTTONS}
        edges = {key: current[key] and not self.previous[key] for key in BUTTONS}
        self.previous = current
        neutral = manual == ZERO and abs(axes[3]-128) <= 12
        if current['x']:
            self.stop('X stop latched')
            self.previous = current
            return
        self.manual = manual if self.mode is Mode.TELEOP else ZERO
        if self.zero_tick:
            return
        if self.mode is Mode.ESTOP:
            if edges['a'] and neutral and not any(current[k] for k in ('lb', 'b', 'rt')):
                self._select(Mode.IDLE)
            return
        if current['a']:
            return
        if edges['lb'] or edges['b']:
            # Toggling the current mode off is always allowed; entering needs neutral.
            if current['lb'] and current['b']:
                return
            selected = Mode.TELEOP if edges['lb'] else Mode.AUTO
            if self.mode is selected:
                self._select(Mode.IDLE)
            elif neutral and not current['rt']:
                if selected is Mode.AUTO and (not self.route or not self.fresh_pose(now)):
                    self.reason = 'Auto needs a route and fresh odometry'
                    return
                self._select(selected)
            return
        if (edges['rt'] and self.mode is Mode.AUTO and
                self.navigation is Navigation.ARRIVED and self.fresh_pose(now) and
                self._at_goal() and self.stationary()):
            self.pending_confirmation = True

    def _select(self, mode):
        self.mode = mode
        self.manual = ZERO
        self._clear_progress()
        if mode is Mode.AUTO:
            self.navigation = Navigation.NAVIGATING
        elif self.navigation is not Navigation.FAULT:
            self.navigation = Navigation.WAITING
        self.reason = f'Mode: {mode.name}'

    def _at_goal(self):
        if not self.route or self.pose is None:
            return False
        target = self.route[self.index]
        return (math.hypot(target.x-self.pose.x, target.y-self.pose.y) <= self.settings.position_tolerance
                and abs(wrap(target.yaw-self.pose.yaw)) <= self.settings.heading_tolerance)

    def _arrival(self):
        if not self._at_goal() or not self.stationary():
            self.settle_start = None
            self.navigation = Navigation.NAVIGATING
            self.pending_confirmation = False
        elif self.pose.stamp != self.evaluated_stamp:
            if self.settle_start is None:
                self.settle_start = self.pose.stamp
            if self.pose.stamp-self.settle_start >= self.settings.settle_duration - 1e-9:
                self.navigation = Navigation.ARRIVED
        self.evaluated_stamp = self.pose.stamp

    def tick(self, now):
        self.watchdogs(now)
        if self.zero_tick:
            self.zero_tick = False
            self.pending_confirmation = False
            return ZERO
        if self.mode is Mode.TELEOP:
            return self.manual
        if self.mode is not Mode.AUTO:
            return ZERO
        if not self.route:
            self._select(Mode.IDLE)
            return ZERO
        self._arrival()
        if self.pending_confirmation:
            self.pending_confirmation = False
            if self.navigation is Navigation.ARRIVED and self._at_goal() and self.stationary():
                self.index += 1
                self.settle_start = None
                self.evaluated_stamp = None
                if self.index == len(self.route):
                    self.route, self.index = [], 0
                    self._select(Mode.IDLE)
                else:
                    self.navigation = Navigation.NAVIGATING
                return ZERO
        if self._at_goal():
            return ZERO
        try:
            result = command(self.route[self.index], self.pose, self.settings, self.feedback_age(now))
            if not all(math.isfinite(v) for v in result):
                raise ValueError("Non-finite velocity calculation")
            return result
        except ValueError as error:
            self.invalidate_pose(str(error))
            return ZERO
