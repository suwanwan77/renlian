@echo off
echo 🚀 启动证件照检测Web应用
echo ================================

echo.
echo 正在检查依赖...
python -c "import sys; sys.path.insert(0, 'yilai'); import cv2, numpy; print('✅ 基础依赖正常')" 2>nul
if %errorlevel% neq 0 (
    echo ❌ 依赖包检查失败，请先运行 install_dependencies.bat
    pause
    exit /b 1
)

echo.
echo 正在检查模型文件...
if not exist "gitkelong\assets\face_detector.onnx" (
    echo ❌ 人脸检测模型文件不存在
    pause
    exit /b 1
)

if not exist "gitkelong\assets\face_landmarks.onnx" (
    echo ❌ 关键点检测模型文件不存在
    pause
    exit /b 1
)

echo ✅ 模型文件检查通过

echo.
echo 正在启动Web应用...
echo 📱 浏览器将自动打开 http://localhost:8000
echo 💡 如果浏览器没有自动打开，请手动访问上述地址
echo ⏹️  按 Ctrl+C 停止服务器
echo.

python simple_web_app.py

echo.
echo 🛑 Web应用已停止
pause
