from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Union
import base64
from pathlib import Path


class BaseAIClient(ABC):
    @abstractmethod
    def generate_text(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        pass
    
    @abstractmethod
    def analyze_image(
        self, 
        image_path: Union[str, Path], 
        prompt: str,
        **kwargs
    ) -> str:
        pass
    
    @abstractmethod
    def generate_image_with_person(
        self,
        person_image_path: Union[str, Path],
        clothing_description: str,
        **kwargs
    ) -> str:
        pass
    
    def _encode_image(self, image_path: Union[str, Path]) -> str:
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")
    
    def _get_image_mime_type(self, image_path: Union[str, Path]) -> str:
        path = Path(image_path)
        ext = path.suffix.lower()
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.gif': 'image/gif'
        }
        return mime_types.get(ext, 'image/jpeg')
