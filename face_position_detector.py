"""
人脸位置和占比检测模块 - 检测人脸是否居中、占比是否合理
"""
import cv2
import numpy as np
from typing import Tuple, Dict


class FacePositionDetector:
    """人脸位置和占比检测器"""
    
    def __init__(self):
        # 证件照标准参数
        self.ideal_face_ratio = 0.6  # 理想人脸占图像高度的比例
        self.min_face_ratio = 0.4    # 最小人脸占比
        self.max_face_ratio = 0.8    # 最大人脸占比
        self.center_tolerance = 0.1   # 居中容忍度
        
    def check_face_centering(self, image_shape: Tuple[int, int], face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        检测人脸是否居中
        
        Args:
            image_shape: 图像尺寸 (height, width)
            face_bbox: 人脸边界框 (x1, y1, x2, y2)
            
        Returns:
            居中检测结果
        """
        img_height, img_width = image_shape
        x1, y1, x2, y2 = face_bbox
        
        # 计算人脸中心点
        face_center_x = (x1 + x2) / 2
        face_center_y = (y1 + y2) / 2
        
        # 计算图像中心点
        img_center_x = img_width / 2
        img_center_y = img_height / 2
        
        # 计算偏移量（相对于图像尺寸的比例）
        offset_x_ratio = abs(face_center_x - img_center_x) / img_width
        offset_y_ratio = abs(face_center_y - img_center_y) / img_height
        
        # 判断是否居中
        is_centered_x = offset_x_ratio <= self.center_tolerance
        is_centered_y = offset_y_ratio <= self.center_tolerance
        is_centered = is_centered_x and is_centered_y
        
        # 生成建议
        suggestions = []
        if not is_centered_x:
            if face_center_x < img_center_x:
                suggestions.append('请将头部向右移动，使其居中')
            else:
                suggestions.append('请将头部向左移动，使其居中')
                
        if not is_centered_y:
            if face_center_y < img_center_y:
                suggestions.append('请将头部向下移动，使其居中')
            else:
                suggestions.append('请将头部向上移动，使其居中')
        
        return {
            'is_centered': is_centered,
            'is_centered_x': is_centered_x,
            'is_centered_y': is_centered_y,
            'offset_x_ratio': float(offset_x_ratio),
            'offset_y_ratio': float(offset_y_ratio),
            'face_center': (float(face_center_x), float(face_center_y)),
            'image_center': (float(img_center_x), float(img_center_y)),
            'suggestions': suggestions
        }
    
    def check_face_size_ratio(self, image_shape: Tuple[int, int], face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        检测人脸大小占比是否合理
        
        Args:
            image_shape: 图像尺寸 (height, width)
            face_bbox: 人脸边界框 (x1, y1, x2, y2)
            
        Returns:
            尺寸占比检测结果
        """
        img_height, img_width = image_shape
        x1, y1, x2, y2 = face_bbox
        
        # 计算人脸尺寸
        face_width = x2 - x1
        face_height = y2 - y1
        
        # 计算占比
        width_ratio = face_width / img_width
        height_ratio = face_height / img_height
        
        # 主要以高度占比为准（证件照标准）
        is_size_appropriate = self.min_face_ratio <= height_ratio <= self.max_face_ratio
        
        # 生成建议
        suggestions = []
        if height_ratio < self.min_face_ratio:
            suggestions.append(f'人脸过小，请靠近相机或裁剪图像（当前占比{height_ratio:.1%}，建议{self.min_face_ratio:.1%}-{self.max_face_ratio:.1%}）')
        elif height_ratio > self.max_face_ratio:
            suggestions.append(f'人脸过大，请远离相机（当前占比{height_ratio:.1%}，建议{self.min_face_ratio:.1%}-{self.max_face_ratio:.1%}）')
        
        # 检查宽高比是否合理（人脸不应该过于扁平或拉长）
        face_aspect_ratio = face_width / face_height
        ideal_aspect_ratio = 0.75  # 理想的人脸宽高比
        aspect_ratio_tolerance = 0.2
        
        is_aspect_ratio_good = abs(face_aspect_ratio - ideal_aspect_ratio) <= aspect_ratio_tolerance
        
        if not is_aspect_ratio_good:
            if face_aspect_ratio > ideal_aspect_ratio + aspect_ratio_tolerance:
                suggestions.append('人脸显得过宽，请调整拍摄角度')
            else:
                suggestions.append('人脸显得过窄，请调整拍摄角度')
        
        return {
            'is_size_appropriate': is_size_appropriate,
            'is_aspect_ratio_good': is_aspect_ratio_good,
            'width_ratio': float(width_ratio),
            'height_ratio': float(height_ratio),
            'face_aspect_ratio': float(face_aspect_ratio),
            'ideal_height_ratio': self.ideal_face_ratio,
            'min_height_ratio': self.min_face_ratio,
            'max_height_ratio': self.max_face_ratio,
            'face_size': (int(face_width), int(face_height)),
            'suggestions': suggestions
        }
    
    def check_head_pose(self, landmarks: np.ndarray) -> Dict:
        """
        检测头部姿态是否正视
        
        Args:
            landmarks: 68个面部关键点
            
        Returns:
            头部姿态检测结果
        """
        if landmarks is None or len(landmarks) != 68:
            return {
                'is_frontal': False,
                'suggestions': ['无法检测面部关键点']
            }
        
        # 使用关键点计算头部偏转角度
        # 左眼和右眼的中心点
        left_eye_center = np.mean(landmarks[36:42], axis=0)
        right_eye_center = np.mean(landmarks[42:48], axis=0)
        
        # 鼻尖和鼻根
        nose_tip = landmarks[30]
        nose_bridge = landmarks[27]
        
        # 嘴角
        left_mouth = landmarks[48]
        right_mouth = landmarks[54]
        
        # 计算眼部水平度
        eye_angle = np.arctan2(right_eye_center[1] - left_eye_center[1], 
                              right_eye_center[0] - left_eye_center[0])
        eye_angle_degrees = np.degrees(eye_angle)
        
        # 计算面部对称性（左右偏转）
        face_center_x = (left_eye_center[0] + right_eye_center[0]) / 2
        nose_offset = abs(nose_tip[0] - face_center_x)
        eye_distance = np.linalg.norm(right_eye_center - left_eye_center)
        nose_offset_ratio = nose_offset / eye_distance
        
        # 计算嘴部对称性
        mouth_center = (left_mouth[0] + right_mouth[0]) / 2
        mouth_offset = abs(mouth_center - face_center_x)
        mouth_offset_ratio = mouth_offset / eye_distance
        
        # 判断是否正视
        angle_threshold = 5.0  # 角度阈值（度）
        offset_threshold = 0.1  # 偏移阈值
        
        is_level = abs(eye_angle_degrees) < angle_threshold
        is_frontal_nose = nose_offset_ratio < offset_threshold
        is_frontal_mouth = mouth_offset_ratio < offset_threshold
        is_frontal = is_level and is_frontal_nose and is_frontal_mouth
        
        # 生成建议
        suggestions = []
        if not is_level:
            if eye_angle_degrees > angle_threshold:
                suggestions.append('请将头部向左倾斜，保持水平')
            else:
                suggestions.append('请将头部向右倾斜，保持水平')
        
        if not is_frontal_nose or not is_frontal_mouth:
            if nose_tip[0] < face_center_x:
                suggestions.append('请将头部向右转，正视相机')
            else:
                suggestions.append('请将头部向左转，正视相机')
        
        return {
            'is_frontal': is_frontal,
            'is_level': is_level,
            'is_frontal_nose': is_frontal_nose,
            'is_frontal_mouth': is_frontal_mouth,
            'eye_angle_degrees': float(eye_angle_degrees),
            'nose_offset_ratio': float(nose_offset_ratio),
            'mouth_offset_ratio': float(mouth_offset_ratio),
            'suggestions': suggestions
        }
    
    def comprehensive_position_check(self, image_shape: Tuple[int, int], 
                                   face_bbox: Tuple[int, int, int, int],
                                   landmarks: np.ndarray = None) -> Dict:
        """
        综合人脸位置检测
        
        Args:
            image_shape: 图像尺寸
            face_bbox: 人脸边界框
            landmarks: 面部关键点（可选）
            
        Returns:
            综合检测结果
        """
        centering_result = self.check_face_centering(image_shape, face_bbox)
        size_result = self.check_face_size_ratio(image_shape, face_bbox)
        
        # 综合评分
        score = 0
        if centering_result['is_centered']:
            score += 40
        if size_result['is_size_appropriate']:
            score += 40
        
        # 如果有关键点，检测头部姿态
        pose_result = None
        if landmarks is not None:
            pose_result = self.check_head_pose(landmarks)
            if pose_result['is_frontal']:
                score += 20
        else:
            score += 10  # 没有关键点时给部分分数
        
        # 收集所有建议
        all_suggestions = []
        all_suggestions.extend(centering_result['suggestions'])
        all_suggestions.extend(size_result['suggestions'])
        if pose_result:
            all_suggestions.extend(pose_result['suggestions'])
        
        return {
            'overall_score': score,
            'is_compliant': score >= 80,
            'centering_check': centering_result,
            'size_check': size_result,
            'pose_check': pose_result,
            'suggestions': all_suggestions
        }
