#!/usr/bin/env python3
"""Small RGB-D streams for viewing in Lichtblick. Runs ON THE ROBOT (raw images do not fit the Wi-Fi).

In:  the HP60C's rgb0/image (bgr8) and depth0/image_raw (16UC1, mm), registered, 640x480
Out: /demo/rgb/compressed   JPEG, RGB_HZ
     /demo/depth/compressed depth as a colour JPEG, RGB_HZ: red = near, blue = far (DEPTH_MAX_M),
                            black = no reading
     /demo/rgbd_cloud       colour points, CLOUD_HZ: every STEPth pixel, out to MAX_M. Field "near" = DEPTH_MAX_M - distance:
                            colour map Turbo, 0 to 4, gives the depth picture's colours
Viewing only: SLAM and Nav2 do not use these topics.
"""
import time
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import CameraInfo, CompressedImage, Image, PointCloud2, PointField

CAM = '/ascamera_hp60c/camera_publisher'
RGB_HZ, CLOUD_HZ, STEP, MIN_M, MAX_M, JPEG_Q = 8.0, 3.0, 4, 0.25, 2.5, 70
DEPTH_MAX_M = 4.0


class DemoRgbd(Node):
    def __init__(self):
        super().__init__('demo_rgbd')
        self.K = self.rgb = None
        self.t_rgb = self.t_cloud = self.t_depth = 0.0
        self.pub_rgb = self.create_publisher(CompressedImage, '/demo/rgb/compressed', 1)
        self.pub_depth = self.create_publisher(CompressedImage, '/demo/depth/compressed', 1)
        self.pub_cloud = self.create_publisher(PointCloud2, '/demo/rgbd_cloud', 1)
        q = qos_profile_sensor_data
        self.create_subscription(CameraInfo, CAM + '/depth0/camera_info', self.on_info, q)
        # raw=True: frames that will be skipped are never decoded
        self.create_subscription(Image, CAM + '/rgb0/image', self.on_rgb, q, raw=True)
        self.create_subscription(Image, CAM + '/depth0/image_raw', self.on_depth, q, raw=True)

    def on_info(self, m):
        self.K = m.k

    @staticmethod
    def rgb_array(m):
        return np.frombuffer(m.data, np.uint8).reshape(m.height, m.step)[:, :m.width * 3].reshape(m.height, m.width, 3)

    @staticmethod
    def depth_m(m):
        return np.frombuffer(m.data, np.uint16).reshape(m.height, m.step // 2)[:, :m.width].astype(np.float32) / 1000

    @staticmethod
    def send_jpeg(pub, header, img):
        ok, jpg = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, JPEG_Q])
        if ok:
            out = CompressedImage(header=header, format='jpeg')
            out.data = jpg.tobytes()
            pub.publish(out)

    def on_rgb(self, raw):
        self.rgb = raw
        now = time.monotonic()
        if now - self.t_rgb < 1 / RGB_HZ or not self.pub_rgb.get_subscription_count():
            return
        self.t_rgb = now
        m = deserialize_message(raw, Image)
        self.send_jpeg(self.pub_rgb, m.header, self.rgb_array(m))

    def depth_picture(self, raw):
        now = time.monotonic()
        if now - self.t_depth < 1 / RGB_HZ or not self.pub_depth.get_subscription_count():
            return
        self.t_depth = now
        m = deserialize_message(raw, Image)
        z = self.depth_m(m)
        near = 255 * (1 - np.clip(z / DEPTH_MAX_M, 0, 1))
        img = cv2.applyColorMap(near.astype(np.uint8), cv2.COLORMAP_TURBO)
        img[z <= 0] = 0
        self.send_jpeg(self.pub_depth, m.header, img)

    def on_depth(self, raw):
        self.depth_picture(raw)
        now = time.monotonic()
        if (now - self.t_cloud < 1 / CLOUD_HZ or self.K is None or self.rgb is None
                or not self.pub_cloud.get_subscription_count()):
            return
        self.t_cloud = now
        m = deserialize_message(raw, Image)
        z = self.depth_m(m)
        bgr = self.rgb_array(deserialize_message(self.rgb, Image))
        if bgr.shape[:2] != z.shape:
            return
        # drop "flying" pixels: depth jumping more than 4% between neighbours (object edges)
        ok = (z > MIN_M) & (z < MAX_M)
        ok[:, 1:] &= np.abs(z[:, 1:] - z[:, :-1]) < 0.04 * z[:, 1:]
        ok[1:, :] &= np.abs(z[1:, :] - z[:-1, :]) < 0.04 * z[1:, :]
        v, u = np.nonzero(ok[::STEP, ::STEP])
        v, u = v * STEP, u * STEP
        d = z[v, u]
        c = bgr[v, u].astype(np.uint32)
        pts = np.empty(len(d), dtype=[('x', '<f4'), ('y', '<f4'), ('z', '<f4'), ('rgb', '<u4'), ('near', '<f4')])
        pts['x'], pts['y'], pts['z'] = (u - self.K[2]) * d / self.K[0], (v - self.K[5]) * d / self.K[4], d
        pts['rgb'] = (c[:, 2] << 16) | (c[:, 1] << 8) | c[:, 0]
        pts['near'] = DEPTH_MAX_M - d
        out = PointCloud2(header=m.header, height=1, width=len(d), point_step=20, row_step=20 * len(d), is_dense=True)
        out.fields = [PointField(name=n, offset=4 * i, count=1, datatype=PointField.FLOAT32)
                      for i, n in enumerate(('x', 'y', 'z', 'rgb', 'near'))]
        out.data = pts.tobytes()
        self.pub_cloud.publish(out)


rclpy.init()
node = DemoRgbd()
try:
    rclpy.spin(node)
except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
    pass
