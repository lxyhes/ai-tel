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
        default_device = p.get_default_input_device_info()['index']
        print(f"使用系统默认输入设备: {default_device}")
    except:
        # 如果没有默认设备，遍历所有设备找到第一个输入设备
        print("未找到系统默认输入设备，正在搜索可用设备...")
        
        # 优先顺序：麦克风 > 线路输入 > 立体声混音
        priority_keywords = [
            ('mic', '麦克'),  # 麦克风
            ('line', '线路'),  # 线路输入
            ('stereo', '混音', '立体声')  # 立体声混音
        ]
        
        for keywords in priority_keywords:
            for i in range(p.get_device_count()):
                device_info = p.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0:
                    device_name = device_info['name'].lower()
                    if any(kw in device_name for kw in keywords):
                        default_device = i
                        print(f"找到输入设备: {device_info['name']} (索引: {i})")
                        break
            if default_device is not None:
                break
        
        # 如果还没找到，使用第一个可用的输入设备
        if default_device is None:
            for i in range(p.get_device_count()):
                device_info = p.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0:
                    default_device = i
                    device_info = p.get_device_info_by_index(default_device)
                    print(f"使用第一个可用输入设备: {device_info['name']} (索引: {default_device})")
                    break
    
    p.terminate()
    return default_device


def record_audio(wave_out_path, record_second):
    """录音函数"""
    max_retries = 3
    retry_delay = 2  # 增加到2秒
    
    # 尝试不同的采样率，因为某些设备可能不支持16000
    sample_rates = [16000, 44100, 48000]
    
    for attempt in range(max_retries):
        p = None
        stream = None
        wf = None
        
        for rate in sample_rates:
            try:
                p = pyaudio.PyAudio()
                
                # 获取输入设备
                input_device_index = get_default_input_device()
                
                if input_device_index is None:
                    raise Exception("未找到可用的音频输入设备！请检查麦克风是否连接。")
                
                # 获取设备信息
                device_info = p.get_device_info_by_index(input_device_index)
                actual_rate = int(device_info.get('defaultSampleRate', rate))
                
                print(f"使用音频输入设备: {input_device_index} (采样率: {actual_rate})")

                # 使用更宽松的参数打开音频流
                stream = p.open(format=FORMAT,
                                channels=CHANNELS,
                                rate=actual_rate,
                                input=True,
                                input_device_index=input_device_index,
                                frames_per_buffer=CHUNK,
                                start=False)  # 不自动启动
                
                # 启动流
                stream.start_stream()
                
                wf = wave.open(wave_out_path, 'wb')
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(p.get_sample_size(FORMAT))
                wf.setframerate(actual_rate)

                print(f"开始录音 {record_second} 秒... (尝试 {attempt + 1}/{max_retries}, 采样率: {actual_rate})")
                for _ in range(0, int(actual_rate * record_second / CHUNK)):
                    data = stream.read(CHUNK, exception_on_overflow=False)
                    wf.writeframes(data)
                
                print("录音完成")
                
                # 清理资源
                stream.stop_stream()
                stream.close()
                p.terminate()
                wf.close()
                
                return  # 成功，退出函数
                
            except Exception as e:
                error_msg = str(e)
                print(f"录音错误 (采样率 {rate}): {error_msg}")
                
                # 清理资源
                if stream is not None:
                    try:
                        stream.stop_stream()
                        stream.close()
                    except:
                        pass
                
                if p is not None:
                    try:
                        p.terminate()
                    except:
                        pass
                
                if wf is not None:
                    try:
                        wf.close()
                    except:
                        pass
                
                # 如果是Unanticipated host error，继续尝试其他采样率
                if "Unanticipated host error" in error_msg or "Errno -9999" in error_msg:
                    continue
                else:
                    break
        
        # 如果所有采样率都失败，等待后重试
        if attempt < max_retries - 1:
            print(f"等待 {retry_delay} 秒后重试...")
            import time
            time.sleep(retry_delay)
    
    # 所有尝试都失败
    raise Exception(f"录音失败，已重试 {max_retries} 次，请检查麦克风是否被其他程序占用或连接正常。")
