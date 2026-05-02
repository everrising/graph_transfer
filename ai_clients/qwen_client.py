import requests
from typing import Optional, Union
from pathlib import Path
import json
import base64

from .base_client import BaseAIClient
from config import config


class QwenClient(BaseAIClient):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.QWEN_API_KEY
        self.base_url = base_url or config.QWEN_BASE_URL
        self.vision_model = config.QWEN_VISION_MODEL
        self.text_model = config.QWEN_TEXT_MODEL
        
        if not self.api_key:
            raise ValueError("QWEN_API_KEY is not set")
    
    def _build_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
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
            "model": self.text_model,
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 2000)
        }
        
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=self._build_headers(),
            json=payload
        )
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"]
    
    def analyze_image(
        self, 
        image_path: Union[str, Path], 
        prompt: str,
        **kwargs
    ) -> str:
        image_base64 = self._encode_image(image_path)
        mime_type = self._get_image_mime_type(image_path)
        
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}"
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ]
        
        payload = {
            "model": self.vision_model,
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.5),
            "max_tokens": kwargs.get("max_tokens", 1000)
        }
        
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=self._build_headers(),
            json=payload
        )
        response.raise_for_status()
        result = response.json()
        
        return result["choices"][0]["message"]["content"]
    
    def generate_image_with_person(
        self,
        person_image_path: Union[str, Path],
        clothing_description: str,
        **kwargs
    ) -> str:
        prompt = f"""请根据这张人物照片和衣服描述，生成该人物穿上这件衣服的效果图。

衣服描述：{clothing_description}

请生成一个高质量的图片，保持人物的面部特征和体型不变，但让人物穿上描述中的衣服。

输出要求：
1. 首先用文字描述你将要生成的效果图
2. 保持人物的外貌特征和姿态
3. 确保衣服穿着自然、合身
"""
        
        try:
            result = self.analyze_image(
                person_image_path,
                prompt,
                temperature=0.8
            )
            return result
        except Exception as e:
            return f"图像生成过程中出现错误：{str(e)}"
