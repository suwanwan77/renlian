"""
摄像头测试脚本 - 验证摄像头和基本人脸检测功能
"""
import sys
import os
import cv2
import numpy as np

# 添加依赖路径
sys.path.insert(0, 'yilai')
sys.path.insert(0, 'gitkelong')

def test_camera_basic():
    """测试基本摄像头功能"""
    print("🔍 测试摄像头基本功能...")
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return False
    
    # 设置分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("✅ 摄像头打开成功")
    print("📹 按 'q' 退出摄像头测试")
    
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ 无法读取摄像头画面")
            break
        
        frame_count += 1
        
        # 显示帧数
        cv2.putText(frame, f"Frame: {frame_count}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, "Press 'q' to quit", (10, frame.shape[0] - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow('Camera Test', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print("✅ 摄像头测试完成")
    return True

def test_face_detection():
    """测试人脸检测功能"""
    print("\n🔍 测试人脸检测功能...")
    
    try:
        from face_detection import FaceDetector
        
        # 检查模型文件
        model_path = "gitkelong/assets/face_detector.onnx"
        if not os.path.exists(model_path):
            print(f"❌ 模型文件不存在: {model_path}")
            return False
        
        # 初始化人脸检测器
        face_detector = FaceDetector(model_path)
        print("✅ 人脸检测器初始化成功")
        
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ 无法打开摄像头")
            return False
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        print("📹 人脸检测测试开始，按 'q' 退出")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # 人脸检测
            faces = face_detector.detect(frame)
            
            # 绘制检测结果
            for face in faces:
                x1, y1, x2, y2 = face[:4].astype(int)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(frame, f"Face", (x1, y1-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # 显示人脸数量
            cv2.putText(frame, f"Faces: {len(faces)}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, "Press 'q' to quit", (10, frame.shape[0] - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            cv2.imshow('Face Detection Test', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        print("✅ 人脸检测测试完成")
        return True
        
    except Exception as e:
        print(f"❌ 人脸检测测试失败: {e}")
        return False

def test_id_photo_detection():
    """测试证件照检测功能"""
    print("\n🔍 测试证件照检测功能...")
    
    try:
        from id_photo_detector import IDPhotoDetector
        
        # 检查模型文件
        face_model = "gitkelong/assets/face_detector.onnx"
        landmark_model = "gitkelong/assets/face_landmarks.onnx"
        
        if not os.path.exists(face_model):
            print(f"❌ 人脸检测模型不存在: {face_model}")
            return False
        
        if not os.path.exists(landmark_model):
            print(f"❌ 关键点检测模型不存在: {landmark_model}")
            return False
        
        # 初始化检测器
        detector = IDPhotoDetector(face_model, landmark_model)
        print("✅ 证件照检测器初始化成功")
        
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ 无法打开摄像头")
            return False
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        print("📹 证件照检测测试开始")
        print("💡 按 'c' 进行完整检测，按 'q' 退出")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # 实时检测（简化版）
            realtime_result = detector.detect_realtime_frame(frame)
            
            # 绘制检测结果
            if realtime_result.get('has_face', False):
                if 'face_bbox' in realtime_result:
                    x1, y1, x2, y2 = realtime_result['face_bbox']
                    
                    # 根据检测结果选择颜色
                    if (realtime_result.get('is_centered', False) and 
                        realtime_result.get('is_size_good', False) and
                        realtime_result.get('is_background_good', False)):
                        color = (0, 255, 0)  # 绿色 - 良好
                        status = "GOOD"
                    else:
                        color = (0, 255, 255)  # 黄色 - 需要调整
                        status = "ADJUST"
                    
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(frame, status, (x1, y1-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            else:
                # 没有检测到人脸
                h, w = frame.shape[:2]
                cv2.rectangle(frame, (10, 10), (w-10, h-10), (0, 0, 255), 2)
            
            # 显示建议
            suggestion = realtime_result.get('suggestion', '正在检测...')
            cv2.putText(frame, suggestion, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.6, (255, 255, 255), 2)
            
            # 显示操作提示
            cv2.putText(frame, "Press 'c' to capture, 'q' to quit", 
                       (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 
                       0.5, (255, 255, 255), 1)
            
            cv2.imshow('ID Photo Detection Test', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('c'):
                # 进行完整检测
                print("\n📸 进行完整检测...")
                result = detector.detect_image(frame)
                
                if result.get('success', False):
                    print(f"✅ 检测成功")
                    print(f"📊 综合评分: {result['overall_score']}/100")
                    print(f"📋 合规状态: {'✅ 合规' if result['is_compliant'] else '❌ 不合规'}")
                    
                    if result['suggestions']:
                        print("💡 建议:")
                        for i, suggestion in enumerate(result['suggestions'][:3], 1):
                            print(f"  {i}. {suggestion}")
                else:
                    print(f"❌ 检测失败: {result.get('error', '未知错误')}")
                
                print("继续实时检测...")
        
        cap.release()
        cv2.destroyAllWindows()
        print("✅ 证件照检测测试完成")
        return True
        
    except Exception as e:
        print(f"❌ 证件照检测测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主测试函数"""
    print("🚀 证件照检测系统 - 摄像头测试")
    print("=" * 50)
    
    # 测试1: 基本摄像头功能
    if not test_camera_basic():
        print("❌ 基本摄像头测试失败，请检查摄像头连接")
        return
    
    # 测试2: 人脸检测功能
    if not test_face_detection():
        print("❌ 人脸检测测试失败，请检查模型文件")
        return
    
    # 测试3: 证件照检测功能
    if not test_id_photo_detection():
        print("❌ 证件照检测测试失败")
        return
    
    print("\n🎉 所有测试通过！系统可以正常使用摄像头进行证件照检测")
    print("\n💡 现在可以运行完整的演示程序:")
    print("   python demo_id_photo.py --realtime")

if __name__ == '__main__':
    main()
