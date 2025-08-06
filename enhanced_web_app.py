"""
增强版证件照检测Web应用
集成了pandingtiaojian文件夹中的专业判定条件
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
sys.path.insert(0, 'pandingtiaojian')

# 导入判定条件模块
from 人像位置判定 import 人像位置判定器
from 人像居中判定 import 人像居中判定器
from 占比符合要求判定 import 占比符合要求判定器

# 导入原有检测模块
try:
    from id_photo_detector import IDPhotoDetector
except ImportError:
    print("⚠️ 无法导入完整检测器，将使用简化版本")
    IDPhotoDetector = None

# 全局变量
detector = None
position_detector = 人像位置判定器()
centering_detector = 人像居中判定器()
ratio_detector = 占比符合要求判定器()

camera = None
detection_active = False
current_frame = None
current_detection_result = None
web_data = {
    'frame': None,
    'detection': None,
    'status': 'stopped'
}

def initialize_detectors():
    """初始化检测器"""
    global detector, position_detector, centering_detector, ratio_detector
    
    try:
        # 初始化完整检测器
        if IDPhotoDetector:
            face_model = "gitkelong/assets/face_detector.onnx"
            landmark_model = "gitkelong/assets/face_landmarks.onnx"
            detector = IDPhotoDetector(face_model, landmark_model)
            print("✅ 完整检测器初始化成功")
        
        # 设置判定条件参数
        centering_detector.设置判定模式('标准')
        ratio_detector.设置证件照类型('身份证')
        
        print("✅ 判定条件模块初始化成功")
        return True
        
    except Exception as e:
        print(f"❌ 检测器初始化失败: {e}")
        return False

def enhanced_face_detection(frame):
    """增强版人脸检测"""
    try:
        if detector:
            # 使用完整检测器
            result = detector.detect_realtime_frame(frame)
            return result
        else:
            # 使用简化检测（模拟）
            h, w = frame.shape[:2]
            # 模拟人脸框（中央区域）
            face_x1 = int(w * 0.3)
            face_y1 = int(h * 0.2)
            face_x2 = int(w * 0.7)
            face_y2 = int(h * 0.8)
            
            return {
                'has_face': True,
                'face_bbox': (face_x1, face_y1, face_x2, face_y2),
                'multiple_faces': False
            }
    except Exception as e:
        print(f"人脸检测错误: {e}")
        return {'has_face': False, 'error': str(e)}

def enhanced_position_analysis(image_shape, face_bbox):
    """增强版位置分析"""
    try:
        # 使用专业判定条件
        position_result = position_detector.综合判定人像位置(image_shape, face_bbox)
        centering_result = centering_detector.综合判定人像居中(image_shape, face_bbox)
        ratio_result = ratio_detector.综合判定占比符合要求(image_shape, face_bbox)
        
        # 计算综合评分
        overall_score = (
            position_result['综合评分'] * 0.4 +
            centering_result['综合居中度'] * 0.3 +
            ratio_result['综合评分'] * 0.3
        )
        
        # 判定是否完全合规
        is_fully_compliant = (
            position_result['完全符合要求'] and
            centering_result['整体居中'] and
            ratio_result['完全符合要求']
        )
        
        # 收集所有建议
        all_suggestions = []
        all_suggestions.extend(position_result.get('所有建议', []))
        all_suggestions.extend(centering_result.get('调整建议', []))
        all_suggestions.extend(ratio_result.get('所有建议', []))
        
        # 去重建议
        unique_suggestions = list(dict.fromkeys(all_suggestions))
        
        return {
            'overall_score': overall_score,
            'is_fully_compliant': is_fully_compliant,
            'position_result': position_result,
            'centering_result': centering_result,
            'ratio_result': ratio_result,
            'suggestions': unique_suggestions[:5],  # 最多5条建议
            'detailed_status': {
                '人像位置': '✅' if position_result['完全符合要求'] else '❌',
                '人像居中': '✅' if centering_result['整体居中'] else '❌',
                '占比符合': '✅' if ratio_result['完全符合要求'] else '❌'
            }
        }
        
    except Exception as e:
        print(f"位置分析错误: {e}")
        return {
            'overall_score': 0,
            'is_fully_compliant': False,
            'suggestions': [f'分析错误: {str(e)}'],
            'detailed_status': {
                '人像位置': '❌',
                '人像居中': '❌',
                '占比符合': '❌'
            }
        }

def format_enhanced_detection_result(face_result, position_analysis):
    """格式化增强版检测结果"""
    if not face_result.get('has_face', False):
        return {
            'status': 'no_face',
            'message': '未检测到人脸',
            'suggestions': ['请将人脸移入画面中央'],
            'is_compliant': False,
            'overall_score': 0,
            'details': {
                'compliant_count': 0,
                'total_count': 3,
                '人像位置': False,
                '人像居中': False,
                '占比符合': False
            }
        }
    
    if face_result.get('multiple_faces', False):
        return {
            'status': 'multiple_faces',
            'message': '检测到多个人脸',
            'suggestions': ['请确保画面中只有一个人'],
            'is_compliant': False,
            'overall_score': 0,
            'details': {
                'compliant_count': 0,
                'total_count': 3,
                '人像位置': False,
                '人像居中': False,
                '占比符合': False
            }
        }
    
    # 计算合规项目数
    detailed_status = position_analysis['detailed_status']
    compliant_count = sum([
        detailed_status['人像位置'] == '✅',
        detailed_status['人像居中'] == '✅',
        detailed_status['占比符合'] == '✅'
    ])
    
    return {
        'status': 'detected',
        'message': f'检测正常 ({compliant_count}/3项合规) - 评分: {position_analysis["overall_score"]:.0f}/100',
        'suggestions': position_analysis['suggestions'] if position_analysis['suggestions'] else ['位置良好，可以拍摄'],
        'is_compliant': position_analysis['is_fully_compliant'],
        'overall_score': position_analysis['overall_score'],
        'details': {
            'compliant_count': compliant_count,
            'total_count': 3,
            '人像位置': detailed_status['人像位置'] == '✅',
            '人像居中': detailed_status['人像居中'] == '✅',
            '占比符合': detailed_status['占比符合'] == '✅'
        },
        'detailed_analysis': {
            'position_score': position_analysis['position_result']['综合评分'],
            'centering_score': position_analysis['centering_result']['综合居中度'],
            'ratio_score': position_analysis['ratio_result']['综合评分']
        }
    }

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
        
        try:
            # 增强版人脸检测
            face_result = enhanced_face_detection(frame)
            
            if face_result.get('has_face', False) and 'face_bbox' in face_result:
                # 增强版位置分析
                image_shape = frame.shape[:2]
                position_analysis = enhanced_position_analysis(image_shape, face_result['face_bbox'])
                
                # 在帧上绘制检测结果
                annotated_frame = draw_enhanced_overlay(frame, face_result, position_analysis)
                
                # 格式化检测结果
                detection_result = format_enhanced_detection_result(face_result, position_analysis)
                current_detection_result = detection_result
            else:
                # 没有检测到人脸
                annotated_frame = draw_no_face_overlay(frame)
                detection_result = format_enhanced_detection_result(face_result, {})
                current_detection_result = detection_result
            
            # 转换为base64
            _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            frame_base64 = base64.b64encode(buffer).decode('utf-8')
            
            # 更新web数据
            web_data['frame'] = frame_base64
            web_data['detection'] = detection_result
            
        except Exception as e:
            print(f"检测错误: {e}")
            web_data['detection'] = {'message': f'检测错误: {e}', 'status': 'error'}
        
        time.sleep(0.1)  # 控制帧率
    
    if camera:
        camera.release()
        print("📹 摄像头已关闭")
    
    web_data['status'] = 'stopped'
    web_data['frame'] = None

def draw_enhanced_overlay(frame, face_result, position_analysis):
    """绘制增强版检测结果覆盖层"""
    annotated_frame = frame.copy()
    
    if 'face_bbox' in face_result:
        x1, y1, x2, y2 = face_result['face_bbox']
        
        # 根据合规状态选择颜色
        if position_analysis['is_fully_compliant']:
            color = (0, 255, 0)  # 绿色 - 完全合规
            status = "EXCELLENT"
        elif position_analysis['overall_score'] >= 70:
            color = (0, 255, 255)  # 黄色 - 基本合规
            status = "GOOD"
        else:
            color = (0, 165, 255)  # 橙色 - 需要调整
            status = "ADJUST"
        
        # 绘制人脸框
        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 3)
        
        # 显示状态和评分
        cv2.putText(annotated_frame, f"{status} ({position_analysis['overall_score']:.0f})", 
                   (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # 显示详细状态
        y_offset = y2 + 25
        for i, (key, value) in enumerate(position_analysis['detailed_status'].items()):
            status_color = (0, 255, 0) if value == '✅' else (0, 0, 255)
            cv2.putText(annotated_frame, f"{key}: {value}", 
                       (x1, y_offset + i*20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 1)
    
    return annotated_frame

def draw_no_face_overlay(frame):
    """绘制无人脸检测覆盖层"""
    annotated_frame = frame.copy()
    h, w = frame.shape[:2]
    
    # 绘制红色边框
    cv2.rectangle(annotated_frame, (10, 10), (w-10, h-10), (0, 0, 255), 3)
    cv2.putText(annotated_frame, "NO FACE DETECTED", (w//2-100, h//2), 
               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    return annotated_frame

class EnhancedRequestHandler(http.server.SimpleHTTPRequestHandler):
    """增强版请求处理器"""
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            # 返回增强版主页
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            with open('enhanced_web_interface.html', 'r', encoding='utf-8') as f:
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
            if not detection_active:
                detection_active = True
                thread = threading.Thread(target=camera_thread)
                thread.daemon = True
                thread.start()
                response = {'success': True, 'message': '增强版检测已开始'}
            else:
                response = {'success': False, 'message': '检测已在进行中'}
            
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
                if current_detection_result['is_compliant']:
                    # 保存照片
                    timestamp = int(time.time())
                    photo_filename = f"enhanced_photo_{timestamp}.jpg"
                    cv2.imwrite(photo_filename, current_frame)
                    
                    response = {
                        'success': True,
                        'message': '拍照成功！',
                        'photo_file': photo_filename,
                        'score': current_detection_result['overall_score'],
                        'is_compliant': True,
                        'summary': f"✅ 证件照完全合规 (评分: {current_detection_result['overall_score']:.0f}/100)"
                    }
                else:
                    response = {
                        'success': False,
                        'message': '照片不符合要求',
                        'issues': current_detection_result['suggestions'],
                        'score': current_detection_result['overall_score']
                    }
            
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
    print("🚀 启动增强版证件照检测Web应用...")
    
    # 初始化检测器
    if not initialize_detectors():
        print("❌ 无法启动应用，检测器初始化失败")
        return
    
    # 启动HTTP服务器
    PORT = 8000
    
    try:
        with socketserver.TCPServer(("", PORT), EnhancedRequestHandler) as httpd:
            print(f"🌐 增强版Web服务器启动成功")
            print(f"📱 请在浏览器中访问: http://localhost:{PORT}")
            print(f"🎯 集成了专业判定条件：人像位置、人像居中、占比符合要求")
            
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
