"""
简单的Web应用测试
"""
import sys
import os
import http.server
import socketserver
import webbrowser
import json

# 添加依赖路径
sys.path.insert(0, 'yilai')

def test_basic_server():
    """测试基本HTTP服务器"""
    
    class SimpleHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/':
                self.send_response(200)
                self.send_header('Content-type', 'text/html; charset=utf-8')
                self.end_headers()
                
                html_content = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>证件照检测系统测试</title>
    <style>
        body { 
            font-family: Arial, sans-serif; 
            max-width: 800px; 
            margin: 50px auto; 
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 { color: #333; text-align: center; }
        .status { 
            padding: 15px; 
            margin: 20px 0; 
            border-radius: 5px; 
            text-align: center;
        }
        .success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .info { background: #d1ecf1; color: #0c5460; border: 1px solid #bee5eb; }
        .btn {
            background: #007bff;
            color: white;
            padding: 10px 20px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            margin: 10px;
            font-size: 16px;
        }
        .btn:hover { background: #0056b3; }
        .test-section {
            margin: 20px 0;
            padding: 15px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 证件照检测系统</h1>
        
        <div class="status success">
            ✅ Web服务器运行正常！
        </div>
        
        <div class="test-section">
            <h3>📋 系统状态检查</h3>
            <div id="system-status">正在检查系统状态...</div>
        </div>
        
        <div class="test-section">
            <h3>📷 摄像头测试</h3>
            <button class="btn" onclick="testCamera()">测试摄像头</button>
            <div id="camera-status"></div>
        </div>
        
        <div class="test-section">
            <h3>🔍 检测器测试</h3>
            <button class="btn" onclick="testDetector()">测试检测器</button>
            <div id="detector-status"></div>
        </div>
        
        <div class="status info">
            <strong>下一步：</strong>如果所有测试通过，可以运行完整的Web应用：<br>
            <code>python simple_web_app.py</code>
        </div>
    </div>

    <script>
        // 检查系统状态
        function checkSystemStatus() {
            fetch('/api/test')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('system-status').innerHTML = 
                        data.success ? '✅ 系统正常' : '❌ 系统异常: ' + data.message;
                })
                .catch(error => {
                    document.getElementById('system-status').innerHTML = '❌ 无法连接到后端';
                });
        }
        
        function testCamera() {
            document.getElementById('camera-status').innerHTML = '正在测试摄像头...';
            fetch('/api/test-camera')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('camera-status').innerHTML = 
                        data.success ? '✅ 摄像头正常' : '❌ 摄像头异常: ' + data.message;
                })
                .catch(error => {
                    document.getElementById('camera-status').innerHTML = '❌ 摄像头测试失败';
                });
        }
        
        function testDetector() {
            document.getElementById('detector-status').innerHTML = '正在测试检测器...';
            fetch('/api/test-detector')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('detector-status').innerHTML = 
                        data.success ? '✅ 检测器正常' : '❌ 检测器异常: ' + data.message;
                })
                .catch(error => {
                    document.getElementById('detector-status').innerHTML = '❌ 检测器测试失败';
                });
        }
        
        // 页面加载时检查系统状态
        window.onload = function() {
            checkSystemStatus();
        };
    </script>
</body>
</html>
                """
                self.wfile.write(html_content.encode('utf-8'))
            
            elif self.path == '/api/test':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                response = {'success': True, 'message': 'Web服务器正常运行'}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            
            elif self.path == '/api/test-camera':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                try:
                    import cv2
                    cap = cv2.VideoCapture(0)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        cap.release()
                        if ret:
                            response = {'success': True, 'message': '摄像头工作正常'}
                        else:
                            response = {'success': False, 'message': '无法读取摄像头画面'}
                    else:
                        response = {'success': False, 'message': '无法打开摄像头'}
                except Exception as e:
                    response = {'success': False, 'message': f'摄像头测试错误: {str(e)}'}
                
                self.wfile.write(json.dumps(response).encode('utf-8'))
            
            elif self.path == '/api/test-detector':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                try:
                    sys.path.insert(0, 'gitkelong')
                    from id_photo_detector import IDPhotoDetector
                    
                    face_model = "gitkelong/assets/face_detector.onnx"
                    landmark_model = "gitkelong/assets/face_landmarks.onnx"
                    
                    if not os.path.exists(face_model):
                        response = {'success': False, 'message': '人脸检测模型文件不存在'}
                    elif not os.path.exists(landmark_model):
                        response = {'success': False, 'message': '关键点检测模型文件不存在'}
                    else:
                        detector = IDPhotoDetector(face_model, landmark_model)
                        response = {'success': True, 'message': '检测器初始化成功'}
                except Exception as e:
                    response = {'success': False, 'message': f'检测器测试错误: {str(e)}'}
                
                self.wfile.write(json.dumps(response).encode('utf-8'))
            
            else:
                self.send_response(404)
                self.end_headers()
    
    PORT = 8001
    
    try:
        with socketserver.TCPServer(("", PORT), SimpleHandler) as httpd:
            print(f"🌐 测试服务器启动成功")
            print(f"📱 请在浏览器中访问: http://localhost:{PORT}")
            
            # 自动打开浏览器
            webbrowser.open(f'http://localhost:{PORT}')
            
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
    
    except KeyboardInterrupt:
        print("\n🛑 测试服务器已停止")

if __name__ == '__main__':
    print("🚀 启动证件照检测系统测试...")
    test_basic_server()
