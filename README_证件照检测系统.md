# 证件照检测系统

基于AI的证件照规范检测系统，支持实时检测和单张图片检测。

## 📁 文件结构

```
📦 人脸检测/
├── 📁 gitkelong/                    # 原始git克隆的代码
│   ├── face_detection.py           # 人脸检测
│   ├── mark_detection.py           # 关键点检测
│   ├── pose_estimation.py          # 姿态估计
│   ├── assets/                     # 模型文件
│   └── ...
├── 📁 yilai/                       # 依赖包目录
├── background_detector.py          # 背景检测模块
├── face_position_detector.py       # 人脸位置检测模块
├── image_quality_detector.py       # 图像质量检测模块
├── occlusion_detector.py          # 遮挡物检测模块
├── id_photo_detector.py           # 主检测系统
├── demo_id_photo.py               # 演示程序
├── install_dependencies.bat       # 依赖安装脚本
├── requirements_extended.txt       # 扩展依赖列表
└── yaoqiu.md                      # 原始需求文档
```

## 🚀 快速开始

### 1. 安装依赖

运行依赖安装脚本：
```bash
install_dependencies.bat
```

或手动安装：
```bash
pip install numpy opencv-python pillow scikit-image matplotlib scipy onnxruntime
```

### 2. 检测单张图片

```bash
python demo_id_photo.py --image path/to/your/photo.jpg --output result.jpg
```

### 3. 实时摄像头检测

```bash
python demo_id_photo.py --realtime
```

## 📋 检测功能

### ✅ 已实现的功能

#### 1. **背景检测** (background_detector.py)
- ✅ 背景颜色检测（白色、浅灰色、浅蓝色）
- ✅ 背景均匀性检测
- ✅ 光照和阴影检测

#### 2. **人脸位置检测** (face_position_detector.py)
- ✅ 人脸居中检测
- ✅ 人脸大小占比检测
- ✅ 头部姿态检测（正视）

#### 3. **图像质量检测** (image_quality_detector.py)
- ✅ 文件格式检测（JPEG、24位彩色）
- ✅ 分辨率和像素数检测（300DPI、48万像素）
- ✅ 文件大小检测（20KB-200KB）
- ✅ 图像清晰度检测
- ✅ 噪声和压缩伪影检测

#### 4. **遮挡物检测** (occlusion_detector.py)
- ✅ 眼镜检测（反光和框架）
- ✅ 头发遮挡检测
- ✅ 其他遮挡物检测

#### 5. **综合检测系统** (id_photo_detector.py)
- ✅ 多模块整合
- ✅ 综合评分系统
- ✅ 智能建议生成
- ✅ 实时检测支持

## 📊 检测标准

### 拍摄要求（对应yaoqiu.md）

| 检测项目 | 标准要求 | 实现状态 |
|---------|---------|---------|
| 实时预览 | 视频帧转图片检测 | ✅ 已实现 |
| 人脸居中 | 人脸位于图像中央 | ✅ 已实现 |
| 人脸占比 | 40%-80%图像高度 | ✅ 已实现 |
| 背景颜色 | 白色/浅灰/浅蓝色 | ✅ 已实现 |
| 光线均匀 | 无阴影、光斑 | ✅ 已实现 |
| 眼镜检测 | 不得佩戴或有反光 | ✅ 已实现 |
| 头发遮挡 | 不得遮挡眼睛 | ✅ 已实现 |
| 头部姿态 | 正视相机 | ✅ 已实现 |

### 技术参数要求

| 参数 | 要求 | 实现状态 |
|-----|------|---------|
| 文件格式 | JPEG | ✅ 已实现 |
| 颜色深度 | 24位彩色 | ✅ 已实现 |
| 分辨率 | ≥300DPI | ✅ 已实现 |
| 像素数 | ≥48万像素 | ✅ 已实现 |
| 文件大小 | 20KB-200KB | ✅ 已实现 |
| 图像清晰度 | 无模糊 | ✅ 已实现 |

## 🎯 使用示例

### 检测结果示例

```
证件照检测结果
============================================================
✅ 检测成功
📊 综合评分: 85/100
📋 合规状态: ✅ 合规

📍 详细检测结果:
  🎨 背景检测: 90/100
    - 背景颜色: ✅ 白色
  📐 位置检测: 85/100
    - 居中: ✅
    - 尺寸: ✅
  🔍 质量检测: 80/100
    - 分辨率: ✅
    - 像素数: ✅
  👓 遮挡检测: 85/100
    - 眼镜: ✅ 无
    - 头发遮挡: ✅ 无

📝 总结:
  ✅ 证件照符合规范要求（评分：85/100）
```

### 实时检测界面

- 🟢 绿色框：位置和尺寸良好
- 🟡 黄色框：需要调整位置或尺寸
- 🔴 红色框：未检测到人脸
- 💬 实时建议：显示具体调整建议

## 🔧 高级配置

### 自定义检测参数

可以修改各检测模块的参数：

```python
# 修改人脸占比要求
detector.position_detector.min_face_ratio = 0.3
detector.position_detector.max_face_ratio = 0.9

# 修改背景颜色范围
detector.background_detector.background_colors['white']['lower'] = np.array([190, 190, 190])
```

### 添加新的背景颜色

```python
detector.background_detector.background_colors['custom'] = {
    'lower': np.array([R_min, G_min, B_min]),
    'upper': np.array([R_max, G_max, B_max]),
    'name': '自定义颜色'
}
```

## 🐛 故障排除

### 常见问题

1. **模型文件不存在**
   - 确保 `gitkelong/assets/` 目录下有模型文件
   - 运行 `git lfs pull` 下载大文件

2. **依赖包安装失败**
   - 运行 `install_dependencies.bat`
   - 或手动安装核心包：`pip install numpy opencv-python pillow`

3. **摄像头无法打开**
   - 检查摄像头是否被其他程序占用
   - 尝试更改摄像头索引：`cv2.VideoCapture(1)`

4. **检测精度不够**
   - 确保图像质量良好
   - 调整检测阈值参数

## 📈 性能优化

- **实时检测**：使用简化算法，保证流畅性
- **批量检测**：支持多张图片批量处理
- **GPU加速**：支持ONNX Runtime GPU版本

## 🤝 贡献

欢迎提交Issue和Pull Request来改进系统！

## 📄 许可证

本项目基于MIT许可证开源。
