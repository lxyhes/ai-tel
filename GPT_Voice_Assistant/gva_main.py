import os
from wakeup import WakeupHandler
from audio_player import play_audio, play_wakeup, play_waiting
from audio_recorder import record_audio
from paddle_service_api import NLPService
from gpt_service_api import GPTBot
from ollama_service_api import OllamaBot
from utils import get_json
import logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Pipeline():
    def __init__(self, settings):
        self.wakeup_handler = WakeupHandler(settings['porcupine'])
        self.nlp_service = NLPService(settings['nlp_service'])
        
        # 初始化多个大模型
        self.models = {}
        if 'openai' in settings:
            self.models['openai'] = GPTBot(settings['openai'])
        if 'ollama' in settings:
            self.models['ollama'] = OllamaBot(settings['ollama'])
        
        # 设置当前使用的模型（默认使用第一个可用的）
        if self.models:
            self.current_model_name = list(self.models.keys())[0]
            self.current_model = self.models[self.current_model_name]
            logger.info(f'当前使用模型: {self.current_model_name}')
        else:
            raise ValueError('至少需要配置一个大模型服务（openai 或 ollama）')

    def switch_model(self, model_name):
        """切换大模型"""
        if model_name in self.models:
            self.current_model_name = model_name
            self.current_model = self.models[model_name]
            logger.info(f'已切换到模型: {model_name}')
            return True
        else:
            logger.error(f'模型 {model_name} 不存在，可用模型: {list(self.models.keys())}')
            return False
    
    def run(self):
        logger.info('running...')
        logger.info(f'可用模型: {list(self.models.keys())}')
        logger.info(f'当前模型: {self.current_model_name}')
        while True:
            keyword = self.wakeup_handler.run_detect_wakeup_word()
            if not keyword:
                continue
            # 1. Wait for the wake word
            logger.info('wakeup & listening...')
            play_wakeup()

            # 2. Record your voice
            temp_audio_path = 'temp.wav'
            record_audio(temp_audio_path, 5)

            # 3. Call Automatic Speech Recognition api
            query_text = self.nlp_service.get_asr_result(temp_audio_path)
            if not query_text:
                logger.info("play not get result")
            logger.info('query text: {}'.format(query_text))

            # 4. Wait for GPT reply
            play_waiting()
            response_text = self.current_model.feed_prompt(query_text)
            logger.info(f'{self.current_model_name} response: {response_text}')
            temp_response_audio_path = 'temp_res.wav'
            logger.info('gen speech...')

            # 5. Call Text to speech api
            self.nlp_service.get_tts_result(
                response_text, temp_response_audio_path)
            logger.info('play response...')

            # 6. Play the speech
            play_audio(temp_response_audio_path)
            logger.info('listening...')

            # 7. Clean up temporary files
            os.remove(temp_audio_path)
            os.remove(temp_response_audio_path)


if __name__ == '__main__':
    settings_file = os.path.join(os.path.dirname(
        os.path.abspath(__file__)), 'resource/settings.json')
    settings = get_json(settings_file)
    pipeline = Pipeline(settings)
    pipeline.run()
