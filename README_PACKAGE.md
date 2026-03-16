打包说明（Windows）

目标：生成一个可复制到其他 Windows 电脑运行的免安装版本。

## 方式选择

### 推荐：`--onedir`（更稳 + 更利于数据持久化）

- 输出是一个文件夹（例如 `dist\Pomodoro\`），把整个文件夹打包/拷贝即可。
- Tkinter 资源与依赖文件更容易随目录一起分发。

### 备选：`--onefile`（单文件更方便，但有取舍）

- 输出是单个 `Pomodoro.exe`。
- 注意：`--onefile` 运行时会解压到临时目录；如果程序把数据写在 `__file__` 同目录（本项目当前就是这种写法：`pomodoro_tasks.json`），可能导致“完成记录在重启后不保留/难以找到”。
  - 如需长期保留记录，建议使用 `--onedir`，或把数据保存位置改到用户目录（例如 `%APPDATA%`）。

## 使用现成脚本（当前仓库自带）

[build_package.bat](build_package.bat) 当前做的事情：

- 依赖：要求本机能运行 `py -3.8`（Python 3.8 x64）
- 自动安装：`pyinstaller==4.10`（偏向兼容较老系统，例如 Windows 7）
- 构建方式：`--onefile --windowed --name Pomodoro`
- 额外数据：把 `pomodoro_tasks.json` 打进包（`--add-data`）

运行：

```powershell
./build_package.bat
```

产物：

- `dist\Pomodoro.exe`

## 手动打包命令示例

### `--onedir`（推荐）

```powershell
py -3 -m pip install -U pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onedir --windowed --name Pomodoro pomodoro.py
```

### `--onefile`

```powershell
py -3 -m pip install -U pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name Pomodoro pomodoro.py
```

## Excel 导出依赖（可选）

- 导出 `.xlsx` 需要 `openpyxl`
- 未安装 `openpyxl` 时，程序会提示并自动降级导出为 CSV

安装：

```powershell
py -3 -m pip install openpyxl
```

## Spec 文件

仓库里有 [Pomodoro.spec](Pomodoro.spec)，也可以直接使用：

```powershell
py -3 -m PyInstaller Pomodoro.spec
```

