@echo off
echo 🚀 正在打开证件照检测系统页面...
echo.

echo 📱 尝试打开完整版检测系统...
start "" "local_camera_app.html"

timeout /t 2 /nobreak >nul

echo 📱 尝试打开独立版检测系统...
start "" "standalone_camera_test.html"

timeout /t 2 /nobreak >nul

echo 🧪 尝试打开测试页面...
start "" "test_page_simple.html"

echo.
echo ✅ 页面已尝试打开
echo 💡 如果页面没有显示，请检查浏览器标签页
echo 💡 或者手动双击HTML文件打开
echo.
pause
