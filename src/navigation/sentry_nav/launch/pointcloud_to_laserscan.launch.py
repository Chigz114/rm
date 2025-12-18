from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # ==================== Launch 参数 ====================
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    
    return LaunchDescription([
        # 声明参数
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation time'
        ),
        
        # ==================== PointCloud to LaserScan Node ====================
        # 将 3D 点云 "压扁" 成 2D LaserScan
        # 输入: /cloud_registered (FAST-LIO 输出的校正后点云)
        # 输出: /scan (2D 激光扫描)
        Node(
            package='pointcloud_to_laserscan',
            executable='pointcloud_to_laserscan_node',
            name='pointcloud_to_laserscan',
            output='screen',
            parameters=[{
                'use_sim_time': use_sim_time,
                
                # 目标坐标系 (LaserScan 发布的坐标系)
                'target_frame': 'base_link',
                
                # 变换容差 (秒)
                'transform_tolerance': 0.1,
                
                # 高度范围: 只提取 0.1m 到 1.0m 的障碍物
                # 忽略地面 (< 0.1m) 和天花板 (> 1.0m)
                'min_height': 0.1,
                'max_height': 1.0,
                
                # LaserScan 角度范围 (360 度)
                'angle_min': -3.14159,  # -180 度
                'angle_max': 3.14159,   # +180 度
                'angle_increment': 0.00872665,  # 约 0.5 度分辨率
                
                # LaserScan 距离范围
                'range_min': 0.1,   # 最小距离 0.1m
                'range_max': 30.0,  # 最大距离 30m
                
                # 扫描时间 (用于时间戳计算)
                'scan_time': 0.1,
                
                # 使用 inf 表示无效值
                'use_inf': True,
                
                # 并发级别
                'concurrency_level': 1,
            }],
            remappings=[
                # 输入: FAST-LIO 输出的校正后点云
                ('cloud_in', '/cloud_registered'),
                # 输出: 2D LaserScan
                ('scan', '/scan'),
            ]
        ),
    ])
