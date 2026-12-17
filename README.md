# TurtleBot3 Lidar Obstacle Avoidance (ROS 2 Jazzy + Gazebo Harmonic)

A ROS 2 node that drives a simulated TurtleBot3 forward and makes it stop and
turn toward the more open side when the lidar sees an obstacle.

## Requirements
- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic
- TurtleBot3 simulation packages (jazzy branch)

## Build
```bash
cd ~/ws_ros2/src
git clone https://github.com/<your-username>/obstacle_avoidance.git
cd ~/ws_ros2
colcon build --symlink-install --packages-select obstacle_avoidance
source install/setup.bash
```

## Run
```bash
export TURTLEBOT3_MODEL=burger
ros2 launch obstacle_avoidance avoid_world.launch.xml
```
Options: `stop_dist:=0.7`, `world_launch:=turtlebot3_house.launch.py`, `rviz:=false`

## Topics
- Subscribes: `/scan` (sensor_msgs/LaserScan)
- Publishes: `/cmd_vel` (geometry_msgs/TwistStamped)

## Parameters
stop_dist (0.5 m), clear_margin (0.15 m), forward_speed (0.15 m/s),
turn_speed (0.6 rad/s), front_angle (30 deg)
