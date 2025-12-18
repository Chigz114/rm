#!/usr/bin/env python3
"""
动态地面检测点云过滤器
- 使用 RANSAC 检测地面平面
- 相对于检测到的地面进行高度过滤
- 输出 LaserScan 用于 costmap
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import PointCloud2, LaserScan
import numpy as np
import struct
import math


class GroundAwareFilter(Node):
    def __init__(self):
        super().__init__('ground_aware_filter')
        
        # 参数
        self.declare_parameter('min_height_above_ground', 0.3)  # 地面以上最小高度
        self.declare_parameter('max_height_above_ground', 2.0)  # 地面以上最大高度
        self.declare_parameter('ransac_threshold', 0.1)  # RANSAC 距离阈值
        self.declare_parameter('ransac_iterations', 50)  # RANSAC 迭代次数
        self.declare_parameter('ground_search_height', 0.5)  # 在此高度以下搜索地面
        self.declare_parameter('angle_min', -3.14159)
        self.declare_parameter('angle_max', 3.14159)
        self.declare_parameter('angle_increment', 0.00872)  # ~0.5度
        self.declare_parameter('range_min', 0.2)
        self.declare_parameter('range_max', 50.0)
        self.declare_parameter('frame_id', 'body')
        
        self.min_height = self.get_parameter('min_height_above_ground').value
        self.max_height = self.get_parameter('max_height_above_ground').value
        self.ransac_threshold = self.get_parameter('ransac_threshold').value
        self.ransac_iterations = self.get_parameter('ransac_iterations').value
        self.ground_search_height = self.get_parameter('ground_search_height').value
        self.angle_min = self.get_parameter('angle_min').value
        self.angle_max = self.get_parameter('angle_max').value
        self.angle_increment = self.get_parameter('angle_increment').value
        self.range_min = self.get_parameter('range_min').value
        self.range_max = self.get_parameter('range_max').value
        self.frame_id = self.get_parameter('frame_id').value
        
        # 计算 LaserScan 的 bin 数量
        self.num_bins = int((self.angle_max - self.angle_min) / self.angle_increment)
        
        # 地面高度估计（滑动平均）
        self.ground_z = -1.4  # 初始估计：body 下方 1.4m
        self.ground_z_alpha = 0.3  # 滑动平均系数
        
        # QoS
        qos = QoSProfile(depth=10)
        qos.reliability = ReliabilityPolicy.BEST_EFFORT
        qos.durability = DurabilityPolicy.VOLATILE
        
        # 订阅点云
        self.sub = self.create_subscription(
            PointCloud2,
            '/cloud_registered',
            self.cloud_callback,
            qos
        )
        
        # 发布 LaserScan
        self.pub = self.create_publisher(LaserScan, '/scan', 10)
        
        self.get_logger().info(f'Ground-aware filter started. Height range: {self.min_height}~{self.max_height}m above ground')
    
    def parse_pointcloud2(self, msg):
        """解析 PointCloud2 消息为 numpy 数组"""
        # 获取字段偏移
        field_names = [f.name for f in msg.fields]
        
        if 'x' not in field_names or 'y' not in field_names or 'z' not in field_names:
            return None
        
        x_offset = next(f.offset for f in msg.fields if f.name == 'x')
        y_offset = next(f.offset for f in msg.fields if f.name == 'y')
        z_offset = next(f.offset for f in msg.fields if f.name == 'z')
        
        points = []
        for i in range(msg.width * msg.height):
            offset = i * msg.point_step
            x = struct.unpack_from('f', msg.data, offset + x_offset)[0]
            y = struct.unpack_from('f', msg.data, offset + y_offset)[0]
            z = struct.unpack_from('f', msg.data, offset + z_offset)[0]
            
            if not (math.isnan(x) or math.isnan(y) or math.isnan(z)):
                points.append([x, y, z])
        
        return np.array(points) if points else None
    
    def ransac_ground_detection(self, points):
        """使用 RANSAC 检测地面平面，返回地面 Z 值"""
        if points is None or len(points) < 10:
            return self.ground_z
        
        # 只使用低处的点来检测地面（body 坐标系下 Z 为负表示下方）
        low_points = points[points[:, 2] < -self.ground_search_height]
        
        if len(low_points) < 10:
            return self.ground_z
        
        best_inliers = 0
        best_z = self.ground_z
        
        for _ in range(self.ransac_iterations):
            # 随机选择3个点
            idx = np.random.choice(len(low_points), 3, replace=False)
            sample = low_points[idx]
            
            # 拟合平面 (假设地面近似水平，只估计 Z)
            # 简化：直接用这3个点的平均 Z
            plane_z = np.mean(sample[:, 2])
            
            # 计算内点
            distances = np.abs(low_points[:, 2] - plane_z)
            inliers = np.sum(distances < self.ransac_threshold)
            
            if inliers > best_inliers:
                best_inliers = inliers
                best_z = plane_z
        
        # 滑动平均更新地面高度
        self.ground_z = self.ground_z_alpha * best_z + (1 - self.ground_z_alpha) * self.ground_z
        
        return self.ground_z
    
    def cloud_callback(self, msg):
        """点云回调"""
        # 解析点云
        points = self.parse_pointcloud2(msg)
        if points is None or len(points) == 0:
            return
        
        # 检测地面
        ground_z = self.ransac_ground_detection(points)
        
        # 计算相对于地面的高度范围
        min_z = ground_z + self.min_height
        max_z = ground_z + self.max_height
        
        # 过滤点云
        mask = (points[:, 2] >= min_z) & (points[:, 2] <= max_z)
        filtered_points = points[mask]
        
        if len(filtered_points) == 0:
            return
        
        # 转换为 LaserScan
        scan = self.points_to_laserscan(filtered_points, msg.header.stamp)
        self.pub.publish(scan)
        
        # 每 50 帧打印一次地面高度
        if not hasattr(self, '_count'):
            self._count = 0
        self._count += 1
        if self._count % 50 == 0:
            self.get_logger().info(f'Ground Z: {ground_z:.3f}m, filter range: [{min_z:.2f}, {max_z:.2f}]m')
    
    def points_to_laserscan(self, points, stamp):
        """将 3D 点云转换为 2D LaserScan"""
        scan = LaserScan()
        scan.header.stamp = stamp
        scan.header.frame_id = self.frame_id
        scan.angle_min = self.angle_min
        scan.angle_max = self.angle_max
        scan.angle_increment = self.angle_increment
        scan.time_increment = 0.0
        scan.scan_time = 0.1
        scan.range_min = self.range_min
        scan.range_max = self.range_max
        
        # 初始化为无穷大
        ranges = [float('inf')] * self.num_bins
        
        for point in points:
            x, y, z = point
            
            # 计算水平距离和角度
            r = math.sqrt(x*x + y*y)
            if r < self.range_min or r > self.range_max:
                continue
            
            angle = math.atan2(y, x)
            if angle < self.angle_min or angle > self.angle_max:
                continue
            
            # 计算 bin 索引
            bin_idx = int((angle - self.angle_min) / self.angle_increment)
            if 0 <= bin_idx < self.num_bins:
                ranges[bin_idx] = min(ranges[bin_idx], r)
        
        scan.ranges = ranges
        return scan


def main(args=None):
    rclpy.init(args=args)
    node = GroundAwareFilter()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
