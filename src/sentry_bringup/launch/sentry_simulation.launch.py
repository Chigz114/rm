import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, GroupAction, ExecuteProcess
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node, SetRemap
from launch.conditions import IfCondition


def generate_launch_description():
    # ==================== 包路径 ====================
    pkg_bringup = get_package_share_directory('sentry_bringup')
    pkg_description = get_package_share_directory('sentry_description')
    pkg_fast_lio = get_package_share_directory('fast_lio')
    pkg_sentry_nav = get_package_share_directory('sentry_nav')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')
    
    # ==================== 文件路径 ====================
    xacro_file = os.path.join(pkg_description, 'urdf', 'sentry.xacro')
    rviz_config = os.path.join(pkg_bringup, 'rviz', 'sentry_simulation.rviz')
    fast_lio_config = os.path.join(pkg_fast_lio, 'config', 'avia.yaml')
    nav2_params = os.path.join(pkg_sentry_nav, 'config', 'nav2_params.yaml')
    
    # ==================== Launch 参数 ====================
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    use_nav2 = LaunchConfiguration('use_nav2', default='true')
    
    # 使用 xacro 处理 URDF
    robot_description = Command(['xacro ', xacro_file])
    
    return LaunchDescription([
        # ==================== 声明参数 ====================
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation time from rosbag'
        ),
        DeclareLaunchArgument(
            'use_nav2',
            default_value='true',
            description='Whether to launch Nav2'
        ),
        
        # ==================== 1. Robot State Publisher ====================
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
        
        # ==================== 2. FAST-LIO Mapping Node ====================
        Node(
            package='fast_lio',
            executable='fastlio_mapping',
            name='fastlio_mapping',
            output='screen',
            parameters=[
                fast_lio_config,
                {'use_sim_time': use_sim_time}
            ]
        ),
        
        # ==================== 3. Static TF: body -> base_link ====================
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='body_to_base_link',
            arguments=['--x', '0', '--y', '0', '--z', '0',
                      '--roll', '0', '--pitch', '0', '--yaw', '0',
                      '--frame-id', 'body', '--child-frame-id', 'base_link']
        ),
        
        # ==================== 4. PointCloud to LaserScan ====================
        # 重力对齐方案：在 camera_init 坐标系中过滤高度
        # camera_init 的 Z=0 在地面，body 在 Z≈1.4m
        # min_height = 0.3m: 过滤地面
        # max_height = 2.5m: 检测障碍物
        Node(
            package='pointcloud_to_laserscan',
            executable='pointcloud_to_laserscan_node',
            name='pointcloud_to_laserscan',
            output='screen',
            parameters=[{
                'use_sim_time': use_sim_time,
                'target_frame': 'camera_init',  # 重力对齐坐标系
                'transform_tolerance': 1.0,
                'min_height': 1.0,    # 只检测 0.6m 以上
                'max_height': 1.6,    # 只检测 1.6m 以下
                'angle_min': -3.14159,
                'angle_max': 3.14159,
                'angle_increment': 0.00872,
                'range_min': 0.2,
                'range_max': 50.0,
                'scan_time': 0.1,
                'use_inf': True,
                'inf_epsilon': 1.0,
            }],
            remappings=[
                ('cloud_in', '/cloud_registered'),
                ('scan', '/scan'),
            ]
        ),
        
        # ==================== 5. Image Decompressor (解压图像给 RViz) ====================
        ExecuteProcess(
            cmd=['ros2', 'run', 'image_transport', 'republish', 'compressed', 'raw',
                 '--ros-args',
                 '--remap', 'in/compressed:=/camera/image_color/compressed',
                 '--remap', 'out:=/camera/image_raw',
                 '-p', 'use_sim_time:=true'],
            output='screen'
        ),
        
        # ==================== 6. Nav2 Navigation Stack ====================
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(pkg_nav2_bringup, 'launch', 'navigation_launch.py')
            ),
            launch_arguments={
                'use_sim_time': 'true',
                'params_file': nav2_params,
                'autostart': 'true',
            }.items(),
            condition=IfCondition(use_nav2)
        ),
        
        # ==================== 6. Rviz2 ====================
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': use_sim_time}]
        ),
    ])
