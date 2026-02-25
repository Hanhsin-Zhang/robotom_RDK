from launch import LaunchDescription
from launch_ros.actions import Node
import os

def generate_launch_description():
    # 键盘控制节点
    # teleop_keyboard_node = Node(
    #     package='robotom',
    #     executable='teleop_keyboard',
    #     name='teleop_keyboard',
    #     output='screen',
    #     emulate_tty=True, # 模拟 TTY，使得 stdin 可以被读取
    #     parameters=[
    #         {'linear_step': 0.1},
    #         {'angular_step': 0.1},
    #         {'max_linear': 1.0},
    #         {'max_angular': 1.0},
    #     ]
    # )

    # 串口控制节点
    serial_controller_node = Node(
        package='robotom',
        executable='serial_controller',
        name='serial_controller',
        output='screen',
        parameters=[
            {'serial_port': '/dev/ttyUSB0'},
            {'baud_rate': 9600},
            {'max_linear': 1.0},
            {'max_angular': 1.0},
        ]
    )

    return LaunchDescription([
        #teleop_keyboard_node,
        serial_controller_node
    ])
