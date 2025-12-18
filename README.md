# RoboMaster Sentry Robot Navigation System

## 工作空间结构

```
robomaster/
└── rm_sentry_ws/
    ├── src/
    │   ├── drivers/
    │   │   ├── Livox-SDK2/          # Livox SDK (已安装到系统)
    │   │   └── livox_ros_driver2/   # Livox ROS 2 驱动
    │   ├── localization/
    │   │   └── FAST_LIO_ROS2/       # FAST-LIO 状态估计
    │   ├── navigation/
    │   │   ├── teb_local_planner/   # TEB 局部规划器 (humble-devel)
    │   │   └── costmap_converter/   # TEB 依赖 (humble)
    │   ├── simulation/              # [待添加] URDF, Gazebo worlds
    │   └── utils/                   # [待添加] Rosbag 工具
    ├── build/
    ├── install/
    └── log/
│   └── utils/                   # [待添加] Rosbag 工具
├── build/
├── install/
└── log/
```

## 系统依赖

- **ROS 2 Humble** (Ubuntu 22.04)
- **Livox-SDK2** (已编译安装到 `/usr/local`)
- **Nav2** (`ros-humble-navigation2`, `ros-humble-nav2-bringup`)

## 使用方法

### 1. Source 工作空间

```bash
source /opt/ros/humble/setup.bash
source ~/robomaster/rm_sentry_ws/install/setup.bash
```

建议添加到 `~/.bashrc`:
```bash
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
echo "source ~/robomaster/rm_sentry_ws/install/setup.bash" >> ~/.bashrc
```

### 2. 重新编译

```bash
cd ~/robomaster/rm_sentry_ws
colcon build --symlink-install --cmake-args -DROS_EDITION=ROS2 -DHUMBLE_ROS=humble
```

### 3. 运行示例

#### FAST-LIO (需要 LiDAR 数据或 Rosbag)
```bash
ros2 launch fast_lio mapping.launch.py
```

#### Livox 驱动 (需要硬件或仿真)
```bash
ros2 launch livox_ros_driver2 msg_MID360_launch.py
```

#### Nav2
```bash
ros2 launch nav2_bringup bringup_launch.py
```

## 下一步开发

1. 添加 URDF 机器人模型到 `src/simulation/`
2. 配置 Gazebo 仿真环境
3. 准备 Rosbag 测试数据
4. 集成 Nav2 参数配置

## 注意事项

- Conda 自动激活已禁用，避免与 ROS 2 冲突
- 编译 `livox_ros_driver2` 时需要 cmake 参数 `-DROS_EDITION=ROS2 -DHUMBLE_ROS=humble`
