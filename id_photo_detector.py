"""
证件照检测主系统 - 整合所有检测模块
"""
import cv2
import numpy as np
import sys
import os
from typing import Dict, List, Tuple, Optional

# 添加gitkelong目录到路径，以便导入原有模块
sys.path.append(os.path.join(os.path.dirname(__file__), 'gitkelong'))

from gitkelong.face_detection import FaceDetector
from gitkelong.mark_detection import MarkDetector
from background_detector import BackgroundDetector
from face_position_detector import FacePositionDetector
from image_quality_detector import ImageQualityDetector
from occlusion_detector import OcclusionDetector


class IDPhotoDetector:
    """证件照综合检测系统"""
    
    def __init__(self, face_model_path: str = "gitkelong/assets/face_detector.onnx",
                 landmark_model_path: str = "gitkelong/assets/face_landmarks.onnx"):
        """
        初始化检测系统
        
        Args:
            face_model_path: 人脸检测模型路径
            landmark_model_path: 关键点检测模型路径
        """
        # 初始化各个检测器
        self.face_detector = FaceDetector(face_model_path)
        self.mark_detector = MarkDetector(landmark_model_path)
        self.background_detector = BackgroundDetector()
        self.position_detector = FacePositionDetector()
        self.quality_detector = ImageQualityDetector()
        self.occlusion_detector = OcclusionDetector()
        
    def detect_single_image(self, image_path: str) -> Dict:
        """
        检测单张图像
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            检测结果字典
        """
        # 读取图像
        image = cv2.imread(image_path)
        if image is None:
            return {
                'success': False,
                'error': f'无法读取图像文件: {image_path}',
                'suggestions': ['请检查文件路径和格式']
            }
        
        return self.detect_image(image, image_path)
    
    def detect_image(self, image: np.ndarray, image_path: str = None) -> Dict:
        """
        检测图像（从数组）
        
        Args:
            image: 图像数组
            image_path: 图像文件路径（可选，用于文件格式检测）
            
        Returns:
            检测结果字典
        """
        try:
            # 1. 人脸检测
            faces = self.face_detector.detect(image)
            
            if len(faces) == 0:
                return {
                    'success': False,
                    'error': '未检测到人脸',
                    'suggestions': ['请确保图像中有清晰的人脸', '请调整光照条件', '请确保人脸正对相机']
                }
            
            if len(faces) > 1:
                return {
                    'success': False,
                    'error': f'检测到{len(faces)}个人脸，证件照应只有一个人脸',
                    'suggestions': ['请确保图像中只有一个人', '请重新拍摄']
                }
            
            # 使用第一个（也是唯一的）人脸
            face = faces[0]
            face_bbox = tuple(face[:4].astype(int))
            
            # 2. 关键点检测
            landmarks = None
            try:
                x1, y1, x2, y2 = face_bbox
                face_patch = image[y1:y2, x1:x2]
                marks = self.mark_detector.detect([face_patch])[0].reshape([68, 2])
                
                # 转换到全图坐标
                marks *= (x2 - x1)
                marks[:, 0] += x1
                marks[:, 1] += y1
                landmarks = marks
            except Exception as e:
                print(f"关键点检测失败: {e}")
            
            # 3. 各项检测
            image_shape = image.shape[:2]
            
            # 背景检测
            background_result = self.background_detector.comprehensive_background_check(image, face_bbox)
            
            # 位置检测
            position_result = self.position_detector.comprehensive_position_check(
                image_shape, face_bbox, landmarks)
            
            # 质量检测
            quality_result = self.quality_detector.comprehensive_quality_check(image, image_path)
            
            # 遮挡检测
            occlusion_result = self.occlusion_detector.comprehensive_occlusion_check(
                image, face_bbox, landmarks)
            
            # 4. 综合评估
            overall_score = self._calculate_overall_score(
                background_result, position_result, quality_result, occlusion_result)
            
            # 5. 生成建议
            all_suggestions = self._collect_all_suggestions(
                background_result, position_result, quality_result, occlusion_result)
            
            # 6. 判断是否合规
            is_compliant = overall_score >= 80
            
            return {
                'success': True,
                'is_compliant': is_compliant,
                'overall_score': overall_score,
                'face_bbox': face_bbox,
                'landmarks': landmarks.tolist() if landmarks is not None else None,
                'background_check': background_result,
                'position_check': position_result,
                'quality_check': quality_result,
                'occlusion_check': occlusion_result,
                'suggestions': all_suggestions,
                'summary': self._generate_summary(is_compliant, overall_score, all_suggestions)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'检测过程中发生错误: {str(e)}',
                'suggestions': ['请检查图像文件', '请重试']
            }
    
    def _calculate_overall_score(self, background_result: Dict, position_result: Dict,
                               quality_result: Dict, occlusion_result: Dict) -> int:
        """计算综合评分"""
        # 权重分配
        weights = {
            'background': 0.25,
            'position': 0.25,
            'quality': 0.30,
            'occlusion': 0.20
        }
        
        score = (
            background_result['overall_score'] * weights['background'] +
            position_result['overall_score'] * weights['position'] +
            quality_result['overall_score'] * weights['quality'] +
            occlusion_result['overall_score'] * weights['occlusion']
        )
        
        return int(round(score))
    
    def _collect_all_suggestions(self, background_result: Dict, position_result: Dict,
                               quality_result: Dict, occlusion_result: Dict) -> List[str]:
        """收集所有建议"""
        all_suggestions = []
        
        # 按优先级排序建议
        priority_suggestions = []
        normal_suggestions = []
        
        for result in [background_result, position_result, quality_result, occlusion_result]:
            for suggestion in result.get('suggestions', []):
                if any(keyword in suggestion for keyword in ['严重', '过大', '过小', '无法']):
                    priority_suggestions.append(suggestion)
                else:
                    normal_suggestions.append(suggestion)
        
        # 去重并合并
        all_suggestions = list(dict.fromkeys(priority_suggestions + normal_suggestions))
        
        return all_suggestions[:10]  # 最多返回10条建议
    
    def _generate_summary(self, is_compliant: bool, score: int, suggestions: List[str]) -> str:
        """生成检测摘要"""
        if is_compliant:
            return f"✅ 证件照符合规范要求（评分：{score}/100）"
        else:
            main_issues = suggestions[:3] if suggestions else ['存在不符合规范的问题']
            issues_text = '、'.join(main_issues)
            return f"❌ 证件照不符合规范要求（评分：{score}/100）\n主要问题：{issues_text}"
    
    def detect_realtime_frame(self, frame: np.ndarray) -> Dict:
        """
        实时检测视频帧（简化版，用于实时预览）
        
        Args:
            frame: 视频帧
            
        Returns:
            简化的检测结果
        """
        try:
            # 只进行基本检测以保证实时性
            faces = self.face_detector.detect(frame)
            
            if len(faces) == 0:
                return {
                    'has_face': False,
                    'suggestion': '请将人脸移入画面中央'
                }
            
            if len(faces) > 1:
                return {
                    'has_face': True,
                    'multiple_faces': True,
                    'suggestion': '检测到多个人脸，请确保只有一个人'
                }
            
            face = faces[0]
            face_bbox = tuple(face[:4].astype(int))
            
            # 快速位置检测
            image_shape = frame.shape[:2]
            position_result = self.position_detector.check_face_centering(image_shape, face_bbox)
            size_result = self.position_detector.check_face_size_ratio(image_shape, face_bbox)
            
            # 快速背景检测
            color_result = self.background_detector.detect_background_color(frame, face_bbox)
            
            suggestions = []
            if not position_result['is_centered']:
                suggestions.extend(position_result['suggestions'])
            if not size_result['is_size_appropriate']:
                suggestions.extend(size_result['suggestions'])
            if not color_result['is_valid']:
                suggestions.append(color_result['suggestion'])
            
            return {
                'has_face': True,
                'multiple_faces': False,
                'face_bbox': face_bbox,
                'is_centered': position_result['is_centered'],
                'is_size_good': size_result['is_size_appropriate'],
                'is_background_good': color_result['is_valid'],
                'suggestion': suggestions[0] if suggestions else '位置良好，可以拍摄'
            }
            
        except Exception as e:
            return {
                'has_face': False,
                'error': str(e),
                'suggestion': '检测出现问题，请重试'
            }
    
    def visualize_detection(self, image: np.ndarray, detection_result: Dict) -> np.ndarray:
        """
        可视化检测结果
        
        Args:
            image: 原始图像
            detection_result: 检测结果
            
        Returns:
            标注后的图像
        """
        if not detection_result.get('success', False):
            return image
        
        result_image = image.copy()
        
        # 绘制人脸框
        if 'face_bbox' in detection_result:
            x1, y1, x2, y2 = detection_result['face_bbox']
            color = (0, 255, 0) if detection_result['is_compliant'] else (0, 0, 255)
            cv2.rectangle(result_image, (x1, y1), (x2, y2), color, 2)
        
        # 绘制关键点
        if detection_result.get('landmarks'):
            landmarks = np.array(detection_result['landmarks'])
            for point in landmarks:
                cv2.circle(result_image, tuple(point.astype(int)), 1, (255, 255, 0), -1)
        
        # 添加文字信息
        score = detection_result.get('overall_score', 0)
        status = "合规" if detection_result.get('is_compliant', False) else "不合规"
        text = f"评分: {score}/100 - {status}"
        
        cv2.putText(result_image, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, (0, 255, 0) if detection_result['is_compliant'] else (0, 0, 255), 2)
        
        return result_image
