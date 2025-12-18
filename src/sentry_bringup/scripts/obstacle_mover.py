#!/usr/bin/env python3
"""
移动障碍物控制器
让红色圆柱体在地图中间区域 (y=0, x=-4 到 x=4) 来回移动
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import math


class ObstacleMover(Node):
    def __init__(self):
        super().__init__('obstacle_mover')
        
        # 发布到移动障碍物的 cmd_vel
        self.pub = self.create_publisher(Twist, '/obstacle/cmd_vel', 10)
        
        # 运动参数
        self.speed = 0.8  # m/s
        self.x_min = -4.0
        self.x_max = 4.0
        self.direction = 1  # 1: 向右, -1: 向左
        
        # 当前位置估计 (简单积分)
        self.x_pos = 0.0
        
        # 定时器 10Hz
        self.timer = self.create_timer(0.1, self.timer_callback)
        
        self.get_logger().info('移动障碍物控制器已启动')
        self.get_logger().info(f'运动范围: x=[{self.x_min}, {self.x_max}], 速度: {self.speed} m/s')

    def timer_callback(self):
        # 更新位置估计
        self.x_pos += self.direction * self.speed * 0.1
        
        # 检查边界，反向
        if self.x_pos >= self.x_max:
            self.direction = -1
            self.x_pos = self.x_max
        elif self.x_pos <= self.x_min:
            self.direction = 1
            self.x_pos = self.x_min
        
        # 发送速度命令
        msg = Twist()
        msg.linear.x = self.direction * self.speed
        msg.linear.y = 0.0
        msg.angular.z = 0.0
        self.pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = ObstacleMover()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # 停止障碍物
        stop_msg = Twist()
        node.pub.publish(stop_msg)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
