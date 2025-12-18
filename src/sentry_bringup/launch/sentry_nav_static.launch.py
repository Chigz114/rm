"""
RoboMaster Sentry - 静态地图导航模式启动文件
基于预建地图进行 AMCL 定位和 Nav2 导航
用法: ros2 launch sentry_bringup sentry_nav_static.launch.py
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch.conditions import IfCondition


def generate_launch_description():
    # ==================== 包路径 ====================
    pkg_bringup = get_package_share_directory('sentry_bringup')
    pkg_description = get_package_share_directory('sentry_description')
    pkg_sentry_nav = get_package_share_directory('sentry_nav')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    
    # ==================== 文件路径 ====================
    xacro_file = os.path.join(pkg_description, 'urdf', 'sentry.xacro')
    world_file = os.path.join(pkg_description, 'worlds', 'rm_map.world')
    nav2_params = os.path.join(pkg_sentry_nav, 'config', 'nav2_static_params.yaml')
    rviz_config = os.path.join(pkg_bringup, 'rviz', 'sentry_nav.rviz')
    default_map = os.path.join(pkg_sentry_nav, 'maps', 'rm_map.yaml')
    
    # ==================== Launch 参数 ====================
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    use_rviz = LaunchConfiguration('use_rviz', default='true')
    map_file = LaunchConfiguration('map', default=default_map)
    
    # 使用 xacro 处理 URDF
    robot_description = Command(['xacro ', xacro_file])
    
    return LaunchDescription([
        # ==================== 声明参数 ====================
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation time'
        ),
        DeclareLaunchArgument(
            'use_rviz',
            default_value='true',
            description='Whether to launch RViz'
        ),
        DeclareLaunchArgument(
            'map',
            default_value=default_map,
            description='Full path to map yaml file'
        ),
        
        # ==================== 1. Gazebo Server + Client ====================
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_gazebo_ros, 'launch', 'gazebo.launch.py')
            ),
            launch_arguments={
                'world': world_file,
                'verbose': 'true',
            }.items(),
        ),
        
        # ==================== 2. Robot State Publisher ====================
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            name='robot_state_publisher',
            output='screen',
            parameters=[{
                'robot_description': robot_description,
                'use_sim_time': use_sim_time
            }]
        ),
        
        # ==================== 3. Spawn Robot in Gazebo ====================
        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            name='spawn_sentry',
            output='screen',
            arguments=[
                '-topic', 'robot_description',
                '-entity', 'sentry_robot',
                '-x', '0.0',
                '-y', '0.0', 
                '-z', '0.1',
                '-Y', '0.0'
            ]
        ),
        
        # ==================== 4. Nav2 完整启动 (包含 map_server + amcl + navigation) ====================
        TimerAction(
            period=8.0,
            actions=[
                IncludeLaunchDescription(
                    PythonLaunchDescriptionSource(
                        os.path.join(pkg_nav2_bringup, 'launch', 'bringup_launch.py')
                    ),
                    launch_arguments={
                        'use_sim_time': 'true',
                        'params_file': nav2_params,
                        'map': map_file,
                        'autostart': 'true',
                    }.items(),
                ),
            ]
        ),
        
        # ==================== 5. RViz2 ====================
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': use_sim_time}],
            condition=IfCondition(use_rviz)
        ),
    ])
