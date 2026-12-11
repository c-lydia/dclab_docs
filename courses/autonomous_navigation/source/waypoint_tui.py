#!/usr/bin/env python3
"""Small line-based terminal UI for entering an odom-frame waypoint route.

Lydia Chheng (>_terminal_gremlin / c-lydia), DCLab course utility.
No additional terminal libraries; editing a draft never commands motion.
"""
import math
import time

from .waypoint_control import MAX_WAYPOINTS, Waypoint


def parse_waypoint(x, y, heading_degrees):
    values = tuple(float(v) for v in (x, y, heading_degrees))
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Use finite numbers for x, y and heading')
    # Reduce before converting, so very large finite degree values stay bounded.
    return Waypoint(values[0], values[1], math.radians(math.remainder(values[2], 360.0)))


def route_message(route, stamp):
    from geometry_msgs.msg import Pose, PoseArray
    message = PoseArray()
    message.header.frame_id = 'odom'
    message.header.stamp = stamp
    for waypoint in route:
        pose = Pose()
        pose.position.x, pose.position.y = waypoint.x, waypoint.y
        pose.orientation.z = math.sin(waypoint.yaw / 2)
        pose.orientation.w = math.cos(waypoint.yaw / 2)
        message.poses.append(pose)
    return message


def show_route(route, output=print):
    output(f'\nDraft: {len(route)}/{MAX_WAYPOINTS} waypoints | frame: odom | m, degrees')
    output('  #          x          y    heading')
    for i, p in enumerate(route, 1):
        output(f'{i:3d} {p.x:10.3f} {p.y:10.3f} {math.degrees(p.yaw):10.1f}')
    if not route:
        output('  (empty)')


def run_menu(send, read=input, output=print):
    """Injectable console interaction; send receives a snapshot, never the draft."""
    draft = []
    output('Waypoint entry | Gamepad: LB manual, B auto/pause, X stop, A reset, RT continue')
    output('Sending only loads a route. Acceptance/rejection appears in the main node log.')
    while True:
        output('\n[A]dd  [L]ist  [R]emove last  [C]lear draft  [S]end  [D]elete robot route  [Q]uit')
        try:
            action = read('> ').strip().lower()
            if action == 'q':
                return
            if action == 'a':
                if len(draft) >= MAX_WAYPOINTS:
                    output('Draft is full (100 waypoints).')
                    continue
                x = read('x (m): ')
                y = read('y (m): ')
                heading = read('heading (degrees): ')
                draft.append(parse_waypoint(x, y, heading))
                show_route(draft, output)
            elif action == 'l':
                show_route(draft, output)
            elif action == 'r':
                if draft:
                    draft.pop()
                show_route(draft, output)
            elif action == 'c':
                draft.clear()
                output('Local draft cleared. Robot route unchanged.')
            elif action == 's':
                if not draft:
                    output('Draft is empty. Use D to explicitly clear the robot route.')
                    continue
                show_route(draft, output)
                if read('Send this route? [y/N]: ').strip().lower() == 'y':
                    send(tuple(draft))
            elif action == 'd':
                if read('Clear the route loaded on the robot? Type CLEAR: ').strip() == 'CLEAR':
                    send(())
            else:
                output('Choose A, L, R, C, S, D or Q.')
        except ValueError as error:
            output(f'Invalid entry: {error}. Draft unchanged.')
        except (EOFError, KeyboardInterrupt):
            output('\nWaypoint entry closed. Use the gamepad to stop or change mode.')
            return


def main(args=None):
    import rclpy
    from geometry_msgs.msg import PoseArray
    from rclpy.node import Node
    from rclpy.qos import QoSProfile
    from rclpy.executors import ExternalShutdownException

    rclpy.init(args=args)
    node = Node('waypoint_entry')
    publisher = node.create_publisher(PoseArray, '/waypoints', QoSProfile(depth=1))

    def send(route):
        deadline = time.monotonic() + 3.0
        while rclpy.ok() and publisher.get_subscription_count() == 0 and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.10)
        if publisher.get_subscription_count() == 0:
            print('Not sent: no /waypoints subscriber discovered. Draft kept.')
            return
        publisher.publish(route_message(route, node.get_clock().now().to_msg()))
        # Keep the process alive briefly so the single volatile message can leave.
        deadline = time.monotonic() + 0.20
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.02)
        print(f'Sent {len(route)} waypoints. Check the main node log for acceptance or rejection.')

    try:
        run_menu(send)
    except ExternalShutdownException:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
