@echo off
echo 🚀 启动增强版证件照检测系统
echo =====================================

echo.
echo 🎯 增强版特色功能:
echo   • 人像位置专业判定
echo   • 人像居中精确检测
echo   • 占比符合要求分析
echo   • 综合评分系统
echo   • 详细调整建议
echo.

echo 正在检查依赖...
python -c "import sys; sys.path.insert(0, 'yilai'); import cv2, numpy; print('✅ 基础依赖正常')" 2>nul
if %errorlevel% neq 0 (
    echo ❌ 依赖包检查失败，请先运行 install_dependencies.bat
    pause
    exit /b 1
)

echo.
echo 正在检查判定条件模块...
python -c "import sys; sys.path.insert(0, 'pandingtiaojian'); from 人像位置判定 import 人像位置判定器; print('✅ 判定条件模块正常')" 2>nul
if %errorlevel% neq 0 (
    echo ❌ 判定条件模块检查失败
    pause
    exit /b 1
)

echo.
echo 正在检查模型文件...
if not exist "gitkelong\assets\face_detector.onnx" (
    echo ⚠️ 人脸检测模型文件不存在，将使用简化版本
) else (
    echo ✅ 人脸检测模型文件存在
)

if not exist "gitkelong\assets\face_landmarks.onnx" (
    echo ⚠️ 关键点检测模型文件不存在，将使用简化版本
) else (
    echo ✅ 关键点检测模型文件存在
)

echo.
echo 正在启动增强版Web应用...
echo 📱 浏览器将自动打开 http://localhost:8000
echo 💡 如果浏览器没有自动打开，请手动访问上述地址
echo ⏹️  按 Ctrl+C 停止服务器
echo.

python enhanced_web_app.py

echo.
echo 🛑 增强版Web应用已停止
pause
