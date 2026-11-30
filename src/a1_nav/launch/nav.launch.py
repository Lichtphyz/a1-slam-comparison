"""Nav2 for the A1: pick a planner/controller stack, an obstacle-sensor set, and a localization source.

    ros2 launch a1_nav nav.launch.py stack:=hybrid sensors:=lidar localization:=amcl map:=/path/map.yaml

Arguments (see docs/navigation.md):
  stack         baseline | hybrid | mppi      -> config/stack_<stack>.yaml
  sensors       lidar | depth | both          -> config/sensors_<sensors>.yaml
  localization  amcl     map_server + AMCL on map:= (bring-up scaffolding)
                external a SLAM node in localization mode already publishes /map and
                         map->odom (slam_toolbox or RTAB-Map); nothing is started here
  map           map YAML (required for localization:=amcl)
  initial_pose  "x,y,yaw" in the map frame, for AMCL; empty = set it in RViz instead
  extra_params  comma-separated overlay YAMLs loaded last (names are looked up in
                config/, e.g. mppi_lite.yaml,mppi_visualize.yaml); empty = none

Parameters load in order nav2_common.yaml -> stack -> sensors -> extra_params; later
files override.
Nav2 publishes /cmd_vel_auto (velocity smoother + behaviours). twist_mux (started by
Robot Bringup, robot/config/twist_mux.yaml) forwards it to /cmd_vel unless the joystick
(/cmd_vel_joy, R2 toggle on) is active. Without twist_mux nothing reaches the driver.
In simulation, sim.launch.py's fake A1 listens on /cmd_vel_auto directly.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

STACKS = ('baseline', 'hybrid', 'mppi')
SENSORS = ('lidar', 'depth', 'both')
LOCALIZATION = ('amcl', 'external')

NAV_NODES = ['controller_server', 'smoother_server', 'planner_server', 'behavior_server',
             'bt_navigator', 'waypoint_follower', 'velocity_smoother']


def _as_bool(text):
    return text.strip().lower() in ('1', 'true', 'yes')


# Saved maps store unknown cells as grey 205, i.e. occupancy p = (255 - 205) / 255 = 0.196.
# Our SLAM maps' YAMLs say free_thresh: 0.25, and map_server (trinary) calls a cell
# free when p < free_thresh, so every unknown cell loads as FREE and the planner can
# route through unexplored space. Load a copy with free_thresh just below 0.196
# instead; the original files are left untouched.
UNKNOWN_P = (255 - 205) / 255
SAFE_FREE_THRESH = 0.19


def _unknown_safe_map(map_yaml):
    import tempfile

    import yaml
    map_yaml = os.path.abspath(map_yaml)
    with open(map_yaml) as f:
        meta = yaml.safe_load(f)
    if meta.get('free_thresh', 0.0) <= UNKNOWN_P or meta.get('mode', 'trinary') != 'trinary':
        return map_yaml
    print(f'[a1_nav] {map_yaml}: free_thresh {meta["free_thresh"]} would load unknown (205) '
          f'cells as free; using free_thresh {SAFE_FREE_THRESH} in a temporary copy')
    meta['free_thresh'] = SAFE_FREE_THRESH
    image = meta['image']
    meta['image'] = image if os.path.isabs(image) else os.path.join(os.path.dirname(map_yaml), image)
    fd, path = tempfile.mkstemp(prefix='a1_nav_map_', suffix='.yaml')
    with os.fdopen(fd, 'w') as f:
        yaml.safe_dump(meta, f)
    return path


def _setup(context):
    share = get_package_share_directory('a1_nav')
    arg = lambda name: LaunchConfiguration(name).perform(context).strip()  # noqa: E731

    stack, sensors, localization = arg('stack'), arg('sensors'), arg('localization')
    for name, value, allowed in (('stack', stack, STACKS), ('sensors', sensors, SENSORS),
                                 ('localization', localization, LOCALIZATION)):
        if value not in allowed:
            raise RuntimeError(f'{name}:={value!r}; expected one of {allowed}')

    extra = []
    for name in filter(None, (n.strip() for n in arg('extra_params').split(','))):
        path = name if os.path.isabs(name) else os.path.join(share, 'config', name)
        if not os.path.isfile(path):
            raise RuntimeError(f'extra_params: {path} not found')
        extra.append(path)
        print(f'[a1_nav] overlay parameters: {path}')

    use_sim_time = _as_bool(arg('use_sim_time'))
    autostart = _as_bool(arg('autostart'))
    log_level = arg('log_level')

    params = [
        os.path.join(share, 'config', 'nav2_common.yaml'),
        os.path.join(share, 'config', f'stack_{stack}.yaml'),
        os.path.join(share, 'config', f'sensors_{sensors}.yaml'),
        *extra,
        {
            'use_sim_time': use_sim_time,
            'default_nav_to_pose_bt_xml':
                os.path.join(share, 'behavior_trees', 'navigate_to_pose_car.xml'),
            'default_nav_through_poses_bt_xml':
                os.path.join(share, 'behavior_trees', 'navigate_through_poses_car.xml'),
        },
    ]
    common = dict(output='screen', parameters=params,
                  arguments=['--ros-args', '--log-level', log_level])

    actions = [
        Node(package='nav2_controller', executable='controller_server',
             remappings=[('cmd_vel', 'cmd_vel_nav')], **common),
        Node(package='nav2_smoother', executable='smoother_server', name='smoother_server',
             **common),
        Node(package='nav2_planner', executable='planner_server', name='planner_server',
             **common),
        Node(package='nav2_behaviors', executable='behavior_server', name='behavior_server',
             remappings=[('cmd_vel', 'cmd_vel_auto')], **common),
        Node(package='nav2_bt_navigator', executable='bt_navigator', name='bt_navigator',
             **common),
        Node(package='nav2_waypoint_follower', executable='waypoint_follower',
             name='waypoint_follower', **common),
        Node(package='nav2_velocity_smoother', executable='velocity_smoother',
             name='velocity_smoother',
             remappings=[('cmd_vel', 'cmd_vel_nav'), ('cmd_vel_smoothed', 'cmd_vel_auto')],
             **common),
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             name='lifecycle_manager_navigation', output='screen',
             parameters=[{'use_sim_time': use_sim_time, 'autostart': autostart,
                          'node_names': NAV_NODES}]),
    ]

    if localization == 'amcl':
        map_yaml = arg('map')
        if not map_yaml:
            raise RuntimeError('localization:=amcl needs map:=/path/to/map.yaml')
        amcl_params = list(params) + [{'yaml_filename': _unknown_safe_map(map_yaml)}]
        pose = arg('initial_pose')
        if pose:
            x, y, yaw = (float(v) for v in pose.split(','))
            amcl_params.append({'set_initial_pose': True, 'initial_pose.x': x,
                                'initial_pose.y': y, 'initial_pose.z': 0.0,
                                'initial_pose.yaw': yaw})
        loc_common = dict(output='screen', parameters=amcl_params,
                          arguments=['--ros-args', '--log-level', log_level])
        actions += [
            Node(package='nav2_map_server', executable='map_server', name='map_server',
                 **loc_common),
            Node(package='nav2_amcl', executable='amcl', name='amcl', **loc_common),
            Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
                 name='lifecycle_manager_localization', output='screen',
                 parameters=[{'use_sim_time': use_sim_time, 'autostart': autostart,
                              'node_names': ['map_server', 'amcl']}]),
        ]

    if sensors in ('depth', 'both'):
        # Depth image -> decimated, voxelised cloud for the costmap depth_layer.
        actions.append(Node(
            package='rtabmap_util', executable='point_cloud_xyz', name='depth_cloud',
            output='screen',
            parameters=[{'use_sim_time': use_sim_time, 'decimation': 4,
                         'voxel_size': 0.02, 'min_depth': 0.15, 'max_depth': 2.5,
                         'approx_sync': False}],
            remappings=[('depth/image', arg('depth_topic')),
                        ('depth/camera_info', arg('depth_info_topic')),
                        ('cloud', '/a1_nav/depth_cloud')]))

    return actions


def generate_launch_description():
    cam = '/ascamera_hp60c/camera_publisher/depth0'
    args = [
        DeclareLaunchArgument('stack', default_value='hybrid', description=' | '.join(STACKS)),
        DeclareLaunchArgument('sensors', default_value='lidar', description=' | '.join(SENSORS)),
        DeclareLaunchArgument('localization', default_value='amcl',
                              description=' | '.join(LOCALIZATION)),
        DeclareLaunchArgument('map', default_value='', description='Map YAML (amcl only)'),
        DeclareLaunchArgument('initial_pose', default_value='',
                              description='"x,y,yaw" for AMCL; empty = set in RViz'),
        DeclareLaunchArgument('extra_params', default_value='',
                              description='Comma-separated overlay YAMLs (config/ names or paths)'),
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('autostart', default_value='true'),
        DeclareLaunchArgument('log_level', default_value='info'),
        DeclareLaunchArgument('depth_topic', default_value=f'{cam}/image_raw'),
        DeclareLaunchArgument('depth_info_topic', default_value=f'{cam}/camera_info'),
    ]
    return LaunchDescription(args + [
        SetEnvironmentVariable('RCUTILS_LOGGING_BUFFERED_STREAM', '1'),
        OpaqueFunction(function=_setup),
    ])
