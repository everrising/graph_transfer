from typing import Dict, Any, Optional, Tuple
from pathlib import Path
import json
import re

from ai_clients import AIClientFactory, BaseAIClient
from config import config


SIZE_SYSTEM_PROMPT = """你是一位专业的服装尺码顾问和形象设计师。你的任务是分析用户的全身照片，根据用户的体型特征推荐合适的服装尺码。

请仔细观察照片中的人物，分析以下特征：
1. 身高比例（与常见物品或环境的相对比例）
2. 体型（瘦弱、标准、健壮、丰满等）
3. 肩宽
4. 胸围/腰围/臀围的大致比例
5. 整体身材特征

根据你的分析，给出以下信息（以JSON格式输出）：
{
    "recommended_size": "推荐的尺码（如：M、L、XL等）",
    "size_analysis": {
        "estimated_height": "估计的身高范围",
        "estimated_weight": "估计的体重范围",
        "body_type": "体型描述",
        "shoulder_width": "肩宽评估（窄/标准/宽）",
        "chest_size": "胸围评估",
        "waist_size": "腰围评估",
        "hip_size": "臀围评估"
    },
    "size_chart": {
        "cn_size": "中国尺码",
        "eu_size": "欧洲尺码",
        "us_size": "美国尺码",
        "chest_cm": "建议胸围(cm)",
        "waist_cm": "建议腰围(cm)",
        "hip_cm": "建议臀围(cm)"
    },
    "suggestions": [
        "穿衣建议1",
        "穿衣建议2"
    ],
    "confidence": 0.8
}

注意事项：
1. 请根据照片中人物的实际特征进行合理推测
2. 如果无法精确判断身高体重，请给出合理的范围
3. 尺码建议要考虑不同品牌可能有差异
4. 给出实用的穿衣搭配建议
"""


class SizeAnalyzer:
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
    
    def analyze_size(
        self, 
        image_path: str,
        user_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        result = {
            "success": False,
            "recommended_size": "",
            "analysis": {},
            "size_chart": {},
            "suggestions": [],
            "confidence": 0.0,
            "raw_response": ""
        }
        
        try:
            additional_info = ""
            if user_info:
                info_parts = []
                if user_info.get("gender"):
                    info_parts.append(f"性别: {user_info['gender']}")
                if user_info.get("height"):
                    info_parts.append(f"身高: {user_info['height']} cm")
                if user_info.get("weight"):
                    info_parts.append(f"体重: {user_info['weight']} kg")
                if user_info.get("age"):
                    info_parts.append(f"年龄: {user_info['age']}岁")
                
                if info_parts:
                    additional_info = f"\n\n用户提供的额外信息：\n{'; '.join(info_parts)}"
            
            prompt = f"""请分析这张全身照片中的人物，推荐合适的服装尺码。{additional_info}

请按照以下JSON格式输出你的分析结果：
{{
    "recommended_size": "推荐的尺码（如：M、L、XL等）",
    "size_analysis": {{
        "estimated_height": "估计的身高范围",
        "estimated_weight": "估计的体重范围",
        "body_type": "体型描述",
        "shoulder_width": "肩宽评估",
        "chest_size": "胸围评估",
        "waist_size": "腰围评估",
        "hip_size": "臀围评估"
    }},
    "size_chart": {{
        "cn_size": "中国尺码",
        "eu_size": "欧洲尺码",
        "us_size": "美国尺码",
        "chest_cm": "建议胸围(cm)",
        "waist_cm": "建议腰围(cm)",
        "hip_cm": "建议臀围(cm)"
    }},
    "suggestions": [
        "穿衣建议1",
        "穿衣建议2"
    ],
    "confidence": 0.8
}}"""
            
            response = self.ai_client.analyze_image(
                image_path=image_path,
                prompt=prompt,
                system_prompt=SIZE_SYSTEM_PROMPT
            )
            
            result["raw_response"] = response
            
            parsed = self._parse_json_response(response)
            
            if parsed:
                result["success"] = True
                result["recommended_size"] = parsed.get("recommended_size", "")
                result["analysis"] = parsed.get("size_analysis", {})
                result["size_chart"] = parsed.get("size_chart", {})
                result["suggestions"] = parsed.get("suggestions", [])
                result["confidence"] = parsed.get("confidence", 0.5)
            else:
                result["success"] = True
                result["recommended_size"] = "无法解析JSON，请查看原始响应"
                result["analysis"] = {"raw_text": response}
            
        except Exception as e:
            result["success"] = False
            result["analysis"] = {"error": str(e)}
        
        return result
    
    def format_size_result(self, result: Dict[str, Any]) -> str:
        if not result["success"]:
            return f"❌ 尺码分析失败：{result.get('analysis', {}).get('error', '未知错误')}"
        
        lines = []
        lines.append("=" * 50)
        lines.append("📏 服装尺码分析结果")
        lines.append("=" * 50)
        lines.append("")
        
        if result.get("recommended_size"):
            lines.append(f"⭐ 推荐尺码：{result['recommended_size']}")
            lines.append("")
        
        analysis = result.get("analysis", {})
        if analysis and "raw_text" not in analysis:
            lines.append("📊 体型分析：")
            if analysis.get("estimated_height"):
                lines.append(f"   • 估计身高：{analysis['estimated_height']}")
            if analysis.get("estimated_weight"):
                lines.append(f"   • 估计体重：{analysis['estimated_weight']}")
            if analysis.get("body_type"):
                lines.append(f"   • 体型：{analysis['body_type']}")
            if analysis.get("shoulder_width"):
                lines.append(f"   • 肩宽：{analysis['shoulder_width']}")
            lines.append("")
        
        size_chart = result.get("size_chart", {})
        if size_chart:
            lines.append("📐 尺码对照表：")
            if size_chart.get("cn_size"):
                lines.append(f"   • 中国尺码：{size_chart['cn_size']}")
            if size_chart.get("eu_size"):
                lines.append(f"   • 欧洲尺码：{size_chart['eu_size']}")
            if size_chart.get("us_size"):
                lines.append(f"   • 美国尺码：{size_chart['us_size']}")
            if size_chart.get("chest_cm"):
                lines.append(f"   • 建议胸围：{size_chart['chest_cm']}")
            if size_chart.get("waist_cm"):
                lines.append(f"   • 建议腰围：{size_chart['waist_cm']}")
            if size_chart.get("hip_cm"):
                lines.append(f"   • 建议臀围：{size_chart['hip_cm']}")
            lines.append("")
        
        suggestions = result.get("suggestions", [])
        if suggestions:
            lines.append("💡 穿衣建议：")
            for i, suggestion in enumerate(suggestions, 1):
                lines.append(f"   {i}. {suggestion}")
            lines.append("")
        
        confidence = result.get("confidence", 0)
        lines.append(f"📊 分析置信度：{confidence:.0%}")
        lines.append("")
        lines.append("=" * 50)
        
        return "\n".join(lines)


def analyze_clothing_size(
    image_path: str,
    user_info: Optional[Dict[str, Any]] = None
) -> Tuple[Dict[str, Any], str]:
    analyzer = SizeAnalyzer()
    result = analyzer.analyze_size(image_path, user_info)
    formatted = analyzer.format_size_result(result)
    return result, formatted
