import pyaudio
import wave
import os
import random
CHUNK = 2048
resource_path = os.path.join(os.path.dirname(__file__), 'resource')


def get_default_output_device():
    """获取默认输出设备"""
    p = pyaudio.PyAudio()
    default_device = None
    
    try:
        # 尝试获取默认设备
        default_device_index = p.get_default_output_device_info()['index']
        default_device = default_device_index
        print(f"使用系统默认输出设备: {default_device_index}")
    except:
        # 如果没有默认设备，遍历所有设备找到第一个输出设备
        print("未找到系统默认输出设备，正在搜索可用设备...")
        for i in range(p.get_device_count()):
            device_info = p.get_device_info_by_index(i)
            if device_info['maxOutputChannels'] > 0:
                # 优先选择包含 'Speaker' 或 '扬声' 的设备
                device_name = device_info['name'].lower()
                if 'speaker' in device_name or '扬声' in device_name or 'realtek' in device_name:
                    default_device = i
                    print(f"找到扬声器设备: {device_info['name']} (索引: {i})")
                    break
                elif default_device is None:
                    # 如果还没找到，先记录第一个可用的输出设备
                    default_device = i
        
        if default_device is not None:
            device_info = p.get_device_info_by_index(default_device)
            print(f"使用输出设备: {device_info['name']} (索引: {default_device})")
    
    p.terminate()
    return default_device


def play_audio(wave_input_path):
    """播放音频文件"""
    p = pyaudio.PyAudio()
    wf = wave.open(wave_input_path, 'rb')
    
    # 获取输出设备
    output_device_index = get_default_output_device()
    
    if output_device_index is None:
        raise Exception("未找到可用的音频输出设备！请检查扬声器/耳机是否连接。")
    
    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True,
                    output_device_index=output_device_index)
    data = wf.readframes(CHUNK)
    while len(data) > 0:
        stream.write(data)
        data = wf.readframes(CHUNK)

    stream.stop_stream()
    stream.close()
    p.terminate()


def play_wakeup():
    wav_path = os.path.join(resource_path, 'wav/wakeup_audio')
    wakeup_audio_list = os.listdir(wav_path)
    select_idx = random.randint(0, len(wakeup_audio_list)-1)
    wakeup_audio = wakeup_audio_list[select_idx]
    wakeup_audio_path = os.path.join(wav_path, wakeup_audio)
    play_audio(wakeup_audio_path)


def play_waiting():
    wav_path = os.path.join(resource_path, 'wav/wait')
    wakeup_audio_list = os.listdir(wav_path)
    select_idx = random.randint(0, len(wakeup_audio_list)-1)
    wakeup_audio = wakeup_audio_list[select_idx]
    wakeup_audio_path = os.path.join(wav_path, wakeup_audio)
    play_audio(wakeup_audio_path)
