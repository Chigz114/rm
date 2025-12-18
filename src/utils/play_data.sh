#!/bin/bash
# ============================================================
# RoboMaster Sentry - Rosbag 数据回放脚本
# ============================================================
# 用途: 播放 Livox ROS 2 数据包
# 用法: ./play_data.sh [avia|hku] [播放速率]
# ============================================================

set -e

# Source ROS 2 环境
source /opt/ros/humble/setup.bash
if [ -f ~/rm_sentry_ws/install/setup.bash ]; then
    source ~/rm_sentry_ws/install/setup.bash
fi

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 数据集选择 (默认 hku)
DATASET="${1:-hku}"
case "$DATASET" in
    avia)
        BAG_DIR="${SCRIPT_DIR}/bags/avia_ros2"
        ;;
    hku)
        BAG_DIR="${SCRIPT_DIR}/bags/hku_campus_ros2"
        ;;
    *)
        echo -e "${RED}未知数据集: $DATASET${NC}"
        echo "用法: ./play_data.sh [avia|hku] [速率]"
        exit 1
        ;;
esac

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  RoboMaster Sentry - 数据回放工具${NC}"
echo -e "${GREEN}========================================${NC}"

# 检查 ROS 2 bag 目录是否存在
if [ ! -d "$BAG_DIR" ]; then
    echo -e "${RED}错误: ROS 2 数据包不存在: ${BAG_DIR}${NC}"
    echo -e "${YELLOW}请先运行 convert_bag.sh 转换数据格式${NC}"
    echo ""
    echo "  ./src/utils/convert_bag.sh"
    exit 1
fi

echo -e "${GREEN}✓ 找到数据包: ${BAG_DIR}${NC}"
echo ""

# 显示 bag 信息
echo -e "${YELLOW}数据包信息:${NC}"
ros2 bag info "$BAG_DIR" 2>/dev/null | head -20
echo ""

# 播放参数
RATE="${2:-1.0}"  # 第二个参数为播放速率，默认 1.0

echo -e "${GREEN}开始播放...${NC}"
echo -e "${YELLOW}话题: /livox/lidar, /livox/imu, /camera/image_color/compressed${NC}"
echo -e "${YELLOW}播放速率: ${RATE}x${NC}"
echo -e "${YELLOW}提示: 按 Ctrl+C 停止播放${NC}"
echo ""

# 播放命令 (关键: --clock 用于同步仿真时间)
ros2 bag play "$BAG_DIR" \
    --clock \
    --rate "$RATE" \
    --topics /livox/lidar /livox/imu /camera/image_color/compressed
