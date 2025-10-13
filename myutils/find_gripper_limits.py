#!/usr/bin/env python3
"""交互式查找夹爪的真实运动范围"""

import time
from lerobot.motors import Motor, MotorNormMode
from lerobot.motors.feetech import FeetechMotorsBus, OperatingMode

# 配置
port = "/dev/tty.usbmodem58FA0825921"  # follower right
gripper_id = 6

bus = FeetechMotorsBus(
    port=port,
    motors={
        "gripper": Motor(gripper_id, "sts3215", MotorNormMode.RANGE_0_100),
    },
)

def move_and_check(bus, target, wait_time=1.0):
    """移动到目标位置并返回实际位置"""
    bus.write("Goal_Position", "gripper", target, normalize=False)
    time.sleep(wait_time)
    actual = bus.read("Present_Position", "gripper", normalize=False)
    load = bus.read("Present_Load", "gripper", normalize=False)
    return actual, load

try:
    bus.connect()
    bus.write("Operating_Mode", "gripper", OperatingMode.POSITION.value)
    bus.write("Torque_Enable", "gripper", 1)
    
    print("\n" + "="*70)
    print("查找夹爪真实运动极限")
    print("="*70)
    
    # 第一步：确定哪个方向是"打开"
    print("\n📍 步骤 1: 确定方向")
    print("-"*70)
    
    current = bus.read("Present_Position", "gripper", normalize=False)
    print(f"当前位置: {current}")
    
    print("\n移动到 1500...")
    move_and_check(bus, 1500, 1.5)
    input("观察夹爪状态。如果是【打开/宽】，按 Enter...")
    
    print("\n移动到 2800...")
    move_and_check(bus, 2800, 1.5)
    input("观察夹爪状态。如果是【关闭/窄】，按 Enter...")
    
    direction = input("\n确认: 小值=打开，大值=关闭？(y/n): ").strip().lower()
    
    if direction != 'y':
        print("⚠️  如果相反，我们需要调整配置")
        use_drive_mode = 0
        print("建议使用 drive_mode=0")
    else:
        use_drive_mode = 1
        print("✓ 方向正常，建议使用 drive_mode=1")
    
    # 第二步：找到打开位置的极限
    print("\n" + "="*70)
    print("📍 步骤 2: 找到【完全打开】位置")
    print("="*70)
    print("我们将从 1500 开始，逐渐减小，直到夹爪无法更打开\n")
    
    test_open_positions = [1500, 1400, 1300, 1200, 1100, 1000]
    open_limit = None
    
    for pos in test_open_positions:
        print(f"\n测试位置: {pos}")
        actual, load = move_and_check(bus, pos, 1.5)
        print(f"  实际到达: {actual}")
        print(f"  负载: {load}")
        
        diff = abs(actual - pos)
        if diff > 50:
            print(f"  ⚠️  偏差 {diff}，可能达到极限")
            open_limit = actual + 50  # 加安全余量
            print(f"  建议 range_min = {open_limit}")
            break
        
        response = input("  夹爪是否完全打开无法更开？(y/n，或按 Enter 继续测试): ").strip().lower()
        if response == 'y':
            open_limit = pos + 50  # 加安全余量
            break
    
    if open_limit is None:
        open_limit = int(input("\n请输入您观察到的【完全打开】位置（建议值）: "))
    
    print(f"\n✓ 确定 range_min = {open_limit}")
    
    # 第三步：找到关闭位置的极限
    print("\n" + "="*70)
    print("📍 步骤 3: 找到【完全关闭】位置")
    print("="*70)
    print("我们将从 2500 开始，逐渐增大，直到夹爪无法更关闭\n")
    
    test_close_positions = [2400, 2500, 2600, 2700, 2800, 2825, 2850, 2875, 2900, 2925, 2950, 3000]
    close_limit = None
    
    for pos in test_close_positions:
        print(f"\n测试位置: {pos}")
        actual, load = move_and_check(bus, pos, 1.5)
        print(f"  实际到达: {actual}")
        print(f"  负载: {load}")
        
        diff = abs(actual - pos)
        if diff > 50:
            print(f"  ⚠️  偏差 {diff}，达到极限！")
            close_limit = actual - 50  # 减安全余量
            print(f"  建议 range_max = {close_limit}")
            break
        
        response = input("  夹爪是否完全关闭？是否有'先关再开'现象？(y/n，或按 Enter 继续): ").strip().lower()
        if response == 'y':
            close_limit = pos - 50  # 减安全余量
            break
    
    if close_limit is None:
        close_limit = int(input("\n请输入您观察到的【完全关闭但不会回弹】的位置: "))
    
    print(f"\n✓ 确定 range_max = {close_limit}")
    
    # 第四步：测试中间位置
    print("\n" + "="*70)
    print("📍 步骤 4: 确定中间位置")
    print("="*70)
    
    mid_pos = (open_limit + close_limit) // 2
    print(f"\n计算的中间位置: {mid_pos}")
    print("移动到中间位置...")
    actual, load = move_and_check(bus, mid_pos, 1.5)
    print(f"实际位置: {actual}")
    
    input("观察夹爪是否在半开状态？按 Enter 继续...")
    
    homing_offset = mid_pos - 2047
    
    # 最终配置
    print("\n" + "="*70)
    print("🎉 建议的校准配置")
    print("="*70)
    print(f"""
{{
    "gripper": {{
        "id": {gripper_id},
        "drive_mode": {use_drive_mode},
        "homing_offset": {homing_offset},
        "range_min": {open_limit},
        "range_max": {close_limit}
    }}
}}
    """)
    
    print("="*70)
    print("📝 配置说明:")
    print(f"  - range_min ({open_limit}): 夹爪完全打开")
    print(f"  - range_max ({close_limit}): 夹爪完全关闭（留有安全余量）")
    print(f"  - drive_mode ({use_drive_mode}): {'反转方向' if use_drive_mode else '不反转'}")
    print(f"  - homing_offset ({homing_offset}): 中间位置偏移")
    print("\n⚠️  这个配置应该能避免'先关闭再回弹'的问题")
    
finally:
    try:
        if bus.is_connected:
            bus.write("Torque_Enable", "gripper", 0)
            bus.disconnect()
            print("\n✅ 测试完成，已断开连接")
    except Exception as e:
        print(f"\n⚠️  断开连接时出错: {e}")

