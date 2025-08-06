"""
背景检测模块 - 检测证件照背景是否符合规范
支持检测：白色、浅灰色、浅蓝色背景，以及背景均匀性
"""
import cv2
import numpy as np
from typing import Tuple, Dict, List


class BackgroundDetector:
    """证件照背景检测器"""
    
    def __init__(self):
        # 定义标准背景颜色范围 (BGR格式)
        self.background_colors = {
            'white': {
                'lower': np.array([200, 200, 200]),
                'upper': np.array([255, 255, 255]),
                'name': '白色'
            },
            'light_gray': {
                'lower': np.array([180, 180, 180]),
                'upper': np.array([220, 220, 220]),
                'name': '浅灰色'
            },
            'light_blue': {
                'lower': np.array([200, 180, 150]),
                'upper': np.array([255, 220, 200]),
                'name': '浅蓝色'
            }
        }
        
    def detect_background_color(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        检测背景颜色是否符合规范
        
        Args:
            image: 输入图像 (BGR格式)
            face_bbox: 人脸边界框 (x1, y1, x2, y2)
            
        Returns:
            检测结果字典
        """
        h, w = image.shape[:2]
        x1, y1, x2, y2 = face_bbox
        
        # 创建背景掩码（排除人脸区域）
        mask = np.ones((h, w), dtype=np.uint8) * 255
        mask[y1:y2, x1:x2] = 0
        
        # 提取背景区域
        background_pixels = image[mask == 255]
        
        if len(background_pixels) == 0:
            return {
                'is_valid': False,
                'color_type': 'unknown',
                'color_name': '未知',
                'confidence': 0.0,
                'suggestion': '无法检测背景区域'
            }
        
        # 计算背景平均颜色
        avg_color = np.mean(background_pixels, axis=0)
        
        # 检测背景颜色类型
        best_match = None
        best_confidence = 0.0
        
        for color_type, color_info in self.background_colors.items():
            # 检查颜色是否在范围内
            in_range = np.all(avg_color >= color_info['lower']) and np.all(avg_color <= color_info['upper'])
            
            if in_range:
                # 计算置信度（基于颜色距离）
                center_color = (color_info['lower'] + color_info['upper']) / 2
                distance = np.linalg.norm(avg_color - center_color)
                max_distance = np.linalg.norm(color_info['upper'] - color_info['lower']) / 2
                confidence = max(0, 1 - distance / max_distance)
                
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_match = color_type
        
        if best_match:
            return {
                'is_valid': True,
                'color_type': best_match,
                'color_name': self.background_colors[best_match]['name'],
                'confidence': best_confidence,
                'avg_color': avg_color.tolist(),
                'suggestion': ''
            }
        else:
            return {
                'is_valid': False,
                'color_type': 'invalid',
                'color_name': '不符合规范',
                'confidence': 0.0,
                'avg_color': avg_color.tolist(),
                'suggestion': '请使用白色、浅灰色或浅蓝色背景'
            }
    
    def check_background_uniformity(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        检测背景均匀性
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            
        Returns:
            均匀性检测结果
        """
        h, w = image.shape[:2]
        x1, y1, x2, y2 = face_bbox
        
        # 创建背景掩码
        mask = np.ones((h, w), dtype=np.uint8) * 255
        mask[y1:y2, x1:x2] = 0
        
        # 提取背景区域
        background = cv2.bitwise_and(image, image, mask=mask)
        background_gray = cv2.cvtColor(background, cv2.COLOR_BGR2GRAY)
        background_pixels = background_gray[mask == 255]
        
        if len(background_pixels) == 0:
            return {
                'is_uniform': False,
                'std_deviation': 0.0,
                'suggestion': '无法检测背景区域'
            }
        
        # 计算标准差来评估均匀性
        std_dev = np.std(background_pixels)
        
        # 均匀性阈值（可调整）
        uniformity_threshold = 15.0
        is_uniform = std_dev < uniformity_threshold
        
        suggestion = ''
        if not is_uniform:
            if std_dev > 30:
                suggestion = '背景不够均匀，请使用纯色背景'
            else:
                suggestion = '背景稍有不均匀，建议改善光照条件'
        
        return {
            'is_uniform': is_uniform,
            'std_deviation': float(std_dev),
            'threshold': uniformity_threshold,
            'suggestion': suggestion
        }
    
    def detect_shadows_and_lighting(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        检测人脸区域的阴影和光照问题
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            
        Returns:
            光照检测结果
        """
        x1, y1, x2, y2 = face_bbox
        face_region = image[y1:y2, x1:x2]
        face_gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
        
        # 计算人脸区域的光照统计
        mean_brightness = np.mean(face_gray)
        std_brightness = np.std(face_gray)
        
        # 检测过暗或过亮区域
        dark_threshold = 50
        bright_threshold = 200
        
        dark_pixels = np.sum(face_gray < dark_threshold)
        bright_pixels = np.sum(face_gray > bright_threshold)
        total_pixels = face_gray.size
        
        dark_ratio = dark_pixels / total_pixels
        bright_ratio = bright_pixels / total_pixels
        
        # 判断光照质量
        has_shadows = dark_ratio > 0.1 or std_brightness > 40
        has_highlights = bright_ratio > 0.1
        
        suggestions = []
        if has_shadows:
            suggestions.append('检测到阴影，请改善光照条件')
        if has_highlights:
            suggestions.append('检测到过亮区域，请避免强光直射')
        if std_brightness > 50:
            suggestions.append('光照不够均匀，建议使用柔和的环境光')
        
        return {
            'has_shadows': has_shadows,
            'has_highlights': has_highlights,
            'mean_brightness': float(mean_brightness),
            'brightness_std': float(std_brightness),
            'dark_ratio': float(dark_ratio),
            'bright_ratio': float(bright_ratio),
            'is_good_lighting': not has_shadows and not has_highlights and std_brightness < 40,
            'suggestions': suggestions
        }
    
    def comprehensive_background_check(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        综合背景检测
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            
        Returns:
            综合检测结果
        """
        color_result = self.detect_background_color(image, face_bbox)
        uniformity_result = self.check_background_uniformity(image, face_bbox)
        lighting_result = self.detect_shadows_and_lighting(image, face_bbox)
        
        # 综合评分
        score = 0
        if color_result['is_valid']:
            score += 40
        if uniformity_result['is_uniform']:
            score += 30
        if lighting_result['is_good_lighting']:
            score += 30
        
        # 收集所有建议
        all_suggestions = []
        if color_result['suggestion']:
            all_suggestions.append(color_result['suggestion'])
        if uniformity_result['suggestion']:
            all_suggestions.append(uniformity_result['suggestion'])
        all_suggestions.extend(lighting_result['suggestions'])
        
        return {
            'overall_score': score,
            'is_compliant': score >= 80,
            'color_check': color_result,
            'uniformity_check': uniformity_result,
            'lighting_check': lighting_result,
            'suggestions': all_suggestions
        }
