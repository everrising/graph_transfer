import requests
import json
import time
import hashlib
import hmac
from typing import Optional, Union
from pathlib import Path
import base64

from .base_client import BaseAIClient
from config import config


class XinghuoClient(BaseAIClient):
    def __init__(self, api_key: Optional[str] = None, app_id: Optional[str] = None, api_secret: Optional[str] = None):
        self.api_key = api_key or config.XINGHUO_API_KEY
        self.app_id = app_id or config.XINGHUO_APP_ID
        self.api_secret = api_secret or config.XINGHUO_API_SECRET
        
        if not all([self.api_key, self.app_id, self.api_secret]):
            raise ValueError("XINGHUO_API_KEY, XINGHUO_APP_ID, or XINGHUO_API_SECRET is not set")
    
    def _generate_auth_url(self, host: str, path: str) -> str:
        date = time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime())
        
        signature_origin = f"host: {host}\ndate: {date}\nGET {path} HTTP/1.1"
        signature_sha = hmac.new(
            self.api_secret.encode('utf-8'),
            signature_origin.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        signature = base64.b64encode(signature_sha).decode(encoding='utf-8')
        
        authorization_origin = f'api_key="{self.api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature}"'
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode(encoding='utf-8')
        
        return f"wss://{host}{path}?authorization={authorization}&date={date.replace(' ', '%20')}&host={host}"
    
    def generate_text(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        raise NotImplementedError("星火大模型的WebSocket API需要特殊处理。建议使用通义千问或智谱AI，它们提供更简单的HTTP API。")
    
    def analyze_image(
        self, 
        image_path: Union[str, Path], 
        prompt: str,
        **kwargs
    ) -> str:
        raise NotImplementedError("星火大模型的图像分析能力有限。请考虑使用通义千问或智谱AI的视觉模型。")
    
    def generate_image_with_person(
        self,
        person_image_path: Union[str, Path],
        clothing_description: str,
        **kwargs
    ) -> str:
        raise NotImplementedError("星火大模型的图像生成能力有限。建议使用通义千问或专门的图像生成模型。")
