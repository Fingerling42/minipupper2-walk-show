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
from mini_pupper_interfaces.srv import DanceCommand, PlayMusic, StopMusic
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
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
            self.get_logger().info('dance service not available, waiting again...')

        self.walk_commands = walk_commands
        self.dance_commands = dance_commands

        self.disp = Display()

        self.timer_start = self.create_timer(
            0.5,
            self.run_show_loop,
            callback_group=self.work_callback_group,
        )

    def run_show_loop(self):
        self.timer_start.cancel()

        while rclpy.ok():
            self.run_walk_part()
            self.run_dance_part()

    def run_walk_part(self):
        self.disp.show_state(BehaviorState.TROT)

        for index, command in enumerate(self.walk_commands):
            if index == 4:
                self.disp.show_state(BehaviorState.HOP)
                self.send_play_music_request(walk_sound_file_name, walk_sound_start_second)

            response = self.send_dance_request(command)
            while response.executed is not True:
                pass

            self.get_logger().info('Walk command executed!')

            if index == len(self.walk_commands) - 1:
                self.send_stop_music_request()

    def run_dance_part(self):
        self.disp.show_state(BehaviorState.HOP)

        for index, command in enumerate(self.dance_commands):
            if index == 0:
                self.send_play_music_request(dance_song_file_name, dance_song_start_second)

            response = self.send_dance_request(command)
            while response.executed is not True:
                pass

            self.get_logger().info('Dance command executed!')

            if index == len(self.dance_commands) - 1:
                self.send_stop_music_request()

    def send_dance_request(self, dance_command):
        req = DanceCommand.Request()
        req.data = dance_command
        future = self.dance_cli.call_async(req)

        while future.result() is None:
            pass

        return future.result()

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
        return None


def main(args=None) -> None:
    rclpy.init(args=args)

    executor = MultiThreadedExecutor(num_threads=4)

    with MiniPupperShowClient() as mini_pupper_show_client:
        try:
            executor.add_node(mini_pupper_show_client)
            executor.spin()
        except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
            mini_pupper_show_client.get_logger().warn(
                'Killing the mini_pupper_show_client node...'
            )
            executor.remove_node(mini_pupper_show_client)
            executor.shutdown()


if __name__ == '__main__':
    main()
