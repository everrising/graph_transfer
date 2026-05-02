from typing import Optional, Dict, Type
from .base_client import BaseAIClient
from .qwen_client import QwenClient
from .wenxin_client import WenxinClient
from .xinghuo_client import XinghuoClient
from .zhipu_client import ZhipuClient
from config import config


class AIClientFactory:
    _clients: Dict[str, Type[BaseAIClient]] = {
        "qwen": QwenClient,
        "wenxin": WenxinClient,
        "xinghuo": XinghuoClient,
        "zhipu": ZhipuClient,
    }
    
    @classmethod
    def get_available_providers(cls) -> list:
        return list(cls._clients.keys())
    
    @classmethod
    def create_client(cls, provider: Optional[str] = None) -> BaseAIClient:
        provider = provider or config.DEFAULT_MODEL_PROVIDER
        
        if provider not in cls._clients:
            raise ValueError(
                f"不支持的模型提供商: {provider}。"
                f"支持的提供商: {cls.get_available_providers()}"
            )
        
        client_class = cls._clients[provider]
        
        try:
            return client_class()
        except ValueError as e:
            raise ValueError(
                f"无法创建 {provider} 客户端: {str(e)}\n"
                f"请检查 .env 文件中是否正确配置了相应的 API 密钥。"
            )
    
    @classmethod
    def create_client_with_visual(cls, provider: Optional[str] = None) -> BaseAIClient:
        visual_providers = ["qwen", "zhipu"]
        
        provider = provider or config.DEFAULT_MODEL_PROVIDER
        
        if provider not in visual_providers:
            provider = "qwen"
        
        return cls.create_client(provider)
