import serial
import time
import struct
import sys
import os

# -----------------------------------------------------------
# 平台兼容性处理：用于读取键盘输入 (支持 Linux/Mac 和 Windows)
# -----------------------------------------------------------
if os.name == 'nt':
    import msvcrt
    def get_key():
        if msvcrt.kbhit():
            return msvcrt.getch().decode('utf-8').lower()
        return None
else:
    import tty, termios, select
    def get_key():
        """Linux/Mac 下获取单个按键，非阻塞"""
        settings = termios.tcgetattr(sys.stdin)
        try:
            tty.setraw(sys.stdin.fileno())
            rlist, _, _ = select.select([sys.stdin], [], [], 0.1) # 0.1s 超时
            if rlist:
                key = sys.stdin.read(1)
                return key
            else:
                return None
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)

# -----------------------------------------------------------
# 配置参数
# -----------------------------------------------------------
SERIAL_PORT = '/dev/ttyUSB0'  # 请根据实际情况修改
BAUD_RATE = 9600

# 控制步长
LINEAR_STEP = 0.1   # 按一次 w/s 增加或减少的速度 (m/s)
ANGULAR_STEP = 0.1  # 按一次 a/d 增加或减少的转向 (rad/s)
MAX_LINEAR = 1.0    # 最大线速度限制
MAX_ANGULAR = 1.0   # 最大角速度限制

def send_velocity(ser, linear_m_s, angular_rad_s):
    """
    发送速度指令给 STM32
    协议: [0xA5, int(v*100), int(w*100), 0x5A]
    """
    # 限制幅度
    linear_m_s = max(-MAX_LINEAR, min(MAX_LINEAR, linear_m_s))
    angular_rad_s = max(-MAX_ANGULAR, min(MAX_ANGULAR, angular_rad_s))

    # 转换为整数
    v_int = int(linear_m_s * 100)
    w_int = int(angular_rad_s * 100)

    # 打包数据: 0xA5 (Uchar), v (Signed char), w (Signed char), 0x5A (Uchar)
    try:
        packet = struct.pack('BbbB', 0xA5, v_int, w_int, 0x5A)
        ser.write(packet)
        # 为了保持界面整洁，这里使用了回车符 \r 覆盖打印
        sys.stdout.write(f"\r[Control] V={linear_m_s:.2f} m/s, W={angular_rad_s:.2f} rad/s | Hex: {packet.hex()}  ")
        sys.stdout.flush()
    except Exception as e:
        print(f"\nSerial Write Error: {e}")

def receive_and_print(ser):
    """读取并打印串口返回的数据（如果有）"""
    if ser.in_waiting > 0:
        try:
            data = ser.read(ser.in_waiting)
            # 另起一行打印接收数据，以免覆盖控制状态
            print(f"\n[Recv] {data.hex(' ')}")
        except Exception as e:
            print(f"\nSerial Read Error: {e}")

def main():
    ser = None
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        print(f"成功连接到 {SERIAL_PORT}")
    except Exception as e:
        print(f"无法打开串口 {SERIAL_PORT}: {e}")
        return

    # 当前的目标速度
    target_v = 0.0
    target_w = 0.0

    print("-" * 50)
    print("键盘控制模式已启动：")
    print("  W       : 增加线速度 (前进)")
    print("  S       : 减少线速度 (后退)")
    print("  A       : 增加角速度 (左转)")
    print("  D       : 减少角速度 (右转)")
    print("  Space   : 急停 (速度归零)")
    print("  Ctrl+C  : 退出程序")
    print("-" * 50)

    try:
        while True:
            # 1. 获取按键
            key = get_key()

            # 2. 根据按键更新目标速度
            if key == 'w':
                target_v += LINEAR_STEP
            elif key == 's':
                target_v -= LINEAR_STEP
            elif key == 'a':
                target_w += ANGULAR_STEP # 通常左转为正
            elif key == 'd':
                target_w -= ANGULAR_STEP # 通常右转为负
            elif key == ' ':
                target_v = 0.0
                target_w = 0.0
                print("\n[STOP] 停车指令已触发")
            elif key == '\x03': # Ctrl+C 的 ASCII 码
                raise KeyboardInterrupt
            
            # 简单的死区处理，防止浮点数计算导致的 -0.0000001 无法归零
            if abs(target_v) < 0.01: target_v = 0.0
            if abs(target_w) < 0.01: target_w = 0.0

            # 限制最大速度
            target_v = max(-MAX_LINEAR, min(MAX_LINEAR, target_v))
            target_w = max(-MAX_ANGULAR, min(MAX_ANGULAR, target_w))

            # 3. 发送指令 (持续发送，保证心跳)
            send_velocity(ser, target_v, target_w)

            # 4. 接收回传 (如果有)
            receive_and_print(ser)

            # 5. 控制循环频率 (约 10Hz - 20Hz 之间，取决于 select 超时)
            # 由于 get_key 在 Linux 下使用了 select 等待，这里不需要额外的 sleep
            # 如果是在 Windows 下，可能需要短暂 sleep
            if os.name == 'nt':
                time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n检测到退出信号，正在停止小车...")
    finally:
        # 发送停止指令
        if ser and ser.is_open:
            send_velocity(ser, 0, 0)
            ser.close()
            print("\n串口已关闭。Bye!")

if __name__ == '__main__':
    main()