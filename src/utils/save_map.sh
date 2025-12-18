#!/bin/bash
# 保存 SLAM Toolbox 构建的地图
# 用法: ./save_map.sh [地图名称]

MAP_NAME=${1:-rm_map}
MAP_DIR="$(dirname "$0")/../navigation/sentry_nav/maps"

echo "=== 保存地图到 ${MAP_DIR}/${MAP_NAME} ==="

# 确保目录存在
mkdir -p "${MAP_DIR}"

# 保存地图
ros2 run nav2_map_server map_saver_cli -f "${MAP_DIR}/${MAP_NAME}" --ros-args -p use_sim_time:=true

echo "=== 地图保存完成 ==="
echo "生成文件:"
echo "  - ${MAP_DIR}/${MAP_NAME}.pgm (图像)"
echo "  - ${MAP_DIR}/${MAP_NAME}.yaml (配置)"
