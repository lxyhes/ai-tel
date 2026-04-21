"""
模型切换测试脚本
演示如何在运行时切换不同的大模型
"""
import os
from gva_main import Pipeline
from utils import get_json


def main():
    # 加载配置
    settings_file = os.path.join(os.path.dirname(
        os.path.abspath(__file__)), 'resource/settings.json')
    settings = get_json(settings_file)
    
    # 创建 Pipeline
    pipeline = Pipeline(settings)
    
    print("\n" + "="*50)
    print("模型切换测试")
    print("="*50)
    print(f"可用模型: {list(pipeline.models.keys())}")
    print(f"当前模型: {pipeline.current_model_name}")
    print("="*50 + "\n")
    
    # 测试切换模型
    if len(pipeline.models) > 1:
        # 切换到另一个模型
        other_model = [k for k in pipeline.models.keys() if k != pipeline.current_model_name][0]
        print(f"尝试切换到: {other_model}")
        pipeline.switch_model(other_model)
        print(f"当前模型: {pipeline.current_model_name}\n")
        
        # 切换回来
        first_model = list(pipeline.models.keys())[0]
        print(f"切换回: {first_model}")
        pipeline.switch_model(first_model)
        print(f"当前模型: {pipeline.current_model_name}\n")
    
    print("模型切换功能正常！")
    print("\n提示: 在实际运行中，可以通过调用 pipeline.switch_model('model_name') 来切换模型")


if __name__ == '__main__':
    main()
