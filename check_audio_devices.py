"""
音频设备检测工具
用于查看系统中所有可用的音频输入和输出设备
"""
import pyaudio


def list_audio_devices():
    """列出所有音频设备"""
    p = pyaudio.PyAudio()
    
    print("=" * 80)
    print("音频设备列表")
    print("=" * 80)
    
    device_count = p.get_device_count()
    
    if device_count == 0:
        print("\n⚠️  未检测到任何音频设备！")
        print("请检查:")
        print("  1. 麦克风/扬声器是否正确连接")
        print("  2. 驱动程序是否已安装")
        print("  3. 设备是否在系统设置中启用")
    else:
        print(f"\n共找到 {device_count} 个音频设备:\n")
        
        input_devices = []
        output_devices = []
        
        for i in range(device_count):
            device_info = p.get_device_info_by_index(i)
            
            device_name = device_info['name']
            max_input_channels = device_info['maxInputChannels']
            max_output_channels = device_info['maxOutputChannels']
            default_sample_rate = device_info['defaultSampleRate']
            
            print(f"设备 {i}:")
            print(f"  名称: {device_name}")
            print(f"  输入通道数: {max_input_channels}")
            print(f"  输出通道数: {max_output_channels}")
            print(f"  默认采样率: {default_sample_rate}")
            
            if max_input_channels > 0:
                input_devices.append((i, device_name))
                print(f"  ✅ 可用作输入设备")
            
            if max_output_channels > 0:
                output_devices.append((i, device_name))
                print(f"  ✅ 可用作输出设备")
            
            print()
        
        print("-" * 80)
        print("输入设备 (麦克风):")
        if input_devices:
            for idx, name in input_devices:
                print(f"  [{idx}] {name}")
        else:
            print("  ⚠️  未找到输入设备")
        
        print("\n输出设备 (扬声器/耳机):")
        if output_devices:
            for idx, name in output_devices:
                print(f"  [{idx}] {name}")
        else:
            print("  ⚠️  未找到输出设备")
        
        print("-" * 80)
        
        # 尝试获取默认设备
        try:
            default_input = p.get_default_input_device_info()
            print(f"\n✅ 默认输入设备: {default_input['name']} (索引: {default_input['index']})")
        except:
            print("\n⚠️  未设置默认输入设备")
        
        try:
            default_output = p.get_default_output_device_info()
            print(f"✅ 默认输出设备: {default_output['name']} (索引: {default_output['index']})")
        except:
            print("⚠️  未设置默认输出设备")
    
    print("=" * 80)
    p.terminate()


def test_audio_recording():
    """测试录音功能"""
    import wave
    from audio_recorder import record_audio
    
    print("\n开始录音测试...")
    print("请对着麦克风说话 3 秒钟")
    
    try:
        record_audio('test_record.wav', 3)
        print("✅ 录音成功！文件保存为: test_record.wav")
        return True
    except Exception as e:
        print(f"❌ 录音失败: {e}")
        return False


if __name__ == '__main__':
    list_audio_devices()
    
    choice = input("\n是否测试录音功能？(y/n): ").strip().lower()
    if choice == 'y':
        test_audio_recording()
