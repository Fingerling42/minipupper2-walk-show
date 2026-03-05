import time
from typing import Any

import rclpy
from geometry_msgs.msg import Pose, Twist
from math_operations import quaternion_from_euler
from mini_pupper_interfaces.srv import DanceCommand
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from typing_extensions import Self


class MiniPupperDanceService(Node):

    def __init__(self):
        super().__init__('mini_pupper_dance_server')
        self.srv = self.create_service(
            DanceCommand,
            'dance_command',
            self._dance_callback,
        )

        self.vel_publisher_ = self.create_publisher(Twist, 'cmd_vel', 10)
        self.pose_publisher_ = self.create_publisher(Pose, 'reference_body_pose', 10)
        self.interval = 1  # seconds

    def _safe_publish(self, publisher, msg):
        if not rclpy.ok():
            return
        try:
            publisher.publish(msg)
        except Exception:
            pass

    def _dance_callback(self, request, response):
        velocity_cmd = Twist()
        pose_cmd = Pose()
        if request.data == 'move_forward':
            velocity_cmd.linear.x = 0.5
            self._safe_publish(self.vel_publisher_, velocity_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(self.interval)

        elif request.data == 'move_backward':
            velocity_cmd.linear.x = -0.5
            self._safe_publish(self.vel_publisher_, velocity_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(self.interval)

        elif request.data == 'move_left':
            velocity_cmd.linear.y = 0.5
            self._safe_publish(self.vel_publisher_, velocity_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(self.interval)

        elif request.data == 'move_right':
            velocity_cmd.linear.y = -0.5
            self._safe_publish(self.vel_publisher_, velocity_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(self.interval)

        elif request.data == 'turn_left':
            velocity_cmd.angular.z = 1.0
            self._safe_publish(self.vel_publisher_, velocity_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(self.interval)

        elif request.data == 'turn_right':
            velocity_cmd.angular.z = -1.0
            self._safe_publish(self.vel_publisher_, velocity_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(self.interval)

        elif request.data == 'look_up':
            x, y, z, w = quaternion_from_euler(0.0, -0.3, 0.0)
            pose_cmd.orientation.x = x
            pose_cmd.orientation.y = y
            pose_cmd.orientation.z = z
            pose_cmd.orientation.w = w

            self._safe_publish(self.pose_publisher_, pose_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(1.5)

        elif request.data == 'look_down':
            x, y, z, w = quaternion_from_euler(0.0, 0.3, 0.0)
            pose_cmd.orientation.x = x
            pose_cmd.orientation.y = y
            pose_cmd.orientation.z = z
            pose_cmd.orientation.w = w

            self._safe_publish(self.pose_publisher_, pose_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(1.5)

        elif request.data == 'look_left':
            x, y, z, w = quaternion_from_euler(0.0, 0.0, 0.3)
            pose_cmd.orientation.x = x
            pose_cmd.orientation.y = y
            pose_cmd.orientation.z = z
            pose_cmd.orientation.w = w

            self._safe_publish(self.pose_publisher_, pose_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(1.5)

        elif request.data == 'look_right':
            x, y, z, w = quaternion_from_euler(0.0, 0.0, -0.3)
            pose_cmd.orientation.x = x
            pose_cmd.orientation.y = y
            pose_cmd.orientation.z = z
            pose_cmd.orientation.w = w

            self._safe_publish(self.pose_publisher_, pose_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(1.5)

        elif request.data == 'look_middle':
            x, y, z, w = quaternion_from_euler(0.0, 0.0, 0.0)
            pose_cmd.orientation.x = x
            pose_cmd.orientation.y = y
            pose_cmd.orientation.z = z
            pose_cmd.orientation.w = w

            self._safe_publish(self.pose_publisher_, pose_cmd)
            self.get_logger().info('Publishing: "%s"' % request.data)
            time.sleep(1.5)

        elif request.data == 'stay':
            time.sleep(1.5)

        else:
            self.get_logger().info('Invalid command: "%s"' % request.data)
            time.sleep(self.interval)

        velocity_cmd = Twist()
        self._safe_publish(self.vel_publisher_, velocity_cmd)

        response.executed = True
        return response

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        return None


def main(args=None) -> None:
    rclpy.init(args=args)

    executor = MultiThreadedExecutor(num_threads=4)

    with MiniPupperDanceService() as mini_pupper_dance_server:
        try:
            executor.add_node(mini_pupper_dance_server)
            executor.spin()
        except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
            pass
        finally:
            try:
                executor.remove_node(mini_pupper_dance_server)
            except Exception:
                pass
            executor.shutdown()


if __name__ == '__main__':
    main()
