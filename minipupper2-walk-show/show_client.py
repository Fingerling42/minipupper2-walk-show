import threading
import time
from enum import Enum
from typing import Any

import rclpy
from episode import (
    dance_commands,
    dance_song_file_name,
    dance_song_start_second,
)
from episode_walk import (
    walk_commands,
    walk_sound_file_name,
    walk_sound_start_second,
)
from MangDang.mini_pupper.display import Display
from math_operations import euler_from_quaternion
from mini_pupper_interfaces.srv import DanceCommand, PlayMusic, StopMusic
from nav_msgs.msg import Odometry
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import Imu, JointState
from typing_extensions import Self


class BehaviorState(Enum):
    DEACTIVATED = -1
    REST = 0
    TROT = 1
    HOP = 2
    FINISHHOP = 3
    SHUTDOWN = 96
    IP = 97
    TEST = 98
    LOWBATTERY = 99


class MiniPupperShowClient(Node):

    def __init__(self) -> None:
        super().__init__('mini_pupper_show_client')

        self.work_callback_group = ReentrantCallbackGroup()
        self._stop_event = threading.Event()
        self._worker_thread = None
        self._cycle_index = 0

        self.dance_cli = self.create_client(
            DanceCommand,
            '/dance_command',
            callback_group=self.work_callback_group,
        )
        self.play_music_cli = self.create_client(
            PlayMusic,
            '/play_music',
            callback_group=self.work_callback_group,
        )
        self.stop_music_cli = self.create_client(
            StopMusic,
            '/stop_music',
            callback_group=self.work_callback_group,
        )

        while not self.dance_cli.wait_for_service(timeout_sec=1.0):
            if self._stop_event.is_set() or not rclpy.ok():
                return
            self.get_logger().info('[init] /dance_command service not available, waiting...')

        self.walk_commands = walk_commands
        self.dance_commands = dance_commands
        self.disp = Display()

        self.latest_odom = None
        self.latest_imu = None
        self.latest_joint_states = None

        self.create_subscription(
            Odometry,
            '/odom',
            self.odom_callback,
            10,
            callback_group=self.work_callback_group,
        )
        self.create_subscription(
            Imu,
            '/imu/data',
            self.imu_callback,
            10,
            callback_group=self.work_callback_group,
        )
        self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_states_callback,
            10,
            callback_group=self.work_callback_group,
        )

        self.timer_start = self.create_timer(
            0.5,
            self.start_show_worker,
            callback_group=self.work_callback_group,
        )

        rclpy.get_default_context().on_shutdown(self.on_shutdown_callback)

    def start_show_worker(self):
        self.timer_start.cancel()
        self._worker_thread = threading.Thread(
            target=self.run_show_loop,
            daemon=True,
        )
        self._worker_thread.start()

    def on_shutdown_callback(self):
        self._stop_event.set()
        try:
            self.send_stop_music_request()
        except Exception:
            pass

    def odom_callback(self, msg: Odometry):
        q = msg.pose.pose.orientation
        _, _, yaw = euler_from_quaternion(q.x, q.y, q.z, q.w)
        self.latest_odom = {
            'x': msg.pose.pose.position.x,
            'y': msg.pose.pose.position.y,
            'yaw': yaw,
            'vx': msg.twist.twist.linear.x,
            'wz': msg.twist.twist.angular.z,
        }

    def imu_callback(self, msg: Imu):
        self.latest_imu = {
            'ax': msg.linear_acceleration.x,
            'ay': msg.linear_acceleration.y,
            'az': msg.linear_acceleration.z,
            'wz': msg.angular_velocity.z,
        }

    def joint_states_callback(self, msg: JointState):
        self.latest_joint_states = {
            'joint_count': len(msg.name),
            'sample_position': msg.position[0] if len(msg.position) > 0 else 0.0,
        }

    def telemetry_snapshot(self) -> str:
        odom_txt = 'odom=n/a'
        imu_txt = 'imu=n/a'
        js_txt = 'joint_states=n/a'

        if self.latest_odom is not None:
            odom_txt = (
                'odom(x={:.2f}, y={:.2f}, yaw={:.2f}, vx={:.2f}, wz={:.2f})'.format(
                    self.latest_odom['x'],
                    self.latest_odom['y'],
                    self.latest_odom['yaw'],
                    self.latest_odom['vx'],
                    self.latest_odom['wz'],
                )
            )

        if self.latest_imu is not None:
            imu_txt = 'imu(az={:.2f}, wz={:.2f})'.format(
                self.latest_imu['az'],
                self.latest_imu['wz'],
            )

        if self.latest_joint_states is not None:
            js_txt = 'joint_states(count={}, sample_pos={:.2f})'.format(
                self.latest_joint_states['joint_count'],
                self.latest_joint_states['sample_position'],
            )

        return '{}, {}, {}'.format(odom_txt, imu_txt, js_txt)

    def run_show_loop(self):
        self.get_logger().info('[show] started: alternating WALK and DANCE phases')

        while not self._stop_event.is_set() and rclpy.ok():
            self._cycle_index += 1
            self.get_logger().info('[show] cycle #{} begin'.format(self._cycle_index))

            self.run_walk_part()
            if self._stop_event.is_set() or not rclpy.ok():
                break

            self.pause_between_phases('WALK', 'DANCE', 30)
            if self._stop_event.is_set() or not rclpy.ok():
                break

            self.run_dance_part()
            if self._stop_event.is_set() or not rclpy.ok():
                break

            self.pause_between_phases('DANCE', 'WALK', 30)

        self.get_logger().info('[show] stopped')

    def pause_between_phases(self, from_phase: str, to_phase: str, seconds: int):
        self.get_logger().info(
            '[phase] {} -> {} transition, waiting {}s'.format(
                from_phase,
                to_phase,
                seconds,
            )
        )

        remaining = seconds
        while remaining > 0 and not self._stop_event.is_set() and rclpy.ok():
            if remaining % 5 == 0 or remaining <= 3:
                self.get_logger().info('[phase] next phase in {}s'.format(remaining))
            time.sleep(1)
            remaining -= 1

    def run_walk_part(self):
        self.disp.show_state(BehaviorState.TROT)
        self.get_logger().info('[phase] WALK start | {}'.format(self.telemetry_snapshot()))

        for index, command in enumerate(self.walk_commands, start=1):
            if self._stop_event.is_set() or not rclpy.ok():
                return

            if index == 5:
                self.disp.show_state(BehaviorState.HOP)
                self.get_logger().info(
                    '[walk] starting music: {} from {:.1f}s'.format(
                        walk_sound_file_name,
                        walk_sound_start_second,
                    )
                )
                self.send_play_music_request(walk_sound_file_name, walk_sound_start_second)

            self.get_logger().info(
                '[walk] cmd {}/{}: {} | {}'.format(
                    index,
                    len(self.walk_commands),
                    command,
                    self.telemetry_snapshot(),
                )
            )

            response = self.send_dance_request(command)
            if response is None:
                return

            if response.executed is True:
                self.get_logger().info('[walk] command executed: {}'.format(command))

            if index == len(self.walk_commands):
                self.send_stop_music_request()
                self.get_logger().info('[walk] music stopped')

        self.get_logger().info('[phase] WALK complete')

    def run_dance_part(self):
        self.disp.show_state(BehaviorState.HOP)
        self.get_logger().info('[phase] DANCE start | {}'.format(self.telemetry_snapshot()))

        for index, command in enumerate(self.dance_commands, start=1):
            if self._stop_event.is_set() or not rclpy.ok():
                return

            if index == 1:
                self.get_logger().info(
                    '[dance] starting music: {} from {:.1f}s'.format(
                        dance_song_file_name,
                        dance_song_start_second,
                    )
                )
                self.send_play_music_request(dance_song_file_name, dance_song_start_second)

            self.get_logger().info(
                '[dance] cmd {}/{}: {} | {}'.format(
                    index,
                    len(self.dance_commands),
                    command,
                    self.telemetry_snapshot(),
                )
            )

            response = self.send_dance_request(command)
            if response is None:
                return

            if response.executed is True:
                self.get_logger().info('[dance] command executed: {}'.format(command))

            if index == len(self.dance_commands):
                self.send_stop_music_request()
                self.get_logger().info('[dance] music stopped')

        self.get_logger().info('[phase] DANCE complete')

    def send_dance_request(self, dance_command):
        req = DanceCommand.Request()
        req.data = dance_command
        future = self.dance_cli.call_async(req)

        while not future.done() and not self._stop_event.is_set() and rclpy.ok():
            time.sleep(0.01)

        if self._stop_event.is_set() or not rclpy.ok():
            return None

        try:
            return future.result()
        except Exception as exc:
            self.get_logger().warn(
                '[dance-request] failed for command {}: {}'.format(dance_command, exc)
            )
            return None

    def send_play_music_request(self, file_name, start_second):
        req = PlayMusic.Request()
        req.file_name = file_name
        req.start_second = start_second
        self.play_music_cli.call_async(req)

    def send_stop_music_request(self):
        req = StopMusic.Request()
        self.stop_music_cli.call_async(req)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self._stop_event.set()
        if self._worker_thread is not None and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)
        return None


def main(args=None) -> None:
    rclpy.init(args=args)

    executor = MultiThreadedExecutor(num_threads=4)

    with MiniPupperShowClient() as mini_pupper_show_client:
        try:
            executor.add_node(mini_pupper_show_client)
            executor.spin()
        except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
            pass
        finally:
            try:
                executor.remove_node(mini_pupper_show_client)
            except Exception:
                pass
            executor.shutdown()


if __name__ == '__main__':
    main()
