# Pomodoro 番茄钟
# 作者：大雄
一个基于 Python + Tkinter 的桌面番茄钟工具，主打轻量、直观、开箱即用。

目前项目已经支持任务管理、番茄钟计时、完成列表查看、Excel/CSV 导入导出，以及小窗模式等常用功能。

## 功能特点

- 番茄钟计时：支持开始、暂停、重置，工作/休息模式自动切换
- 今日任务：可添加、编辑、删除任务，并在任务列表中直接进入某个任务的计时页
- 列表排序：今日任务按添加顺序倒序展示，最近添加的任务排在最前
- 计时锁定：当某个任务正在计时，返回今日任务页时，只有当前任务可点击，其他任务会灰显并禁用操作
- 完成列表：已完成任务会移出今日任务，集中显示在完成列表中
- 数据导出：完成列表支持导出为 Excel `.xlsx`；未安装 `openpyxl` 时可自动降级导出为 CSV
- 数据导入：支持导入本程序导出的 Excel/CSV 文件，并自动跳过重复的完成记录
- 小窗模式：支持切换悬浮小窗，方便在桌面边角查看倒计时
- 窗口置顶：支持主窗口/小窗置顶

## 运行环境

- Python 3.10+
- Tkinter
- 可选依赖：`openpyxl`
  用于导出和导入 Excel `.xlsx`

## 快速开始

在项目根目录执行：

```powershell
python pomodoro.py
```

如果你想使用真正的 Excel 导入导出，先安装：

```powershell
python -m pip install openpyxl
```

## 数据文件

程序默认使用项目目录下的 `pomodoro_tasks.json` 保存数据，主要包含：

- `task_items`：任务列表
- `focus_sessions`：专注记录

## 导出说明

完成列表支持以下导出格式：

- Excel `.xlsx`
- CSV `.csv`

导出内容包含以下字段：

- `id`
- `name`
- `spent_min`
- `completed_time`

如果当前环境没有安装 `openpyxl`：

- 选择 `.xlsx` 时会提示并自动改为导出 `.csv`
- 仍然可以正常备份完成列表数据

## 导入说明

完成列表支持从以下文件导入：

- 本程序导出的 Excel `.xlsx`
- 本程序导出的 CSV `.csv`

导入规则：

- 只导入完成记录
- 不覆盖当前已有的未完成任务
- 如果检测到重复完成记录，会自动跳过
- 导入成功后会刷新完成列表和任务主页

## 项目结构

```text
.
├─ pomodoro.py
├─ pomodoro_tasks.json
├─ README.md
├─ README_PACKAGE.md
├─ Pomodoro.spec
├─ build_package.bat
├─ build/
├─ dist/
├─ tools/
└─ wheels/
```

## 打包

Windows 打包说明见：

[README_PACKAGE.md](README_PACKAGE.md)

