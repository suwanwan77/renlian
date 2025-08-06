"""
图像质量检测模块 - 检测图像的技术参数和质量指标
包括：分辨率、文件大小、清晰度、格式等
"""
import cv2
import numpy as np
import os
from typing import Dict, Tuple
from PIL import Image
from PIL.ExifTags import TAGS


class ImageQualityDetector:
    """图像质量检测器"""
    
    def __init__(self):
        # 证件照技术要求
        self.min_dpi = 300
        self.min_pixels = 480000  # 48万像素
        self.min_file_size = 20 * 1024  # 20KB
        self.max_file_size = 200 * 1024  # 200KB
        self.required_format = 'JPEG'
        self.required_color_depth = 24  # 24位彩色
        
    def check_file_format_and_size(self, image_path: str) -> Dict:
        """
        检测文件格式和大小
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            格式和大小检测结果
        """
        if not os.path.exists(image_path):
            return {
                'is_valid_format': False,
                'is_valid_size': False,
                'suggestions': ['文件不存在']
            }
        
        # 获取文件大小
        file_size = os.path.getsize(image_path)
        
        # 检测文件格式
        try:
            with Image.open(image_path) as img:
                format_name = img.format
                color_mode = img.mode
                
                # 检查格式
                is_jpeg = format_name == 'JPEG'
                
                # 检查颜色模式（RGB为24位彩色）
                is_24bit_color = color_mode == 'RGB'
                
                # 检查文件大小
                is_size_valid = self.min_file_size <= file_size <= self.max_file_size
                
                suggestions = []
                if not is_jpeg:
                    suggestions.append(f'文件格式应为JPEG，当前为{format_name}')
                if not is_24bit_color:
                    suggestions.append(f'图像应为24位彩色(RGB)，当前为{color_mode}')
                if file_size < self.min_file_size:
                    suggestions.append(f'文件过小({file_size/1024:.1f}KB)，应在{self.min_file_size/1024}KB-{self.max_file_size/1024}KB之间')
                elif file_size > self.max_file_size:
                    suggestions.append(f'文件过大({file_size/1024:.1f}KB)，应在{self.min_file_size/1024}KB-{self.max_file_size/1024}KB之间')
                
                return {
                    'is_valid_format': is_jpeg,
                    'is_valid_color': is_24bit_color,
                    'is_valid_size': is_size_valid,
                    'file_format': format_name,
                    'color_mode': color_mode,
                    'file_size_bytes': file_size,
                    'file_size_kb': round(file_size / 1024, 1),
                    'suggestions': suggestions
                }
                
        except Exception as e:
            return {
                'is_valid_format': False,
                'is_valid_size': False,
                'suggestions': [f'无法读取图像文件: {str(e)}']
            }
    
    def check_resolution_and_pixels(self, image: np.ndarray, image_path: str = None) -> Dict:
        """
        检测分辨率和像素数
        
        Args:
            image: 图像数组
            image_path: 图像文件路径（用于获取DPI信息）
            
        Returns:
            分辨率检测结果
        """
        height, width = image.shape[:2]
        total_pixels = height * width
        
        # 尝试获取DPI信息
        dpi_x, dpi_y = None, None
        if image_path and os.path.exists(image_path):
            try:
                with Image.open(image_path) as img:
                    dpi_info = img.info.get('dpi', (None, None))
                    if dpi_info and len(dpi_info) == 2:
                        dpi_x, dpi_y = dpi_info
            except:
                pass
        
        # 如果无法获取DPI，根据像素尺寸估算
        if dpi_x is None:
            # 假设是标准证件照尺寸（35mm x 45mm）
            # 计算需要的DPI来达到当前像素数
            mm_to_inch = 25.4
            width_inch = 35 / mm_to_inch
            height_inch = 45 / mm_to_inch
            estimated_dpi_x = width / width_inch
            estimated_dpi_y = height / height_inch
            dpi_x, dpi_y = estimated_dpi_x, estimated_dpi_y
        
        # 检查是否满足要求
        is_dpi_sufficient = (dpi_x or 0) >= self.min_dpi and (dpi_y or 0) >= self.min_dpi
        is_pixels_sufficient = total_pixels >= self.min_pixels
        
        suggestions = []
        if not is_pixels_sufficient:
            suggestions.append(f'像素数不足({total_pixels:,}像素)，应不少于{self.min_pixels:,}像素')
        if not is_dpi_sufficient:
            suggestions.append(f'分辨率不足({dpi_x:.0f}DPI)，应不低于{self.min_dpi}DPI')
        
        return {
            'is_dpi_sufficient': is_dpi_sufficient,
            'is_pixels_sufficient': is_pixels_sufficient,
            'width': width,
            'height': height,
            'total_pixels': total_pixels,
            'dpi_x': float(dpi_x) if dpi_x else None,
            'dpi_y': float(dpi_y) if dpi_y else None,
            'suggestions': suggestions
        }
    
    def check_image_sharpness(self, image: np.ndarray) -> Dict:
        """
        检测图像清晰度
        
        Args:
            image: 输入图像
            
        Returns:
            清晰度检测结果
        """
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # 使用Laplacian算子计算清晰度
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # 使用Sobel算子计算边缘强度
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        sobel_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)
        sobel_mean = np.mean(sobel_magnitude)
        
        # 清晰度阈值（可根据实际情况调整）
        laplacian_threshold = 100
        sobel_threshold = 20
        
        is_sharp_laplacian = laplacian_var > laplacian_threshold
        is_sharp_sobel = sobel_mean > sobel_threshold
        is_sharp = is_sharp_laplacian and is_sharp_sobel
        
        suggestions = []
        if not is_sharp:
            if laplacian_var < laplacian_threshold * 0.5:
                suggestions.append('图像严重模糊，请重新拍摄')
            else:
                suggestions.append('图像稍显模糊，请确保对焦准确')
        
        return {
            'is_sharp': is_sharp,
            'laplacian_variance': float(laplacian_var),
            'sobel_mean': float(sobel_mean),
            'sharpness_score': min(100, (laplacian_var / laplacian_threshold + sobel_mean / sobel_threshold) * 50),
            'suggestions': suggestions
        }
    
    def check_noise_and_artifacts(self, image: np.ndarray) -> Dict:
        """
        检测图像噪声和伪影
        
        Args:
            image: 输入图像
            
        Returns:
            噪声检测结果
        """
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # 计算图像噪声（使用高频成分）
        # 应用高斯模糊
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        # 计算原图与模糊图的差异
        noise = cv2.absdiff(gray, blurred)
        noise_level = np.mean(noise)
        
        # 检测JPEG压缩伪影（使用DCT系数分析的简化版本）
        # 计算8x8块的方差来检测块效应
        h, w = gray.shape
        block_variances = []
        for i in range(0, h-8, 8):
            for j in range(0, w-8, 8):
                block = gray[i:i+8, j:j+8]
                block_variances.append(np.var(block))
        
        if block_variances:
            block_var_std = np.std(block_variances)
        else:
            block_var_std = 0
        
        # 阈值设定
        noise_threshold = 10
        artifact_threshold = 1000
        
        has_excessive_noise = noise_level > noise_threshold
        has_compression_artifacts = block_var_std > artifact_threshold
        
        suggestions = []
        if has_excessive_noise:
            suggestions.append('图像噪声较多，请改善拍摄环境或降低ISO')
        if has_compression_artifacts:
            suggestions.append('检测到压缩伪影，请使用更高质量的JPEG设置')
        
        return {
            'has_excessive_noise': has_excessive_noise,
            'has_compression_artifacts': has_compression_artifacts,
            'noise_level': float(noise_level),
            'block_variance_std': float(block_var_std),
            'suggestions': suggestions
        }
    
    def comprehensive_quality_check(self, image: np.ndarray, image_path: str = None) -> Dict:
        """
        综合图像质量检测
        
        Args:
            image: 图像数组
            image_path: 图像文件路径
            
        Returns:
            综合质量检测结果
        """
        # 各项检测
        format_result = self.check_file_format_and_size(image_path) if image_path else {
            'is_valid_format': True, 'is_valid_color': True, 'is_valid_size': True, 'suggestions': []
        }
        resolution_result = self.check_resolution_and_pixels(image, image_path)
        sharpness_result = self.check_image_sharpness(image)
        noise_result = self.check_noise_and_artifacts(image)
        
        # 综合评分
        score = 0
        if format_result['is_valid_format'] and format_result['is_valid_color']:
            score += 20
        if format_result['is_valid_size']:
            score += 15
        if resolution_result['is_dpi_sufficient']:
            score += 20
        if resolution_result['is_pixels_sufficient']:
            score += 15
        if sharpness_result['is_sharp']:
            score += 20
        if not noise_result['has_excessive_noise'] and not noise_result['has_compression_artifacts']:
            score += 10
        
        # 收集所有建议
        all_suggestions = []
        all_suggestions.extend(format_result['suggestions'])
        all_suggestions.extend(resolution_result['suggestions'])
        all_suggestions.extend(sharpness_result['suggestions'])
        all_suggestions.extend(noise_result['suggestions'])
        
        return {
            'overall_score': score,
            'is_compliant': score >= 80,
            'format_check': format_result,
            'resolution_check': resolution_result,
            'sharpness_check': sharpness_result,
            'noise_check': noise_result,
            'suggestions': all_suggestions
        }
