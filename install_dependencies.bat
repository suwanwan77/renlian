@echo off
echo 证件照检测系统 - 依赖包安装脚本
echo =====================================

echo.
echo 正在创建yilai目录...
if not exist yilai mkdir yilai

echo.
echo 尝试安装依赖包到yilai目录...
echo.

REM 清除代理设置
set HTTP_PROXY=
set HTTPS_PROXY=
set http_proxy=
set https_proxy=

echo 方法1: 使用阿里云镜像源
pip install numpy opencv-python pillow scikit-image matplotlib scipy --target yilai -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com

if %errorlevel% neq 0 (
    echo.
    echo 方法1失败，尝试方法2: 使用豆瓣镜像源
    pip install numpy opencv-python pillow scikit-image matplotlib scipy --target yilai -i https://pypi.douban.com/simple/ --trusted-host pypi.douban.com
)

if %errorlevel% neq 0 (
    echo.
    echo 方法2失败，尝试方法3: 使用清华镜像源
    pip install numpy opencv-python pillow scikit-image matplotlib scipy --target yilai -i https://pypi.tuna.tsinghua.edu.cn/simple/ --trusted-host pypi.tuna.tsinghua.edu.cn
)

if %errorlevel% neq 0 (
    echo.
    echo 方法3失败，尝试方法4: 使用默认源
    pip install numpy opencv-python pillow scikit-image matplotlib scipy --target yilai
)

echo.
echo 安装原有依赖包...
pip install coloredlogs flatbuffers humanfriendly mpmath protobuf sympy --target yilai -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com

echo.
echo 尝试安装ONNX Runtime...
pip install onnxruntime --target yilai -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com

echo.
echo 检查安装结果...
python -c "import sys; sys.path.insert(0, 'yilai'); import numpy, cv2, PIL; print('✅ 核心依赖包安装成功')" 2>nul
if %errorlevel% neq 0 (
    echo ❌ 部分依赖包安装失败
    echo.
    echo 请手动安装以下包：
    echo pip install numpy opencv-python pillow scikit-image matplotlib scipy
    echo.
) else (
    echo ✅ 依赖包安装完成
)

echo.
echo 安装完成！按任意键继续...
pause >nul
