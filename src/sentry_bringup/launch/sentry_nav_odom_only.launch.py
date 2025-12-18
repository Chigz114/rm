"""
RoboMaster Sentry - 纯里程计模式 (诊断用)
禁用 AMCL，只用 EKF 里程计定位
用法: ros2 launch sentry_bringup sentry_nav_odom_only.launch.py
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.conditions import IfCondition


def generate_launch_description():
    pkg_bringup = get_package_share_directory('sentry_bringup')
    pkg_description = get_package_share_directory('sentry_description')
    pkg_sentry_nav = get_package_share_directory('sentry_nav')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    
    xacro_file = os.path.join(pkg_description, 'urdf', 'sentry.xacro')
    world_file = os.path.join(pkg_description, 'worlds', 'rm_map_dynamic.world')
    ekf_config = os.path.join(pkg_bringup, 'config', 'ekf.yaml')
    rviz_config = os.path.join(pkg_bringup, 'rviz', 'sentry_nav.rviz')
    
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    
    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]),
        value_type=str
    )
    
    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        
        # Gazebo
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_gazebo_ros, 'launch', 'gazebo.launch.py')
            ),
            launch_arguments={'world': world_file, 'verbose': 'true'}.items(),
        ),
        
        # Robot State Publisher
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description, 'use_sim_time': use_sim_time}]
        ),
        
        # Spawn Robot
        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            arguments=['-topic', 'robot_description', '-entity', 'sentry_robot',
                       '-x', '-6.0', '-y', '-4.0', '-z', '0.1', '-Y', '0.0']
        ),
        
        # EKF
        TimerAction(
            period=3.0,
            actions=[
                Node(
                    package='robot_localization',
                    executable='ekf_node',
                    name='ekf_filter_node',
                    output='screen',
                    parameters=[ekf_config, {'use_sim_time': True}],
                ),
            ]
        ),
        
        # 静态 TF: map -> odom (假设完美定位)
        TimerAction(
            period=3.0,
            actions=[
                Node(
                    package='tf2_ros',
                    executable='static_transform_publisher',
                    arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
                    parameters=[{'use_sim_time': True}],
                ),
            ]
        ),
        
        # 移动障碍物
        TimerAction(
            period=4.0,
            actions=[
                Node(
                    package='sentry_bringup',
                    executable='obstacle_mover.py',
                    name='obstacle_mover',
                    output='screen',
                ),
            ]
        ),
        
        # RViz
        Node(
            package='rviz2',
            executable='rviz2',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': use_sim_time}],
        ),
    ])
