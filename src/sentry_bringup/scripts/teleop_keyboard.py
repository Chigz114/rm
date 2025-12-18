#!/usr/bin/env python3
"""
简单键盘遥控节点
WASD 控制平移，QE 控制旋转
"""

import sys
import termios
import tty
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist

# 按键说明
HELP_MSG = """
========================================
     Sentry 键盘遥控
========================================
    W: 前进    S: 后退
    A: 左移    D: 右移
    Q: 左转    E: 右转
    
    空格: 急停
    
    1/2: 减速/加速 (线速度)
    3/4: 减速/加速 (角速度)
    
    Ctrl+C: 退出
========================================
"""

# 按键映射: (vx, vy, omega)
KEY_BINDINGS = {
    'w': (1.0, 0.0, 0.0),   # 前进
    's': (-1.0, 0.0, 0.0),  # 后退
    'a': (0.0, 1.0, 0.0),   # 左移
    'd': (0.0, -1.0, 0.0),  # 右移
    'q': (0.0, 0.0, 1.0),   # 左转
    'e': (0.0, 0.0, -1.0),  # 右转
    ' ': (0.0, 0.0, 0.0),   # 急停
}


def get_key(settings):
    """获取单个按键"""
    tty.setraw(sys.stdin.fileno())
    key = sys.stdin.read(1)
    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
    return key


class TeleopKeyboard(Node):
    def __init__(self):
        super().__init__('teleop_keyboard')
        
        # 发布器
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        
        # 速度参数
        self.linear_speed = 0.5   # m/s
        self.angular_speed = 1.0  # rad/s
        
        self.get_logger().info('键盘遥控节点已启动')
        self.get_logger().info(f'线速度: {self.linear_speed} m/s, 角速度: {self.angular_speed} rad/s')
    
    def run(self):
        """主循环"""
        settings = termios.tcgetattr(sys.stdin)
        
        print(HELP_MSG)
        print(f"当前速度 - 线速度: {self.linear_speed:.2f} m/s, 角速度: {self.angular_speed:.2f} rad/s")
        
        try:
            while True:
                key = get_key(settings)
                
                # Ctrl+C 退出
                if key == '\x03':
                    break
                
                # 速度调节
                if key == '1':
                    self.linear_speed = max(0.1, self.linear_speed - 0.1)
                    print(f"\r线速度: {self.linear_speed:.2f} m/s     ", end='')
                    continue
                elif key == '2':
                    self.linear_speed = min(2.0, self.linear_speed + 0.1)
                    print(f"\r线速度: {self.linear_speed:.2f} m/s     ", end='')
                    continue
                elif key == '3':
                    self.angular_speed = max(0.2, self.angular_speed - 0.2)
                    print(f"\r角速度: {self.angular_speed:.2f} rad/s  ", end='')
                    continue
                elif key == '4':
                    self.angular_speed = min(3.0, self.angular_speed + 0.2)
                    print(f"\r角速度: {self.angular_speed:.2f} rad/s  ", end='')
                    continue
                
                # 移动控制
                if key.lower() in KEY_BINDINGS:
                    vx, vy, omega = KEY_BINDINGS[key.lower()]
                    
                    twist = Twist()
                    twist.linear.x = vx * self.linear_speed
                    twist.linear.y = vy * self.linear_speed
                    twist.angular.z = omega * self.angular_speed
                    
                    self.pub.publish(twist)
                    
                    # 显示状态
                    if key == ' ':
                        print("\r[急停]                    ", end='')
                    else:
                        print(f"\r发送: vx={twist.linear.x:.2f}, vy={twist.linear.y:.2f}, ω={twist.angular.z:.2f}    ", end='')
                else:
                    # 未知按键，发送停止
                    twist = Twist()
                    self.pub.publish(twist)
                    
        except Exception as e:
            print(f"\n错误: {e}")
        finally:
            # 退出前发送停止命令
            twist = Twist()
            self.pub.publish(twist)
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
            print("\n已退出键盘遥控")


def main(args=None):
    rclpy.init(args=args)
    node = TeleopKeyboard()
    
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
