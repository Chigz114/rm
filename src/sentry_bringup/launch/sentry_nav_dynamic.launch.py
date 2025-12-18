"""
RoboMaster Sentry - 动态避障导航模式启动文件 (硬核模式)
包含 IMU + EKF 传感器融合 + 移动障碍物 + 自动导航
用法: ros2 launch sentry_bringup sentry_nav_dynamic.launch.py
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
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
    world_file = os.path.join(pkg_description, 'worlds', 'rm_map_dynamic.world')
    nav2_params = os.path.join(pkg_sentry_nav, 'config', 'nav2_static_params.yaml')
    ekf_config = os.path.join(pkg_bringup, 'config', 'ekf.yaml')
    rviz_config = os.path.join(pkg_bringup, 'rviz', 'sentry_nav.rviz')
    default_map = os.path.join(pkg_sentry_nav, 'maps', 'rm_map.yaml')
    
    # ==================== Launch 参数 ====================
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    use_rviz = LaunchConfiguration('use_rviz', default='true')
    auto_nav = LaunchConfiguration('auto_nav', default='true')
    map_file = LaunchConfiguration('map', default=default_map)
    
    # 使用 xacro 处理 URDF (必须用 ParameterValue 包装)
    robot_description = ParameterValue(
        Command(['xacro ', xacro_file]),
        value_type=str
    )
    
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
            'auto_nav',
            default_value='true',
            description='Whether to auto navigate'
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
        
        # ==================== 3. Spawn Robot in Gazebo (左下角) ====================
        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            name='spawn_sentry',
            output='screen',
            arguments=[
                '-topic', 'robot_description',
                '-entity', 'sentry_robot',
                '-x', '-6.0',
                '-y', '-4.0', 
                '-z', '0.1',
                '-Y', '0.0'
            ]
        ),
        
        # ==================== 4. EKF 传感器融合节点 (关键!) ====================
        # 必须在 Nav2 之前启动，提供 odom -> base_link 的 TF
        TimerAction(
            period=3.0,
            actions=[
                Node(
                    package='robot_localization',
                    executable='ekf_node',
                    name='ekf_filter_node',
                    output='screen',
                    parameters=[ekf_config, {'use_sim_time': True}],
                    remappings=[('odometry/filtered', 'odometry/filtered')]
                ),
            ]
        ),
        
        # ==================== 5. 移动障碍物控制器 ====================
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
        
        # ==================== 6. Nav2 完整启动 ====================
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
        
        # ==================== 7. 自动导航节点 ====================
        TimerAction(
            period=15.0,
            actions=[
                Node(
                    package='sentry_bringup',
                    executable='auto_navigator.py',
                    name='auto_navigator',
                    output='screen',
                    condition=IfCondition(auto_nav)
                ),
            ]
        ),
        
        # ==================== 8. RViz2 ====================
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
