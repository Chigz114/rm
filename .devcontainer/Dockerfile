FROM ros:humble-desktop-full

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        git \
        python3-pip \
        python3-colcon-common-extensions \
        ros-humble-rosidl-default-generators \
        ros-humble-rosidl-default-runtime \
        ros-humble-rclcpp \
        ros-humble-rclcpp-components \
        ros-humble-rclcpp-action \
        ros-humble-rclcpp-lifecycle \
        ros-humble-rclpy \
        ros-humble-std-msgs \
        ros-humble-sensor-msgs \
        ros-humble-geometry-msgs \
        ros-humble-nav-msgs \
        ros-humble-common-interfaces \
        ros-humble-visualization-msgs \
        ros-humble-tf2 \
        ros-humble-tf2-ros \
        ros-humble-tf2-eigen \
        ros-humble-pluginlib \
        ros-humble-class-loader \
        ros-humble-pcl-conversions \
        ros-humble-pcl-ros \
        ros-humble-cv-bridge \
        ros-humble-nav2-bringup \
        ros-humble-nav2-costmap-2d \
        ros-humble-nav2-msgs \
        ros-humble-nav2-util \
        ros-humble-nav2-core \
        ros-humble-dwb-critics \
        ros-humble-rosbag2 \
        ros-humble-robot-state-publisher \
        ros-humble-xacro \
        ros-humble-ros2-control \
        ros-humble-gazebo-ros2-control \
        ros-humble-controller-manager \
        ros-humble-joint-state-broadcaster \
        ros-humble-position-controllers \
        ros-humble-velocity-controllers \
        ros-humble-rcl-interfaces \
        libpcl-all-dev \
        libg2o-dev \
        libapr1-dev \
        libaprutil1-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir \
        numpy \
        scipy \
        matplotlib \
        pandas
