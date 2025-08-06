"""
简化版证件照检测Web应用
使用本地HTTP服务器，不依赖Flask
"""
import sys
import os
import cv2
import base64
import json
import threading
import time
import http.server
import socketserver
from urllib.parse import urlparse, parse_qs
import webbrowser

# 添加依赖路径
sys.path.insert(0, 'yilai')
sys.path.insert(0, 'gitkelong')

from id_photo_detector import IDPhotoDetector

# 全局变量
detector = None
camera = None
detection_active = False
current_frame = None
current_detection_result = None
web_data = {
    'frame': None,
    'detection': None,
    'status': 'stopped'
}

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
    global camera, detection_active, current_frame, current_detection_result, web_data
    
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    if not camera.isOpened():
        print("❌ 无法打开摄像头")
        web_data['status'] = 'error'
        web_data['detection'] = {'message': '无法打开摄像头'}
        return
    
    print("✅ 摄像头启动成功")
    web_data['status'] = 'running'
    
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
                
                # 转换为base64
                _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                frame_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # 更新web数据
                web_data['frame'] = frame_base64
                web_data['detection'] = format_detection_result(detection_result)
                
            except Exception as e:
                print(f"检测错误: {e}")
                web_data['detection'] = {'message': f'检测错误: {e}', 'status': 'error'}
        
        time.sleep(0.1)  # 控制帧率
    
    if camera:
        camera.release()
        print("📹 摄像头已关闭")
    
    web_data['status'] = 'stopped'
    web_data['frame'] = None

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
            'details': {'compliant_count': 0, 'total_count': 3}
        }
    
    if detection_result.get('multiple_faces', False):
        return {
            'status': 'multiple_faces',
            'message': '检测到多个人脸',
            'suggestions': ['请确保画面中只有一个人'],
            'is_compliant': False,
            'details': {'compliant_count': 0, 'total_count': 3}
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

class RequestHandler(http.server.SimpleHTTPRequestHandler):
    """自定义请求处理器"""
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            # 返回主页
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            with open('simple_web_interface.html', 'r', encoding='utf-8') as f:
                self.wfile.write(f.read().encode('utf-8'))
        
        elif parsed_path.path == '/api/status':
            # 返回当前状态
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                'status': web_data['status'],
                'frame': web_data['frame'],
                'detection': web_data['detection']
            }
            self.wfile.write(json.dumps(response).encode('utf-8'))
        
        elif parsed_path.path == '/api/start':
            # 开始检测
            global detection_active
            if not detection_active and detector:
                detection_active = True
                thread = threading.Thread(target=camera_thread)
                thread.daemon = True
                thread.start()
                response = {'success': True, 'message': '检测已开始'}
            else:
                response = {'success': False, 'message': '检测已在进行中或检测器未初始化'}
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))
        
        elif parsed_path.path == '/api/stop':
            # 停止检测
            global detection_active
            detection_active = False
            response = {'success': True, 'message': '检测已停止'}
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))
        
        elif parsed_path.path == '/api/capture':
            # 拍照
            global current_frame, current_detection_result
            
            if current_frame is None:
                response = {'success': False, 'message': '没有可用的画面'}
            elif current_detection_result is None:
                response = {'success': False, 'message': '没有检测结果'}
            else:
                # 检查是否符合要求
                formatted_result = format_detection_result(current_detection_result)
                
                if not formatted_result['is_compliant']:
                    response = {
                        'success': False, 
                        'message': '照片不符合要求',
                        'issues': formatted_result['suggestions']
                    }
                else:
                    # 进行完整检测并保存照片
                    try:
                        full_result = detector.detect_image(current_frame)
                        
                        if full_result.get('success', False):
                            timestamp = int(time.time())
                            photo_filename = f"captured_photo_{timestamp}.jpg"
                            cv2.imwrite(photo_filename, current_frame)
                            
                            response = {
                                'success': True,
                                'message': '拍照成功！',
                                'photo_file': photo_filename,
                                'score': full_result['overall_score'],
                                'is_compliant': full_result['is_compliant'],
                                'summary': full_result['summary']
                            }
                        else:
                            response = {
                                'success': False,
                                'message': '完整检测失败',
                                'error': full_result.get('error', '未知错误')
                            }
                    except Exception as e:
                        response = {'success': False, 'message': f'拍照过程中发生错误: {str(e)}'}
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
        
        else:
            # 404
            self.send_response(404)
            self.end_headers()

def main():
    """主函数"""
    print("🚀 启动证件照检测Web应用...")
    
    # 初始化检测器
    if not initialize_detector():
        print("❌ 无法启动应用，检测器初始化失败")
        return
    
    # 启动HTTP服务器
    PORT = 8000
    
    try:
        with socketserver.TCPServer(("", PORT), RequestHandler) as httpd:
            print(f"🌐 Web服务器启动成功")
            print(f"📱 请在浏览器中访问: http://localhost:{PORT}")
            
            # 自动打开浏览器
            webbrowser.open(f'http://localhost:{PORT}')
            
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
    
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
        global detection_active
        detection_active = False

if __name__ == '__main__':
    main()
