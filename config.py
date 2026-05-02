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
    
    DEFAULT_MODEL_PROVIDER = os.getenv("DEFAULT_MODEL_PROVIDER", "qwen")
    
    FULL_BODY_THRESHOLD = 0.7
    
    OUTPUT_DIR = "output"
    TEMP_DIR = "temp"
    
    MAX_IMAGE_SIZE = 4 * 1024 * 1024
    ALLOWED_IMAGE_FORMATS = ['jpg', 'jpeg', 'png', 'webp']

config = Config()

os.makedirs(config.OUTPUT_DIR, exist_ok=True)
os.makedirs(config.TEMP_DIR, exist_ok=True)
