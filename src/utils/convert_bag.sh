#!/bin/bash
# ROS 1 → ROS 2 Bag 格式转换
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INPUT_BAG="${SCRIPT_DIR}/bags/2020-09-16-quick-shack.bag"
OUTPUT_DIR="${SCRIPT_DIR}/bags/avia_ros2"

echo "转换: ${INPUT_BAG} → ${OUTPUT_DIR}"

[ -d "$OUTPUT_DIR" ] && rm -rf "$OUTPUT_DIR"

rosbags-convert --src "$INPUT_BAG" --dst "$OUTPUT_DIR" --dst-typestore ros2_humble

echo "✓ 转换完成"
ls -la "$OUTPUT_DIR"
