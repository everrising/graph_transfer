from typing import Dict, Any, Optional, Tuple, List
from pathlib import Path
import json
import re

from ai_clients import AIClientFactory, BaseAIClient
from config import config


PRESET_CLOTHING_ITEMS = [
    {
        "name": "经典白色休闲衬衫",
        "style": "日常休闲",
        "color": "白色",
        "clothing_type": "衬衫",
        "gender": "中性",
        "season": "春秋",
        "description": "简约百搭的白色衬衫，适合各种场合",
        "price": "¥199",
        "image_url": "",
        "suitable_for": ["职场", "日常", "约会"]
    },
    {
        "name": "修身黑色西装外套",
        "style": "商务正装",
        "color": "黑色",
        "clothing_type": "外套",
        "gender": "中性",
        "season": "春秋冬",
        "description": "经典黑色西装，修身剪裁，提升气质",
        "price": "¥599",
        "image_url": "",
        "suitable_for": ["商务", "正式场合", "面试"]
    },
    {
        "name": "蓝色牛仔外套",
        "style": "休闲时尚",
        "color": "蓝色",
        "clothing_type": "外套",
        "gender": "中性",
        "season": "春秋",
        "description": "复古牛仔外套，百搭单品",
        "price": "¥299",
        "image_url": "",
        "suitable_for": ["日常", "约会", "出游"]
    },
    {
        "name": "运动速干T恤",
        "style": "运动健身",
        "color": "灰色",
        "clothing_type": "T恤",
        "gender": "中性",
        "season": "四季",
        "description": "透气速干面料，适合运动穿着",
        "price": "¥129",
        "image_url": "",
        "suitable_for": ["健身", "运动", "户外"]
    },
    {
        "name": "优雅红色连衣裙",
        "style": "优雅淑女",
        "color": "红色",
        "clothing_type": "连衣裙",
        "gender": "女士",
        "season": "春秋夏",
        "description": "优雅红色连衣裙，彰显女性魅力",
        "price": "¥399",
        "image_url": "",
        "suitable_for": ["约会", "派对", "晚宴"]
    },
    {
        "name": "复古格纹大衣",
        "style": "复古风格",
        "color": "格纹",
        "clothing_type": "大衣",
        "gender": "中性",
        "season": "秋冬",
        "description": "经典格纹设计，保暖又时尚",
        "price": "¥899",
        "image_url": "",
        "suitable_for": ["日常", "通勤", "秋冬"]
    },
    {
        "name": "简约基础款卫衣",
        "style": "简约百搭",
        "color": "黑色",
        "clothing_type": "卫衣",
        "gender": "中性",
        "season": "春秋冬",
        "description": "舒适休闲卫衣，日常必备单品",
        "price": "¥249",
        "image_url": "",
        "suitable_for": ["日常", "休闲", "居家"]
    },
    {
        "name": "街头嘻哈风格外套",
        "style": "街头嘻哈",
        "color": "多色",
        "clothing_type": "外套",
        "gender": "中性",
        "season": "春秋",
        "description": "潮流街头风，个性十足",
        "price": "¥459",
        "image_url": "",
        "suitable_for": ["日常", "出游", "派对"]
    },
    {
        "name": "商务休闲POLO衫",
        "style": "商务休闲",
        "color": "藏青色",
        "clothing_type": "POLO衫",
        "gender": "男士",
        "season": "春夏秋",
        "description": "商务休闲两相宜，气质之选",
        "price": "¥279",
        "image_url": "",
        "suitable_for": ["商务", "日常", "休闲"]
    },
    {
        "name": "甜美碎花连衣裙",
        "style": "甜美优雅",
        "color": "碎花",
        "clothing_type": "连衣裙",
        "gender": "女士",
        "season": "春夏",
        "description": "清新碎花设计，浪漫甜美",
        "price": "¥329",
        "image_url": "",
        "suitable_for": ["约会", "出游", "日常"]
    },
    {
        "name": "机能风工装裤",
        "style": "街头潮流",
        "color": "卡其色",
        "clothing_type": "裤子",
        "gender": "中性",
        "season": "春秋冬",
        "description": "多口袋设计，实用又时尚",
        "price": "¥299",
        "image_url": "",
        "suitable_for": ["日常", "出游", "户外"]
    },
    {
        "name": "羊绒质感针织衫",
        "style": "优雅简约",
        "color": "米色",
        "clothing_type": "针织衫",
        "gender": "中性",
        "season": "春秋冬",
        "description": "柔软舒适，保暖又优雅",
        "price": "¥399",
        "image_url": "",
        "suitable_for": ["日常", "通勤", "约会"]
    }
]


RECOMMENDATION_SYSTEM_PROMPT = """你是一位专业的时尚穿搭顾问和推荐系统专家。你的任务是根据用户的偏好，推荐合适的衣服。

请根据用户提供的以下偏好信息，推荐5-8件合适的衣服：
- 性别倾向
- 适合季节
- 喜欢的风格
- 喜欢的颜色
- 衣服类型
- 预算范围
- 其他描述

每件推荐的衣服需要包含以下信息：
1. name：衣服名称（吸引人的标题）
2. style：衣服风格
3. color：颜色
4. clothing_type：衣服类型
5. gender：适合性别
6. season：适合季节
7. description：详细描述（20-50字）
8. price：价格（合理的价格范围）
9. suitable_for：适合的场合列表

请以JSON格式输出推荐结果，格式如下：
{
    "recommendations": [
        {
            "name": "衣服名称",
            "style": "风格",
            "color": "颜色",
            "clothing_type": "类型",
            "gender": "性别",
            "season": "季节",
            "description": "详细描述",
            "price": "价格",
            "suitable_for": ["场合1", "场合2"]
        }
    ]
}
"""


class ClothingRecommender:
    def __init__(self, ai_client: Optional[BaseAIClient] = None):
        self.ai_client = ai_client or AIClientFactory.create_client()
    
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
    
    def filter_preset_items(self, preferences: Dict[str, Any]) -> List[Dict[str, Any]]:
        filtered = []
        
        gender = preferences.get('gender', '').lower()
        season = preferences.get('season', '').lower()
        style = preferences.get('style', '').lower()
        color = preferences.get('color', '').lower()
        clothing_type = preferences.get('clothing_type', '').lower()
        
        for item in PRESET_CLOTHING_ITEMS:
            score = 0
            
            if gender:
                if gender in item['gender'].lower() or item['gender'] == '中性':
                    score += 2
            
            if season:
                if season in item['season'].lower():
                    score += 2
            
            if style:
                style_terms = [s.strip().lower() for s in style.replace('、', ',').split(',')]
                for term in style_terms:
                    if term and term in item['style'].lower():
                        score += 3
            
            if color:
                color_terms = [c.strip().lower() for c in color.replace('、', ',').split(',')]
                for term in color_terms:
                    if term and term in item['color'].lower():
                        score += 2
            
            if clothing_type:
                type_terms = [t.strip().lower() for t in clothing_type.replace('、', ',').split(',')]
                for term in type_terms:
                    if term and term in item['clothing_type'].lower():
                        score += 3
            
            if score > 0:
                filtered.append({**item, 'match_score': score})
        
        filtered.sort(key=lambda x: x.get('match_score', 0), reverse=True)
        
        if len(filtered) < 3:
            for item in PRESET_CLOTHING_ITEMS:
                if item not in [f for f in filtered]:
                    filtered.append(item)
                    if len(filtered) >= 6:
                        break
        
        for item in filtered:
            if 'match_score' in item:
                del item['match_score']
        
        return filtered[:8]
    
    def recommend_with_ai(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            "success": False,
            "recommendations": [],
            "message": "",
            "raw_response": ""
        }
        
        try:
            preference_text = ""
            if preferences.get('gender'):
                preference_text += f"性别倾向：{preferences['gender']}\n"
            if preferences.get('season'):
                preference_text += f"适合季节：{preferences['season']}\n"
            if preferences.get('style'):
                preference_text += f"喜欢的风格：{preferences['style']}\n"
            if preferences.get('color'):
                preference_text += f"喜欢的颜色：{preferences['color']}\n"
            if preferences.get('clothing_type'):
                preference_text += f"衣服类型：{preferences['clothing_type']}\n"
            if preferences.get('budget'):
                preference_text += f"预算范围：{preferences['budget']}\n"
            if preferences.get('description'):
                preference_text += f"其他描述：{preferences['description']}\n"
            
            if not preference_text:
                preference_text = "请推荐一些流行的日常穿搭。"
            
            prompt = f"""根据以下用户偏好，推荐合适的衣服：

{preference_text}

请以JSON格式输出5-8件推荐的衣服，每件衣服包含：name, style, color, clothing_type, gender, season, description, price, suitable_for。

输出格式：
{{
    "recommendations": [
        {{
            "name": "衣服名称",
            "style": "风格",
            "color": "颜色",
            "clothing_type": "类型",
            "gender": "性别",
            "season": "季节",
            "description": "详细描述",
            "price": "价格",
            "suitable_for": ["场合1", "场合2"]
        }}
    ]
}}"""
            
            response = self.ai_client.generate_text(
                prompt=prompt,
                system_prompt=RECOMMENDATION_SYSTEM_PROMPT,
                temperature=0.8
            )
            
            result["raw_response"] = response
            
            parsed = self._parse_json_response(response)
            
            if parsed and parsed.get("recommendations"):
                recommendations = parsed["recommendations"]
                for item in recommendations:
                    if "suitable_for" not in item or not item["suitable_for"]:
                        item["suitable_for"] = ["日常", "休闲"]
                    if "price" not in item or not item["price"]:
                        item["price"] = "¥299"
                
                result["recommendations"] = recommendations
                result["success"] = True
                result["message"] = f"成功为您推荐了 {len(recommendations)} 件衣服"
            else:
                result["success"] = False
                result["message"] = "AI 推荐结果解析失败，使用预设推荐"
                
        except Exception as e:
            result["success"] = False
            result["message"] = f"AI 推荐过程中出现错误：{str(e)}"
        
        return result


def recommend_clothing(preferences: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    recommender = ClothingRecommender()
    
    ai_result = recommender.recommend_with_ai(preferences)
    
    if ai_result.get("success") and ai_result.get("recommendations"):
        return {"success": True, "message": ai_result.get("message")}, ai_result["recommendations"]
    
    preset_items = recommender.filter_preset_items(preferences)
    
    return {"success": True, "message": f"使用预设推荐，共 {len(preset_items)} 件"}, preset_items
