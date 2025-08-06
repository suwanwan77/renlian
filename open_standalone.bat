@echo off
echo 🚀 启动证件照检测系统 - 独立版
echo =====================================

echo.
echo 正在打开独立版证件照检测系统...
echo 💡 这个版本直接在浏览器中运行，无需Python服务器
echo.

REM 检查HTML文件是否存在
if not exist "standalone_camera_test.html" (
    echo ❌ 找不到 standalone_camera_test.html 文件
    pause
    exit /b 1
)

echo ✅ 找到HTML文件，正在打开浏览器...

REM 尝试用默认浏览器打开
start "" "standalone_camera_test.html"

echo.
echo 🌐 浏览器应该已经打开了证件照检测系统
echo.
echo 📋 使用说明:
echo   1. 点击"开始检测"启动摄像头
echo   2. 调整位置使人脸居中
echo   3. 点击"拍照"保存图片
echo.
echo 💡 如果浏览器没有自动打开，请手动双击 standalone_camera_test.html 文件
echo.
echo ⚠️  注意: 首次使用时浏览器会询问摄像头权限，请点击"允许"
echo.

pause
