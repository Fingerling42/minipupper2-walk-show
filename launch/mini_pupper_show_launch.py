import os

from ament_index_python.packages import get_package_share_directory
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

from launch import LaunchDescription


def generate_launch_description():
    ld = LaunchDescription()

    mini_pupper_music = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                os.path.join(get_package_share_directory('mini_pupper_music'), 'launch'),
                '/music.launch.py',
            ]
        )
    )

    dance_server_node = Node(
        package='minipupper2-walk-show',
        executable='mini_pupper_dance_server',
    )

    pose_controller_node = Node(
        package='minipupper2-walk-show',
        executable='mini_pupper_pose_controller',
    )

    show_client_node = Node(
        package='minipupper2-walk-show',
        executable='mini_pupper_show_client',
    )

    dance_server_timer = TimerAction(
        period=10.0,
        actions=[dance_server_node, pose_controller_node],
    )

    show_client_timer = TimerAction(
        period=15.0,
        actions=[show_client_node],
    )

    ld.add_action(mini_pupper_music)
    ld.add_action(show_client_timer)
    ld.add_action(dance_server_timer)

    return ld
