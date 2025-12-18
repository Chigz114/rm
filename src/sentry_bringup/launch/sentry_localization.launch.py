import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, PathJoinSubstitution
from launch_ros.actions import Node


def generate_launch_description():
    # ==================== 包路径 ====================
    pkg_bringup = get_package_share_directory('sentry_bringup')
    pkg_description = get_package_share_directory('sentry_description')
    pkg_fast_lio = get_package_share_directory('fast_lio')
    
    # ==================== 文件路径 ====================
    xacro_file = os.path.join(pkg_description, 'urdf', 'sentry.xacro')
    rviz_config = os.path.join(pkg_bringup, 'rviz', 'sentry_localization.rviz')
    fast_lio_config = os.path.join(pkg_fast_lio, 'config', 'avia.yaml')
    
    # ==================== Launch 参数 ====================
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    
    # 使用 xacro 处理 URDF
    robot_description = Command(['xacro ', xacro_file])
    
    return LaunchDescription([
        # ==================== 声明参数 ====================
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation time from rosbag'
        ),
        
        # ==================== 1. Robot State Publisher ====================
        # 发布机器人模型 TF (base_link -> livox_frame)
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
        # FAST-LIO 输出 body 坐标系，我们的 URDF 使用 base_link
        # 这里将它们对齐（重合）
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='body_to_base_link',
            arguments=['0', '0', '0', '0', '0', '0', 'body', 'base_link']
        ),
        
        # ==================== 4. Rviz2 ====================
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config],
            parameters=[{'use_sim_time': use_sim_time}]
        ),
    ])
