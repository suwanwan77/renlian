"""
证件照检测演示程序
支持单张图片检测和实时摄像头检测
"""
import cv2
import argparse
import json
import os
from id_photo_detector import IDPhotoDetector


def print_detection_result(result):
    """打印检测结果"""
    print("\n" + "="*60)
    print("证件照检测结果")
    print("="*60)
    
    if not result.get('success', False):
        print(f"❌ 检测失败: {result.get('error', '未知错误')}")
        if 'suggestions' in result:
            print("\n建议:")
            for suggestion in result['suggestions']:
                print(f"  • {suggestion}")
        return
    
    # 基本信息
    print(f"✅ 检测成功")
    print(f"📊 综合评分: {result['overall_score']}/100")
    print(f"📋 合规状态: {'✅ 合规' if result['is_compliant'] else '❌ 不合规'}")
    
    # 各项检测结果
    print(f"\n📍 详细检测结果:")
    
    # 背景检测
    bg = result['background_check']
    print(f"  🎨 背景检测: {bg['overall_score']}/100")
    if bg['color_check']['is_valid']:
        print(f"    - 背景颜色: ✅ {bg['color_check']['color_name']}")
    else:
        print(f"    - 背景颜色: ❌ {bg['color_check']['color_name']}")
    
    # 位置检测
    pos = result['position_check']
    print(f"  📐 位置检测: {pos['overall_score']}/100")
    print(f"    - 居中: {'✅' if pos['centering_check']['is_centered'] else '❌'}")
    print(f"    - 尺寸: {'✅' if pos['size_check']['is_size_appropriate'] else '❌'}")
    
    # 质量检测
    qual = result['quality_check']
    print(f"  🔍 质量检测: {qual['overall_score']}/100")
    if 'resolution_check' in qual:
        print(f"    - 分辨率: {'✅' if qual['resolution_check']['is_dpi_sufficient'] else '❌'}")
        print(f"    - 像素数: {'✅' if qual['resolution_check']['is_pixels_sufficient'] else '❌'}")
    
    # 遮挡检测
    occl = result['occlusion_check']
    print(f"  👓 遮挡检测: {occl['overall_score']}/100")
    print(f"    - 眼镜: {'❌ 有' if occl['has_glasses'] else '✅ 无'}")
    print(f"    - 头发遮挡: {'❌ 有' if occl['hair_occlusion_check']['has_hair_occlusion'] else '✅ 无'}")
    
    # 建议
    if result['suggestions']:
        print(f"\n💡 改进建议:")
        for i, suggestion in enumerate(result['suggestions'], 1):
            print(f"  {i}. {suggestion}")
    
    print(f"\n📝 总结:")
    print(f"  {result['summary']}")


def detect_single_image(detector, image_path, output_path=None):
    """检测单张图片"""
    print(f"正在检测图片: {image_path}")
    
    result = detector.detect_single_image(image_path)
    print_detection_result(result)
    
    # 保存可视化结果
    if output_path and result.get('success', False):
        image = cv2.imread(image_path)
        if image is not None:
            result_image = detector.visualize_detection(image, result)
            cv2.imwrite(output_path, result_image)
            print(f"\n📸 可视化结果已保存到: {output_path}")
    
    # 保存JSON结果
    json_path = image_path.replace('.jpg', '_result.json').replace('.png', '_result.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"📄 检测结果已保存到: {json_path}")


def realtime_detection(detector):
    """实时摄像头检测"""
    print("启动实时检测模式...")
    print("按 'c' 拍照检测，按 'q' 退出")
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return
    
    # 设置摄像头分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ 无法读取摄像头画面")
            break
        
        # 实时检测（简化版）
        realtime_result = detector.detect_realtime_frame(frame)
        
        # 绘制实时反馈
        if realtime_result.get('has_face', False):
            if 'face_bbox' in realtime_result:
                x1, y1, x2, y2 = realtime_result['face_bbox']
                
                # 根据检测结果选择颜色
                if realtime_result.get('is_centered', False) and realtime_result.get('is_size_good', False):
                    color = (0, 255, 0)  # 绿色 - 良好
                else:
                    color = (0, 255, 255)  # 黄色 - 需要调整
                
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        else:
            # 没有检测到人脸时用红色边框
            h, w = frame.shape[:2]
            cv2.rectangle(frame, (10, 10), (w-10, h-10), (0, 0, 255), 2)
        
        # 显示建议
        suggestion = realtime_result.get('suggestion', '正在检测...')
        cv2.putText(frame, suggestion, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.6, (255, 255, 255), 2)
        
        # 显示操作提示
        cv2.putText(frame, "Press 'c' to capture, 'q' to quit", (10, frame.shape[0] - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow('ID Photo Detection', frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('c'):
            # 拍照并进行完整检测
            print("\n📸 拍照检测中...")
            result = detector.detect_image(frame)
            print_detection_result(result)
            
            # 保存拍摄的图片和结果
            timestamp = cv2.getTickCount()
            capture_path = f"capture_{timestamp}.jpg"
            cv2.imwrite(capture_path, frame)
            
            if result.get('success', False):
                result_image = detector.visualize_detection(frame, result)
                result_path = f"result_{timestamp}.jpg"
                cv2.imwrite(result_path, result_image)
                print(f"📸 原图保存到: {capture_path}")
                print(f"📸 结果图保存到: {result_path}")
    
    cap.release()
    cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description='证件照检测系统')
    parser.add_argument('--image', type=str, help='要检测的图片路径')
    parser.add_argument('--output', type=str, help='输出图片路径')
    parser.add_argument('--realtime', action='store_true', help='启动实时检测模式')
    parser.add_argument('--face_model', type=str, default='gitkelong/assets/face_detector.onnx',
                       help='人脸检测模型路径')
    parser.add_argument('--landmark_model', type=str, default='gitkelong/assets/face_landmarks.onnx',
                       help='关键点检测模型路径')
    
    args = parser.parse_args()
    
    # 检查模型文件
    if not os.path.exists(args.face_model):
        print(f"❌ 人脸检测模型文件不存在: {args.face_model}")
        return
    
    if not os.path.exists(args.landmark_model):
        print(f"❌ 关键点检测模型文件不存在: {args.landmark_model}")
        return
    
    # 初始化检测器
    print("🚀 初始化证件照检测系统...")
    try:
        detector = IDPhotoDetector(args.face_model, args.landmark_model)
        print("✅ 检测系统初始化成功")
    except Exception as e:
        print(f"❌ 检测系统初始化失败: {e}")
        return
    
    # 根据参数选择模式
    if args.realtime:
        realtime_detection(detector)
    elif args.image:
        if not os.path.exists(args.image):
            print(f"❌ 图片文件不存在: {args.image}")
            return
        detect_single_image(detector, args.image, args.output)
    else:
        print("请指定 --image 或 --realtime 参数")
        print("使用 --help 查看详细帮助")


if __name__ == '__main__':
    main()
