"""Kinova demo: MoveIt + RViz on a simulated or real arm.

Simulation (no arm attached):
    ros2 launch kinova_demo demo.launch.py sim:=true

Real arm:
    ros2 launch kinova_demo demo.launch.py robot_ip:=192.168.1.10

Arm model is chosen with robot:=gen3_7dof|gen3_6dof|gen3_lite (default from
the ROBOT environment variable set in .env).
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.substitutions import FindPackageShare

MOVEIT_CONFIGS = {
    "gen3_7dof": "kinova_gen3_7dof_robotiq_2f_85_moveit_config",
    "gen3_6dof": "kinova_gen3_6dof_robotiq_2f_85_moveit_config",
    "gen3_lite": "kinova_gen3_lite_moveit_config",
}


def _include_moveit(context):
    robot = LaunchConfiguration("robot").perform(context)
    if robot not in MOVEIT_CONFIGS:
        raise RuntimeError(
            f"Unknown robot '{robot}'. Choose one of: {', '.join(MOVEIT_CONFIGS)}"
        )
    sim = LaunchConfiguration("sim").perform(context).lower() in ("true", "1", "yes")

    moveit_launch = os.path.join(
        FindPackageShare(MOVEIT_CONFIGS[robot]).perform(context), "launch", "robot.launch.py"
    )
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(moveit_launch),
            launch_arguments={
                "robot_ip": LaunchConfiguration("robot_ip"),
                "use_fake_hardware": "true" if sim else "false",
                "launch_rviz": LaunchConfiguration("launch_rviz"),
            }.items(),
        )
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "robot",
                default_value=os.environ.get("ROBOT", "gen3_7dof"),
                description="Arm model: " + " | ".join(MOVEIT_CONFIGS),
            ),
            DeclareLaunchArgument(
                "sim",
                default_value="false",
                description="Use fake hardware instead of a real arm.",
            ),
            DeclareLaunchArgument(
                "robot_ip",
                default_value=os.environ.get("ROBOT_IP", "192.168.1.10"),
                description="IP address of the arm (ignored when sim:=true).",
            ),
            DeclareLaunchArgument("launch_rviz", default_value="true", description="Open RViz."),
            OpaqueFunction(function=_include_moveit),
        ]
    )
