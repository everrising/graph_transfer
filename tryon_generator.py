import re
import requests
from typing import Dict, Any, Optional, Tuple
from pathlib import Path
from urllib.parse import urlparse
import base64

from ai_clients import AIClientFactory, BaseAIClient
from config import config

try:
    from image_generator import (
        ImageGeneratorFactory,
        generate_tryon_image,
        build_tryon_prompt
    )
    IMAGE_GENERATION_AVAILABLE = True
except ImportError:
    IMAGE_GENERATION_AVAILABLE = False


TRYNON_SYSTEM_PROMPT = """你是一位专业的虚拟试穿顾问和时尚设计师。你的任务是根据用户的照片和衣服描述，想象并描述用户穿上这件衣服后的效果。

请仔细观察照片中的人物，结合衣服描述，给出详细的试穿效果描述。

输出要求：
1. 首先给出整体印象评分（1-10分）
2. 详细描述穿上衣服后的视觉效果
3. 给出尺码是否合适的判断
4. 给出搭配建议和改进建议
5. 用生动的语言描述，让用户能想象自己穿上这件衣服的样子
"""

CLOTHING_IMAGE_ANALYSIS_PROMPT = """你是一位专业的服装分析师。请仔细分析这张衣服图片，提取以下关键信息：

1. 衣服类型（如：T恤、衬衫、连衣裙、外套、裤子、裙子等）
2. 颜色
3. 材质
4. 风格（如：休闲、正式、运动、时尚、复古等）
5. 适合的季节
6. 主要特征和设计细节

请以JSON格式输出你的分析结果：
{
    "clothing_name": "衣服名称（简短描述）",
    "clothing_type": "衣服类型",
    "clothing_color": "颜色",
    "clothing_material": "材质",
    "clothing_style": "风格",
    "suitable_season": "适合季节",
    "clothing_description": "详细描述（50-100字）",
    "key_features": ["特征1", "特征2", "特征3"]
}
"""

TRYON_WITH_IMAGES_PROMPT = """你是一位专业的虚拟试穿顾问和时尚设计师。现在有两张图片：
1. 人物照片（全身照）
2. 衣服照片

请仔细观察这两张图片，想象并描述这个人物穿上这件衣服后的视觉效果。

请详细分析：
1. 人物的体型特征和气质
2. 衣服的款式、颜色、风格
3. 这件衣服是否适合这个人
4. 穿上后的整体视觉效果
5. 可能的搭配建议

请用生动的语言描述试穿效果，让用户能够想象自己穿上这件衣服的样子。

输出要求：
1. 首先给出整体印象评分（1-10分）
2. 详细描述穿上衣服后的视觉效果
3. 给出尺码是否合适的判断
4. 给出搭配建议和改进建议
"""

IMAGE_GENERATION_PROMPT = """你是一位专业的时尚摄影师和图像描述专家。请根据以下信息，生成一个非常详细的图像生成提示词（英文），用于生成人物穿上这件衣服的真实感照片。

人物照片分析结果：
{person_analysis}

衣服信息：
{clothing_info}

请生成一个详细的英文提示词，包含以下要素：
1. 人物的体型、外貌、姿态描述
2. 衣服的详细描述（颜色、款式、材质、风格）
3. 场景和光线设置（工作室灯光、专业摄影）
4. 画质要求（高分辨率、真实感、细节丰富）
5. 构图要求（全身照、自然姿态）

只输出英文提示词，不要包含其他解释。
"""


class TryOnGenerator:
    def __init__(self, ai_client: Optional[BaseAIClient] = None):
        self.ai_client = ai_client or AIClientFactory.create_client_with_visual()
        self.image_generator = None
        
        if IMAGE_GENERATION_AVAILABLE and config.ENABLE_IMAGE_GENERATION:
            try:
                self.image_generator = ImageGeneratorFactory.create_generator()
            except Exception as e:
                print(f"图像生成器初始化失败: {e}")
                self.image_generator = None
    
    def is_url(self, input_str: str) -> bool:
        try:
            result = urlparse(input_str)
            return all([result.scheme, result.netloc])
        except ValueError:
            return False
    
    def extract_clothing_from_url(self, url: str) -> Dict[str, Any]:
        result = {
            "success": False,
            "clothing_description": "",
            "clothing_name": "",
            "clothing_type": "",
            "clothing_color": "",
            "raw_content": ""
        }
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            html_content = response.text
            
            titles = re.findall(r'<title[^>]*>([^<]+)</title>', html_content, re.IGNORECASE)
            if titles:
                result["clothing_name"] = titles[0].strip()
            
            meta_descriptions = re.findall(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', html_content, re.IGNORECASE)
            if meta_descriptions:
                result["clothing_description"] = meta_descriptions[0].strip()
            
            og_titles = re.findall(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html_content, re.IGNORECASE)
            if og_titles:
                result["clothing_name"] = og_titles[0].strip()
            
            og_descriptions = re.findall(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', html_content, re.IGNORECASE)
            if og_descriptions:
                result["clothing_description"] = og_descriptions[0].strip()
            
            result["raw_content"] = html_content[:5000]
            result["success"] = bool(result["clothing_name"] or result["clothing_description"])
            
            if not result["clothing_description"]:
                result["clothing_description"] = result["clothing_name"]
            
        except Exception as e:
            result["clothing_description"] = f"无法解析链接，请手动描述衣服：{str(e)}"
        
        return result
    
    def analyze_clothing_with_ai(
        self, 
        clothing_input: str,
        is_url: bool = False
    ) -> Dict[str, Any]:
        result = {
            "success": False,
            "clothing_description": "",
            "clothing_name": "",
            "clothing_type": "",
            "clothing_color": "",
            "clothing_material": "",
            "clothing_style": "",
            "suggested_size": ""
        }
        
        try:
            if is_url:
                url_info = self.extract_clothing_from_url(clothing_input)
                clothing_description = url_info["clothing_description"] or clothing_input
                result["clothing_name"] = url_info["clothing_name"]
            else:
                clothing_description = clothing_input
            
            prompt = f"""请分析以下衣服描述，提取关键信息并以JSON格式输出：

衣服描述：{clothing_description}

请输出以下信息：
{{
    "clothing_name": "衣服名称",
    "clothing_type": "衣服类型（如：T恤、衬衫、连衣裙、外套、裤子等）",
    "clothing_color": "衣服颜色",
    "clothing_material": "衣服材质",
    "clothing_style": "衣服风格（如：休闲、正式、运动、时尚等）",
    "suitable_season": "适合季节",
    "key_features": ["特征1", "特征2"]
}}"""
            
            response = self.ai_client.generate_text(
                prompt=prompt,
                system_prompt="你是一位专业的服装分析师。请根据描述提取衣服的关键信息。"
            )
            
            import json
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    result.update(parsed)
                    result["clothing_description"] = clothing_description
                    result["success"] = True
                except json.JSONDecodeError:
                    result["clothing_description"] = clothing_description
                    result["success"] = True
            else:
                result["clothing_description"] = clothing_description
                result["success"] = True
            
        except Exception as e:
            result["clothing_description"] = clothing_input if not is_url else clothing_input
            result["success"] = True
        
        return result
    
    def analyze_person_image(
        self,
        person_image_path: str
    ) -> Dict[str, Any]:
        result = {
            "success": False,
            "gender": "",
            "estimated_age": "",
            "body_type": "",
            "height_estimate": "",
            "appearance_description": "",
            "posture": "",
            "raw_response": ""
        }
        
        try:
            prompt = """请仔细分析这张人物照片，提取以下信息：

1. 性别（男/女/不确定）
2. 估计年龄范围
3. 体型描述（瘦弱、标准、健壮、丰满等）
4. 估计身高范围
5. 外貌特征描述（面部特征、发型等）
6. 姿态描述（站姿、表情等）

请以JSON格式输出：
{
    "gender": "性别",
    "estimated_age": "年龄范围",
    "body_type": "体型",
    "height_estimate": "身高估计",
    "appearance_description": "外貌描述",
    "posture": "姿态描述"
}"""
            
            response = self.ai_client.analyze_image(
                image_path=person_image_path,
                prompt=prompt,
                system_prompt="你是一位专业的人物分析师。请仔细分析照片中的人物特征。"
            )
            
            result["raw_response"] = response
            
            import json
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    result.update(parsed)
                    result["success"] = True
                except json.JSONDecodeError:
                    result["appearance_description"] = response
                    result["success"] = True
            else:
                result["appearance_description"] = response
                result["success"] = True
            
        except Exception as e:
            result["appearance_description"] = f"无法分析人物照片：{str(e)}"
            result["success"] = False
        
        return result
    
    def generate_image_generation_prompt(
        self,
        person_analysis: Dict[str, Any],
        clothing_info: Dict[str, Any]
    ) -> str:
        try:
            person_desc = json.dumps(person_analysis, ensure_ascii=False, indent=2)
            clothing_desc = json.dumps(clothing_info, ensure_ascii=False, indent=2)
            
            prompt = IMAGE_GENERATION_PROMPT.format(
                person_analysis=person_desc,
                clothing_info=clothing_desc
            )
            
            response = self.ai_client.generate_text(
                prompt=prompt,
                system_prompt="你是一位专业的图像提示词专家。请生成详细的英文图像生成提示词。",
                temperature=0.8
            )
            
            return response.strip()
        except Exception as e:
            clothing_name = clothing_info.get("clothing_name", "clothing")
            clothing_color = clothing_info.get("clothing_color", "")
            clothing_style = clothing_info.get("clothing_style", "")
            
            return f"A photorealistic full-body photo of a person wearing {clothing_color} {clothing_style} {clothing_name}, professional studio lighting, high quality, detailed, sharp focus, natural pose"
    
    def generate_tryon_image(
        self,
        person_analysis: Dict[str, Any],
        clothing_info: Dict[str, Any],
        style: str = "photorealistic"
    ) -> Tuple[bool, str, str]:
        if not self.image_generator:
            return False, "", "图像生成功能未启用或不可用"
        
        try:
            image_prompt = self.generate_image_generation_prompt(person_analysis, clothing_info)
            
            if style == "photorealistic":
                size = "1024x1792"
                style_preset = "vivid"
            elif style == "fashion":
                size = "1024x1024"
                style_preset = "vivid"
            else:
                size = "1024x1024"
                style_preset = "vivid"
            
            success, image_path, message = self.image_generator.generate_image(
                prompt=image_prompt,
                size=size,
                style=style_preset
            )
            
            return success, image_path, message
            
        except Exception as e:
            return False, "", f"图像生成失败: {str(e)}"
    
    def generate_tryon_effect(
        self,
        person_image_path: str,
        clothing_description: str,
        size_analysis: Optional[Dict[str, Any]] = None,
        clothing_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        result = {
            "success": False,
            "overall_score": 0,
            "visual_description": "",
            "size_fit": "",
            "style_match": "",
            "suggestions": [],
            "raw_response": "",
            "generated_image_path": "",
            "image_generation_message": ""
        }
        
        try:
            additional_info = ""
            
            if size_analysis and size_analysis.get("success"):
                recommended_size = size_analysis.get("recommended_size", "")
                if recommended_size:
                    additional_info += f"\n\n用户推荐尺码：{recommended_size}"
                
                analysis = size_analysis.get("analysis", {})
                if analysis:
                    body_type = analysis.get("body_type", "")
                    if body_type:
                        additional_info += f"\n用户体型：{body_type}"
            
            if clothing_info:
                clothing_type = clothing_info.get("clothing_type", "")
                clothing_color = clothing_info.get("clothing_color", "")
                clothing_style = clothing_info.get("clothing_style", "")
                
                if clothing_type:
                    additional_info += f"\n衣服类型：{clothing_type}"
                if clothing_color:
                    additional_info += f"\n衣服颜色：{clothing_color}"
                if clothing_style:
                    additional_info += f"\n衣服风格：{clothing_style}"
            
            prompt = f"""请分析这张人物照片，并根据以下衣服描述，想象并描述这个人穿上这件衣服后的效果。

衣服描述：{clothing_description}
{additional_info}

请以详细、生动的语言描述试穿效果，包括：
1. 整体视觉效果和协调度
2. 衣服的尺码是否合身
3. 衣服的颜色、款式是否适合这个人的气质
4. 可能的搭配建议
5. 整体评分（1-10分）

请用中文回答，语言要生动具体，让用户能够想象自己穿上这件衣服的样子。"""
            
            response = self.ai_client.analyze_image(
                image_path=person_image_path,
                prompt=prompt,
                system_prompt=TRYNON_SYSTEM_PROMPT
            )
            
            result["raw_response"] = response
            
            score_match = re.search(r'(\d+)[\s]*分|评分[\s:：]*(\d+)', response)
            if score_match:
                score = int(score_match.group(1) or score_match.group(2))
                result["overall_score"] = min(max(score, 1), 10)
            else:
                result["overall_score"] = 7
            
            result["visual_description"] = response
            result["success"] = True
            
            if re.search(r'[合适合身正好匹配]', response):
                result["size_fit"] = "合身"
            elif re.search(r'[宽大小略大偏松]', response):
                result["size_fit"] = "偏大"
            elif re.search(r'[紧小略小偏紧]', response):
                result["size_fit"] = "偏小"
            else:
                result["size_fit"] = "需要根据实际尺码调整"
            
            style_keywords = {
                "适合": "很适合",
                "搭配": "搭配良好",
                "协调": "风格协调",
                "时尚": "时尚感强",
                "优雅": "优雅大方"
            }
            
            for keyword, desc in style_keywords.items():
                if keyword in response:
                    result["style_match"] = desc
                    break
            else:
                result["style_match"] = "效果一般"
            
            suggestions = re.findall(r'[建议提示提醒][：:]\s*([^\n。]+)', response)
            if suggestions:
                result["suggestions"] = [s.strip() for s in suggestions]
            else:
                result["suggestions"] = [
                    "建议根据实际尺码选择合适的尺寸",
                    "可以考虑搭配相应的配饰提升整体效果"
                ]
            
            if self.image_generator and config.ENABLE_IMAGE_GENERATION:
                person_analysis = self.analyze_person_image(person_image_path)
                
                if clothing_info is None:
                    clothing_info = {
                        "clothing_name": clothing_description,
                        "clothing_description": clothing_description
                    }
                
                img_success, img_path, img_msg = self.generate_tryon_image(
                    person_analysis=person_analysis,
                    clothing_info=clothing_info
                )
                
                result["generated_image_path"] = img_path
                result["image_generation_message"] = img_msg
                
                if not img_success:
                    print(f"图像生成警告: {img_msg}")
            
        except Exception as e:
            result["visual_description"] = f"生成试穿效果时出现错误：{str(e)}"
            result["success"] = False
        
        return result
    
    def analyze_clothing_image(
        self,
        clothing_image_path: str
    ) -> Dict[str, Any]:
        result = {
            "success": False,
            "clothing_name": "",
            "clothing_type": "",
            "clothing_color": "",
            "clothing_material": "",
            "clothing_style": "",
            "suitable_season": "",
            "clothing_description": "",
            "key_features": [],
            "raw_response": ""
        }
        
        try:
            prompt = """请仔细分析这张衣服图片，提取以下关键信息：

1. 衣服类型（如：T恤、衬衫、连衣裙、外套、裤子、裙子等）
2. 颜色
3. 材质
4. 风格（如：休闲、正式、运动、时尚、复古等）
5. 适合的季节
6. 主要特征和设计细节

请以JSON格式输出你的分析结果：
{
    "clothing_name": "衣服名称（简短描述）",
    "clothing_type": "衣服类型",
    "clothing_color": "颜色",
    "clothing_material": "材质",
    "clothing_style": "风格",
    "suitable_season": "适合季节",
    "clothing_description": "详细描述（50-100字）",
    "key_features": ["特征1", "特征2", "特征3"]
}"""
            
            response = self.ai_client.analyze_image(
                image_path=clothing_image_path,
                prompt=prompt,
                system_prompt=CLOTHING_IMAGE_ANALYSIS_PROMPT
            )
            
            result["raw_response"] = response
            
            import json
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    result.update(parsed)
                    result["success"] = True
                except json.JSONDecodeError:
                    result["clothing_description"] = response
                    result["success"] = True
            else:
                result["clothing_description"] = response
                result["success"] = True
            
            if not result["clothing_description"]:
                result["clothing_description"] = "上传的衣服"
            
        except Exception as e:
            result["clothing_description"] = f"无法分析衣服图片：{str(e)}"
            result["success"] = False
        
        return result
    
    def generate_tryon_effect_with_clothing_image(
        self,
        person_image_path: str,
        clothing_image_path: str,
        clothing_description: str,
        size_analysis: Optional[Dict[str, Any]] = None,
        clothing_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        result = {
            "success": False,
            "overall_score": 0,
            "visual_description": "",
            "size_fit": "",
            "style_match": "",
            "suggestions": [],
            "raw_response": "",
            "clothing_analysis": {},
            "generated_image_path": "",
            "image_generation_message": ""
        }
        
        try:
            if clothing_info is None:
                clothing_info = self.analyze_clothing_image(clothing_image_path)
            
            result["clothing_analysis"] = clothing_info
            
            if clothing_info.get("clothing_description"):
                clothing_description = clothing_info["clothing_description"]
            
            additional_info = ""
            
            if size_analysis and size_analysis.get("success"):
                recommended_size = size_analysis.get("recommended_size", "")
                if recommended_size:
                    additional_info += f"\n用户推荐尺码：{recommended_size}"
                
                analysis = size_analysis.get("analysis", {})
                if analysis:
                    body_type = analysis.get("body_type", "")
                    if body_type:
                        additional_info += f"\n用户体型：{body_type}"
            
            if clothing_info:
                clothing_type = clothing_info.get("clothing_type", "")
                clothing_color = clothing_info.get("clothing_color", "")
                clothing_style = clothing_info.get("clothing_style", "")
                
                if clothing_type:
                    additional_info += f"\n衣服类型：{clothing_type}"
                if clothing_color:
                    additional_info += f"\n衣服颜色：{clothing_color}"
                if clothing_style:
                    additional_info += f"\n衣服风格：{clothing_style}"
            
            prompt = f"""请仔细观察这张人物照片，并想象这个人穿上描述中的衣服后的效果。

衣服描述：{clothing_description}
{additional_info}

请详细分析：
1. 人物的体型特征和气质
2. 这件衣服是否适合这个人
3. 穿上后的整体视觉效果和协调度
4. 衣服的尺码是否合身
5. 可能的搭配建议
6. 整体评分（1-10分）

请用生动的语言描述试穿效果，让用户能够想象自己穿上这件衣服的样子。
"""
            
            response = self.ai_client.analyze_image(
                image_path=person_image_path,
                prompt=prompt,
                system_prompt=TRYON_WITH_IMAGES_PROMPT
            )
            
            result["raw_response"] = response
            
            score_match = re.search(r'(\d+)[\s]*分|评分[\s:：]*(\d+)', response)
            if score_match:
                score = int(score_match.group(1) or score_match.group(2))
                result["overall_score"] = min(max(score, 1), 10)
            else:
                result["overall_score"] = 7
            
            result["visual_description"] = response
            result["success"] = True
            
            if re.search(r'[合适合身正好匹配]', response):
                result["size_fit"] = "合身"
            elif re.search(r'[宽大小略大偏松]', response):
                result["size_fit"] = "偏大"
            elif re.search(r'[紧小略小偏紧]', response):
                result["size_fit"] = "偏小"
            else:
                result["size_fit"] = "需要根据实际尺码调整"
            
            style_keywords = {
                "适合": "很适合",
                "搭配": "搭配良好",
                "协调": "风格协调",
                "时尚": "时尚感强",
                "优雅": "优雅大方"
            }
            
            for keyword, desc in style_keywords.items():
                if keyword in response:
                    result["style_match"] = desc
                    break
            else:
                result["style_match"] = "效果一般"
            
            suggestions = re.findall(r'[建议提示提醒][：:]\s*([^\n。]+)', response)
            if suggestions:
                result["suggestions"] = [s.strip() for s in suggestions]
            else:
                result["suggestions"] = [
                    "建议根据实际尺码选择合适的尺寸",
                    "可以考虑搭配相应的配饰提升整体效果"
                ]
            
            if self.image_generator and config.ENABLE_IMAGE_GENERATION:
                person_analysis = self.analyze_person_image(person_image_path)
                
                img_success, img_path, img_msg = self.generate_tryon_image(
                    person_analysis=person_analysis,
                    clothing_info=clothing_info
                )
                
                result["generated_image_path"] = img_path
                result["image_generation_message"] = img_msg
                
                if not img_success:
                    print(f"图像生成警告: {img_msg}")
            
        except Exception as e:
            result["visual_description"] = f"生成试穿效果时出现错误：{str(e)}"
            result["success"] = False
        
        return result
    
    def format_tryon_result(self, result: Dict[str, Any]) -> str:
        if not result["success"]:
            return f"❌ 试穿效果生成失败：{result.get('visual_description', '未知错误')}"
        
        lines = []
        lines.append("=" * 60)
        lines.append("👗 虚拟试穿效果")
        lines.append("=" * 60)
        lines.append("")
        
        score = result.get("overall_score", 0)
        stars = "⭐" * score + "☆" * (10 - score)
        lines.append(f"📊 整体评分：{score}/10 分  {stars}")
        lines.append("")
        
        size_fit = result.get("size_fit", "")
        if size_fit:
            lines.append(f"📏 尺码合身度：{size_fit}")
        
        style_match = result.get("style_match", "")
        if style_match:
            lines.append(f"✨ 风格匹配度：{style_match}")
        lines.append("")
        
        generated_image = result.get("generated_image_path", "")
        if generated_image:
            lines.append("🖼️ 生成的试穿图片：")
            lines.append(f"   图片路径：{generated_image}")
            lines.append("")
        
        image_msg = result.get("image_generation_message", "")
        if image_msg and not generated_image:
            lines.append(f"ℹ️ 图像生成信息：{image_msg}")
            lines.append("")
        
        lines.append("🎨 试穿效果描述：")
        lines.append("-" * 40)
        visual_desc = result.get("visual_description", "")
        lines.append(visual_desc)
        lines.append("")
        
        suggestions = result.get("suggestions", [])
        if suggestions:
            lines.append("💡 建议：")
            for i, suggestion in enumerate(suggestions, 1):
                lines.append(f"   {i}. {suggestion}")
            lines.append("")
        
        lines.append("=" * 60)
        
        return "\n".join(lines)


def generate_virtual_tryon(
    person_image_path: str,
    clothing_input: str,
    size_analysis: Optional[Dict[str, Any]] = None
) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
    generator = TryOnGenerator()
    
    is_url = generator.is_url(clothing_input)
    
    clothing_info = generator.analyze_clothing_with_ai(clothing_input, is_url=is_url)
    
    clothing_desc = clothing_info.get("clothing_description", clothing_input)
    if not clothing_desc:
        clothing_desc = clothing_input
    
    result = generator.generate_tryon_effect(
        person_image_path=person_image_path,
        clothing_description=clothing_desc,
        size_analysis=size_analysis,
        clothing_info=clothing_info
    )
    
    formatted = generator.format_tryon_result(result)
    
    return result, formatted, clothing_info
