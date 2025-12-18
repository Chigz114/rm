#!/usr/bin/env python3
"""
自动导航节点 - 简化版
直接发布目标到 /goal_pose 话题
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
import math


class AutoNavigator(Node):
    def __init__(self):
        super().__init__('auto_navigator')
        
        # 发布器
        self.initial_pose_pub = self.create_publisher(
            PoseWithCovarianceStamped, '/initialpose', 10)
        self.goal_pub = self.create_publisher(
            PoseStamped, '/goal_pose', 10)
        
        # 订阅里程计
        self.robot_odom_sub = self.create_subscription(
            Odometry, '/odom', self.robot_odom_callback, 10)
        self.obstacle_odom_sub = self.create_subscription(
            Odometry, '/obstacle/odom', self.obstacle_odom_callback, 10)
        
        # 状态
        self.robot_pose = None
        self.obstacle_pose = None
        self.goal_sent = False
        
        # 坐标
        self.start_pose = (-6.0, -4.0)
        self.goal_pose = (0.0, 0.0)
        
        self.get_logger().info('=== 自动导航节点已启动 ===')
        
        # 定时器
        self.create_timer(3.0, self.set_initial_pose)
        self.create_timer(10.0, self.send_goal)
        self.create_timer(2.0, self.monitor)

    def robot_odom_callback(self, msg):
        self.robot_pose = (msg.pose.pose.position.x, msg.pose.pose.position.y)

    def obstacle_odom_callback(self, msg):
        self.obstacle_pose = (msg.pose.pose.position.x, msg.pose.pose.position.y)

    def set_initial_pose(self):
        """发布初始位姿"""
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = 'map'
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose.pose.position.x = self.start_pose[0]
        msg.pose.pose.position.y = self.start_pose[1]
        msg.pose.pose.orientation.w = 1.0
        msg.pose.covariance[0] = 0.25
        msg.pose.covariance[7] = 0.25
        msg.pose.covariance[35] = 0.07
        
        self.initial_pose_pub.publish(msg)
        self.get_logger().info(f'发布初始位姿: {self.start_pose}')

    def send_goal(self):
        """发布导航目标"""
        if self.goal_sent:
            return
        self.goal_sent = True
        
        msg = PoseStamped()
        msg.header.frame_id = 'map'
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose.position.x = self.goal_pose[0]
        msg.pose.position.y = self.goal_pose[1]
        msg.pose.orientation.w = 1.0
        
        self.goal_pub.publish(msg)
        self.get_logger().info(f'发布导航目标: {self.goal_pose}')

    def monitor(self):
        """监控距离"""
        if self.robot_pose and self.obstacle_pose:
            dx = self.robot_pose[0] - self.obstacle_pose[0]
            dy = self.robot_pose[1] - self.obstacle_pose[1]
            dist = math.sqrt(dx*dx + dy*dy)
            self.get_logger().info(f'机器人位置: ({self.robot_pose[0]:.1f}, {self.robot_pose[1]:.1f}), 距障碍物: {dist:.1f}m')


def main(args=None):
    rclpy.init(args=args)
    node = AutoNavigator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
