# Copyright (c) 2024 PickNik, Inc.
# Modifications copyright (c) 2026 Ruhan Shafi
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Kinova Gen3 lite + 2F gripper with MoveIt, simulated or real.

Adapted from kinova_gen3_lite_moveit_config/launch/robot.launch.py
(ros2_kortex, jazzy branch). The one functional change: the robot model is
built directly from kortex_description instead of the MoveIt config's
config/gen3_lite_gen3_lite_2f.urdf.xacro. That file appends an extra
always-mock "FakeSystem" ros2_control block on top of the real hardware
block, so every arm joint was declared by two hardware components. It only
worked because the mock block loads last and fails; on the real arm we do not
want to depend on that ordering.

It also loads kinova_demo/config/gen3_lite.srdf, which adds named poses
(home, retract, vertical, opened, closed) for RViz's Goal State dropdown.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction, RegisterEventHandler
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder

MOVEIT_PKG = 'kinova_gen3_lite_moveit_config'


def launch_setup(context, *args, **kwargs):
    use_fake_hardware = LaunchConfiguration('use_fake_hardware')
    launch_rviz = LaunchConfiguration('launch_rviz')
    use_sim_time = LaunchConfiguration('use_sim_time')

    xacro_args = {
        'robot_ip': LaunchConfiguration('robot_ip').perform(context),
        'use_fake_hardware': use_fake_hardware.perform(context),
        'gripper': 'gen3_lite_2f',
        'gripper_joint_name': 'right_finger_bottom_joint',
        'dof': '6',
        'gripper_max_velocity': LaunchConfiguration('gripper_max_velocity').perform(context),
        'gripper_max_force': LaunchConfiguration('gripper_max_force').perform(context),
        'use_internal_bus_gripper_comm': LaunchConfiguration(
            'use_internal_bus_gripper_comm'
        ).perform(context),
        'use_external_cable': LaunchConfiguration('use_external_cable').perform(context),
    }

    robot_xacro = os.path.join(
        get_package_share_directory('kortex_description'),
        'robots',
        'gen3_lite_gen3_lite_2f.xacro',
    )
    moveit_config = (
        MoveItConfigsBuilder('gen3_lite_gen3_lite_2f', package_name=MOVEIT_PKG)
        .robot_description(file_path=robot_xacro, mappings=xacro_args)
        # Our copy of the SRDF, which adds named poses (home, retract, ...)
        .robot_description_semantic(
            file_path=os.path.join(
                get_package_share_directory('kinova_demo'), 'config', 'gen3_lite.srdf'
            )
        )
        .trajectory_execution(file_path='config/moveit_controllers.yaml')
        .planning_scene_monitor(
            publish_robot_description=True, publish_robot_description_semantic=True
        )
        .planning_pipelines(pipelines=['ompl'])
        .to_moveit_configs()
    )
    moveit_config.moveit_cpp.update({'use_sim_time': use_sim_time.perform(context) == 'true'})

    move_group_node = Node(
        package='moveit_ros_move_group',
        executable='move_group',
        output='screen',
        parameters=[moveit_config.to_dict()],
    )

    # The URDF already contains the fixed world -> base_link joint, so
    # robot_state_publisher covers that transform (no static_transform_publisher).
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='both',
        parameters=[moveit_config.robot_description],
    )

    ros2_controllers_path = os.path.join(
        get_package_share_directory(MOVEIT_PKG), 'config', 'ros2_controllers.yaml'
    )
    ros2_control_node = Node(
        package='controller_manager',
        executable='ros2_control_node',
        parameters=[ros2_controllers_path],
        remappings=[('/controller_manager/robot_description', '/robot_description')],
        output='both',
    )

    def spawner(*args, **kw):
        return Node(
            package='controller_manager',
            executable='spawner',
            arguments=[*args, '-c', '/controller_manager'],
            **kw,
        )

    joint_state_broadcaster_spawner = spawner('joint_state_broadcaster')

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2_moveit',
        output='log',
        arguments=[
            '-d',
            os.path.join(get_package_share_directory(MOVEIT_PKG), 'config', 'moveit.rviz'),
        ],
        parameters=[
            moveit_config.robot_description,
            moveit_config.robot_description_semantic,
            moveit_config.robot_description_kinematics,
            moveit_config.planning_pipelines,
            moveit_config.joint_limits,
        ],
    )

    return [
        ros2_control_node,
        robot_state_publisher,
        joint_state_broadcaster_spawner,
        # Start RViz once joint states are flowing
        RegisterEventHandler(
            OnProcessExit(target_action=joint_state_broadcaster_spawner, on_exit=[rviz_node]),
            condition=IfCondition(launch_rviz),
        ),
        spawner('joint_trajectory_controller'),
        spawner('twist_controller', '--inactive'),
        spawner('gen3_lite_2f_gripper_controller'),
        # Clears arm faults; only exists on real hardware
        spawner('fault_controller', condition=UnlessCondition(use_fake_hardware)),
        move_group_node,
    ]


def generate_launch_description():
    args = [
        DeclareLaunchArgument('robot_ip', description='IP address of the arm.'),
        DeclareLaunchArgument(
            'use_fake_hardware',
            default_value='false',
            description='Mock hardware that mirrors commands to states.',
        ),
        DeclareLaunchArgument('gripper_max_velocity', default_value='100.0'),
        DeclareLaunchArgument('gripper_max_force', default_value='100.0'),
        DeclareLaunchArgument(
            'use_internal_bus_gripper_comm',
            default_value='true',
            description="Talk to the gripper through the arm's internal bus.",
        ),
        DeclareLaunchArgument('use_external_cable', default_value='false'),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('launch_rviz', default_value='true', description='Open RViz.'),
    ]
    return LaunchDescription(args + [OpaqueFunction(function=launch_setup)])
