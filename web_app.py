"""
证件照检测Web应用
提供Web界面进行实时摄像头检测和拍照功能
"""
import sys
import os
import cv2
import base64
import json
import threading
import time
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO, emit
import numpy as np

# 添加依赖路径
sys.path.insert(0, 'yilai')
sys.path.insert(0, 'gitkelong')

from id_photo_detector import IDPhotoDetector

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*")

# 全局变量
detector = None
camera = None
detection_active = False
current_frame = None
current_detection_result = None

def initialize_detector():
    """初始化检测器"""
    global detector
    try:
        face_model = "gitkelong/assets/face_detector.onnx"
        landmark_model = "gitkelong/assets/face_landmarks.onnx"
        detector = IDPhotoDetector(face_model, landmark_model)
        print("✅ 检测器初始化成功")
        return True
    except Exception as e:
        print(f"❌ 检测器初始化失败: {e}")
        return False

def camera_thread():
    """摄像头线程"""
    global camera, detection_active, current_frame, current_detection_result
    
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    if not camera.isOpened():
        print("❌ 无法打开摄像头")
        return
    
    print("✅ 摄像头启动成功")
    
    while detection_active:
        ret, frame = camera.read()
        if not ret:
            break
        
        current_frame = frame.copy()
        
        # 进行实时检测
        if detector:
            try:
                detection_result = detector.detect_realtime_frame(frame)
                current_detection_result = detection_result
                
                # 在帧上绘制检测结果
                annotated_frame = draw_detection_overlay(frame, detection_result)
                
                # 转换为base64发送到前端
                _, buffer = cv2.imencode('.jpg', annotated_frame)
                frame_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # 发送到前端
                socketio.emit('frame_update', {
                    'frame': frame_base64,
                    'detection': format_detection_result(detection_result)
                })
                
            except Exception as e:
                print(f"检测错误: {e}")
        
        time.sleep(0.1)  # 控制帧率
    
    if camera:
        camera.release()
        print("📹 摄像头已关闭")

def draw_detection_overlay(frame, detection_result):
    """在帧上绘制检测结果"""
    annotated_frame = frame.copy()
    
    if detection_result.get('has_face', False):
        if 'face_bbox' in detection_result:
            x1, y1, x2, y2 = detection_result['face_bbox']
            
            # 根据检测结果选择颜色
            if (detection_result.get('is_centered', False) and 
                detection_result.get('is_size_good', False) and
                detection_result.get('is_background_good', False)):
                color = (0, 255, 0)  # 绿色 - 良好
                status = "GOOD"
            else:
                color = (0, 255, 255)  # 黄色 - 需要调整
                status = "ADJUST"
            
            # 绘制人脸框
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 3)
            cv2.putText(annotated_frame, status, (x1, y1-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    else:
        # 没有检测到人脸时绘制红色边框
        h, w = frame.shape[:2]
        cv2.rectangle(annotated_frame, (10, 10), (w-10, h-10), (0, 0, 255), 3)
        cv2.putText(annotated_frame, "NO FACE", (w//2-50, h//2), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    return annotated_frame

def format_detection_result(detection_result):
    """格式化检测结果用于前端显示"""
    if not detection_result.get('has_face', False):
        return {
            'status': 'no_face',
            'message': '未检测到人脸',
            'suggestions': ['请将人脸移入画面中央'],
            'is_compliant': False,
            'details': {}
        }
    
    if detection_result.get('multiple_faces', False):
        return {
            'status': 'multiple_faces',
            'message': '检测到多个人脸',
            'suggestions': ['请确保画面中只有一个人'],
            'is_compliant': False,
            'details': {}
        }
    
    # 分析各项检测结果
    is_centered = detection_result.get('is_centered', False)
    is_size_good = detection_result.get('is_size_good', False)
    is_background_good = detection_result.get('is_background_good', False)
    
    # 计算合规项目数
    compliant_items = sum([is_centered, is_size_good, is_background_good])
    total_items = 3
    
    suggestions = []
    if not is_centered:
        suggestions.append('请调整位置，使人脸居中')
    if not is_size_good:
        suggestions.append('请调整距离，使人脸大小合适')
    if not is_background_good:
        suggestions.append('请使用白色、浅灰色或浅蓝色背景')
    
    is_compliant = compliant_items == total_items
    
    return {
        'status': 'detected',
        'message': f'检测正常 ({compliant_items}/{total_items}项合规)',
        'suggestions': suggestions if suggestions else ['位置良好，可以拍摄'],
        'is_compliant': is_compliant,
        'details': {
            'centered': is_centered,
            'size_good': is_size_good,
            'background_good': is_background_good,
            'compliant_count': compliant_items,
            'total_count': total_items
        }
    }

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@socketio.on('start_detection')
def handle_start_detection():
    """开始检测"""
    global detection_active
    
    if not detector:
        emit('error', {'message': '检测器未初始化'})
        return
    
    if detection_active:
        emit('error', {'message': '检测已在进行中'})
        return
    
    detection_active = True
    thread = threading.Thread(target=camera_thread)
    thread.daemon = True
    thread.start()
    
    emit('detection_started', {'message': '检测已开始'})

@socketio.on('stop_detection')
def handle_stop_detection():
    """停止检测"""
    global detection_active
    detection_active = False
    emit('detection_stopped', {'message': '检测已停止'})

@socketio.on('capture_photo')
def handle_capture_photo():
    """拍照"""
    global current_frame, current_detection_result
    
    if current_frame is None:
        emit('capture_error', {'message': '没有可用的画面'})
        return
    
    if current_detection_result is None:
        emit('capture_error', {'message': '没有检测结果'})
        return
    
    # 检查是否符合要求
    formatted_result = format_detection_result(current_detection_result)
    
    if not formatted_result['is_compliant']:
        emit('capture_warning', {
            'message': '照片不符合要求',
            'issues': formatted_result['suggestions']
        })
        return
    
    # 进行完整检测
    try:
        full_result = detector.detect_image(current_frame)
        
        if not full_result.get('success', False):
            emit('capture_error', {
                'message': '完整检测失败',
                'error': full_result.get('error', '未知错误')
            })
            return
        
        # 保存照片
        timestamp = int(time.time())
        photo_filename = f"captured_photo_{timestamp}.jpg"
        cv2.imwrite(photo_filename, current_frame)
        
        # 保存检测结果
        result_filename = f"detection_result_{timestamp}.json"
        with open(result_filename, 'w', encoding='utf-8') as f:
            json.dump(full_result, f, ensure_ascii=False, indent=2)
        
        emit('capture_success', {
            'message': '拍照成功！',
            'photo_file': photo_filename,
            'result_file': result_filename,
            'score': full_result['overall_score'],
            'is_compliant': full_result['is_compliant'],
            'summary': full_result['summary']
        })
        
    except Exception as e:
        emit('capture_error', {
            'message': f'拍照过程中发生错误: {str(e)}'
        })

if __name__ == '__main__':
    print("🚀 启动证件照检测Web应用...")
    
    # 初始化检测器
    if not initialize_detector():
        print("❌ 无法启动应用，检测器初始化失败")
        exit(1)
    
    print("🌐 Web应用启动成功")
    print("📱 请在浏览器中访问: http://localhost:5000")
    
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)
