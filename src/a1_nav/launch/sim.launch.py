"""Nav2 on a saved map with the kinematic fake A1 (scripts/fake_a1.py) instead of the robot.

    ros2 launch a1_nav sim.launch.py map:=/ws/projects/slam-comparison/results/A/L01_A1.yaml \
        x:=0.0 y:=0.0 yaw:=0.0 stack:=hybrid

Starts the fake robot at (x, y, yaw) in the map frame, then nav.launch.py with AMCL
initialised at the same pose. Lidar only: the fake robot has no depth camera.
Open RViz with the Nav2 view to watch:
    ros2 run rviz2 rviz2 -d /opt/ros/humble/share/nav2_bringup/rviz/nav2_default_view.rviz
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory('a1_nav')
    cfg = {n: LaunchConfiguration(n) for n in
           ('map', 'x', 'y', 'yaw', 'stack', 'odom_noise', 'log_level', 'extra_params')}

    return LaunchDescription([
        DeclareLaunchArgument('map', description='Map YAML'),
        DeclareLaunchArgument('x', default_value='0.0'),
        DeclareLaunchArgument('y', default_value='0.0'),
        DeclareLaunchArgument('yaw', default_value='0.0'),
        DeclareLaunchArgument('stack', default_value='hybrid'),
        DeclareLaunchArgument('odom_noise', default_value='0.02',
                              description='Fractional odometry error (0 = perfect)'),
        DeclareLaunchArgument('log_level', default_value='info'),
        DeclareLaunchArgument('extra_params', default_value='',
                              description='Overlay YAMLs, passed on to nav.launch.py'),

        Node(package='a1_nav', executable='fake_a1.py', name='fake_a1', output='screen',
             parameters=[{'map': cfg['map'], 'x': cfg['x'], 'y': cfg['y'], 'yaw': cfg['yaw'],
                          'odom_noise': cfg['odom_noise']}],
             remappings=[('cmd_vel', 'cmd_vel_auto')]),   # no twist_mux in simulation

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(share, 'launch', 'nav.launch.py')),
            launch_arguments={
                'stack': cfg['stack'], 'sensors': 'lidar', 'localization': 'amcl',
                'map': cfg['map'], 'log_level': cfg['log_level'],
                'extra_params': cfg['extra_params'],
                'initial_pose': [cfg['x'], ',', cfg['y'], ',', cfg['yaw']],
            }.items()),
    ])
