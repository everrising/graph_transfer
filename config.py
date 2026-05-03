import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    QWEN_API_KEY = os.getenv("QWEN_API_KEY", "")
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    QWEN_VISION_MODEL = os.getenv("QWEN_VISION_MODEL", "qwen-vl-max")
    QWEN_TEXT_MODEL = os.getenv("QWEN_TEXT_MODEL", "qwen-plus")
    
    WENXIN_API_KEY = os.getenv("WENXIN_API_KEY", "")
    WENXIN_SECRET_KEY = os.getenv("WENXIN_SECRET_KEY", "")
    
    XINGHUO_API_KEY = os.getenv("XINGHUO_API_KEY", "")
    XINGHUO_APP_ID = os.getenv("XINGHUO_APP_ID", "")
    XINGHUO_API_SECRET = os.getenv("XINGHUO_API_SECRET", "")
    
    ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
    ZHIPU_BASE_URL = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    DALL_E_MODEL = os.getenv("DALL_E_MODEL", "dall-e-3")
    
    STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "")
    STABILITY_BASE_URL = os.getenv("STABILITY_BASE_URL", "https://api.stability.ai")
    
    QWEN_IMAGE_MODEL = os.getenv("QWEN_IMAGE_MODEL", "wanx-v1")
    
    DEFAULT_IMAGE_PROVIDER = os.getenv("DEFAULT_IMAGE_PROVIDER", "openai")
    
    def _should_enable_image_generation():
        env_value = os.getenv("ENABLE_IMAGE_GENERATION", "")
        if env_value.lower() == "true":
            return True
        if env_value.lower() == "false":
            return False
        if os.getenv("OPENAI_API_KEY", ""):
            return True
        if os.getenv("STABILITY_API_KEY", ""):
            return True
        return False
    
    ENABLE_IMAGE_GENERATION = _should_enable_image_generation()
    
    DEFAULT_MODEL_PROVIDER = os.getenv("DEFAULT_MODEL_PROVIDER", "qwen")
    
    FULL_BODY_THRESHOLD = 0.7
    
    OUTPUT_DIR = "output"
    TEMP_DIR = "temp"
    
    MAX_IMAGE_SIZE = 4 * 1024 * 1024
    ALLOWED_IMAGE_FORMATS = ['jpg', 'jpeg', 'png', 'webp']

config = Config()

os.makedirs(config.OUTPUT_DIR, exist_ok=True)
os.makedirs(config.TEMP_DIR, exist_ok=True)
