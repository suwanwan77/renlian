"""
最简单的Web服务器测试
"""
import http.server
import socketserver
import webbrowser
import os

def main():
    PORT = 8000
    
    print(f"🚀 启动最简单的Web服务器测试...")
    print(f"📁 当前目录: {os.getcwd()}")
    
    # 创建简单的HTML文件
    html_content = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>测试页面</title>
</head>
<body>
    <h1>🎉 Web服务器工作正常！</h1>
    <p>如果您能看到这个页面，说明Web服务器已经成功启动。</p>
    <p>端口: 8000</p>
    <p>时间: <span id="time"></span></p>
    
    <script>
        document.getElementById('time').textContent = new Date().toLocaleString();
    </script>
</body>
</html>
    """
    
    # 保存HTML文件
    with open('test_page.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    try:
        # 启动服务器
        handler = http.server.SimpleHTTPRequestHandler
        with socketserver.TCPServer(("", PORT), handler) as httpd:
            print(f"✅ 服务器启动成功！")
            print(f"🌐 访问地址: http://localhost:{PORT}/test_page.html")
            
            # 尝试打开浏览器
            try:
                webbrowser.open(f'http://localhost:{PORT}/test_page.html')
                print("🌐 浏览器已自动打开")
            except Exception as e:
                print(f"⚠️ 无法自动打开浏览器: {e}")
                print("请手动在浏览器中访问上述地址")
            
            print("按 Ctrl+C 停止服务器")
            httpd.serve_forever()
            
    except OSError as e:
        print(f"❌ 启动失败: {e}")
        if "Address already in use" in str(e):
            print("端口8000已被占用，请关闭其他程序后重试")
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    finally:
        # 清理临时文件
        if os.path.exists('test_page.html'):
            os.remove('test_page.html')

if __name__ == '__main__':
    main()
