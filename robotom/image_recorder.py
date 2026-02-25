import datetime
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import CompressedImage


class ImageRecorder(Node):
    """Node that saves JPEG images at a fixed interval."""

    def __init__(self) -> None:
        super().__init__("image_recorder")
        output_directory_param = self.declare_parameter(
            "output_directory", str(Path.home() / "mipi_dual_images")
        )
        save_interval_param = self.declare_parameter("save_interval", 3.0)
        self.output_directory = Path(
            output_directory_param.get_parameter_value().string_value
        ).expanduser()
        self.output_directory.mkdir(parents=True, exist_ok=True)
        self.save_interval = float(save_interval_param.value)
        self._last_saved_monotonic = 0.0
        self.create_subscription(
            CompressedImage,
            "/image_combine_jpeg",
            self.image_callback,
            10,
        )

    def image_callback(self, msg: CompressedImage) -> None:
        now = time.monotonic()
        if now - self._last_saved_monotonic < self.save_interval:
            return
        self._last_saved_monotonic = now
        timestamp = datetime.datetime.now().strftime("%d-%H-%M-%S-%f")[:-3]
        file_path = self.output_directory / f"{timestamp}.jpg"
        try:
            file_path.write_bytes(bytes(msg.data))
        except OSError as error:
            self.get_logger().error(f"Failed to write image: {error}")


def main() -> None:
    """Entry point for the image recorder node."""
    rclpy.init()
    node = ImageRecorder()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

