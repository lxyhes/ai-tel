"""
测试不同的音频输入设备
找出可以正常工作的麦克风
"""
import pyaudio
import wave
import time

FORMAT = pyaudio.paInt16
CHANNELS = 1
CHUNK = 2048


def test_device(device_index, device_name, duration=2):
    """测试单个设备"""
    print(f"\n测试设备 [{device_index}]: {device_name}")
    print("-" * 60)
    
    # 尝试不同的采样率
    sample_rates = [16000, 44100, 48000]
    
    for rate in sample_rates:
        p = None
        stream = None
        try:
            p = pyaudio.PyAudio()
            
            print(f"  尝试采样率: {rate} Hz", end=" ... ")
            
            stream = p.open(format=FORMAT,
                           channels=CHANNELS,
                           rate=rate,
                           input=True,
                           input_device_index=device_index,
                           frames_per_buffer=CHUNK,
                           start=False)
            
            stream.start_stream()
            
            # 读取一小段数据测试
            frames = []
            for _ in range(0, int(rate * 0.5 / CHUNK)):  # 只读0.5秒
                data = stream.read(CHUNK, exception_on_overflow=False)
                frames.append(data)
            
            stream.stop_stream()
            stream.close()
            p.terminate()
            
            print("✅ 成功")
            return True, rate
            
        except Exception as e:
            error_msg = str(e)
            if "Unanticipated host error" in error_msg:
                print(f"❌ 失败: 设备可能被占用或不可用")
            else:
                print(f"❌ 失败: {error_msg[:50]}")
            
            if stream:
                try:
                    stream.stop_stream()
                    stream.close()
                except:
                    pass
            if p:
                try:
                    p.terminate()
                except:
                    pass
    
    return False, None


def main():
    p = pyaudio.PyAudio()
    
    print("=" * 60)
    print("音频输入设备测试工具")
    print("=" * 60)
    
    # 找出所有输入设备
    input_devices = []
    for i in range(p.get_device_count()):
        device_info = p.get_device_info_by_index(i)
        if device_info['maxInputChannels'] > 0:
            input_devices.append((i, device_info['name']))
    
    if not input_devices:
        print("\n❌ 未找到任何输入设备！")
        p.terminate()
        return
    
    print(f"\n找到 {len(input_devices)} 个输入设备:\n")
    for idx, name in input_devices:
        print(f"  [{idx}] {name}")
    
    print("\n" + "=" * 60)
    print("开始测试每个设备...\n")
    
    successful_devices = []
    
    for device_index, device_name in input_devices:
        success, rate = test_device(device_index, device_name)
        if success:
            successful_devices.append((device_index, device_name, rate))
            print(f"\n  🎉 设备 {device_index} 可用！建议采样率: {rate} Hz")
            print(f"  可以在 audio_recorder.py 中设置 RATE = {rate}")
        time.sleep(0.5)  # 等待设备释放
    
    p.terminate()
    
    # 输出结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    if successful_devices:
        print(f"\n✅ 找到 {len(successful_devices)} 个可用设备:\n")
        for idx, name, rate in successful_devices:
            print(f"  [{idx}] {name}")
            print(f"      建议采样率: {rate} Hz")
        
        print("\n📝 下一步操作:")
        print("  1. 打开 audio_recorder.py")
        print(f"  2. 将 RATE = 16000 改为 RATE = {successful_devices[0][2]}")
        print(f"  3. 或者修改 get_default_input_device() 返回设备索引 {successful_devices[0][0]}")
    else:
        print("\n❌ 没有找到可用的输入设备！")
        print("\n可能的原因:")
        print("  1. 麦克风被其他程序占用（如QQ、微信、Teams等）")
        print("  2. Windows音频独占模式冲突")
        print("  3. 麦克风硬件问题")
        print("\n建议:")
        print("  1. 关闭所有可能使用麦克风的程序")
        print("  2. 在Windows声音设置中，右键麦克风 > 属性 > 高级")
        print("     - 取消勾选'允许应用程序独占控制该设备'")
        print("  3. 重新启动计算机后再试")


if __name__ == '__main__':
    main()
