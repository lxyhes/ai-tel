import pyaudio
import wave
import sys

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 2048


def get_default_input_device():
    """获取默认输入设备"""
    p = pyaudio.PyAudio()
    default_device = None
    
    try:
        # 尝试获取默认设备
        default_device_index = p.get_default_input_device_info()['index']
        default_device = default_device_index
        print(f"使用系统默认输入设备: {default_device_index}")
    except:
        # 如果没有默认设备，遍历所有设备找到第一个输入设备
        print("未找到系统默认输入设备，正在搜索可用设备...")
        for i in range(p.get_device_count()):
            device_info = p.get_device_info_by_index(i)
            if device_info['maxInputChannels'] > 0:
                # 优先选择包含 'Mic' 或 '麦克' 的设备
                device_name = device_info['name'].lower()
                if 'mic' in device_name or '麦克' in device_name:
                    default_device = i
                    print(f"找到麦克风设备: {device_info['name']} (索引: {i})")
                    break
                elif default_device is None:
                    # 如果还没找到，先记录第一个可用的输入设备
                    default_device = i
        
        if default_device is not None:
            device_info = p.get_device_info_by_index(default_device)
            print(f"使用输入设备: {device_info['name']} (索引: {default_device})")
    
    p.terminate()
    return default_device


def record_audio(wave_out_path, record_second):
    """录音函数"""
    p = pyaudio.PyAudio()
    
    # 获取输入设备
    input_device_index = get_default_input_device()
    
    if input_device_index is None:
        raise Exception("未找到可用的音频输入设备！请检查麦克风是否连接。")
    
    print(f"使用音频输入设备: {input_device_index}")

    stream = p.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    input_device_index=input_device_index,
                    frames_per_buffer=CHUNK)
    wf = wave.open(wave_out_path, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(RATE)

    print(f"开始录音 {record_second} 秒...")
    for _ in range(0, int(RATE * record_second / CHUNK)):
        data = stream.read(CHUNK, exception_on_overflow=False)
        wf.writeframes(data)
    
    print("录音完成")
    stream.stop_stream()
    stream.close()
    p.terminate()
    wf.close()
