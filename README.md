# FileBat 🗂️

> 文件批量处理工具 · 终端版 — 重命名、复制、移动，一键搞定。

![Python](https://img.shields.io/badge/python-3.8%2B-green)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Features

- **批量重命名** — 前缀、后缀、查找替换、序号编号，实时预览
- **批量复制/移动** — 按扩展名筛选，复制或移动文件
- **Rich 终端 UI** — 彩色表格预览、交互式菜单
- **撤销支持** — 误操作一键回退
- **轻量** — 仅依赖 `rich`（纯 Python 包，无编译）

## Install & Run

```bash
# 安装依赖
pip3 install rich

# 运行
cd FileBat
python3 main.py
```

输入文件夹路径，然后选操作即可。

## 菜单

```
选择操作:
  [1] 📝 批量重命名
  [2] 📁 批量复制/移动
  [3] ↩️  撤销上一步
  [4] 📂 切换文件夹
  [5] ℹ️  查看状态
  [6] 🚪 退出
```

## Project structure

```
FileBat/
├── main.py            # 主程序（318 行）
├── requirements.txt   # rich
└── README.md
```

## Tech stack

| Component | Role |
|---|---|
| **Python 3** | Language |
| **Rich** | Terminal UI (tables / panels / prompts) |
| **os / shutil** | File operations |

## License

MIT
