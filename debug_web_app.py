"""
调试版Web应用 - 简化版本用于诊断问题
"""
import sys
import os
import http.server
import socketserver
import webbrowser
import json

# 添加依赖路径
sys.path.insert(0, 'yilai')

def create_simple_html():
    """创建简单的HTML页面"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>证件照检测系统 - 调试版</title>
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
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .status {
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
            text-align: center;
        }
        .success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        .info {
            background: #d1ecf1;
            color: #0c5460;
            border: 1px solid #bee5eb;
        }
        .error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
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
        .btn:hover {
            background: #0056b3;
        }
        .test-section {
            margin: 20px 0;
            padding: 15px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        .log {
            background: #f8f9fa;
            padding: 10px;
            border-radius: 5px;
            font-family: monospace;
            white-space: pre-wrap;
            max-height: 200px;
            overflow-y: auto;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 证件照检测系统 - 调试版</h1>
        
        <div class="status success">
            ✅ Web服务器运行正常！端口: 8000
        </div>
        
        <div class="test-section">
            <h3>📋 系统诊断</h3>
            <button class="btn" onclick="runDiagnostics()">运行诊断</button>
            <div id="diagnostics-result"></div>
        </div>
        
        <div class="test-section">
            <h3>📷 摄像头测试</h3>
            <button class="btn" onclick="testCamera()">测试摄像头</button>
            <div id="camera-result"></div>
        </div>
        
        <div class="test-section">
            <h3>🔍 检测器测试</h3>
            <button class="btn" onclick="testDetector()">测试检测器</button>
            <div id="detector-result"></div>
        </div>
        
        <div class="test-section">
            <h3>📝 系统日志</h3>
            <div id="system-log" class="log">等待操作...</div>
        </div>
        
        <div class="status info">
            <strong>说明：</strong>这是调试版本，用于诊断系统问题。<br>
            如果所有测试通过，说明系统正常，可以使用完整版应用。
        </div>
    </div>

    <script>
        function log(message) {
            const logElement = document.getElementById('system-log');
            const timestamp = new Date().toLocaleTimeString();
            logElement.textContent += `[${timestamp}] ${message}\n`;
            logElement.scrollTop = logElement.scrollHeight;
        }
        
        function showResult(elementId, success, message) {
            const element = document.getElementById(elementId);
            element.innerHTML = `<div class="status ${success ? 'success' : 'error'}">
                ${success ? '✅' : '❌'} ${message}
            </div>`;
        }
        
        async function runDiagnostics() {
            log('开始系统诊断...');
            
            try {
                const response = await fetch('/api/diagnostics');
                const result = await response.json();
                
                showResult('diagnostics-result', result.success, result.message);
                log(`诊断结果: ${result.message}`);
                
                if (result.details) {
                    result.details.forEach(detail => log(`  - ${detail}`));
                }
            } catch (error) {
                showResult('diagnostics-result', false, `诊断失败: ${error.message}`);
                log(`诊断错误: ${error.message}`);
            }
        }
        
        async function testCamera() {
            log('开始摄像头测试...');
            
            try {
                const response = await fetch('/api/test-camera');
                const result = await response.json();
                
                showResult('camera-result', result.success, result.message);
                log(`摄像头测试: ${result.message}`);
            } catch (error) {
                showResult('camera-result', false, `摄像头测试失败: ${error.message}`);
                log(`摄像头测试错误: ${error.message}`);
            }
        }
        
        async function testDetector() {
            log('开始检测器测试...');
            
            try {
                const response = await fetch('/api/test-detector');
                const result = await response.json();
                
                showResult('detector-result', result.success, result.message);
                log(`检测器测试: ${result.message}`);
            } catch (error) {
                showResult('detector-result', false, `检测器测试失败: ${error.message}`);
                log(`检测器测试错误: ${error.message}`);
            }
        }
        
        // 页面加载时自动运行诊断
        window.onload = function() {
            log('页面加载完成');
            log('Web应用调试版启动成功');
        };
    </script>
</body>
</html>
    """

class DebugHandler(http.server.SimpleHTTPRequestHandler):
    """调试版请求处理器"""
    
    def log_message(self, format, *args):
        """重写日志方法"""
        print(f"[{self.address_string()}] {format % args}")
    
    def do_GET(self):
        """处理GET请求"""
        print(f"收到请求: {self.path}")
        
        if self.path == '/':
            # 返回主页
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            
            html_content = create_simple_html()
            self.wfile.write(html_content.encode('utf-8'))
            print("返回主页HTML")
        
        elif self.path == '/api/diagnostics':
            # 系统诊断
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            details = []
            success = True
            
            try:
                # 检查Python版本
                import sys
                details.append(f"Python版本: {sys.version}")
                
                # 检查依赖包
                try:
                    import cv2
                    details.append(f"OpenCV版本: {cv2.__version__}")
                except ImportError:
                    details.append("OpenCV: 未安装")
                    success = False
                
                try:
                    import numpy as np
                    details.append(f"NumPy版本: {np.__version__}")
                except ImportError:
                    details.append("NumPy: 未安装")
                    success = False
                
                # 检查模型文件
                face_model = "gitkelong/assets/face_detector.onnx"
                landmark_model = "gitkelong/assets/face_landmarks.onnx"
                
                if os.path.exists(face_model):
                    details.append("人脸检测模型: 存在")
                else:
                    details.append("人脸检测模型: 不存在")
                    success = False
                
                if os.path.exists(landmark_model):
                    details.append("关键点检测模型: 存在")
                else:
                    details.append("关键点检测模型: 不存在")
                    success = False
                
                message = "系统诊断完成" if success else "发现问题"
                
            except Exception as e:
                success = False
                message = f"诊断过程中发生错误: {str(e)}"
                details.append(f"错误详情: {str(e)}")
            
            response = {
                'success': success,
                'message': message,
                'details': details
            }
            
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            print(f"返回诊断结果: {message}")
        
        elif self.path == '/api/test-camera':
            # 摄像头测试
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
                        response = {'success': True, 'message': f'摄像头工作正常，画面尺寸: {frame.shape}'}
                    else:
                        response = {'success': False, 'message': '无法读取摄像头画面'}
                else:
                    response = {'success': False, 'message': '无法打开摄像头'}
            except Exception as e:
                response = {'success': False, 'message': f'摄像头测试错误: {str(e)}'}
            
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            print(f"摄像头测试结果: {response['message']}")
        
        elif self.path == '/api/test-detector':
            # 检测器测试
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            try:
                sys.path.insert(0, 'gitkelong')
                from id_photo_detector import IDPhotoDetector
                
                face_model = "gitkelong/assets/face_detector.onnx"
                landmark_model = "gitkelong/assets/face_landmarks.onnx"
                
                detector = IDPhotoDetector(face_model, landmark_model)
                response = {'success': True, 'message': '检测器初始化成功'}
            except Exception as e:
                response = {'success': False, 'message': f'检测器测试错误: {str(e)}'}
            
            self.wfile.write(json.dumps(response, ensure_ascii=False).encode('utf-8'))
            print(f"检测器测试结果: {response['message']}")
        
        else:
            # 404
            self.send_response(404)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b'404 Not Found')
            print(f"404: {self.path}")

def main():
    """主函数"""
    PORT = 8000
    
    print("🚀 启动证件照检测系统调试版...")
    print(f"📁 工作目录: {os.getcwd()}")
    print(f"🐍 Python版本: {sys.version}")
    
    try:
        with socketserver.TCPServer(("", PORT), DebugHandler) as httpd:
            print(f"🌐 调试服务器启动成功")
            print(f"📱 请在浏览器中访问: http://localhost:{PORT}")
            print(f"🔧 这是调试版本，用于诊断问题")
            
            # 自动打开浏览器
            try:
                webbrowser.open(f'http://localhost:{PORT}')
                print("🌐 浏览器已自动打开")
            except:
                print("⚠️ 无法自动打开浏览器，请手动访问上述地址")
            
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
    
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"❌ 端口{PORT}已被占用，请先关闭其他程序或使用其他端口")
        else:
            print(f"❌ 启动服务器失败: {e}")
    except KeyboardInterrupt:
        print("\n🛑 调试服务器已停止")

if __name__ == '__main__':
    main()
