import cv2
import numpy as np
from typing import Tuple, Optional, Dict, Any
from pathlib import Path
import mediapipe as mp
from PIL import Image

from config import config


class FullBodyDetector:
    KEY_POINTS = {
        "NOSE": 0,
        "LEFT_SHOULDER": 11,
        "RIGHT_SHOULDER": 12,
        "LEFT_HIP": 23,
        "RIGHT_HIP": 24,
        "LEFT_KNEE": 25,
        "RIGHT_KNEE": 26,
        "LEFT_ANKLE": 27,
        "RIGHT_ANKLE": 28,
    }
    
    REQUIRED_POINTS = [
        "NOSE",
        "LEFT_SHOULDER", "RIGHT_SHOULDER",
        "LEFT_HIP", "RIGHT_HIP",
        "LEFT_KNEE", "RIGHT_KNEE",
        "LEFT_ANKLE", "RIGHT_ANKLE"
    ]
    
    def __init__(self, min_detection_confidence: float = 0.5):
        self.min_detection_confidence = min_detection_confidence
        self.mp_pose = mp.solutions.pose
        self.pose = None
    
    def _init_pose(self):
        if self.pose is None:
            self.pose = self.mp_pose.Pose(
                static_image_mode=True,
                min_detection_confidence=self.min_detection_confidence,
                min_tracking_confidence=0.5
            )
    
    def _load_image(self, image_path: str) -> np.ndarray:
        img = Image.open(image_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        return np.array(img)
    
    def _detect_pose(self, image: np.ndarray) -> Optional[Any]:
        self._init_pose()
        
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB) if len(image.shape) == 3 and image.shape[2] == 3 else image
        results = self.pose.process(image_rgb)
        
        return results
    
    def _check_visibility(self, landmarks) -> Tuple[bool, Dict[str, float]]:
        visibility_scores = {}
        
        for point_name in self.REQUIRED_POINTS:
            point_idx = self.KEY_POINTS[point_name]
            landmark = landmarks.landmark[point_idx]
            visibility = landmark.visibility
            visibility_scores[point_name] = visibility
        
        all_visible = all(
            visibility_scores[point] >= 0.5 
            for point in self.REQUIRED_POINTS
        )
        
        return all_visible, visibility_scores
    
    def _check_full_body_proportion(self, landmarks, image_height: int) -> Tuple[bool, Dict[str, Any]]:
        nose_y = landmarks.landmark[self.KEY_POINTS["NOSE"]].y
        left_ankle_y = landmarks.landmark[self.KEY_POINTS["LEFT_ANKLE"]].y
        right_ankle_y = landmarks.landmark[self.KEY_POINTS["RIGHT_ANKLE"]].y
        
        ankle_y = max(left_ankle_y, right_ankle_y)
        
        body_height_ratio = ankle_y - nose_y
        
        nose_rel_y = nose_y
        ankle_rel_y = ankle_y
        
        proportion_ok = body_height_ratio >= config.FULL_BODY_THRESHOLD
        
        analysis = {
            "body_height_ratio": body_height_ratio,
            "nose_relative_y": nose_rel_y,
            "ankle_relative_y": ankle_rel_y,
            "threshold": config.FULL_BODY_THRESHOLD,
            "proportion_ok": proportion_ok
        }
        
        return proportion_ok, analysis
    
    def detect(self, image_path: str) -> Dict[str, Any]:
        result = {
            "is_full_body": False,
            "confidence": 0.0,
            "message": "",
            "details": {}
        }
        
        try:
            image = self._load_image(image_path)
            h, w = image.shape[:2]
            
            pose_results = self._detect_pose(image)
            
            if not pose_results.pose_landmarks:
                result["message"] = "未能检测到人体，请确保照片中有人物"
                return result
            
            landmarks = pose_results.pose_landmarks
            
            all_visible, visibility_scores = self._check_visibility(landmarks)
            
            if not all_visible:
                missing_points = [
                    point for point in self.REQUIRED_POINTS
                    if visibility_scores[point] < 0.5
                ]
                result["message"] = f"检测不完整，缺少关键部位：{', '.join(missing_points)}。请确保照片包含从头到脚的完整身体。"
                result["details"]["visibility_scores"] = visibility_scores
                return result
            
            proportion_ok, analysis = self._check_full_body_proportion(landmarks, h)
            
            avg_visibility = sum(visibility_scores.values()) / len(visibility_scores)
            
            if proportion_ok:
                result["is_full_body"] = True
                result["confidence"] = avg_visibility
                result["message"] = "✅ 检测通过：这是一张完整的全身照"
            else:
                result["is_full_body"] = False
                result["confidence"] = 0.0
                result["message"] = (
                    f"❌ 检测不通过：照片中人物比例不符合全身照要求。\n"
                    f"检测到的身体高度占比: {analysis['body_height_ratio']:.2%}\n"
                    f"要求的最小占比: {analysis['threshold']:.0%}\n"
                    f"建议：请上传一张包含从头到脚完整身体的照片"
                )
            
            result["details"]["visibility_scores"] = visibility_scores
            result["details"]["proportion_analysis"] = analysis
            
        except Exception as e:
            result["message"] = f"检测过程中出现错误：{str(e)}"
        
        return result
    
    def __del__(self):
        try:
            pose = getattr(self, 'pose', None)
            if pose is not None:
                pose.close()
        except Exception:
            pass


def validate_full_body_image(image_path: str) -> Tuple[bool, str, Dict[str, Any]]:
    detector = FullBodyDetector()
    result = detector.detect(image_path)
    return result["is_full_body"], result["message"], result["details"]
