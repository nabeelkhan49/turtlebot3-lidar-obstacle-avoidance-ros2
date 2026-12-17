# TurtleBot3 Lidar Obstacle Avoidance (ROS 2 Jazzy + Gazebo Harmonic)

A ROS 2 package that makes a simulated TurtleBot3 drive on its own and avoid obstacles using its 2D lidar. The robot drives forward. When something is closer than 0.5 m in front, it stops and turns toward the side with more free space, then continues.

Everything runs in simulation (Gazebo Harmonic), so no real robot is needed.

## Demo



https://github.com/user-attachments/assets/a2d0a622-e747-441f-b9a2-ca24a53ea95a



## Overview

The project has one custom node, `avoider`, plus a launch file that starts the whole setup with one command.

- Gazebo simulates the TurtleBot3 (burger model) and its lidar.
- `ros_gz_bridge` connects Gazebo topics to ROS 2 topics.
- The `avoider` node reads `/scan` and publishes speed commands on `/cmd_vel`.
- RViz2 shows the lidar scan while the robot drives.

```
Gazebo lidar --> /scan --> avoider --> /cmd_vel --> Gazebo wheels
                  (through ros_gz_bridge in both directions)
```

## How the avoider works

1. It receives a `LaserScan` message with 360 distance readings (one per degree).
2. It splits the scan into three areas: front (-30 to 30 degrees), left (30 to 90) and right (-90 to -30).
3. It finds the smallest distance in each area.
4. If the front distance is below `stop_dist`, the robot stops and rotates toward the side with more space. Otherwise it drives forward.
5. Once the robot starts turning, it keeps the same direction until the front is free by `stop_dist + clear_margin`. This stops it from flipping left and right in corners.
6. The command is published on `/cmd_vel`.

Lidar special values are handled on purpose: `+inf` and NaN mean nothing was detected, and `-inf` means an object is closer than the sensor's minimum range, so it is treated as blocked.

## Topics

| Topic | Type | Direction |
|---|---|---|
| `/scan` | `sensor_msgs/LaserScan` | subscribed |
| `/cmd_vel` | `geometry_msgs/TwistStamped` | published |

On Jazzy, TurtleBot3 uses `TwistStamped` on `/cmd_vel`. If `ros2 topic info /cmd_vel` shows plain `Twist` on your setup, change the message type in `avoider.py`.

## Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `stop_dist` | 0.5 m | Stop and turn when the front is closer than this |
| `clear_margin` | 0.15 m | Extra free space needed before driving again |
| `forward_speed` | 0.15 m/s | Driving speed |
| `turn_speed` | 0.6 rad/s | Turning speed |
| `front_angle` | 30 deg | Half-width of the front area |

## Requirements

- Ubuntu 24.04
- ROS 2 Jazzy
- Gazebo Harmonic (`ros-jazzy-ros-gz`)
- TurtleBot3 simulation packages, `jazzy` branch
- RViz2 (optional)

## Installation

Install the dependencies and clone the TurtleBot3 packages and this package into a workspace:

```bash
sudo apt update
sudo apt install -y ros-jazzy-ros-gz ros-jazzy-nav2-common ros-jazzy-rviz2 \
    python3-colcon-common-extensions python3-rosdep git

mkdir -p ~/ws_ros2/src && cd ~/ws_ros2/src
git clone -b jazzy https://github.com/ROBOTIS-GIT/turtlebot3.git
git clone -b jazzy https://github.com/ROBOTIS-GIT/turtlebot3_msgs.git
git clone -b jazzy https://github.com/ROBOTIS-GIT/turtlebot3_simulations.git
git clone https://github.com/nabeelkhan49/turtlebot3-lidar-obstacle-avoidance-ros2.git obstacle_avoidance
```

## Build

```bash
cd ~/ws_ros2
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

To rebuild only this package later:

```bash
colcon build --symlink-install --packages-select obstacle_avoidance
```

## Run

Start Gazebo, the robot, the avoider and RViz2 with one command:

```bash
export TURTLEBOT3_MODEL=burger
ros2 launch obstacle_avoidance avoid_world.launch.xml
```

Launch options:

```bash
ros2 launch obstacle_avoidance avoid_world.launch.xml stop_dist:=0.7
ros2 launch obstacle_avoidance avoid_world.launch.xml rviz:=false
ros2 launch obstacle_avoidance avoid_world.launch.xml world_launch:=turtlebot3_house.launch.py
```

### Run the nodes one by one

Open a separate terminal for each step. In every terminal, run this first:

```bash
source /opt/ros/jazzy/setup.bash
source ~/ws_ros2/install/setup.bash
export TURTLEBOT3_MODEL=burger
```

Terminal 1, simulation (Gazebo, robot, bridge):

```bash
ros2 launch turtlebot3_gazebo turtlebot3_world.launch.py
```

Terminal 2, avoider node:

```bash
ros2 run obstacle_avoidance avoider --ros-args -p use_sim_time:=true
```

Terminal 3, RViz2 (optional):

```bash
rviz2 -d ~/ws_ros2/install/obstacle_avoidance/share/obstacle_avoidance/rviz/avoid.rviz \
  --ros-args -p use_sim_time:=true
```

Start the simulation first, then the avoider, then RViz2. Press Ctrl+C in each terminal to stop.

## Check that it works

In another terminal (source it first):

```bash
ros2 node list
ros2 topic list
ros2 topic info /cmd_vel
ros2 topic echo /scan --once
ros2 topic echo /cmd_vel
```

You can also change a parameter when starting the node:

```bash
ros2 run obstacle_avoidance avoider --ros-args -p use_sim_time:=true -p stop_dist:=0.7
```

## Project structure

```
obstacle_avoidance/
├── launch/
│   └── avoid_world.launch.xml
├── rviz/
│   └── avoid.rviz
├── obstacle_avoidance/
│   ├── __init__.py
│   └── avoider.py
├── resource/
│   └── obstacle_avoidance
├── media/
│   └── demo.mp4
├── package.xml
├── setup.py
└── setup.cfg
```

- `avoider.py`: the node with the avoidance logic
- `avoid_world.launch.xml`: starts the simulation, the avoider and RViz2
- `avoid.rviz`: RViz2 settings for showing the lidar scan

## Troubleshooting

- **Robot does not move:** run `ros2 topic info /cmd_vel` and check that the message type matches the one in `avoider.py`.
- **Robot not visible in Gazebo:** the camera may be looking somewhere else. Right-click the robot in the entity list and choose Move to.
- **Robot drives into a wall:** make sure you are using the current `avoider.py`, which treats `-inf` readings as blocked.
- **Nothing in RViz:** set the LaserScan reliability to Best Effort and try Fixed Frame `odom`.
- **Package or executable not found:** run `source install/setup.bash` in that terminal.
- **Slow simulation:** start with `rviz:=false`.

## Possible improvements

- Slow down gradually as a wall gets closer instead of stopping suddenly
- Follow walls using the left or right distance
- Try the larger house world
- Run the same node on a real TurtleBot3

## Author

Nabeel Khan ([@nabeelkhan49](https://github.com/nabeelkhan49))

## License

Apache-2.0
