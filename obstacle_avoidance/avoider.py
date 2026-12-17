import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import TwistStamped  # use Twist if /cmd_vel is plain Twist


class Avoider(Node):
    """Drive forward; when the front is blocked, stop and turn toward free space."""

    def __init__(self):
        super().__init__('avoider')
        self.declare_parameter('stop_dist', 0.5)        # m, stop and turn below this
        self.declare_parameter('clear_margin', 0.15)    # m, extra room needed before driving again
        self.declare_parameter('forward_speed', 0.15)   # m/s
        self.declare_parameter('turn_speed', 0.6)       # rad/s
        self.declare_parameter('front_angle', 30.0)     # deg, half-width of the front sector

        self.sub = self.create_subscription(
            LaserScan, '/scan', self.on_scan, qos_profile_sensor_data)
        self.pub = self.create_publisher(TwistStamped, '/cmd_vel', 10)

        self.turning = False   # True while rotating away from an obstacle
        self.turn_dir = 1.0    # +1 = left, -1 = right (kept until the front is clear)

    def sector_min(self, scan, lo_deg, hi_deg):
        """Smallest distance between two angles (degrees, 0 = front, + = left).

        Gazebo lidar conventions:
          +inf or NaN -> nothing detected (ignored)
          -inf or below range_min -> something closer than range_min (treated as 0.0, blocked)
        """
        lo, hi = math.radians(lo_deg), math.radians(hi_deg)
        best = float('inf')
        for i, r in enumerate(scan.ranges):
            if math.isnan(r) or r == float('inf'):
                continue
            if r == float('-inf') or r < scan.range_min:
                r = 0.0
            elif r > scan.range_max:
                continue
            a = scan.angle_min + i * scan.angle_increment
            a = math.atan2(math.sin(a), math.cos(a))  # wrap to [-pi, pi]
            if lo <= a <= hi:
                best = min(best, r)
        return best

    def on_scan(self, scan):
        stop = self.get_parameter('stop_dist').value
        margin = self.get_parameter('clear_margin').value
        fwd = self.get_parameter('forward_speed').value
        turn = self.get_parameter('turn_speed').value
        fa = self.get_parameter('front_angle').value

        front = self.sector_min(scan, -fa, fa)
        left = self.sector_min(scan, fa, 90.0)
        right = self.sector_min(scan, -90.0, -fa)

        if not self.turning and front < stop:
            # Start turning: pick the more open side once and keep it
            self.turning = True
            self.turn_dir = 1.0 if left >= right else -1.0
            self.get_logger().info(
                f'Obstacle at {front:.2f} m, turning {"left" if self.turn_dir > 0 else "right"}')
        elif self.turning and front > stop + margin:
            self.turning = False  # hysteresis: only resume once clearly free

        cmd = TwistStamped()
        cmd.header.stamp = self.get_clock().now().to_msg()
        cmd.header.frame_id = 'base_link'
        # for plain Twist: drop the header lines and use cmd.linear.x / cmd.angular.z

        if self.turning:
            cmd.twist.linear.x = 0.0
            cmd.twist.angular.z = self.turn_dir * turn
        else:
            cmd.twist.linear.x = fwd
            cmd.twist.angular.z = 0.0

        self.pub.publish(cmd)


def main():
    rclpy.init()
    node = Avoider()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # stop the robot on exit
        stop_cmd = TwistStamped()
        stop_cmd.header.stamp = node.get_clock().now().to_msg()
        node.pub.publish(stop_cmd)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()