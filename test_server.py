"""
最简单的测试服务器
"""
import http.server
import socketserver
import webbrowser
import os

def main():
    PORT = 8000
    
    print(f"🚀 启动测试服务器...")
    print(f"📁 当前目录: {os.getcwd()}")
    print(f"📱 访问地址: http://localhost:{PORT}")
    
    try:
        # 创建简单的HTML文件
        html_content = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>测试页面</title>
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
            text-align: center;
        }
        h1 { color: #333; }
        .status { 
            padding: 15px; 
            margin: 20px 0; 
            border-radius: 5px; 
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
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
        .btn:hover { background: #0056b3; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎉 测试服务器运行成功！</h1>
        
        <div class="status">
            ✅ 如果您能看到这个页面，说明服务器工作正常
        </div>
        
        <p><strong>端口:</strong> 8000</p>
        <p><strong>时间:</strong> <span id="time"></span></p>
        
        <button class="btn" onclick="testAPI()">测试API</button>
        <button class="btn" onclick="location.reload()">刷新页面</button>
        
        <div id="result" style="margin-top: 20px;"></div>
    </div>

    <script>
        document.getElementById('time').textContent = new Date().toLocaleString();
        
        function testAPI() {
            document.getElementById('result').innerHTML = '<p>API测试功能暂未实现</p>';
        }
    </script>
</body>
</html>
        """
        
        # 保存HTML文件
        with open('test_page.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
        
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
            print("或者尝试使用其他端口")
    except KeyboardInterrupt:
        print("\n🛑 服务器已停止")
    finally:
        # 清理临时文件
        if os.path.exists('test_page.html'):
            os.remove('test_page.html')

if __name__ == '__main__':
    main()
