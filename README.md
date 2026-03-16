# Pomodoro 番茄钟（Tkinter）

一个基于 Python + Tkinter 的番茄钟桌面小工具，主打“轻量、好看、够用”。

## 功能

- 工作 / 休息倒计时：开始 / 暂停 / 重置，结束弹窗提示并发声
- 自定义：任务名称、专注分钟、休息分钟
- 置顶：右上角图钉（📍/📌）一键切换窗口置顶
- 小窗模式：缩略悬浮窗（可拖动；滚轮缩放；Ctrl+滚轮调透明度）
- 今日完成列表：查看今天完成的专注记录
- 导出：CSV / Excel（.xlsx）/ JSON
- 清空：仅今天 / 全部 / 自定义日期范围

## 运行环境

- Python 3（Windows/macOS/Linux 均可；需要 Tkinter）
- 可选：`openpyxl`（用于导出 Excel `.xlsx`；未安装会自动降级导出为 CSV）

## 快速开始

在项目根目录执行：

```powershell
python pomodoro.py
```

可选安装 Excel 导出依赖：

```powershell
python -m pip install openpyxl
```

## 数据文件说明

- 完成记录保存在 `pomodoro_tasks.json`
- 程序只保留“当天”的完成任务：跨天会自动清空旧数据并重新开始记录

## 打包（Windows）

打包与分发说明见 [README_PACKAGE.md](README_PACKAGE.md)。

