"""
修复版证件照检测Web应用
解决JSON解析错误问题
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
from urllib.parse import urlparse
import webbrowser

# 添加依赖路径
sys.path.insert(0, 'yilai')

# 全局变量
camera = None
detection_active = False
current_frame = None
web_data = {
    'frame': None,
    'detection': None,
    'status': 'stopped'
}

def simple_face_detection(frame):
    """简化的人脸检测"""
    try:
        # 使用OpenCV的内置人脸检测器
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        
        if len(faces) > 0:
            # 取最大的人脸
            largest_face = max(faces, key=lambda x: x[2] * x[3])
            x, y, w, h = largest_face
            return {
                'has_face': True,
                'face_bbox': (x, y, x+w, y+h),
                'multiple_faces': len(faces) > 1
            }
        else:
            return {'has_face': False}
    except Exception as e:
        print(f"人脸检测错误: {e}")
        return {'has_face': False, 'error': str(e)}

def analyze_face_position(image_shape, face_bbox):
    """分析人脸位置"""
    try:
        h, w = image_shape[:2]
        x1, y1, x2, y2 = face_bbox
        
        # 计算人脸中心
        face_center_x = (x1 + x2) / 2
        face_center_y = (y1 + y2) / 2
        
        # 计算图像中心
        image_center_x = w / 2
        image_center_y = h / 2
        
        # 计算偏移
        offset_x = abs(face_center_x - image_center_x) / w
        offset_y = abs(face_center_y - image_center_y) / h
        
        # 计算人脸占比
        face_width = x2 - x1
        face_height = y2 - y1
        width_ratio = face_width / w
        height_ratio = face_height / h
        
        # 判定结果
        is_centered = offset_x < 0.1 and offset_y < 0.1
        is_size_good = 0.3 < height_ratio < 0.8 and 0.2 < width_ratio < 0.6
        
        # 计算评分
        centering_score = max(0, 100 * (1 - (offset_x + offset_y) / 0.2))
        size_score = 100 if is_size_good else 50
        overall_score = (centering_score + size_score) / 2
        
        # 生成建议
        suggestions = []
        if not is_centered:
            if face_center_x < image_center_x:
                suggestions.append("请向右移动")
            else:
                suggestions.append("请向左移动")
            if face_center_y < image_center_y:
                suggestions.append("请向下移动")
            else:
                suggestions.append("请向上移动")
        
        if not is_size_good:
            if height_ratio < 0.3:
                suggestions.append("请靠近相机")
            elif height_ratio > 0.8:
                suggestions.append("请远离相机")
        
        return {
            'is_centered': is_centered,
            'is_size_good': is_size_good,
            'overall_score': overall_score,
            'suggestions': suggestions,
            'details': {
                'height_ratio': height_ratio,
                'width_ratio': width_ratio,
                'offset_x': offset_x,
                'offset_y': offset_y
            }
        }
    except Exception as e:
        print(f"位置分析错误: {e}")
        return {
            'is_centered': False,
            'is_size_good': False,
            'overall_score': 0,
            'suggestions': [f'分析错误: {str(e)}']
        }

def format_detection_result(face_result, position_analysis=None):
    """格式化检测结果"""
    if not face_result.get('has_face', False):
        return {
            'status': 'no_face',
            'message': '未检测到人脸',
            'suggestions': ['请将人脸移入画面中央'],
            'is_compliant': False,
            'overall_score': 0,
            'details': {
                'compliant_count': 0,
                'total_count': 2,
                'centered': False,
                'size_good': False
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
                'total_count': 2,
                'centered': False,
                'size_good': False
            }
        }
    
    if position_analysis is None:
        return {
            'status': 'detected',
            'message': '检测到人脸',
            'suggestions': ['正在分析位置...'],
            'is_compliant': False,
            'overall_score': 50,
            'details': {
                'compliant_count': 1,
                'total_count': 2,
                'centered': False,
                'size_good': False
            }
        }
    
    # 计算合规项目数
    compliant_count = sum([
        position_analysis['is_centered'],
        position_analysis['is_size_good']
    ])
    
    return {
        'status': 'detected',
        'message': f'检测正常 ({compliant_count}/2项合规) - 评分: {position_analysis["overall_score"]:.0f}/100',
        'suggestions': position_analysis['suggestions'] if position_analysis['suggestions'] else ['位置良好，可以拍摄'],
        'is_compliant': compliant_count == 2,
        'overall_score': position_analysis['overall_score'],
        'details': {
            'compliant_count': compliant_count,
            'total_count': 2,
            'centered': position_analysis['is_centered'],
            'size_good': position_analysis['is_size_good']
        }
    }

def draw_detection_overlay(frame, face_result, position_analysis=None):
    """绘制检测结果覆盖层"""
    annotated_frame = frame.copy()
    
    if face_result.get('has_face', False) and 'face_bbox' in face_result:
        x1, y1, x2, y2 = face_result['face_bbox']
        
        # 根据检测结果选择颜色
        if position_analysis and position_analysis['is_centered'] and position_analysis['is_size_good']:
            color = (0, 255, 0)  # 绿色 - 良好
            status = "GOOD"
        elif position_analysis:
            color = (0, 255, 255)  # 黄色 - 需要调整
            status = "ADJUST"
        else:
            color = (255, 0, 0)  # 蓝色 - 检测中
            status = "DETECTING"
        
        # 绘制人脸框
        cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 3)
        cv2.putText(annotated_frame, status, (x1, y1-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        # 显示评分
        if position_analysis:
            score_text = f"Score: {position_analysis['overall_score']:.0f}"
            cv2.putText(annotated_frame, score_text, (x1, y2+25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    else:
        # 没有检测到人脸
        h, w = frame.shape[:2]
        cv2.rectangle(annotated_frame, (10, 10), (w-10, h-10), (0, 0, 255), 3)
        cv2.putText(annotated_frame, "NO FACE", (w//2-50, h//2), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    
    return annotated_frame

def camera_thread():
    """摄像头线程"""
    global camera, detection_active, current_frame, web_data
    
    try:
        camera = cv2.VideoCapture(0)
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        if not camera.isOpened():
            print("❌ 无法打开摄像头")
            web_data['status'] = 'error'
            web_data['detection'] = {'message': '无法打开摄像头', 'status': 'error'}
            return
        
        print("✅ 摄像头启动成功")
        web_data['status'] = 'running'
        
        while detection_active:
            ret, frame = camera.read()
            if not ret:
                break
            
            current_frame = frame.copy()
            
            try:
                # 人脸检测
                face_result = simple_face_detection(frame)
                
                if face_result.get('has_face', False):
                    # 位置分析
                    position_analysis = analyze_face_position(frame.shape, face_result['face_bbox'])
                    
                    # 绘制检测结果
                    annotated_frame = draw_detection_overlay(frame, face_result, position_analysis)
                    
                    # 格式化检测结果
                    detection_result = format_detection_result(face_result, position_analysis)
                else:
                    # 没有检测到人脸
                    annotated_frame = draw_detection_overlay(frame, face_result)
                    detection_result = format_detection_result(face_result)
                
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
        
    except Exception as e:
        print(f"摄像头线程错误: {e}")
        web_data['status'] = 'error'
        web_data['detection'] = {'message': f'摄像头错误: {e}', 'status': 'error'}
    finally:
        if camera:
            camera.release()
            print("📹 摄像头已关闭")
        
        web_data['status'] = 'stopped'
        web_data['frame'] = None

class FixedRequestHandler(http.server.SimpleHTTPRequestHandler):
    """修复版请求处理器"""
    
    def log_message(self, format, *args):
        """重写日志方法，减少输出"""
        pass
    
    def do_GET(self):
        """处理GET请求"""
        parsed_path = urlparse(self.path)
        
        try:
            if parsed_path.path == '/':
                # 返回主页
                self.send_response(200)
                self.send_header('Content-type', 'text/html; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                # 检查HTML文件是否存在
                if os.path.exists('enhanced_web_interface.html'):
                    with open('enhanced_web_interface.html', 'r', encoding='utf-8') as f:
                        self.wfile.write(f.read().encode('utf-8'))
                else:
                    # 返回简单的HTML页面
                    html = """
<!DOCTYPE html>
<html>
<head><title>证件照检测系统</title></head>
<body>
<h1>证件照检测系统</h1>
<p>HTML文件未找到，请检查文件是否存在。</p>
</body>
</html>
                    """
                    self.wfile.write(html.encode('utf-8'))
            
            elif parsed_path.path == '/api/status':
                # 返回当前状态
                self.send_response(200)
                self.send_header('Content-type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                response = {
                    'status': web_data['status'],
                    'frame': web_data['frame'],
                    'detection': web_data['detection']
                }
                
                json_str = json.dumps(response, ensure_ascii=False)
                self.wfile.write(json_str.encode('utf-8'))
            
            elif parsed_path.path == '/api/start':
                # 开始检测
                global detection_active
                if not detection_active:
                    detection_active = True
                    thread = threading.Thread(target=camera_thread)
                    thread.daemon = True
                    thread.start()
                    response = {'success': True, 'message': '检测已开始'}
                else:
                    response = {'success': False, 'message': '检测已在进行中'}
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                json_str = json.dumps(response, ensure_ascii=False)
                self.wfile.write(json_str.encode('utf-8'))
            
            elif parsed_path.path == '/api/stop':
                # 停止检测
                global detection_active
                detection_active = False
                response = {'success': True, 'message': '检测已停止'}
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                json_str = json.dumps(response, ensure_ascii=False)
                self.wfile.write(json_str.encode('utf-8'))
            
            elif parsed_path.path == '/api/capture':
                # 拍照
                global current_frame
                
                if current_frame is None:
                    response = {'success': False, 'message': '没有可用的画面'}
                elif web_data['detection'] and web_data['detection'].get('is_compliant', False):
                    # 保存照片
                    timestamp = int(time.time())
                    photo_filename = f"captured_photo_{timestamp}.jpg"
                    cv2.imwrite(photo_filename, current_frame)
                    
                    response = {
                        'success': True,
                        'message': '拍照成功！',
                        'photo_file': photo_filename,
                        'score': web_data['detection'].get('overall_score', 0),
                        'summary': '证件照检测合格'
                    }
                else:
                    response = {
                        'success': False,
                        'message': '照片不符合要求',
                        'issues': web_data['detection'].get('suggestions', ['请调整位置']) if web_data['detection'] else ['请先开始检测']
                    }
                
                self.send_response(200)
                self.send_header('Content-type', 'application/json; charset=utf-8')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                json_str = json.dumps(response, ensure_ascii=False)
                self.wfile.write(json_str.encode('utf-8'))
            
            else:
                # 404
                self.send_response(404)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(b'404 Not Found')
        
        except Exception as e:
            print(f"请求处理错误: {e}")
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            error_response = {'error': str(e)}
            self.wfile.write(json.dumps(error_response).encode('utf-8'))

def main():
    """主函数"""
    print("🚀 启动修复版证件照检测Web应用...")
    
    # 启动HTTP服务器
    PORT = 8000
    
    try:
        with socketserver.TCPServer(("", PORT), FixedRequestHandler) as httpd:
            print(f"🌐 修复版Web服务器启动成功")
            print(f"📱 请在浏览器中访问: http://localhost:{PORT}")
            
            # 自动打开浏览器
            webbrowser.open(f'http://localhost:{PORT}')
            
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
    
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
        global detection_active
        detection_active = False
    except Exception as e:
        print(f"❌ 服务器启动失败: {e}")

if __name__ == '__main__':
    main()
