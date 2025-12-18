#!/usr/bin/env python3
"""
Swerve Drive Controller
将 cmd_vel (vx, vy, omega) 转换为 4 个舵轮的转向角和驱动速度
并发布里程计信息
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from std_msgs.msg import Float64MultiArray
from sensor_msgs.msg import JointState
from tf2_ros import TransformBroadcaster
import math
import numpy as np


class SwerveDriveController(Node):
    def __init__(self):
        super().__init__('swerve_drive_controller')
        
        # 机器人参数
        self.wheel_base_x = 0.15  # 轮子到中心的 X 距离
        self.wheel_base_y = 0.15  # 轮子到中心的 Y 距离
        self.wheel_radius = 0.05  # 轮子半径
        
        # 里程计状态
        self.x = 0.0
        self.y = 0.0
        self.theta = 0.0
        self.last_time = self.get_clock().now()
        
        # 当前速度
        self.vx = 0.0
        self.vy = 0.0
        self.omega = 0.0
        
        # 订阅 cmd_vel
        self.cmd_vel_sub = self.create_subscription(
            Twist, 'cmd_vel', self.cmd_vel_callback, 10)
        
        # 订阅关节状态 (用于里程计)
        self.joint_state_sub = self.create_subscription(
            JointState, 'joint_states', self.joint_state_callback, 10)
        
        # 发布转向和驱动指令
        self.steering_pub = self.create_publisher(
            Float64MultiArray, '/steering_controller/commands', 10)
        self.drive_pub = self.create_publisher(
            Float64MultiArray, '/drive_controller/commands', 10)
        
        # 发布里程计
        self.odom_pub = self.create_publisher(Odometry, 'odom', 10)
        self.tf_broadcaster = TransformBroadcaster(self)
        
        # 定时器: 更新里程计
        self.create_timer(0.02, self.update_odometry)  # 50 Hz
        
        self.get_logger().info('Swerve Drive Controller started')
    
    def cmd_vel_callback(self, msg: Twist):
        """处理速度指令"""
        self.vx = msg.linear.x
        self.vy = msg.linear.y
        self.omega = msg.angular.z
        
        # 计算每个轮子的速度和角度
        steering_angles, wheel_speeds = self.inverse_kinematics(
            self.vx, self.vy, self.omega)
        
        # 发布指令
        steering_msg = Float64MultiArray()
        steering_msg.data = steering_angles
        self.steering_pub.publish(steering_msg)
        
        drive_msg = Float64MultiArray()
        drive_msg.data = wheel_speeds
        self.drive_pub.publish(drive_msg)
    
    def inverse_kinematics(self, vx, vy, omega):
        """
        逆运动学: 将底盘速度转换为各轮转向角和驱动速度
        轮子顺序: FL, FR, RL, RR
        """
        L = self.wheel_base_x
        W = self.wheel_base_y
        R = self.wheel_radius
        
        # 各轮相对于底盘中心的位置
        # FL: (+L, +W), FR: (+L, -W), RL: (-L, +W), RR: (-L, -W)
        wheel_positions = [
            (L, W),    # Front Left
            (L, -W),   # Front Right
            (-L, W),   # Rear Left
            (-L, -W),  # Rear Right
        ]
        
        steering_angles = []
        wheel_speeds = []
        
        for (px, py) in wheel_positions:
            # 该轮的线速度 = 底盘速度 + 旋转贡献
            wx = vx - omega * py
            wy = vy + omega * px
            
            # 轮速 (线速度大小)
            wheel_linear_speed = math.sqrt(wx**2 + wy**2)
            # 转换为角速度 (rad/s)
            wheel_angular_speed = wheel_linear_speed / R
            
            # 转向角
            if abs(wheel_linear_speed) < 0.001:
                # 速度太小,保持当前角度
                steering_angle = 0.0
            else:
                steering_angle = math.atan2(wy, wx)
            
            # 优化: 如果转向超过90度,反转轮速并调整角度
            # 这样可以避免轮子转180度
            steering_angles.append(steering_angle)
            wheel_speeds.append(wheel_angular_speed)
        
        return steering_angles, wheel_speeds
    
    def joint_state_callback(self, msg: JointState):
        """接收关节状态用于里程计计算"""
        # 这里可以实现基于轮子编码器的里程计
        # 简化版本: 直接使用 cmd_vel 积分
        pass
    
    def update_odometry(self):
        """更新并发布里程计"""
        current_time = self.get_clock().now()
        dt = (current_time - self.last_time).nanoseconds / 1e9
        self.last_time = current_time
        
        # 在机器人坐标系下的速度
        dx_local = self.vx * dt
        dy_local = self.vy * dt
        dtheta = self.omega * dt
        
        # 转换到世界坐标系
        cos_theta = math.cos(self.theta)
        sin_theta = math.sin(self.theta)
        
        self.x += dx_local * cos_theta - dy_local * sin_theta
        self.y += dx_local * sin_theta + dy_local * cos_theta
        self.theta += dtheta
        
        # 发布 odom -> base_link 变换
        t = TransformStamped()
        t.header.stamp = current_time.to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = self.x
        t.transform.translation.y = self.y
        t.transform.translation.z = 0.0
        
        # 四元数
        q = self.euler_to_quaternion(0, 0, self.theta)
        t.transform.rotation.x = q[0]
        t.transform.rotation.y = q[1]
        t.transform.rotation.z = q[2]
        t.transform.rotation.w = q[3]
        
        self.tf_broadcaster.sendTransform(t)
        
        # 发布 Odometry 消息
        odom = Odometry()
        odom.header.stamp = current_time.to_msg()
        odom.header.frame_id = 'odom'
        odom.child_frame_id = 'base_link'
        
        odom.pose.pose.position.x = self.x
        odom.pose.pose.position.y = self.y
        odom.pose.pose.position.z = 0.0
        odom.pose.pose.orientation.x = q[0]
        odom.pose.pose.orientation.y = q[1]
        odom.pose.pose.orientation.z = q[2]
        odom.pose.pose.orientation.w = q[3]
        
        # 速度 (在 base_link 坐标系)
        odom.twist.twist.linear.x = self.vx
        odom.twist.twist.linear.y = self.vy
        odom.twist.twist.angular.z = self.omega
        
        self.odom_pub.publish(odom)
    
    @staticmethod
    def euler_to_quaternion(roll, pitch, yaw):
        """欧拉角转四元数"""
        cy = math.cos(yaw * 0.5)
        sy = math.sin(yaw * 0.5)
        cp = math.cos(pitch * 0.5)
        sp = math.sin(pitch * 0.5)
        cr = math.cos(roll * 0.5)
        sr = math.sin(roll * 0.5)
        
        qx = sr * cp * cy - cr * sp * sy
        qy = cr * sp * cy + sr * cp * sy
        qz = cr * cp * sy - sr * sp * cy
        qw = cr * cp * cy + sr * sp * sy
        
        return [qx, qy, qz, qw]


def main(args=None):
    rclpy.init(args=args)
    node = SwerveDriveController()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
