import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node


def generate_launch_description():
    # 获取包路径
    pkg_description = get_package_share_directory('sentry_description')
    
    # URDF 文件路径
    xacro_file = os.path.join(pkg_description, 'urdf', 'sentry.xacro')
    
    # Rviz 配置文件路径
    rviz_config = os.path.join(pkg_description, 'rviz', 'view_robot.rviz')
    
    # 使用 xacro 处理 URDF
    robot_description = Command(['xacro ', xacro_file])
    
    # 声明参数
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    
    return LaunchDescription([
        # 声明 use_sim_time 参数
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use simulation (Gazebo) clock if true'
        ),
        
        # Robot State Publisher - 发布 TF 和 robot_description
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
        
        # Joint State Publisher GUI - 用于调试关节状态
        Node(
            package='joint_state_publisher_gui',
            executable='joint_state_publisher_gui',
            name='joint_state_publisher_gui',
            output='screen',
            condition=None  # 总是启动
        ),
        
        # Rviz2 - 可视化
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config] if os.path.exists(rviz_config) else []
        ),
    ])
