该ROS2包是机器汤姆猫的RDK端算法部署，主要包括以下功能：a.启动mipi相机抓图转换格式发布，b.启动串口接受cmd_vel速度目标，根据底盘机械特性运行运动学解算成电机转速，通过串口编码后发送给下位STM32控制器。c.通过键盘发布目标速度开车（测试）
编译方法和普通ROS2包相同

启动相机：ros2 launch robotom mipi_cam_dual_channel_release.launch.py
启动运动学解算和串口发送： ros2 run robotom serial_controller
启动键盘控制：ros2 run robotom teleop_keyboard
