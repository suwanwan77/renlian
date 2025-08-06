"""
快速验证脚本 - 检查系统是否可以调用摄像头
"""
import sys
import os

# 添加依赖路径
sys.path.insert(0, 'yilai')

def test_imports():
    """测试导入"""
    print("🔍 测试依赖包导入...")
    
    try:
        import cv2
        print(f"✅ OpenCV {cv2.__version__} 导入成功")
    except ImportError as e:
        print(f"❌ OpenCV 导入失败: {e}")
        return False
    
    try:
        import numpy as np
        print(f"✅ NumPy {np.__version__} 导入成功")
    except ImportError as e:
        print(f"❌ NumPy 导入失败: {e}")
        return False
    
    try:
        import onnxruntime as ort
        print(f"✅ ONNX Runtime {ort.__version__} 导入成功")
    except ImportError as e:
        print(f"❌ ONNX Runtime 导入失败: {e}")
        return False
    
    return True

def test_camera():
    """测试摄像头"""
    print("\n🔍 测试摄像头...")
    
    import cv2
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return False
    
    ret, frame = cap.read()
    if not ret:
        print("❌ 无法读取摄像头画面")
        cap.release()
        return False
    
    print(f"✅ 摄像头工作正常，画面尺寸: {frame.shape}")
    cap.release()
    return True

def test_models():
    """测试模型文件"""
    print("\n🔍 测试模型文件...")
    
    face_model = "gitkelong/assets/face_detector.onnx"
    landmark_model = "gitkelong/assets/face_landmarks.onnx"
    
    if not os.path.exists(face_model):
        print(f"❌ 人脸检测模型不存在: {face_model}")
        return False
    else:
        print(f"✅ 人脸检测模型存在: {face_model}")
    
    if not os.path.exists(landmark_model):
        print(f"❌ 关键点检测模型不存在: {landmark_model}")
        return False
    else:
        print(f"✅ 关键点检测模型存在: {landmark_model}")
    
    return True

def test_face_detector():
    """测试人脸检测器初始化"""
    print("\n🔍 测试人脸检测器...")
    
    try:
        sys.path.insert(0, 'gitkelong')
        from face_detection import FaceDetector
        
        face_detector = FaceDetector("gitkelong/assets/face_detector.onnx")
        print("✅ 人脸检测器初始化成功")
        return True
    except Exception as e:
        print(f"❌ 人脸检测器初始化失败: {e}")
        return False

def main():
    """主函数"""
    print("🚀 证件照检测系统 - 快速验证")
    print("=" * 40)
    
    # 测试导入
    if not test_imports():
        print("\n❌ 依赖包测试失败")
        return
    
    # 测试摄像头
    if not test_camera():
        print("\n❌ 摄像头测试失败")
        return
    
    # 测试模型文件
    if not test_models():
        print("\n❌ 模型文件测试失败")
        return
    
    # 测试人脸检测器
    if not test_face_detector():
        print("\n❌ 人脸检测器测试失败")
        return
    
    print("\n🎉 所有基础测试通过！")
    print("\n💡 系统可以调用摄像头进行证件照检测")
    print("\n🚀 运行完整演示:")
    print("   python demo_id_photo.py --realtime")

if __name__ == '__main__':
    main()
