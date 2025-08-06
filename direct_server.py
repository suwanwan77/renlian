"""
直接启动的简单服务器
"""
import http.server
import socketserver
import webbrowser
import threading
import time

def start_server():
    PORT = 8000
    
    class MyHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            print(f"[{time.strftime('%H:%M:%S')}] {format % args}")
    
    try:
        with socketserver.TCPServer(("", PORT), MyHandler) as httpd:
            print(f"🚀 服务器启动成功！")
            print(f"📱 访问地址: http://localhost:{PORT}")
            print(f"📁 当前目录文件:")
            import os
            files = [f for f in os.listdir('.') if f.endswith('.html')]
            for f in files:
                print(f"  - {f}")
            
            # 延迟打开浏览器
            def open_browser():
                time.sleep(2)
                try:
                    webbrowser.open(f'http://localhost:{PORT}/local_camera_app.html')
                    print("🌐 浏览器已自动打开")
                except:
                    print("⚠️ 请手动打开浏览器访问")
            
            threading.Thread(target=open_browser, daemon=True).start()
            
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
            
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"❌ 端口{PORT}已被占用")
            print("尝试使用其他端口...")
            # 尝试其他端口
            for port in [8001, 8080, 9000]:
                try:
                    with socketserver.TCPServer(("", port), MyHandler) as httpd:
                        print(f"✅ 使用端口{port}启动成功！")
                        webbrowser.open(f'http://localhost:{port}/local_camera_app.html')
                        httpd.serve_forever()
                        break
                except:
                    continue
        else:
            print(f"❌ 启动失败: {e}")
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")

if __name__ == '__main__':
    start_server()
