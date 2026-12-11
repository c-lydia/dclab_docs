#!/usr/bin/env bash
# Source your ROS distribution first. This builds isolated packages in /tmp.
set -euo pipefail
lesson_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
test_ws="$(mktemp -d /tmp/waypoint-smoke.XXXXXX)"
export ROS_LOG_DIR="$test_ws/ros-logs"
export ROS_DOMAIN_ID=175
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export ROS_LOCALHOST_ONLY=1
mkdir -p "$test_ws/src/custom_messages/msg" "$test_ws/src/omni_robot/omni_robot" "$test_ws/src/omni_robot/resource"
cp "$lesson_dir/../teleoperation/source/BetterGamePad.msg" "$test_ws/src/custom_messages/msg/"
cp "$lesson_dir/source/main.py" "$lesson_dir/source/waypoint_control.py" "$lesson_dir/source/waypoint_tui.py" "$test_ws/src/omni_robot/omni_robot/"
touch "$test_ws/src/omni_robot/omni_robot/__init__.py" "$test_ws/src/omni_robot/resource/omni_robot"
cat > "$test_ws/src/custom_messages/CMakeLists.txt" <<'EOF'
cmake_minimum_required(VERSION 3.10)
project(custom_messages)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME} "msg/BetterGamePad.msg")
ament_export_dependencies(rosidl_default_runtime)
ament_package()
EOF
cat > "$test_ws/src/custom_messages/package.xml" <<'EOF'
<package format="3">
  <name>custom_messages</name><version>0.0.0</version>
  <description>Isolated test interface, not a replacement robot package</description>
  <maintainer email="lab@example.com">DCLab</maintainer><license>Apache-2.0</license>
  <buildtool_depend>ament_cmake</buildtool_depend>
  <build_depend>rosidl_default_generators</build_depend>
  <exec_depend>rosidl_default_runtime</exec_depend>
  <member_of_group>rosidl_interface_packages</member_of_group>
</package>
EOF
cat > "$test_ws/src/omni_robot/package.xml" <<'EOF'
<package format="3">
  <name>omni_robot</name><version>0.0.0</version><description>Waypoint smoke test</description>
  <maintainer email="lab@example.com">DCLab</maintainer><license>Apache-2.0</license>
  <buildtool_depend>ament_python</buildtool_depend>
  <depend>nav_msgs</depend><depend>std_srvs</depend><depend>rclpy</depend><depend>geometry_msgs</depend><depend>custom_messages</depend>
  <export><build_type>ament_python</build_type></export>
</package>
EOF
cat > "$test_ws/src/omni_robot/setup.py" <<'EOF'
from setuptools import setup
setup(name='omni_robot', version='0.0.0', packages=['omni_robot'],
      data_files=[('share/ament_index/resource_index/packages', ['resource/omni_robot']),
                  ('share/omni_robot', ['package.xml'])],
      entry_points={'console_scripts': ['main_node = omni_robot.main:main', 'waypoint_tui = omni_robot.waypoint_tui:main']})
EOF
cat > "$test_ws/src/omni_robot/setup.cfg" <<'EOF'
[develop]
script_dir=$base/lib/omni_robot
[install]
install_scripts=$base/lib/omni_robot
EOF
cd "$test_ws"
colcon build --symlink-install --packages-up-to omni_robot
set +u  # Some ROS environment scripts read unset variables.
source install/setup.bash
set -u
python3 -m unittest discover -s "$lesson_dir/tests" -p 'test_ros.py' -v
python3 "$lesson_dir/tests/ros_smoke.py"
printf 'Build and test artifacts: %s\n' "$test_ws"
