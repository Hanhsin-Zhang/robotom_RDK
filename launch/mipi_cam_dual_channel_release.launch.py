import os

from ament_index_python import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    mipi_lpwm_enable_arg = DeclareLaunchArgument(
        "mipi_lpwm_enable",
        default_value="False",
        description="mipi lpwm enable",
    )
    mipi_camera_calibration_file_path_arg = DeclareLaunchArgument(
        "mipi_camera_calibration_file_path",
        default_value="default",
        description="mipi camera calibration file path",
    )
    mipi_image_width_arg = DeclareLaunchArgument(
        "mipi_image_width",
        default_value="640",
        description="mipi width",
    )
    mipi_image_height_arg = DeclareLaunchArgument(
        "mipi_image_height",
        default_value="540",
        description="mipi height",
    )
    mipi_rotation_arg = DeclareLaunchArgument(
        "mipi_rotation",
        default_value="90.0",
        description="mipi camera out image rotation",
    )
    mipi_cal_rotation_arg = DeclareLaunchArgument(
        "mipi_cal_rotation",
        default_value="0.0",
        description="mipi camera calibration rotation",
    )
    mipi_gdc_enable_arg = DeclareLaunchArgument(
        "mipi_gdc_enable",
        default_value="True",
        description="mipi gdc enable",
    )
    mipi_image_framerate_arg = DeclareLaunchArgument(
        "mipi_image_framerate",
        default_value="10.0",
        description="mipi camera out image framerate",
    )
    output_directory_arg = DeclareLaunchArgument(
        "output_directory",
        default_value=str(os.path.expanduser("~/mipi_dual_images")),
        description="directory to save recorded images",
    )
    save_interval_arg = DeclareLaunchArgument(
        "save_interval",
        default_value="1.0",
        description="interval in seconds between saved images",
    )
    mipi_node = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("mipi_cam"),
                "launch/mipi_cam_dual_channel.launch.py",
            )
        ),
        launch_arguments={
            "mipi_image_width": LaunchConfiguration("mipi_image_width"),
            "mipi_image_height": LaunchConfiguration("mipi_image_height"),
            "mipi_image_framerate": LaunchConfiguration("mipi_image_framerate"),
            "mipi_io_method": "ros",
            "device_mode": "dual",
            "dual_combine": "2",
            "mipi_channel": "2",
            "mipi_channel2": "0",
            "mipi_lpwm_enable": LaunchConfiguration("mipi_lpwm_enable"),
            "mipi_camera_calibration_file_path": LaunchConfiguration(
                "mipi_camera_calibration_file_path"
            ),
            "mipi_gdc_bin_file": "./sc230ai_gdc.bin",
            "mipi_rotation": LaunchConfiguration("mipi_rotation"),
            "mipi_cal_rotation": LaunchConfiguration("mipi_cal_rotation"),
            "mipi_gdc_enable": LaunchConfiguration("mipi_gdc_enable"),
            "mipi_frame_ts_type": "sensor",
        }.items(),
    )
    jpeg_codec_node = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("hobot_codec"),
                "launch/hobot_codec_encode.launch.py",
            )
        ),
        launch_arguments={
            "codec_in_mode": "ros",
            "codec_out_mode": "ros",
            "codec_jpg_quality": "85.0",
            "codec_sub_topic": "/image_combine_raw",
            "codec_pub_topic": "/image_combine_jpeg",
        }.items(),
    )
    shared_mem_node = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory("hobot_shm"),
                "launch/hobot_shm.launch.py",
            )
        )
    )
    # recorder_node = Node(
    #     package="robotom",
    #     executable="image_recorder",
    #     output="screen",
    #     parameters=[
    #         {"output_directory": LaunchConfiguration("output_directory")},
    #         {"save_interval": LaunchConfiguration("save_interval")},
    #     ],
    # )
    return LaunchDescription(
        [
            mipi_lpwm_enable_arg,
            mipi_camera_calibration_file_path_arg,
            mipi_image_width_arg,
            mipi_image_height_arg,
            mipi_rotation_arg,
            mipi_cal_rotation_arg,
            mipi_gdc_enable_arg,
            mipi_image_framerate_arg,
            output_directory_arg,
            save_interval_arg,
            shared_mem_node,
            mipi_node,
            jpeg_codec_node,
            # recorder_node,
        ]
    )

