import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import serial
import struct
import sys

class SerialController(Node):
    def __init__(self):
        super().__init__('serial_controller')
        self.subscription = self.create_subscription(
            Twist,
            'cmd_vel',
            self.cmd_vel_callback,
            10
        )
        
        # Configuration parameters
        self.declare_parameter('serial_port', '/dev/ttyUSB0')
        self.declare_parameter('baud_rate', 9600)
        self.declare_parameter('max_linear', 1.0)
        self.declare_parameter('max_angular', 1.0)
        
        self.serial_port = self.get_parameter('serial_port').value
        self.baud_rate = self.get_parameter('baud_rate').value
        self.max_linear = self.get_parameter('max_linear').value
        self.max_angular = self.get_parameter('max_angular').value
        
        self.ser = None
        try:
            self.ser = serial.Serial(self.serial_port, self.baud_rate, timeout=0.1)
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            self.get_logger().info(f"Connected to {self.serial_port} at {self.baud_rate} baud")
        except Exception as e:
            self.get_logger().error(f"Failed to open serial port {self.serial_port}: {e}")
            
        self.get_logger().info('Serial Controller Node started')

    def cmd_vel_callback(self, msg):
        """
        Callback for cmd_vel topic.
        Encodes data and sends to serial port.
        Protocol: [0xA5, int(v*100), int(w*100), 0x5A]
        """
        if self.ser is None or not self.ser.is_open:
            self.get_logger().error("Serial port not open, cannot send command.")
            return

        # Limit velocities
        linear_m_s = max(-self.max_linear, min(self.max_linear, msg.linear.x))
        angular_rad_s = max(-self.max_angular, min(self.max_angular, msg.angular.z))

        # Convert to integers for protocol (signed char)
        v_int = int(linear_m_s * 100)
        w_int = int(angular_rad_s * 100)

        # Pack data: 0xA5 (Uchar), v (Signed char), w (Signed char), 0x5A (Uchar)
        try:
            packet = struct.pack('BbbB', 0xA5, v_int, w_int, 0x5A)
            self.ser.write(packet)
            
            # Use ROS 2 logger for logging instead of direct sys.stdout
            self.get_logger().debug(f"[Serial] V={linear_m_s:.2f} m/s, W={angular_rad_s:.2f} rad/s | Hex: {packet.hex()}")
            
            # If we want to read feedback (like the original receive_and_print)
            self.receive_and_print()
            
        except Exception as e:
            self.get_logger().error(f"Serial write error: {e}")

    def receive_and_print(self):
        """Read and print feedback from the serial port (if any)"""
        if self.ser.in_waiting > 0:
            try:
                data = self.ser.read(self.ser.in_waiting)
                self.get_logger().info(f"[Recv] {data.hex(' ')}")
            except Exception as e:
                self.get_logger().error(f"Serial read error: {e}")

    def destroy_node(self):
        """Cleanup on shutdown"""
        if self.ser and self.ser.is_open:
            # Send stop command before closing
            stop_packet = struct.pack('BbbB', 0xA5, 0, 0, 0x5A)
            self.ser.write(stop_packet)
            self.ser.close()
            self.get_logger().info("Serial port closed.")
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = SerialController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
