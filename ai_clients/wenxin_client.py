import requests
from typing import Optional, Union
from pathlib import Path
import base64

from .base_client import BaseAIClient
from config import config


class WenxinClient(BaseAIClient):
    def __init__(self, api_key: Optional[str] = None, secret_key: Optional[str] = None):
        self.api_key = api_key or config.WENXIN_API_KEY
        self.secret_key = secret_key or config.WENXIN_SECRET_KEY
        self._access_token = None
        
        if not self.api_key or not self.secret_key:
            raise ValueError("WENXIN_API_KEY or WENXIN_SECRET_KEY is not set")
    
    def _get_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        
        url = "https://aip.baidubce.com/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key
        }
        
        response = requests.post(url, params=params)
        response.raise_for_status()
        result = response.json()
        
        self._access_token = result["access_token"]
        return self._access_token
    
    def _build_url(self, model: str) -> str:
        access_token = self._get_access_token()
        
        model_urls = {
            "ERNIE-Bot-4": "completions_pro",
            "ERNIE-Bot": "completions",
            "ERNIE-Bot-turbo": "eb-instant",
            "ERNIE-ViLG": "text2image",
        }
        
        url_model = model_urls.get(model, "completions")
        return f"https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/{url_model}?access_token={access_token}"
    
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
        
        payload = {
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.7),
            "max_output_tokens": kwargs.get("max_tokens", 2000)
        }
        
        url = self._build_url("ERNIE-Bot-4")
        response = requests.post(url, json=payload)
        response.raise_for_status()
        result = response.json()
        
        if "error_code" in result:
            raise Exception(f"文心一言API错误: {result.get('error_msg', str(result))}")
        
        return result["result"]
    
    def analyze_image(
        self, 
        image_path: Union[str, Path], 
        prompt: str,
        **kwargs
    ) -> str:
        image_base64 = self._encode_image(image_path)
        
        payload = {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
        
        raise NotImplementedError("文心一言图像分析需要使用特定的视觉模型。请考虑使用通义千问或智谱AI的视觉模型。")
    
    def generate_image_with_person(
        self,
        person_image_path: Union[str, Path],
        clothing_description: str,
        **kwargs
    ) -> str:
        prompt = f"""请根据这张人物照片和衣服描述，生成该人物穿上这件衣服的效果图。

衣服描述：{clothing_description}

请保持人物的面部特征和体型不变，让人物穿上描述中的衣服。
"""
        
        raise NotImplementedError("文心一言的图像生成能力有限。建议使用通义千问或专门的图像生成模型。")
