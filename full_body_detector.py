from typing import Tuple, Optional, Dict, Any
from pathlib import Path
import json
import re

from ai_clients import AIClientFactory, BaseAIClient
from config import config


FULL_BODY_DETECT_SYSTEM_PROMPT = """你是一位专业的照片审核员。你的任务是判断一张照片是否是完整的全身照。

什么是完整的全身照：
1. 照片中清晰可见人物的从头到脚
2. 头部（包括脸部）完全可见
3. 躯干（肩膀、胸部、腰部、臀部）完全可见
4. 腿部（大腿、小腿、脚踝/脚部）完全可见
5. 人物在照片中的比例合适，身体占据照片的主要部分

什么不是完整的全身照：
- 只有上半身（没有腿）
- 只有下半身（没有头）
- 头部被裁剪
- 脚部被裁剪
- 人物距离太远，无法看清细节
- 多人合影（需要单人照）

请以 JSON 格式输出你的判断结果：
{
    "is_full_body": true/false,
    "confidence": 0.0-1.0,
    "reason": "详细说明为什么是或不是全身照",
    "missing_parts": ["缺失的身体部位列表，如果是全身照则为空数组"],
    "suggestions": ["如果不是全身照，给出改进建议"]
}
"""


class FullBodyDetector:
    def __init__(self, ai_client: Optional[BaseAIClient] = None):
        self.ai_client = ai_client or AIClientFactory.create_client_with_visual()
    
    def _parse_json_response(self, response: str) -> Optional[Dict[str, Any]]:
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return None
    
    def detect(self, image_path: str) -> Dict[str, Any]:
        result = {
            "is_full_body": False,
            "confidence": 0.0,
            "message": "",
            "details": {}
        }
        
        try:
            prompt = """请仔细分析这张照片，判断是否是完整的全身照。

请检查以下内容：
1. 头部（脸部）是否完整可见？
2. 肩膀和躯干是否完整可见？
3. 腿部（大腿、小腿）是否完整可见？
4. 脚踝或脚部是否可见？
5. 人物是否是单人照？
6. 人物在照片中的比例是否合适？

请以 JSON 格式输出你的判断结果：
{
    "is_full_body": true/false,
    "confidence": 0.0-1.0,
    "reason": "详细说明判断理由",
    "missing_parts": ["缺失的部位"],
    "suggestions": ["改进建议"]
}"""
            
            response = self.ai_client.analyze_image(
                image_path=image_path,
                prompt=prompt,
                system_prompt=FULL_BODY_DETECT_SYSTEM_PROMPT
            )
            
            parsed = self._parse_json_response(response)
            
            if parsed:
                is_full_body = parsed.get("is_full_body", False)
                confidence = parsed.get("confidence", 0.5)
                reason = parsed.get("reason", "")
                missing_parts = parsed.get("missing_parts", [])
                suggestions = parsed.get("suggestions", [])
                
                result["details"]["ai_analysis"] = parsed
                result["details"]["raw_response"] = response
                
                if is_full_body:
                    result["is_full_body"] = True
                    result["confidence"] = confidence
                    result["message"] = f"✅ 检测通过：这是一张完整的全身照\n\n分析结果：{reason}"
                else:
                    result["is_full_body"] = False
                    result["confidence"] = 0.0
                    
                    message_parts = ["❌ 检测不通过：这不是一张完整的全身照"]
                    message_parts.append(f"\n分析结果：{reason}")
                    
                    if missing_parts:
                        message_parts.append(f"\n检测到缺失的部位：{', '.join(missing_parts)}")
                    
                    if suggestions:
                        message_parts.append("\n建议：")
                        for i, suggestion in enumerate(suggestions, 1):
                            message_parts.append(f"   {i}. {suggestion}")
                    
                    message_parts.append("\n请上传一张包含从头到脚完整身体的单人照。")
                    
                    result["message"] = "\n".join(message_parts)
            else:
                result["is_full_body"] = False
                result["message"] = f"❌ AI 分析结果无法解析，请重试。\n\n原始响应：{response[:500]}"
                result["details"]["raw_response"] = response
            
        except ConnectionError as e:
            result["message"] = (
                f"❌ 网络连接错误：无法连接到 AI 服务器\n\n"
                f"错误详情：{str(e)}\n\n"
                f"💡 可能的解决方案：\n"
                f"1. 检查您的网络连接是否正常\n"
                f"2. 检查防火墙或代理设置\n"
                f"3. 稍后重试（网络可能暂时不稳定）\n"
                f"4. 检查您的 API 密钥是否正确配置"
            )
            result["details"]["error"] = str(e)
            result["details"]["error_type"] = "connection"
        
        except TimeoutError as e:
            result["message"] = (
                f"❌ 请求超时：AI 服务器响应太慢\n\n"
                f"错误详情：{str(e)}\n\n"
                f"💡 可能的解决方案：\n"
                f"1. 稍后重试（服务器可能繁忙）\n"
                f"2. 检查您的网络速度\n"
                f"3. 减少图片大小后再试"
            )
            result["details"]["error"] = str(e)
            result["details"]["error_type"] = "timeout"
        
        except PermissionError as e:
            result["message"] = (
                f"❌ API 密钥无效：无法访问 AI 服务\n\n"
                f"错误详情：{str(e)}\n\n"
                f"💡 可能的解决方案：\n"
                f"1. 检查您的通义千问 API 密钥是否正确\n"
                f"2. 在阿里云控制台查看 API 密钥状态\n"
                f"3. 确保账户有足够的余额"
            )
            result["details"]["error"] = str(e)
            result["details"]["error_type"] = "permission"
        
        except Exception as e:
            result["message"] = (
                f"❌ 检测过程中出现错误\n\n"
                f"错误详情：{str(e)}\n\n"
                f"💡 建议：\n"
                f"1. 稍后重试\n"
                f"2. 检查图片格式是否支持（JPG、PNG、WebP）\n"
                f"3. 检查图片文件是否损坏"
            )
            result["details"]["error"] = str(e)
            result["details"]["error_type"] = "unknown"
        
        return result


def validate_full_body_image(image_path: str) -> Tuple[bool, str, Dict[str, Any]]:
    detector = FullBodyDetector()
    result = detector.detect(image_path)
    return result["is_full_body"], result["message"], result["details"]
