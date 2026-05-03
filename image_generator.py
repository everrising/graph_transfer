import requests
import base64
import uuid
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from abc import ABC, abstractmethod

from config import config


class BaseImageGenerator(ABC):
    @abstractmethod
    def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        style: str = "vivid",
        **kwargs
    ) -> Tuple[bool, str, str]:
        pass
    
    def _save_image(self, image_data: bytes, output_dir: str = None) -> str:
        if output_dir is None:
            output_dir = Path(config.OUTPUT_DIR)
        else:
            output_dir = Path(output_dir)
        
        output_dir.mkdir(exist_ok=True)
        
        image_id = str(uuid.uuid4())
        image_path = output_dir / f"{image_id}.png"
        
        with open(image_path, "wb") as f:
            f.write(image_data)
        
        return str(image_path)


class OpenAIDALLEGenerator(BaseImageGenerator):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.OPENAI_API_KEY
        self.base_url = base_url or config.OPENAI_BASE_URL
        self.model = config.DALL_E_MODEL
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is not set")
    
    def _build_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        style: str = "vivid",
        quality: str = "standard",
        n: int = 1,
        **kwargs
    ) -> Tuple[bool, str, str]:
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "n": n,
                "size": size,
                "quality": quality,
                "style": style,
                "response_format": "b64_json"
            }
            
            response = requests.post(
                f"{self.base_url}/images/generations",
                headers=self._build_headers(),
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            
            result = response.json()
            
            if "data" in result and len(result["data"]) > 0:
                b64_json = result["data"][0].get("b64_json")
                if b64_json:
                    image_data = base64.b64decode(b64_json)
                    image_path = self._save_image(image_data)
                    return True, image_path, "图像生成成功"
                else:
                    url = result["data"][0].get("url", "")
                    return True, url, "返回图像 URL"
            
            return False, "", "图像生成失败，无返回数据"
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP 错误: {e.response.status_code}"
            try:
                error_data = e.response.json()
                if "error" in error_data:
                    error_msg = f"API 错误: {error_data['error'].get('message', str(e))}"
            except:
                pass
            return False, "", error_msg
            
        except Exception as e:
            return False, "", f"图像生成失败: {str(e)}"


class StabilityAIGenerator(BaseImageGenerator):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.STABILITY_API_KEY
        self.base_url = base_url or config.STABILITY_BASE_URL
        
        if not self.api_key:
            raise ValueError("STABILITY_API_KEY is not set")
    
    def _build_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }
    
    def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        style_preset: str = "photographic",
        **kwargs
    ) -> Tuple[bool, str, str]:
        try:
            width, height = map(int, size.split("x"))
            
            payload = {
                "text_prompts": [
                    {
                        "text": prompt,
                        "weight": 1.0
                    }
                ],
                "cfg_scale": 7,
                "height": height,
                "width": width,
                "samples": 1,
                "steps": 30,
                "style_preset": style_preset
            }
            
            response = requests.post(
                f"{self.base_url}/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image",
                headers=self._build_headers(),
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            
            result = response.json()
            
            if "artifacts" in result and len(result["artifacts"]) > 0:
                b64_image = result["artifacts"][0].get("base64")
                if b64_image:
                    image_data = base64.b64decode(b64_image)
                    image_path = self._save_image(image_data)
                    return True, image_path, "图像生成成功"
            
            return False, "", "图像生成失败，无返回数据"
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP 错误: {e.response.status_code}"
            try:
                error_data = e.response.json()
                if "message" in error_data:
                    error_msg = f"API 错误: {error_data['message']}"
            except:
                pass
            return False, "", error_msg
            
        except Exception as e:
            return False, "", f"图像生成失败: {str(e)}"


class QwenWanXGenerator(BaseImageGenerator):
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.QWEN_API_KEY
        self.base_url = base_url or "https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis"
        self.model = config.QWEN_IMAGE_MODEL
        
        if not self.api_key:
            raise ValueError("QWEN_API_KEY is not set")
    
    def _build_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable"
        }
    
    def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        style: str = "<photography>",
        **kwargs
    ) -> Tuple[bool, str, str]:
        try:
            width, height = map(int, size.split("x"))
            
            payload = {
                "model": self.model,
                "input": {
                    "prompt": prompt
                },
                "parameters": {
                    "style": style,
                    "size": size,
                    "n": 1
                }
            }
            
            response = requests.post(
                self.base_url,
                headers=self._build_headers(),
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            task_id = result.get("output", {}).get("task_id")
            if not task_id:
                return False, "", "创建任务失败"
            
            return self._wait_for_task(task_id)
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP 错误: {e.response.status_code}"
            try:
                error_data = e.response.json()
                if "message" in error_data:
                    error_msg = f"API 错误: {error_data['message']}"
            except:
                pass
            return False, "", error_msg
            
        except Exception as e:
            return False, "", f"图像生成失败: {str(e)}"
    
    def _wait_for_task(self, task_id: str, max_attempts: int = 30, interval: int = 5) -> Tuple[bool, str, str]:
        import time
        
        status_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        for attempt in range(max_attempts):
            try:
                response = requests.get(status_url, headers=headers, timeout=10)
                response.raise_for_status()
                
                result = response.json()
                status = result.get("output", {}).get("task_status")
                
                if status == "SUCCEEDED":
                    results = result.get("output", {}).get("results", [])
                    if results:
                        image_url = results[0].get("url")
                        if image_url:
                            image_response = requests.get(image_url, timeout=60)
                            image_response.raise_for_status()
                            image_path = self._save_image(image_response.content)
                            return True, image_path, "图像生成成功"
                    return False, "", "任务完成但无图像数据"
                    
                elif status == "FAILED":
                    error_msg = result.get("output", {}).get("message", "任务失败")
                    return False, "", error_msg
                
                time.sleep(interval)
                
            except Exception as e:
                return False, "", f"轮询任务状态失败: {str(e)}"
        
        return False, "", "任务超时"


class ImageGeneratorFactory:
    _generators = {
        "openai": OpenAIDALLEGenerator,
        "dalle": OpenAIDALLEGenerator,
        "stability": StabilityAIGenerator,
        "stabilityai": StabilityAIGenerator,
        "qwen": QwenWanXGenerator,
        "wanx": QwenWanXGenerator,
        "aliyun": QwenWanXGenerator,
    }
    
    @classmethod
    def get_available_providers(cls) -> list:
        return list(cls._generators.keys())
    
    @classmethod
    def create_generator(cls, provider: Optional[str] = None) -> BaseImageGenerator:
        provider = provider or config.DEFAULT_IMAGE_PROVIDER
        
        if provider not in cls._generators:
            raise ValueError(
                f"不支持的图像生成提供商: {provider}。"
                f"支持的提供商: {cls.get_available_providers()}"
            )
        
        generator_class = cls._generators[provider]
        
        try:
            return generator_class()
        except ValueError as e:
            raise ValueError(
                f"无法创建 {provider} 图像生成器: {str(e)}\n"
                f"请检查 .env 文件中是否正确配置了相应的 API 密钥。"
            )
    
    @classmethod
    def is_available(cls, provider: Optional[str] = None) -> bool:
        provider = provider or config.DEFAULT_IMAGE_PROVIDER
        
        if not config.ENABLE_IMAGE_GENERATION:
            return False
        
        try:
            cls.create_generator(provider)
            return True
        except:
            return False


def generate_tryon_image(
    prompt: str,
    provider: Optional[str] = None,
    **kwargs
) -> Tuple[bool, str, str]:
    if not config.ENABLE_IMAGE_GENERATION:
        return False, "", "图像生成功能未启用，请在 .env 中设置 ENABLE_IMAGE_GENERATION=true"
    
    try:
        generator = ImageGeneratorFactory.create_generator(provider)
        return generator.generate_image(prompt, **kwargs)
    except Exception as e:
        return False, "", f"创建图像生成器失败: {str(e)}"


def build_tryon_prompt(
    person_description: str,
    clothing_description: str,
    style: str = "photorealistic"
) -> str:
    prompt_parts = []
    
    if style == "photorealistic":
        prompt_parts.append("A photorealistic full-body photograph of a person")
    elif style == "fashion":
        prompt_parts.append("A high-fashion studio photograph of a person")
    else:
        prompt_parts.append("A photograph of a person")
    
    prompt_parts.append(f"{person_description}")
    
    prompt_parts.append(f"wearing {clothing_description}")
    
    prompt_parts.append("in a well-lit studio setting")
    prompt_parts.append("professional photography, high quality, detailed, sharp focus")
    
    return ", ".join(prompt_parts)
