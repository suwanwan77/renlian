"""
遮挡物检测模块 - 检测眼镜、头发遮挡、其他遮挡物等
"""
import cv2
import numpy as np
from typing import Dict, List, Tuple


class OcclusionDetector:
    """遮挡物检测器"""
    
    def __init__(self):
        # 眼镜检测的特征参数
        self.glasses_cascade = None
        self._load_classifiers()
        
    def _load_classifiers(self):
        """加载分类器（如果可用）"""
        try:
            # 尝试加载眼镜检测分类器
            # 注意：这需要预训练的分类器文件
            self.glasses_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye_tree_eyeglasses.xml')
        except:
            self.glasses_cascade = None
    
    def detect_glasses_by_reflection(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        通过反光检测眼镜
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            
        Returns:
            眼镜检测结果
        """
        x1, y1, x2, y2 = face_bbox
        face_region = image[y1:y2, x1:x2]
        
        # 转换为HSV色彩空间，更容易检测反光
        hsv = cv2.cvtColor(face_region, cv2.COLOR_BGR2HSV)
        
        # 检测高亮区域（可能的反光）
        # 高饱和度和高亮度的区域
        lower_reflection = np.array([0, 0, 200])
        upper_reflection = np.array([180, 50, 255])
        reflection_mask = cv2.inRange(hsv, lower_reflection, upper_reflection)
        
        # 形态学操作去除噪声
        kernel = np.ones((3, 3), np.uint8)
        reflection_mask = cv2.morphologyEx(reflection_mask, cv2.MORPH_CLOSE, kernel)
        reflection_mask = cv2.morphologyEx(reflection_mask, cv2.MORPH_OPEN, kernel)
        
        # 计算反光区域的面积和位置
        contours, _ = cv2.findContours(reflection_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        total_reflection_area = 0
        eye_region_reflections = 0
        
        face_height, face_width = face_region.shape[:2]
        eye_region_y1 = int(face_height * 0.2)
        eye_region_y2 = int(face_height * 0.6)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 50:  # 过滤小的噪声点
                total_reflection_area += area
                
                # 检查是否在眼部区域
                M = cv2.moments(contour)
                if M["m00"] != 0:
                    cy = int(M["m01"] / M["m00"])
                    if eye_region_y1 <= cy <= eye_region_y2:
                        eye_region_reflections += 1
        
        # 判断是否有眼镜
        face_area = face_width * face_height
        reflection_ratio = total_reflection_area / face_area
        
        has_glasses_reflection = (reflection_ratio > 0.01 and eye_region_reflections >= 2) or reflection_ratio > 0.03
        
        suggestions = []
        if has_glasses_reflection:
            suggestions.append('检测到可能的眼镜反光，请摘下眼镜或调整光照角度')
        
        return {
            'has_glasses_reflection': has_glasses_reflection,
            'reflection_ratio': float(reflection_ratio),
            'eye_region_reflections': eye_region_reflections,
            'total_reflection_area': float(total_reflection_area),
            'suggestions': suggestions
        }
    
    def detect_glasses_by_edges(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        通过边缘检测眼镜框
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            
        Returns:
            眼镜框检测结果
        """
        x1, y1, x2, y2 = face_bbox
        face_region = image[y1:y2, x1:x2]
        gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
        
        # 边缘检测
        edges = cv2.Canny(gray, 50, 150)
        
        # 霍夫圆检测（检测圆形或椭圆形眼镜框）
        circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                                  param1=50, param2=30, minRadius=10, maxRadius=50)
        
        # 霍夫直线检测（检测眼镜框的直线部分）
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=30, 
                               minLineLength=20, maxLineGap=10)
        
        face_height, face_width = gray.shape
        eye_region_y1 = int(face_height * 0.2)
        eye_region_y2 = int(face_height * 0.6)
        
        # 统计眼部区域的几何特征
        eye_region_circles = 0
        eye_region_lines = 0
        
        if circles is not None:
            circles = np.round(circles[0, :]).astype("int")
            for (x, y, r) in circles:
                if eye_region_y1 <= y <= eye_region_y2:
                    eye_region_circles += 1
        
        if lines is not None:
            for line in lines:
                x1_l, y1_l, x2_l, y2_l = line[0]
                # 检查线段是否在眼部区域
                if (eye_region_y1 <= y1_l <= eye_region_y2) or (eye_region_y1 <= y2_l <= eye_region_y2):
                    eye_region_lines += 1
        
        # 判断是否有眼镜框
        has_glasses_frame = (eye_region_circles >= 2) or (eye_region_lines >= 4)
        
        suggestions = []
        if has_glasses_frame:
            suggestions.append('检测到可能的眼镜框，请摘下眼镜')
        
        return {
            'has_glasses_frame': has_glasses_frame,
            'eye_region_circles': eye_region_circles,
            'eye_region_lines': eye_region_lines,
            'suggestions': suggestions
        }
    
    def detect_hair_occlusion(self, image: np.ndarray, landmarks: np.ndarray) -> Dict:
        """
        检测头发遮挡眼睛
        
        Args:
            image: 输入图像
            landmarks: 68个面部关键点
            
        Returns:
            头发遮挡检测结果
        """
        if landmarks is None or len(landmarks) != 68:
            return {
                'has_hair_occlusion': False,
                'suggestions': ['无法检测面部关键点']
            }
        
        # 获取眼部关键点
        left_eye_points = landmarks[36:42]
        right_eye_points = landmarks[42:48]
        
        # 获取额头区域（可能有头发）
        forehead_points = landmarks[17:27]  # 眉毛区域
        
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 检测每只眼睛上方的区域
        occlusion_detected = False
        suggestions = []
        
        for eye_name, eye_points in [('左眼', left_eye_points), ('右眼', right_eye_points)]:
            # 计算眼部边界框
            eye_x1, eye_y1 = np.min(eye_points, axis=0).astype(int)
            eye_x2, eye_y2 = np.max(eye_points, axis=0).astype(int)
            
            # 扩展到眼部上方区域
            check_y1 = max(0, eye_y1 - 30)
            check_y2 = eye_y1
            check_x1 = max(0, eye_x1 - 10)
            check_x2 = min(gray.shape[1], eye_x2 + 10)
            
            if check_y2 > check_y1 and check_x2 > check_x1:
                # 提取眼部上方区域
                upper_region = gray[check_y1:check_y2, check_x1:check_x2]
                
                # 检测暗色区域（可能是头发）
                # 头发通常比皮肤暗
                dark_threshold = np.mean(upper_region) - 30
                dark_pixels = np.sum(upper_region < dark_threshold)
                total_pixels = upper_region.size
                dark_ratio = dark_pixels / total_pixels if total_pixels > 0 else 0
                
                # 如果暗色像素比例过高，可能有头发遮挡
                if dark_ratio > 0.3:
                    occlusion_detected = True
                    suggestions.append(f'检测到{eye_name}上方可能有头发遮挡，请整理发型')
        
        return {
            'has_hair_occlusion': occlusion_detected,
            'suggestions': suggestions
        }
    
    def detect_other_occlusions(self, image: np.ndarray, face_bbox: Tuple[int, int, int, int]) -> Dict:
        """
        检测其他遮挡物（手、物品等）
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            
        Returns:
            其他遮挡物检测结果
        """
        x1, y1, x2, y2 = face_bbox
        face_region = image[y1:y2, x1:x2]
        
        # 转换为HSV色彩空间
        hsv = cv2.cvtColor(face_region, cv2.COLOR_BGR2HSV)
        
        # 检测非肤色区域
        # 定义肤色范围（HSV）
        lower_skin1 = np.array([0, 20, 70])
        upper_skin1 = np.array([20, 255, 255])
        lower_skin2 = np.array([160, 20, 70])
        upper_skin2 = np.array([180, 255, 255])
        
        skin_mask1 = cv2.inRange(hsv, lower_skin1, upper_skin1)
        skin_mask2 = cv2.inRange(hsv, lower_skin2, upper_skin2)
        skin_mask = cv2.bitwise_or(skin_mask1, skin_mask2)
        
        # 形态学操作
        kernel = np.ones((5, 5), np.uint8)
        skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)
        skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel)
        
        # 计算非肤色区域
        non_skin_mask = cv2.bitwise_not(skin_mask)
        non_skin_area = np.sum(non_skin_mask == 255)
        total_area = face_region.shape[0] * face_region.shape[1]
        non_skin_ratio = non_skin_area / total_area
        
        # 检测大块的非肤色区域（可能是遮挡物）
        contours, _ = cv2.findContours(non_skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        large_occlusions = 0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > total_area * 0.05:  # 大于面部5%的区域
                large_occlusions += 1
        
        has_occlusions = non_skin_ratio > 0.3 or large_occlusions > 2
        
        suggestions = []
        if has_occlusions:
            suggestions.append('检测到可能的遮挡物，请确保面部无遮挡')
        
        return {
            'has_other_occlusions': has_occlusions,
            'non_skin_ratio': float(non_skin_ratio),
            'large_occlusion_count': large_occlusions,
            'suggestions': suggestions
        }
    
    def comprehensive_occlusion_check(self, image: np.ndarray, 
                                    face_bbox: Tuple[int, int, int, int],
                                    landmarks: np.ndarray = None) -> Dict:
        """
        综合遮挡检测
        
        Args:
            image: 输入图像
            face_bbox: 人脸边界框
            landmarks: 面部关键点（可选）
            
        Returns:
            综合遮挡检测结果
        """
        # 各项检测
        reflection_result = self.detect_glasses_by_reflection(image, face_bbox)
        frame_result = self.detect_glasses_by_edges(image, face_bbox)
        hair_result = self.detect_hair_occlusion(image, landmarks) if landmarks is not None else {
            'has_hair_occlusion': False, 'suggestions': []
        }
        other_result = self.detect_other_occlusions(image, face_bbox)
        
        # 综合判断眼镜
        has_glasses = reflection_result['has_glasses_reflection'] or frame_result['has_glasses_frame']
        
        # 综合评分
        score = 100
        if has_glasses:
            score -= 30
        if hair_result['has_hair_occlusion']:
            score -= 25
        if other_result['has_other_occlusions']:
            score -= 25
        
        score = max(0, score)
        
        # 收集所有建议
        all_suggestions = []
        all_suggestions.extend(reflection_result['suggestions'])
        all_suggestions.extend(frame_result['suggestions'])
        all_suggestions.extend(hair_result['suggestions'])
        all_suggestions.extend(other_result['suggestions'])
        
        return {
            'overall_score': score,
            'is_compliant': score >= 80,
            'has_glasses': has_glasses,
            'glasses_reflection_check': reflection_result,
            'glasses_frame_check': frame_result,
            'hair_occlusion_check': hair_result,
            'other_occlusion_check': other_result,
            'suggestions': all_suggestions
        }
