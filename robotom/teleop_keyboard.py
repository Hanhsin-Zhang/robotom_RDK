import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import sys
import os
import termios
import tty
import select

class TeleopKeyboard(Node):
    def __init__(self):
        super().__init__('teleop_keyboard')
        self.publisher_ = self.create_publisher(Twist, 'cmd_vel', 10)
        
        # Parameters for steps and limits
        self.declare_parameter('linear_step', 0.1)
        self.declare_parameter('angular_step', 0.1)
        self.declare_parameter('max_linear', 1.0)
        self.declare_parameter('max_angular', 1.0)
        
        self.linear_step = self.get_parameter('linear_step').value
        self.angular_step = self.get_parameter('angular_step').value
        self.max_linear = self.get_parameter('max_linear').value
        self.max_angular = self.get_parameter('max_angular').value
        
        self.target_v = 0.0
        self.target_w = 0.0
        
        self.settings = None
        if os.name != 'nt':
            if sys.stdin.isatty():
                self.settings = termios.tcgetattr(sys.stdin)
            else:
                self.get_logger().error('Standard input is not a terminal. Keyboard control will not work!')
            
        self.get_logger().info('Teleop Keyboard Node started')
        self.print_usage()
        if self.settings:
            tty.setcbreak(sys.stdin.fileno())
        # Create a timer to read keyboard at 10Hz
        self.timer = self.create_timer(0.1, self.timer_callback)

    def print_usage(self):
        self.get_logger().info("-" * 50)
        self.get_logger().info("Keyboard control mode started:")
        self.get_logger().info("  W       : Increase linear velocity (Forward)")
        self.get_logger().info("  S       : Decrease linear velocity (Backward)")
        self.get_logger().info("  A       : Increase angular velocity (Left turn)")
        self.get_logger().info("  D       : Decrease angular velocity (Right turn)")
        self.get_logger().info("  Space   : Stop (Reset velocity)")
        self.get_logger().info("  Ctrl+C  : Exit")
        self.get_logger().info("-" * 50)

    def get_key(self):
        if os.name == 'nt':
            import msvcrt
            if msvcrt.kbhit():
                return msvcrt.getch().decode('utf-8').lower()
            return None
        else:
            if self.settings is None:
                return None
            try:
                #tty.setraw(sys.stdin.fileno())
                rlist, _, _ = select.select([sys.stdin], [], [], 0.05)
                if rlist:
                    key = sys.stdin.read(1)
                    return key
                return None
            except Exception:
                return None
            finally:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)

    def timer_callback(self):
        key = self.get_key()
        #self.get_logger().info("111111")#debug
        if key is not None:
            self.get_logger().info("get input")
            if key == 'w':
                self.target_v += self.linear_step
            elif key == 's':
                self.target_v -= self.linear_step
            elif key == 'a':
                self.target_w += self.angular_step
            elif key == 'd':
                self.target_w -= self.angular_step
            elif key == ' ':
                self.target_v = 0.0
                self.target_w = 0.0
                self.get_logger().info("STOP command triggered")
            elif key == '\x03':  # Ctrl+C
                self.get_logger().info("Exiting...")
                # Raise KeyboardInterrupt to be caught by main loop's try-except
                raise KeyboardInterrupt
            
            # Deadzone handling
            if abs(self.target_v) < 0.01: self.target_v = 0.0
            if abs(self.target_w) < 0.01: self.target_w = 0.0

            # Limits
            self.target_v = max(-self.max_linear, min(self.max_linear, self.target_v))
            self.target_w = max(-self.max_angular, min(self.max_angular, self.target_w))
            
            # Print current target speed
            sys.stdout.write(f"\r[Keyboard] V={self.target_v:.2f} m/s, W={self.target_w:.2f} rad/s  ")
            sys.stdout.flush()

        # Always publish the current target velocities
        msg = Twist()
        msg.linear.x = self.target_v
        msg.angular.z = self.target_w
        self.publisher_.publish(msg)

    def destroy_node(self):
        if self.settings and os.name != 'nt':
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
        super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = TeleopKeyboard()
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
