#!/usr/bin/env python3
import platform
try:
    import winsound
except Exception:
    winsound = None

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import tkinter.font as tkfont
import csv
import json
import os
import sys
from datetime import datetime, date, timedelta
import math
import random


# Simple tooltip helper for Tk widgets
class Tooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tipwindow = None
        widget.bind('<Enter>', self._enter)
        widget.bind('<Leave>', self._leave)

    def _enter(self, event=None):
        self.showtip()

    def _leave(self, event=None):
        self.hidetip()

    def showtip(self):
        if self.tipwindow:
            return
        try:
            x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
            self.tipwindow = tw = tk.Toplevel(self.widget)
            tw.wm_overrideredirect(True)
            tw.wm_geometry(f"+{x}+{y}")
            lbl = tk.Label(tw, text=self.text, bg='#FFFFE0', relief='solid', borderwidth=1, font=('Segoe UI', 9))
            lbl.pack(ipadx=6, ipady=2)
        except Exception:
            pass

    def hidetip(self):
        if self.tipwindow:
            try:
                self.tipwindow.destroy()
            except Exception:
                pass
            self.tipwindow = None

class PomodoroApp:
    def __init__(self, root):
        self.root = root
        root.title("Pomodoro 番茄钟")
        root.resizable(False, False)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        # 状态与变量
        self.work_var = tk.IntVar(value=25)
        self.break_var = tk.IntVar(value=5)
        self.work_name_var = tk.StringVar(value='任务')
        self.mode = 'Work'
        self.running = False
        self._timer_job = None
        self.total_seconds = self.work_var.get() * 60
        self.remaining = self.total_seconds

        # 字体与样式
        # try a slightly more modern-looking font fallbacks
        self.title_font = tkfont.Font(family='Segoe UI', size=14, weight='bold')
        self.timer_font = tkfont.Font(family='Segoe UI', size=40, weight='bold')
        self.small_font = tkfont.Font(family='Segoe UI', size=10)
        self.focus_label_font = tkfont.Font(family='Segoe UI', size=9, weight='bold')
        self.focus_value_font = tkfont.Font(family='Segoe UI', size=12, weight='bold')

        # 全新艺术感主题配色（霓虹 + 星云）
        self.palette = {
            'window_bg': '#EAF6FF',
            'card_bg': '#FFFFFF',
            'card_bg_alt': '#F6FBFF',
            'border': '#D6E8FF',
            'text': '#07203A',
            'muted': '#5B6D84',
            'input_bg': '#FFFFFF',
            'shadow': '#E6F2FF',
            # 蓝色主调（统一）
            'accent_work': '#2B6DF6',
            'accent_work_hover': '#1F5FED',
            'accent_work_glow': '#89B7FF',
            'accent_work_glow2': '#BFDFFF',
            'accent_break': '#37B3FF',
            'accent_break_hover': '#269BE6',
            'accent_break_glow': '#9FE6FF',
            'accent_break_glow2': '#CCF5FF',
            'accent_cyan': '#0B79FF',
            'danger': '#FF5C5C',
            'danger_hover': '#E54848',
            # mini button custom green
            'mini_btn_bg': '#2ECC71',
            'mini_btn_hover': '#27AE60',
        }

        # 主画布
        self.canvas_width = 360
        self.canvas_height = 360
        self.canvas = tk.Canvas(root, width=self.canvas_width, height=self.canvas_height, highlightthickness=0, bg=self.palette['window_bg'])
        self.canvas.grid(row=0, column=0, padx=18, pady=(18,6), sticky='nsew')
        self.center_x = self.canvas_width // 2
        self.center_y = self.canvas_height // 2
        self.radius = min(self.canvas_width, self.canvas_height) // 2 - 24
        self.bg_circle = None
        self.progress_arc = None
        self.mode_text_id = None
        self.time_text_id = None
        self._recreate_canvas_items()

        # 置顶按钮
        try:
            self._always_on_top = False
            self.top_btn = ttk.Button(root, text='📍', width=2, command=self._toggle_always_on_top_ui)
            self.top_btn.place(relx=1.0, x=-12, y=8, anchor='ne')
        except Exception:
            pass

        # 绑定窗口大小变化与关闭拦截
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        try:
            root.protocol('WM_DELETE_WINDOW', self._on_close)
        except Exception:
            pass

        # 控件区域
        self.controls = ttk.Frame(root, padding=(8,6))
        self.controls.grid(row=1, column=0, pady=(4,12))

        self.style = ttk.Style()
        try:
            self.style.theme_use('clam')
        except Exception:
            pass

        for i in range(3):
            self.controls.columnconfigure(i, weight=1)

        self.start_pause_btn = ttk.Button(self.controls, text="开始", style='Accent.TButton', command=self._toggle_start_pause, width=12)
        self.start_pause_btn.grid(row=0, column=0, padx=6, sticky='ew')
        self.reset_btn = ttk.Button(self.controls, text="重置", style='Danger.TButton', command=self.reset, width=12)
        self.reset_btn.grid(row=0, column=1, padx=6, sticky='ew')
        self.mini_var = tk.BooleanVar(value=False)
        self.mini_btn = ttk.Button(self.controls, text="小窗模式", style='Mini.TButton', command=self._toggle_mini, width=10)
        self.mini_btn.grid(row=0, column=2, padx=(8,0), sticky='ew')

        # hover bindings for nicer interactivity
        try:
            self.start_pause_btn.bind('<Enter>', lambda e: self.start_pause_btn.config(style='AccentHover.TButton'))
            self.start_pause_btn.bind('<Leave>', lambda e: self.start_pause_btn.config(style='Accent.TButton'))
            self.reset_btn.bind('<Enter>', lambda e: self.reset_btn.config(style='DangerHover.TButton'))
            self.reset_btn.bind('<Leave>', lambda e: self.reset_btn.config(style='Danger.TButton'))
            # mini button should darken (green) on hover, not become white
            self.mini_btn.bind('<Enter>', lambda e: self.mini_btn.config(style='MiniHover.TButton'))
            self.mini_btn.bind('<Leave>', lambda e: self.mini_btn.config(style='Mini.TButton'))
        except Exception:
            pass

        # 设置栏
        self.settings = ttk.Frame(root, padding=(8,4), style='Card.TFrame')
        self.settings.grid(row=2, column=0, pady=(0,8))
        ttk.Label(self.settings, text="任务名称:", font=self.small_font, foreground=self.palette['accent_cyan']).grid(row=0, column=0, sticky='e', padx=(0,4))
        self.work_name_entry = ttk.Entry(self.settings, textvariable=self.work_name_var, width=10, font=self.small_font)
        self.work_name_entry.grid(row=0, column=1, padx=(0,12))
        try:
            self.work_name_entry.configure(state='readonly')
        except Exception:
            pass
        ttk.Label(self.settings, text="专注:", font=self.small_font, foreground=self.palette['accent_cyan']).grid(row=0, column=2, sticky='e', padx=(0,4))
        self.work_spin = ttk.Spinbox(self.settings, from_=1, to=180, textvariable=self.work_var, width=4, command=self._on_setting_change, font=self.small_font)
        self.work_spin.grid(row=0, column=3, padx=(0,8))
        ttk.Label(self.settings, text="休息:", font=self.small_font, foreground=self.palette['accent_cyan']).grid(row=0, column=4, sticky='e', padx=(0,4))
        self.break_spin = ttk.Spinbox(self.settings, from_=1, to=60, textvariable=self.break_var, width=4, command=self._on_setting_change, font=self.small_font)
        self.break_spin.grid(row=0, column=5, padx=(0,8))
        try:
            for i in range(8):
                self.settings.columnconfigure(i, weight=0)
        except Exception:
            pass

        # 绑定变量与事件
        try:
            self.work_var.trace_add('write', lambda *a: self._on_setting_change())
            self.break_var.trace_add('write', lambda *a: self._on_setting_change())
            self.work_name_var.trace_add('write', lambda *a: self._update_visuals())
        except Exception:
            try:
                self.work_var.trace('w', lambda *a: self._on_setting_change())
                self.break_var.trace('w', lambda *a: self._on_setting_change())
                self.work_name_var.trace('w', lambda *a: self._update_visuals())
            except Exception:
                pass

        try:
            self.work_spin.bind('<FocusOut>', lambda e: self._on_setting_change())
            self.work_spin.bind('<Return>', lambda e: self._on_setting_change())
            self.break_spin.bind('<FocusOut>', lambda e: self._on_setting_change())
            self.break_spin.bind('<Return>', lambda e: self._on_setting_change())
            self.work_name_entry.bind('<FocusOut>', lambda e: self._update_visuals())
            self.work_name_entry.bind('<Return>', lambda e: self._update_visuals())
        except Exception:
            pass

        # 初始化显示与任务存储
        self._update_visuals()
        # 优先从程序所在目录获取存储路径，解决打包后相对路径变化的问题
        app_dir = os.path.dirname(os.path.abspath(__file__))
        if "Temp" in app_dir or "_MEI" in app_dir: # PyInstaller 临时目录判断
            app_dir = os.path.dirname(os.path.abspath(sys.executable if hasattr(sys, 'executable') else __file__))
            
        self._tasks_file = os.path.join(app_dir, 'pomodoro_tasks.json')
        self._today = date.today().isoformat()
        self._task_items = []
        self._focus_sessions = []
        self._active_task_id = None
        self._next_task_id = 1
        self._load_tasks()
        self._day_rollover_job = None

        # 今日专注总时长显示（移入倒计时圆圈内）
        try:
            self.today_focus_var = tk.StringVar(value='0分')
            self._update_today_focus()
        except Exception:
            self.today_focus_var = None
        self.today_focus_label_id = None
        self.today_focus_value_id = None

        try:
            self.timer_back_btn = ttk.Button(self.root, text='返回', style='Ghost.TButton', command=self._show_task_home, width=7)
            self.timer_back_btn.place(x=12, y=10, anchor='nw')
            self.timer_back_btn.place_forget()
        except Exception:
            self.timer_back_btn = None

        # 任务列表首页（默认首页）
        self.home_frame = None
        self.home_list_container = None
        self._build_task_home()
        self._show_task_home()

        # 统一应用主题样式
        try:
            self._apply_theme(force=True)
        except Exception:
            pass

        # 启动跨天检查：在第二天凌晨自动清零今日专注
        try:
            self._schedule_day_rollover_check()
        except Exception:
            pass

    def _toggle_always_on_top(self):
        # 保留历史兼容调用（仍作为 noop）
        return

    def _toggle_always_on_top_ui(self):
        # 切换置顶状态并同步主窗口与缩略窗口
        try:
            self._always_on_top = not getattr(self, '_always_on_top', False)
            try:
                self.root.attributes('-topmost', bool(self._always_on_top))
            except Exception:
                pass
            try:
                if getattr(self, 'mini_win', None):
                    self.mini_win.attributes('-topmost', bool(self._always_on_top))
            except Exception:
                pass
            try:
                # 更新图标状态：实心图钉表示置顶，空心表示非置顶
                self.top_btn.config(text='📌' if self._always_on_top else '📍')
            except Exception:
                pass
        except Exception:
            pass

    def _toggle_mini(self):
        if not getattr(self, 'mini_win', None):
            self._open_mini()
        else:
            self._close_mini()

    def _open_mini(self):
        # 创建无边框顶层窗口作为缩略视图
        try:
            self.mini_win = tk.Toplevel(self.root)
            self.mini_win.overrideredirect(True)
            # 默认缩略窗为置顶，保证在其它窗口前显示
            try:
                self.mini_win.attributes('-topmost', True)
            except Exception:
                pass
            # 小窗口样式
            theme = self._get_theme()
            self.mini_win.configure(bg=theme['window_bg'])
            # 动态计算缩略窗口大小以适配内容
            full = f"{self._mode_text()} {self._format_time(self.remaining)}"
            # 使用更小的字体测量以缩小窗口
            lbl_font = tkfont.Font(family='Segoe UI', size=16, weight='bold')
            lbl_w = lbl_font.measure(full)
            lbl_h = lbl_font.metrics('linespace')

            btn_font = tkfont.Font(family='Segoe UI', size=9, weight='bold')
            # 计算按钮宽度（加内边距），减小内边距以节省空间
            btn_w = max(btn_font.measure('▶'), btn_font.measure('Ⅱ'), btn_font.measure('╳')) + 12
            total_btns_w = btn_w * 3 + 12

            # 窗口宽度至少能够容纳标签或按钮区域，留较小左右边距
            w = int(max(lbl_w + 24, total_btns_w + 12))
            w = max(160, min(w, 420))
            # 窗口高度 = 标签高度 + 按钮高度 + 外边距（缩小垂直间距）
            btn_h = btn_font.metrics('linespace') + 8
            h = int(lbl_h + btn_h + 24)
            # 初始位置：默认放在屏幕右下角（更符合小窗常见行为）
            try:
                screen_w = self.root.winfo_screenwidth()
                screen_h = self.root.winfo_screenheight()
                offset_right = 20
                offset_bottom = 40
                x = max(0, screen_w - w - offset_right)
                y = max(0, screen_h - h - offset_bottom)
            except Exception:
                x = self.root.winfo_x() + 40
                y = self.root.winfo_y() + 40
            self.mini_win.geometry(f"{w}x{h}+{x}+{y}")

            # 内容：使用左右两栏布局——左侧滚动模式文本，右侧固定时间，保证时间始终可见
            top_frame = tk.Frame(self.mini_win, bg=theme['window_bg'])
            top_frame.pack(fill='both', expand=True, pady=(6,0), padx=6)
            # store base sizes so we can scale them with the mouse wheel
            self._mini_base_mode_font_size = 14
            self._mini_base_time_font_size = 14
            self._mini_base_btn_font_size = 9
            self._mini_scale = getattr(self, '_mini_scale', 1.0)
            self._mini_mode_font = tkfont.Font(family='Segoe UI', size=int(self._mini_base_mode_font_size * self._mini_scale), weight='bold')
            self._mini_time_font = tkfont.Font(family='Segoe UI', size=int(self._mini_base_time_font_size * self._mini_scale), weight='bold')
            self._mini_btn_font = tkfont.Font(family='Segoe UI', size=max(8, int(self._mini_base_btn_font_size * self._mini_scale)), weight='bold')
            mode_lbl = tk.Label(top_frame, text=self._mode_text(), font=self._mini_mode_font, bg=theme['window_bg'], fg=theme['mode_text'], anchor='w')
            mode_lbl.pack(side='left', fill='x', expand=True)
            time_lbl = tk.Label(top_frame, text=self._format_time(self.remaining), font=self._mini_time_font, bg=theme['window_bg'], fg=theme['accent'], anchor='e')
            time_lbl.pack(side='right')
            btn_frame = tk.Frame(self.mini_win, bg=theme['window_bg'])
            btn_frame.pack(fill='x', pady=(0,8))
            # 合并开始/暂停为单个切换按钮（与主窗口同步）
            mini_toggle_text = 'Ⅱ' if self.running else '▶'
            self._mini_toggle_btn = tk.Button(btn_frame, text=mini_toggle_text, command=self._toggle_start_pause, bg=theme['accent'] if not self.running else theme['card_bg_alt'], fg='#fff' if not self.running else theme['accent'], font=self._mini_btn_font, relief='flat', activebackground=theme['accent_hover'], activeforeground='#fff', bd=0)
            self._mini_toggle_btn.pack(side='left', expand=True, fill='x', padx=(8,4))
            cbtn = tk.Button(btn_frame, text='╳', command=self._close_mini, bg=theme['danger'], fg='#fff', font=self._mini_btn_font, relief='flat', activebackground=theme['danger_hover'], activeforeground='#fff', bd=0)
            cbtn.pack(side='left', padx=(4,8))

            # 允许拖动
            def start_move(e):
                self._drag_x = e.x
                self._drag_y = e.y

            def do_move(e):
                x = self.mini_win.winfo_x() + (e.x - self._drag_x)
                y = self.mini_win.winfo_y() + (e.y - self._drag_y)
                self.mini_win.geometry(f"+{x}+{y}")

            self.mini_win.bind('<ButtonPress-1>', start_move)
            self.mini_win.bind('<B1-Motion>', do_move)

            # keep references to mode and time labels for updates
            self._mini_mode_label = mode_lbl
            self._mini_time_label = time_lbl
            self._mini_toggle_btn = self._mini_toggle_btn
            self._mini_close_btn = cbtn
            # transparency state
            self._mini_transparent = False
            # current alpha for the mini window (1.0 = opaque)
            self._mini_alpha = getattr(self, '_mini_alpha', 1.0)
            # transparency toggle button (light icon)
            try:
                # use icons instead of text: fog for semi-transparent, sun for opaque
                tbtn = tk.Button(btn_frame, text='🌫️', command=self._toggle_mini_transparency, bg=theme['card_bg_alt'], fg=theme['accent_cyan'], font=self._mini_btn_font, relief='flat', bd=0)
                tbtn.pack(side='left', padx=(4,6))
                self._mini_transparency_btn = tbtn
            except Exception:
                self._mini_transparency_btn = None
            # bind mouse wheel for proportional scaling
            try:
                # Windows / macOS
                self.mini_win.bind('<MouseWheel>', self._mini_on_wheel)
                # allow Ctrl+wheel to adjust transparency
                self.mini_win.bind('<Control-MouseWheel>', self._mini_on_alpha_wheel)
                # X11 (some systems)
                self.mini_win.bind('<Button-4>', self._mini_on_wheel)
                self.mini_win.bind('<Button-5>', self._mini_on_wheel)
                self.mini_win.bind('<Control-Button-4>', self._mini_on_alpha_wheel)
                self.mini_win.bind('<Control-Button-5>', self._mini_on_alpha_wheel)
            except Exception:
                pass
            # 调整 geometry 以应用动态计算的宽高
            try:
                # ensure the mini window remains at bottom-right after size adjustments
                screen_w = self.root.winfo_screenwidth()
                screen_h = self.root.winfo_screenheight()
                offset_right = 20
                offset_bottom = 40
                x = max(0, screen_w - w - offset_right)
                y = max(0, screen_h - h - offset_bottom)
                self.mini_win.geometry(f"{w}x{h}+{x}+{y}")
            except Exception:
                pass
            # Update immediately
            self._update_visuals()
            # 初始化走马灯文本（仅包含模式名）与启动（如果模式名较长）
            self._mini_text_full = self._mode_text()
            self._mini_marquee_pos = 0
            self._start_mini_marquee()
        except Exception:
            self.mini_win = None
        else:
            # 隐藏主窗口，让缩略窗口独立显示在最前
            try:
                self.root.withdraw()
            except Exception:
                pass
            try:
                self.mini_btn.config(text='恢复')
            except Exception:
                pass

    def _close_mini(self):
        try:
            # 停止走马灯
            try:
                self._stop_mini_marquee()
            except Exception:
                pass
            # unbind wheel handlers
            try:
                if getattr(self, 'mini_win', None):
                    self.mini_win.unbind('<MouseWheel>')
                    self.mini_win.unbind('<Control-MouseWheel>')
                    self.mini_win.unbind('<Button-4>')
                    self.mini_win.unbind('<Button-5>')
                    self.mini_win.unbind('<Control-Button-4>')
                    self.mini_win.unbind('<Control-Button-5>')
            except Exception:
                pass
            # clear transparency btn reference
            try:
                self._mini_transparency_btn = None
            except Exception:
                pass
            if getattr(self, 'mini_win', None):
                self.mini_win.destroy()
        finally:
            self.mini_win = None
            self._mini_mode_label = None
            self._mini_time_label = None
            # 恢复主窗口
            try:
                self.root.deiconify()
                self.root.lift()
            except Exception:
                pass
            try:
                self.mini_btn.config(text='小窗模式')
            except Exception:
                pass
            # 清理 mini 切换按钮引用
            try:
                self._mini_toggle_btn = None
            except Exception:
                pass

    def _draw_gradient(self, color1: str, color2: str, steps: int = 60):
        # 在 canvas 上绘制同心圆渐变，从 color1 到 color2
        try:
            r1, g1, b1 = self._hex_to_rgb(color1)
            r2, g2, b2 = self._hex_to_rgb(color2)
        except Exception:
            return
        # draw from outer to inner for smoother visual
        max_radius = max(self.canvas_width, self.canvas_height) // 2 + 50
        for i in reversed(range(steps)):
            t = i / max(1, (steps - 1))
            r = int(r1 + (r2 - r1) * t)
            g = int(g1 + (g2 - g1) * t)
            b = int(b1 + (b2 - b1) * t)
            hexc = f'#{r:02x}{g:02x}{b:02x}'
            radius = int(max_radius * (1 - i / steps))
            if radius <= 0:
                continue
            self.canvas.create_oval(self.center_x - radius, self.center_y - radius,
                                    self.center_x + radius, self.center_y + radius,
                                    outline=hexc, fill=hexc)

    def _hex_to_rgb(self, hx: str):
        hx = hx.lstrip('#')
        return tuple(int(hx[i:i+2], 16) for i in (0, 2, 4))

    def _init_particles(self):
        # 创建星尘粒子（轻微漂移 + 闪烁）
        try:
            if getattr(self, '_particles', None) is None:
                self._particles = []
            self._particles.clear()
            max_dim = max(self.canvas_width, self.canvas_height)
            count = max(24, int(max_dim / 18))
            for _ in range(count):
                x = random.randint(0, self.canvas_width)
                y = random.randint(0, self.canvas_height)
                r = random.randint(1, 3)
                vx = random.uniform(-0.25, 0.25)
                vy = random.uniform(-0.25, 0.25)
                base = random.choice(['#5AE0FF', '#9C8CFF', '#FFE38F', '#7BFFB1'])
                tw = random.randint(0, 100)
                dot = self.canvas.create_oval(x - r, y - r, x + r, y + r, fill=base, outline='', tags=('particle',))
                self._particles.append({'id': dot, 'x': x, 'y': y, 'r': r, 'vx': vx, 'vy': vy, 'base': base, 'tw': tw})
        except Exception:
            self._particles = []

    def _animate_particles(self):
        # 粒子动画
        try:
            if not getattr(self, '_particles', None):
                return
            for p in self._particles:
                p['x'] += p['vx']
                p['y'] += p['vy']
                # wrap around
                if p['x'] < 0:
                    p['x'] = self.canvas_width
                if p['x'] > self.canvas_width:
                    p['x'] = 0
                if p['y'] < 0:
                    p['y'] = self.canvas_height
                if p['y'] > self.canvas_height:
                    p['y'] = 0
                # twinkle
                p['tw'] = (p['tw'] + 1) % 100
                t = 0.6 + 0.4 * math.sin(p['tw'] * (2 * math.pi / 100))
                try:
                    r, g, b = self._hex_to_rgb(p['base'])
                    r = int(r * t)
                    g = int(g * t)
                    b = int(b * t)
                    color = f'#{r:02x}{g:02x}{b:02x}'
                except Exception:
                    color = p['base']
                r = p['r']
                self.canvas.coords(p['id'], p['x'] - r, p['y'] - r, p['x'] + r, p['y'] + r)
                self.canvas.itemconfigure(p['id'], fill=color)
        except Exception:
            pass
        finally:
            try:
                self._particle_job = self.root.after(80, self._animate_particles)
            except Exception:
                self._particle_job = None

    def _get_theme(self):
        # 返回当前模式对应的配色
        base = {
            'window_bg': self.palette['window_bg'],
            'card_bg': self.palette['card_bg'],
            'card_bg_alt': self.palette['card_bg_alt'],
            'border': self.palette['border'],
            'text': self.palette['text'],
            'muted': self.palette['muted'],
            'input_bg': self.palette['input_bg'],
            'shadow': self.palette['shadow'],
            'accent_cyan': self.palette['accent_cyan'],
            'danger': self.palette['danger'],
            'danger_hover': self.palette['danger_hover'],
            'bg_grad1': '#F3FAFF',
            'bg_grad2': '#E6F6FF',
            'circle_bg': '#FFFFFF',
            'circle_shadow': '#F0F7FF',
        }
        if self.mode == 'Work':
            base.update({
                'accent': self.palette['accent_work'],
                'accent_hover': self.palette['accent_work_hover'],
                'accent_glow': self.palette['accent_work_glow'],
                'accent_glow2': self.palette['accent_work_glow2'],
                'mode_text': self.palette['accent_cyan'],
                'bg_grad1': '#F3FBFF',
                'bg_grad2': '#E6F6FF',
            })
        else:
            base.update({
                'accent': self.palette['accent_break'],
                'accent_hover': self.palette['accent_break_hover'],
                'accent_glow': self.palette['accent_break_glow'],
                'accent_glow2': self.palette['accent_break_glow2'],
                'mode_text': self.palette['accent_break'],
                'bg_grad1': '#F0FBFF',
                'bg_grad2': '#E6F7FF',
            })
        return base

    def _apply_theme(self, force: bool = False):
        theme = self._get_theme()
        if not force and theme == getattr(self, '_theme_cache', None):
            return theme
        self._theme_cache = theme
        try:
            self.root.configure(bg=theme['window_bg'])
        except Exception:
            pass
        try:
            self.canvas.configure(bg=theme['window_bg'])
        except Exception:
            pass

        # ttk styles
        try:
            self.style.configure('.', background=theme['window_bg'], foreground=theme['text'], font=self.small_font)
            self.style.configure('TFrame', background=theme['window_bg'])
            self.style.configure('Card.TFrame', background=theme['card_bg'])
            self.style.configure('TLabel', background=theme['window_bg'], foreground=theme['text'])
            self.style.configure('Card.TLabel', background=theme['card_bg'], foreground=theme['text'])
            self.style.configure('TButton', background=theme['card_bg'], foreground=theme['text'], padding=8, borderwidth=0)
            self.style.map('TButton', background=[('active', theme['card_bg_alt'])])

            self.style.configure('Ghost.TButton', background=theme['card_bg_alt'], foreground=theme['text'], padding=8, borderwidth=0)
            self.style.map('Ghost.TButton', background=[('active', theme['card_bg']), ('pressed', theme['border'])])
            self.style.configure('GhostHover.TButton', background=theme['card_bg'], foreground=theme['text'], padding=8, borderwidth=0)
            self.style.map('GhostHover.TButton', background=[('active', theme['card_bg_alt']), ('pressed', theme['border'])])

            # Mini (小窗模式) green button styling — hover darkens like other buttons
            try:
                self.style.configure('Mini.TButton', foreground='#ffffff', background=theme.get('mini_btn_bg', '#2ECC71'), font=self.small_font, padding=8, borderwidth=0, relief='flat')
                # match Accent.TButton behavior: active/pressed use darker hover color and change relief
                self.style.map('Mini.TButton', background=[('active', theme.get('mini_btn_hover', '#27AE60')), ('pressed', theme.get('mini_btn_hover', '#27AE60'))], relief=[('active', 'groove'), ('pressed', 'sunken')])
                # hover style explicitly uses the darker green
                self.style.configure('MiniHover.TButton', foreground='#ffffff', background=theme.get('mini_btn_hover', '#27AE60'), font=self.small_font, padding=8, borderwidth=0, relief='flat')
                self.style.map('MiniHover.TButton', background=[('active', theme.get('mini_btn_hover', '#27AE60')), ('pressed', theme.get('mini_btn_bg', '#2ECC71'))], relief=[('pressed', 'sunken')])
            except Exception:
                pass

            self.style.configure('Accent.TButton', foreground='#ffffff', background=theme['accent'], font=self.small_font, padding=8, borderwidth=0, relief='flat')
            self.style.map('Accent.TButton', background=[('active', theme['accent_hover']), ('pressed', theme['accent_hover'])], relief=[('active', 'groove'), ('pressed', 'sunken')])
            self.style.configure('AccentHover.TButton', foreground='#ffffff', background=theme['accent_hover'], font=self.small_font, padding=8, borderwidth=0, relief='flat')
            self.style.map('AccentHover.TButton', background=[('active', theme['accent_hover']), ('pressed', theme['accent'])])

            self.style.configure('Danger.TButton', foreground='#ffffff', background=theme['danger'], font=self.small_font, padding=8, borderwidth=0, relief='flat')
            self.style.map('Danger.TButton', background=[('active', theme['danger_hover']), ('pressed', theme['danger_hover'])], relief=[('pressed', 'sunken')])
            self.style.configure('DangerHover.TButton', foreground='#ffffff', background=theme['danger_hover'], font=self.small_font, padding=8, borderwidth=0, relief='flat')
            self.style.map('DangerHover.TButton', background=[('active', theme['danger_hover']), ('pressed', theme['danger'])])

            self.style.configure('TEntry', fieldbackground=theme['input_bg'], foreground=theme['text'], background=theme['input_bg'], bordercolor=theme['border'])
            self.style.configure('TSpinbox', fieldbackground=theme['input_bg'], foreground=theme['text'], background=theme['input_bg'], bordercolor=theme['border'])

            self.style.configure('Treeview', background=theme['card_bg'], fieldbackground=theme['card_bg'], foreground=theme['text'], rowheight=26, borderwidth=0)
            self.style.map('Treeview', background=[('selected', theme['accent'])], foreground=[('selected', '#ffffff')])
            self.style.configure('Treeview.Heading', background=theme['card_bg_alt'], foreground=theme['text'], font=self.small_font)

            self.style.configure('Vertical.TScrollbar', background=theme['card_bg_alt'], troughcolor=theme['window_bg'], bordercolor=theme['border'])
            self.style.configure('Horizontal.TScrollbar', background=theme['card_bg_alt'], troughcolor=theme['window_bg'], bordercolor=theme['border'])

            self.style.configure('Icon.TButton', background=theme['card_bg_alt'], foreground=theme['accent_cyan'], padding=4, borderwidth=0)
            self.style.map('Icon.TButton', background=[('active', theme['card_bg'])])
        except Exception:
            pass

        # apply frame styles if created
        try:
            self.controls.configure(style='Card.TFrame')
        except Exception:
            pass
        try:
            self.settings.configure(style='Card.TFrame')
        except Exception:
            pass
        try:
            if getattr(self, 'tasks_frame', None):
                self.tasks_frame.configure(style='Card.TFrame')
        except Exception:
            pass
        try:
            if getattr(self, 'top_btn', None):
                self.top_btn.configure(style='Icon.TButton')
        except Exception:
            pass
        try:
            if getattr(self, 'home_frame', None):
                self.home_frame.configure(style='Card.TFrame')
        except Exception:
            pass
        try:
            if getattr(self, 'home_list_container', None):
                self.home_list_container.configure(style='Card.TFrame')
        except Exception:
            pass
        try:
            if getattr(self, 'home_list_canvas', None):
                self.home_list_canvas.configure(bg=theme['window_bg'])
        except Exception:
            pass
        try:
            if getattr(self, 'home_focus_label', None):
                self.home_focus_label.configure(bg=theme['card_bg'], fg=theme['accent'])
        except Exception:
            pass

        # update mini window colors if it exists
        try:
            self._update_mini_theme(theme)
        except Exception:
            pass
        return theme

    def _update_mini_theme(self, theme=None):
        if not getattr(self, 'mini_win', None):
            return
        if theme is None:
            theme = self._get_theme()
        try:
            self.mini_win.configure(bg=theme['window_bg'])
        except Exception:
            pass
        try:
            if getattr(self, '_mini_mode_label', None):
                self._mini_mode_label.config(bg=theme['window_bg'], fg=theme['mode_text'])
            if getattr(self, '_mini_time_label', None):
                self._mini_time_label.config(bg=theme['window_bg'], fg=theme['accent'])
        except Exception:
            pass
        try:
            if getattr(self, '_mini_toggle_btn', None):
                if self.running:
                    self._mini_toggle_btn.config(bg=theme['card_bg_alt'], fg=theme['accent'])
                else:
                    self._mini_toggle_btn.config(bg=theme['accent'], fg='#ffffff')
        except Exception:
            pass
        try:
            if getattr(self, '_mini_close_btn', None):
                self._mini_close_btn.config(bg=theme['danger'], fg='#ffffff', activebackground=theme['danger_hover'])
        except Exception:
            pass
        try:
            if getattr(self, '_mini_transparency_btn', None):
                self._mini_transparency_btn.config(bg=theme['card_bg_alt'], fg=theme['accent_cyan'])
        except Exception:
            pass

    def _load_icon(self, name: str):
        """Try to load a PNG icon from common locations and cache the PhotoImage.
        Search order: <app_dir>/icons/{name}.png, <app_dir>/{name}.png, <app_dir>/resources/{name}.png
        Returns a tk.PhotoImage or None.
        """
        try:
            if not hasattr(self, '_icon_images'):
                self._icon_images = {}
            if name in self._icon_images:
                return self._icon_images[name]
            app_dir = os.path.dirname(os.path.abspath(__file__))
            candidates = [
                os.path.join(app_dir, 'icons', f'{name}.png'),
                os.path.join(app_dir, f'{name}.png'),
                os.path.join(app_dir, 'resources', f'{name}.png'),
            ]
            for p in candidates:
                try:
                    if p and os.path.exists(p):
                        img = tk.PhotoImage(file=p)
                        # auto-scale large icons to a max dimension (~24px) using integer subsample
                        try:
                            w = img.width()
                            h = img.height()
                            max_dim = max(w, h)
                            if max_dim > 24:
                                factor = max(1, int(max_dim / 24))
                                try:
                                    img = img.subsample(factor, factor)
                                except Exception:
                                    pass
                        except Exception:
                            pass
                        self._icon_images[name] = img
                        return img
                except Exception:
                    continue
        except Exception:
            pass
        return None

    # --- mini 窗口走马灯（marquee）控制 ---
    def _start_mini_marquee(self):
        # 取消已有任务
        self._stop_mini_marquee()
        if not getattr(self, '_mini_mode_label', None):
            return
        text = self._mini_text_full or ''
        # 如果文本短则直接显示
        if len(text) <= 12:
            try:
                self._mini_mode_label.config(text=text)
            except Exception:
                pass
            return
        # 启动滚动
        self._mini_marquee_pos = self._mini_marquee_pos % len(text)
        self._mini_marquee_step()

    def _mini_marquee_step(self):
        if not getattr(self, '_mini_mode_label', None):
            return
        text = (self._mini_text_full or '') + '   '
        pos = self._mini_marquee_pos
        width = 12
        display = text[pos:pos+width]
        if len(display) < width:
            display += text[:width - len(display)]
        try:
            self._mini_mode_label.config(text=display)
        except Exception:
            pass
        self._mini_marquee_pos = (pos + 1) % len(text)
        try:
            self._mini_marquee_job = self.root.after(self._mini_marquee_delay, self._mini_marquee_step)
        except Exception:
            self._mini_marquee_job = None

    def _stop_mini_marquee(self):
        if getattr(self, '_mini_marquee_job', None):
            try:
                self.root.after_cancel(self._mini_marquee_job)
            except Exception:
                pass
        self._mini_marquee_job = None

    def _mini_on_wheel(self, event):
        # Adjust mini window scale with mouse wheel; proportional scaling
        try:
            # event.delta positive for wheel up on Windows/macOS; on X11 use Button-4/5
            delta = 0
            if hasattr(event, 'delta') and event.delta:
                delta = event.delta / 120.0
            elif str(event.type) == '4':
                # ButtonPress event: Button-4 is up, Button-5 is down
                if event.num == 4:
                    delta = 1
                elif event.num == 5:
                    delta = -1
            if delta == 0:
                return
            factor = 1.12 ** delta
            new_scale = getattr(self, '_mini_scale', 1.0) * factor
            new_scale = max(0.6, min(2.0, new_scale))
            self._mini_scale = new_scale
            self._mini_apply_scale()
        except Exception:
            pass

    def _mini_on_alpha_wheel(self, event):
        # Adjust mini window transparency with Ctrl+wheel; small step per tick
        try:
            if not getattr(self, 'mini_win', None):
                return
            delta = 0
            if hasattr(event, 'delta') and event.delta:
                delta = event.delta / 120.0
            elif str(event.type) == '4':
                if event.num == 4:
                    delta = 1
                elif event.num == 5:
                    delta = -1
            if delta == 0:
                return
            # change alpha in small increments
            step = 0.06 * delta
            new_alpha = getattr(self, '_mini_alpha', 1.0) + step
            new_alpha = max(0.1, min(1.0, new_alpha))
            self._mini_alpha = new_alpha
            try:
                self.mini_win.attributes('-alpha', self._mini_alpha)
            except Exception:
                pass
        except Exception:
            pass

    def _on_home_list_mousewheel(self, event):
        try:
            if not getattr(self, 'home_list_canvas', None):
                return
            delta = 0
            if hasattr(event, 'delta') and event.delta:
                delta = int(-event.delta / 120)
            elif hasattr(event, 'num') and event.num in (4, 5):
                delta = -1 if event.num == 4 else 1
            if delta == 0:
                return
            self.home_list_canvas.yview_scroll(delta, 'units')
            return 'break'
        except Exception:
            return None

    def _bind_home_list_mousewheel(self, widget):
        try:
            widget.bind('<MouseWheel>', self._on_home_list_mousewheel, add='+')
            widget.bind('<Button-4>', self._on_home_list_mousewheel, add='+')
            widget.bind('<Button-5>', self._on_home_list_mousewheel, add='+')
        except Exception:
            pass

    def _toggle_mini_transparency(self):
        try:
            if not getattr(self, 'mini_win', None):
                return
            self._mini_transparent = not getattr(self, '_mini_transparent', False)
            if self._mini_transparent:
                # semi-transparent: 30% opacity (more transparent)
                try:
                    self._mini_alpha = 0.3
                    self.mini_win.attributes('-alpha', self._mini_alpha)
                except Exception:
                    pass
            else:
                try:
                    self._mini_alpha = 1.0
                    self.mini_win.attributes('-alpha', self._mini_alpha)
                except Exception:
                    pass
        except Exception:
            pass

    def _mini_apply_scale(self):
        # apply current self._mini_scale to fonts and geometry
        try:
            scale = getattr(self, '_mini_scale', 1.0)
            # update fonts
            if getattr(self, '_mini_mode_font', None):
                try:
                    self._mini_mode_font.configure(size=max(8, int(self._mini_base_mode_font_size * scale)))
                except Exception:
                    pass
            if getattr(self, '_mini_time_font', None):
                try:
                    self._mini_time_font.configure(size=max(8, int(self._mini_base_time_font_size * scale)))
                except Exception:
                    pass
            if getattr(self, '_mini_btn_font', None):
                try:
                    self._mini_btn_font.configure(size=max(8, int(self._mini_base_btn_font_size * scale)))
                except Exception:
                    pass

            # recompute geometry to fit content
            try:
                # measure text widths
                mode_text = f"{self._mode_text()} {self._format_time(self.remaining)}"
                lbl_w = self._mini_mode_font.measure(mode_text)
                lbl_h = self._mini_mode_font.metrics('linespace')
                btn_w = max(self._mini_btn_font.measure('▶'), self._mini_btn_font.measure('Ⅱ'), self._mini_btn_font.measure('╳')) + int(12 * scale)
                total_btns_w = btn_w * 3 + int(12 * scale)
                w = int(max(lbl_w + 24, total_btns_w + 12))
                w = max(120, min(w, 640))
                btn_h = self._mini_btn_font.metrics('linespace') + int(8 * scale)
                h = int(lbl_h + btn_h + 24)
                try:
                    # Preserve current mini window position when applying scale from wheel events
                    try:
                        cur_x = self.mini_win.winfo_x()
                        cur_y = self.mini_win.winfo_y()
                    except Exception:
                        cur_x = self.root.winfo_x() + 40
                        cur_y = self.root.winfo_y() + 40
                    # Clamp to screen bounds so the window doesn't go off-screen after resize
                    try:
                        screen_w = self.root.winfo_screenwidth()
                        screen_h = self.root.winfo_screenheight()
                        x = min(max(0, cur_x), max(0, screen_w - w))
                        y = min(max(0, cur_y), max(0, screen_h - h))
                    except Exception:
                        x = cur_x
                        y = cur_y
                    try:
                        self.mini_win.geometry(f"{w}x{h}+{x}+{y}")
                    except Exception:
                        pass
                except Exception:
                    pass
            except Exception:
                pass
        except Exception:
            pass

    def _recreate_canvas_items(self):
        # 清空并重建画布上的元素（用于 resize）
        try:
            self.canvas.delete('all')
        except Exception:
            pass
        try:
            if getattr(self, '_particle_job', None):
                self.root.after_cancel(self._particle_job)
        except Exception:
            pass
        theme = self._get_theme()
        # 绘制渐变背景（霓虹深色氛围）
        self._draw_gradient(theme['bg_grad1'], theme['bg_grad2'])
        # 粒子星尘
        self._init_particles()
        try:
            self.canvas.tag_lower('particle')
        except Exception:
            pass
        # 重新计算中心与半径
        self.center_x = self.canvas_width // 2
        self.center_y = self.canvas_height // 2
        self.radius = int(min(self.canvas_width, self.canvas_height) // 2 * 0.78)
        
        # 动态调整字体大小
        try:
            # 基准半径约为 156 (360尺寸时)，以此为基准进行缩放
            scale = self.radius / 156.0
            if getattr(self, 'title_font', None):
                self.title_font.configure(size=max(10, int(14 * scale)))
            if getattr(self, 'timer_font', None):
                self.timer_font.configure(size=max(20, int(40 * scale)))
            if getattr(self, 'focus_label_font', None):
                self.focus_label_font.configure(size=max(8, int(9 * scale)))
            if getattr(self, 'focus_value_font', None):
                self.focus_value_font.configure(size=max(9, int(12 * scale)))
        except Exception:
            pass

        # subtle drop shadow (slightly offset darker oval)
        shadow_pad = int(self.radius * 0.04)
        try:
            self.bg_circle_shadow = self.canvas.create_oval(self.center_x - self.radius + shadow_pad, self.center_y - self.radius + shadow_pad,
                                                            self.center_x + self.radius + shadow_pad, self.center_y + self.radius + shadow_pad,
                                                            fill=theme['circle_shadow'], outline='')
        except Exception:
            self.bg_circle_shadow = None
            
        # bg circle
        self.bg_circle = self.canvas.create_oval(self.center_x - self.radius, self.center_y - self.radius,
                                                 self.center_x + self.radius, self.center_y + self.radius,
                                                 fill=theme['circle_bg'], outline='')
                                                 
        # progress arc (glows)
        self.progress_glow_arcs = []
        try:
            # multiple layers for neon glow effect
            for i in range(3, 0, -1):
                w = max(6, int(self.radius*0.12)) + i*4
                alpha_arc = self.canvas.create_arc(self.center_x - self.radius, self.center_y - self.radius,
                                                   self.center_x + self.radius, self.center_y + self.radius,
                                                   start=90, extent=0, style='arc', width=w, outline=theme['accent_glow'])
                self.progress_glow_arcs.append(alpha_arc)
        except Exception:
            self.progress_glow_arcs = []
        self.progress_arc = self.canvas.create_arc(self.center_x - self.radius, self.center_y - self.radius,
                                                   self.center_x + self.radius, self.center_y + self.radius,
                                                   start=90, extent=0, style='arc', width=max(6, int(self.radius*0.12)), outline=theme['accent'])
        # pulse ring (initially invisible)
        pr_width = max(6, int(self.radius * 0.08))
        try:
            self.pulse_ring = self.canvas.create_oval(self.center_x - self.radius - pr_width, self.center_y - self.radius - pr_width,
                                                      self.center_x + self.radius + pr_width, self.center_y + self.radius + pr_width,
                                                      outline='', width=pr_width)
        except Exception:
            self.pulse_ring = None
        # 文本
        # 模式文本限制宽度以避免水平溢出，居中显示并允许换行
        # place mode above center, time centered, focus below center
        mode_y = int(self.center_y - self.radius * 0.36)
        time_y = int(self.center_y)
        focus_y = int(self.center_y + self.radius * 0.4)
        max_text_width = int(self.radius * 1.75)
        self._mode_text_max_width = max_text_width
        self.mode_text_id = self.canvas.create_text(self.center_x, mode_y, text=self._mode_text(), font=self.title_font, fill=theme['mode_text'], width=max_text_width, justify='center')
        self.time_text_id = self.canvas.create_text(self.center_x, time_y, text=self._format_time(self.remaining), font=self.timer_font, fill=theme['text'])
        self.today_focus_label_id = None
        self.today_focus_value_id = None
        # 启动粒子动画
        try:
            self._animate_particles()
        except Exception:
            pass

    def _on_canvas_configure(self, event):
        # 响应 Canvas 大小变化，重新计算中心点和半径并重绘
        width = event.width
        height = event.height
        if width < 10 or height < 10:
            return
            
        if abs(width - getattr(self, 'canvas_width', 0)) > 2 or abs(height - getattr(self, 'canvas_height', 0)) > 2:
            self.canvas_width = width
            self.canvas_height = height
            self._recreate_canvas_items()
            self._update_visuals()

    def _mode_text(self):
        text = self.work_name_var.get() if self.mode == 'Work' else "休息"
        max_width = int(getattr(self, '_mode_text_max_width', max(140, int(self.radius * 1.75))))
        return self._ellipsize_text(text, self.title_font, max_width)

    def _ellipsize_text(self, text: str, font_obj, max_width: int) -> str:
        try:
            value = str(text or '')
            if max_width <= 0 or font_obj.measure(value) <= max_width:
                return value
            suffix = '...'
            if font_obj.measure(suffix) >= max_width:
                return suffix
            low, high = 0, len(value)
            result = suffix
            while low <= high:
                mid = (low + high) // 2
                candidate = value[:mid].rstrip() + suffix
                if font_obj.measure(candidate) <= max_width:
                    result = candidate
                    low = mid + 1
                else:
                    high = mid - 1
            return result
        except Exception:
            return str(text or '')

    def _format_datetime_display(self, time_text: str) -> str:
        try:
            if not time_text:
                return ''
            return datetime.fromisoformat(time_text).strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            try:
                return str(time_text).replace('T', ' ')[:19]
            except Exception:
                return ''

    # --- pulsing ring visual ---
    def _start_pulse(self):
        try:
            if getattr(self, '_pulse_job', None) is None:
                self._pulse_phase = 0
                self._pulse_step()
        except Exception:
            pass

    def _stop_pulse(self):
        try:
            if getattr(self, '_pulse_job', None):
                self.root.after_cancel(self._pulse_job)
        except Exception:
            pass
        self._pulse_job = None
        # clear pulse ring
        try:
            if getattr(self, 'pulse_ring', None):
                self.canvas.itemconfigure(self.pulse_ring, outline='')
        except Exception:
            pass

    def _pulse_step(self):
        try:
            # animate a soft pulsing by varying outline color brightness and width
            phase = (getattr(self, '_pulse_phase', 0) + 1) % 30
            self._pulse_phase = phase
            # sine based smooth t in [0,1]
            t = 0.5 + 0.5 * math.sin(phase * (2 * math.pi / 30))
            theme = self._get_theme()
            # color between two glow tones
            try:
                r1, g1, b1 = self._hex_to_rgb(theme['accent_glow'])
                r2, g2, b2 = self._hex_to_rgb(theme['accent_glow2'])
            except Exception:
                r1, g1, b1 = (120, 170, 210)
                r2, g2, b2 = (220, 240, 255)
            r = int(r1 + (r2 - r1) * t)
            g = int(g1 + (g2 - g1) * t)
            b = int(b1 + (b2 - b1) * t)
            color = f'#{r:02x}{g:02x}{b:02x}'
            width = max(4, int(self.radius * 0.06 * (0.8 + 0.6 * t)))
            if getattr(self, 'pulse_ring', None):
                try:
                    self.canvas.itemconfigure(self.pulse_ring, outline=color, width=width)
                except Exception:
                    pass
            self._pulse_job = self.root.after(120, self._pulse_step)
        except Exception:
            self._pulse_job = None

    def _safe_int_var(self, var, fallback: int):
        """Safely read an IntVar/variable that may temporarily be empty (Spinbox user clearing input).
        Returns an int value or the provided fallback if the variable is invalid or empty.
        """
        try:
            v = var.get()
        except Exception:
            return fallback
        try:
            if v is None or v == '':
                return fallback
            # allow numeric strings or floats
            return int(float(v))
        except Exception:
            return fallback

    def _on_setting_change(self):
        if not self.running:
            mins = self._safe_int_var(self.work_var, 25) if self.mode == 'Work' else self._safe_int_var(self.break_var, 5)
            self.total_seconds = mins * 60
            self.remaining = self.total_seconds
            self._update_visuals()

    def _format_time(self, seconds: int) -> str:
        m = seconds // 60
        s = seconds % 60
        return f"{m:02d}:{s:02d}"

    def _update_time_label(self):
        # kept for compatibility but primary visuals updated by _update_visuals
        pass

    def _format_focus_time(self, total_mins: int) -> str:
        if total_mins < 60:
            return f"{total_mins}分"
        h = total_mins // 60
        m = total_mins % 60
        if m == 0:
            return f"{h}小时"
        return f"{h}小时{m}分"

    def _update_visuals(self):
        # 更新文本与进度弧
        theme = self._apply_theme()
        self.canvas.itemconfigure(self.time_text_id, text=self._format_time(self.remaining), fill=theme['text'])
        self.canvas.itemconfigure(self.mode_text_id, text=self._mode_text(), fill=theme['mode_text'])
        try:
            focus_text = self._format_focus_time(self._sum_today_focus())
            if getattr(self, 'today_focus_label_id', None):
                self.canvas.itemconfigure(self.today_focus_label_id, text='今日专注', fill=theme['muted'])
            if getattr(self, 'today_focus_value_id', None):
                self.canvas.itemconfigure(self.today_focus_value_id, text=focus_text, fill=theme['accent'])
        except Exception:
            pass
        # 计算进度（顺时针从上方开始）
        if self.total_seconds <= 0:
            extent = 0
        else:
            pct = (self.total_seconds - self.remaining) / self.total_seconds
            extent = -max(0, min(360, pct * 360))
        # canvas arc extent 为度数（顺时针为负，从 start 开始），我们用 start=90
        try:
            self.canvas.itemconfigure(self.progress_arc, extent=extent, outline=theme['accent'])
        except Exception:
            pass
        try:
            for i, arc in enumerate(getattr(self, 'progress_glow_arcs', []) or []):
                color = theme['accent_glow2'] if i == 0 else theme['accent_glow']
                self.canvas.itemconfigure(arc, extent=extent, outline=color)
        except Exception:
            pass
        try:
            if getattr(self, 'bg_circle', None):
                self.canvas.itemconfigure(self.bg_circle, fill=theme['circle_bg'])
        except Exception:
            pass
        # 更新缩略窗口文本（如果存在）并启动/停止走马灯
        try:
            if getattr(self, '_mini_mode_label', None) or getattr(self, '_mini_time_label', None):
                # 模式名和时间分别更新，时间标签始终显示完整时间
                mode_text = self._mode_text()
                time_text = self._format_time(self.remaining)
                self._mini_time_label and self._mini_time_label.config(text=time_text)
                # 走马灯仅用于模式名较长的情形
                self._mini_text_full = mode_text
                if len(mode_text) <= 12:
                    self._stop_mini_marquee()
                    try:
                        if getattr(self, '_mini_mode_label', None):
                            self._mini_mode_label.config(text=mode_text)
                    except Exception:
                        pass
                else:
                    if self._mini_marquee_job is None:
                        self._mini_marquee_pos = 0
                        self._start_mini_marquee()
        except Exception:
            pass

    def start(self):
        if not self.running:
            self.running = True
            if self.remaining <= 0:
                mins = self._safe_int_var(self.work_var, 25) if self.mode == 'Work' else self._safe_int_var(self.break_var, 5)
                self.total_seconds = mins * 60
                self.remaining = self.total_seconds
            # 更新按钮显示
            try:
                self.start_pause_btn.config(text='暂停')
            except Exception:
                pass
            try:
                if getattr(self, '_mini_toggle_btn', None):
                    self._mini_toggle_btn.config(text='Ⅱ')
            except Exception:
                pass
            try:
                self._start_pulse()
            except Exception:
                pass
            try:
                self._apply_theme()
            except Exception:
                pass
            self._count_down()

    def pause(self):
        if self.running:
            self.running = False
            if self._timer_job:
                self.root.after_cancel(self._timer_job)
                self._timer_job = None
            try:
                self.start_pause_btn.config(text='开始')
            except Exception:
                pass
            try:
                if getattr(self, '_mini_toggle_btn', None):
                    self._mini_toggle_btn.config(text='▶')
            except Exception:
                pass
            try:
                self._stop_pulse()
            except Exception:
                pass
            try:
                self._apply_theme()
            except Exception:
                pass

    def _toggle_start_pause(self):
        # Toggle between start and pause; keep button states in sync
        try:
            if self.running:
                self.pause()
            else:
                self.start()
        except Exception:
            # fallback: directly toggle state
            if getattr(self, 'running', False):
                try:
                    self.pause()
                except Exception:
                    pass
            else:
                try:
                    self.start()
                except Exception:
                    pass

    def reset(self):
        # 仅重置当前模式下的倒计时，保留当前任务名称与用户已修改的时长设置
        try:
            self.pause()
        except Exception:
            pass
        # 重新计算并应用当前模式对应的时长
        mins = self._safe_int_var(self.work_var, 25) if self.mode == 'Work' else self._safe_int_var(self.break_var, 5)
        self.total_seconds = mins * 60
        self.remaining = self.total_seconds
        # 同步按钮与缩略窗口显示
        try:
            self.start_pause_btn.config(text='开始')
        except Exception:
            pass
        try:
            if getattr(self, '_mini_toggle_btn', None):
                self._mini_toggle_btn.config(text='▶')
        except Exception:
            pass
        try:
            # 更新缩略窗口标签内容（如果存在）
            if getattr(self, '_mini_mode_label', None):
                self._mini_mode_label.config(text=self._mode_text())
            if getattr(self, '_mini_time_label', None):
                self._mini_time_label.config(text=self._format_time(self.remaining))
        except Exception:
            pass
        self._update_visuals()

    def switch_mode(self):
        self.pause()
        self.mode = 'Break' if self.mode == 'Work' else 'Work'
        mins = self._safe_int_var(self.work_var, 25) if self.mode == 'Work' else self._safe_int_var(self.break_var, 5)
        self.total_seconds = mins * 60
        self.remaining = self.total_seconds
        self._update_visuals()

    def _count_down(self):
        try:
            self._rollover_to_today_if_needed()
        except Exception:
            pass
        self._update_visuals()
        if self.remaining <= 0:
            # 记录完成（仅当当前为工作模式时）
            if self.mode == 'Work':
                try:
                    self._record_completed_task()
                except Exception:
                    pass
            # 本轮结束后自动关闭小窗
            try:
                if getattr(self, 'mini_win', None):
                    self._close_mini()
            except Exception:
                pass
            prev_mode = self.mode
            acknowledged = self._notify()
            # 自动切换模式并继续计时（若处于 running 状态）
            self.mode = 'Break' if self.mode == 'Work' else 'Work'
            mins = self._safe_int_var(self.work_var, 25) if self.mode == 'Work' else self._safe_int_var(self.break_var, 5)
            self.total_seconds = mins * 60
            self.remaining = self.total_seconds
            self._update_visuals()
            if prev_mode == 'Break' and not acknowledged:
                self.pause()
                return
            if self.running:
                self._timer_job = self.root.after(1000, self._count_down)
            return

        if self.running:
            self.remaining -= 1
            self._timer_job = self.root.after(1000, self._count_down)

    def _notify(self):
        title = "番茄钟"
        msg = "工作完成，开始休息！" if self.mode == 'Work' else "休息结束，开始工作！"
        try:
            if winsound and platform.system() == 'Windows':
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            else:
                self.root.bell()
        except Exception:
            pass
        acknowledged = True
        try:
            self.root.attributes('-topmost', True)  # 临时置顶主窗口
            self.root.deiconify() # 确保窗口不被最小化
            self.root.update()

            dlg = tk.Toplevel(self.root)
            dlg.title(title)
            dlg.transient(self.root)
            dlg.grab_set()
            dlg.resizable(False, False)
            try:
                dlg.attributes('-topmost', True)
            except Exception:
                pass

            theme = self._get_theme()
            dlg.configure(bg=theme['window_bg'])
            outer = tk.Frame(dlg, bg=theme['window_bg'], padx=18, pady=14)
            outer.pack(fill='both', expand=True)
            tk.Label(outer, text=msg, bg=theme['window_bg'], fg=theme['text'], font=self.small_font, justify='left', anchor='w').pack(anchor='w')

            btn_row = tk.Frame(outer, bg=theme['window_bg'])
            btn_row.pack(fill='x', pady=(14, 0))

            result = {'ack': True}

            def _close_with(value):
                result['ack'] = value
                try:
                    dlg.grab_release()
                except Exception:
                    pass
                dlg.destroy()

            ttk.Button(btn_row, text='确定', style='Accent.TButton', command=lambda: _close_with(True)).pack(side='right')
            dlg.protocol('WM_DELETE_WINDOW', lambda: _close_with(False))

            try:
                dlg.update_idletasks()
                root_x = self.root.winfo_rootx()
                root_y = self.root.winfo_rooty()
                root_w = self.root.winfo_width()
                root_h = self.root.winfo_height()
                dlg_w = dlg.winfo_width()
                dlg_h = dlg.winfo_height()
                x = max(0, root_x + (root_w - dlg_w) // 2)
                y = max(0, root_y + (root_h - dlg_h) // 2)
                dlg.geometry(f'+{x}+{y}')
            except Exception:
                pass

            self.root.wait_window(dlg)
            acknowledged = bool(result.get('ack', True))
            self.root.attributes('-topmost', False) # 恢复非置顶
        except Exception:
            print(title, msg)
        return acknowledged

    # --- 任务列表首页与持久化 ---
    def _build_task_home(self):
        try:
            if getattr(self, 'home_frame', None):
                return
            self.home_frame = ttk.Frame(self.root, padding=12, style='Card.TFrame')
            self.home_frame.grid(row=0, column=0, rowspan=3, sticky='nsew')
            self.home_frame.grid_remove()

            header = ttk.Frame(self.home_frame, style='Card.TFrame')
            header.grid(row=0, column=0, sticky='ew', pady=(0, 10))
            header.columnconfigure(0, weight=1)
            ttk.Label(header, text='今日任务', font=self.title_font).grid(row=0, column=0, sticky='w')
            ttk.Button(header, text='完成列表', style='Ghost.TButton', command=self._show_today_tasks).grid(row=0, column=1, padx=(0, 6))
            ttk.Button(header, text='➕', style='Accent.TButton', command=self._add_task, width=3).grid(row=0, column=2)

            self.home_focus_label = tk.Label(self.home_frame, text='今日专注：0分', font=self.small_font, bg=self.palette['card_bg'], fg=self.palette['accent_cyan'])
            self.home_focus_label.grid(row=1, column=0, sticky='w', pady=(0, 8), padx=(2, 0))

            list_wrap = ttk.Frame(self.home_frame, style='Card.TFrame')
            list_wrap.grid(row=2, column=0, sticky='nsew')
            self.home_frame.rowconfigure(2, weight=1)
            self.home_frame.columnconfigure(0, weight=1)

            self.home_list_canvas = tk.Canvas(list_wrap, highlightthickness=0, borderwidth=0)
            self.home_list_canvas.grid(row=0, column=0, sticky='nsew')
            list_vsb = ttk.Scrollbar(list_wrap, orient='vertical', command=self.home_list_canvas.yview, style='Vertical.TScrollbar')
            list_vsb.grid(row=0, column=1, sticky='ns')
            self.home_list_canvas.configure(yscrollcommand=list_vsb.set)

            self.home_list_container = ttk.Frame(self.home_list_canvas, style='Card.TFrame')
            self.home_list_window = self.home_list_canvas.create_window((0, 0), window=self.home_list_container, anchor='nw')

            def _on_inner_configure(event):
                try:
                    self.home_list_canvas.configure(scrollregion=self.home_list_canvas.bbox('all'))
                except Exception:
                    pass

            def _on_canvas_configure(event):
                try:
                    self.home_list_canvas.itemconfigure(self.home_list_window, width=event.width)
                except Exception:
                    pass

            self.home_list_container.bind('<Configure>', _on_inner_configure)
            self.home_list_canvas.bind('<Configure>', _on_canvas_configure)
            try:
                self._bind_home_list_mousewheel(list_wrap)
                self._bind_home_list_mousewheel(self.home_list_canvas)
                self._bind_home_list_mousewheel(self.home_list_container)
            except Exception:
                pass
            list_wrap.rowconfigure(0, weight=1)
            list_wrap.columnconfigure(0, weight=1)
        except Exception:
            pass

    def _show_task_home(self):
        try:
            if getattr(self, 'tasks_frame', None):
                self.tasks_frame.destroy()
                self.tasks_frame = None
        except Exception:
            pass
        try:
            self.canvas.grid_remove()
            self.controls.grid_remove()
            self.settings.grid_remove()
        except Exception:
            pass
        try:
            self.home_frame.grid()
        except Exception:
            pass
        try:
            if getattr(self, 'timer_back_btn', None):
                self.timer_back_btn.place_forget()
        except Exception:
            pass
        self._render_task_home()

    def _show_task_timer(self, task_id):
        task = self._get_task(task_id)
        if task is None:
            return
        self._active_task_id = task_id
        try:
            self.work_name_var.set(task.get('name', '任务') or '任务')
        except Exception:
            pass
        try:
            if getattr(self, 'tasks_frame', None):
                self.tasks_frame.destroy()
                self.tasks_frame = None
        except Exception:
            pass
        try:
            self.home_frame.grid_remove()
        except Exception:
            pass
        try:
            self.canvas.grid(row=0, column=0, padx=18, pady=(18,6), sticky='nsew')
            self.controls.grid(row=1, column=0, pady=(4,12))
            self.settings.grid(row=2, column=0, pady=(0,8))
        except Exception:
            pass
        try:
            if getattr(self, 'timer_back_btn', None):
                self.timer_back_btn.place(x=12, y=10, anchor='nw')
                self.timer_back_btn.lift()
        except Exception:
            pass
        try:
            self._update_visuals()
        except Exception:
            pass

    def _render_task_home(self):
        try:
            if not getattr(self, 'home_list_container', None):
                return
            try:
                if getattr(self, 'home_focus_label', None):
                    self.home_focus_label.configure(text=f"今日专注：{self._format_focus_time(self._sum_today_focus())}")
            except Exception:
                pass
            for child in self.home_list_container.winfo_children():
                child.destroy()
            try:
                self.home_list_container.columnconfigure(0, weight=1)
            except Exception:
                pass

            # 今日任务应只显示未完成的任务（已完成的任务移到完成列表）
            active_items = [task for task in self._task_items if not bool(task.get('completed', False)) and not bool(task.get('hide_from_home', False))]
            active_items = list(reversed(active_items))
            if not active_items:
                ttk.Label(self.home_list_container, text='今日暂无任务，点击右上角“添加”创建任务。', font=self.small_font).grid(row=0, column=0, sticky='w', padx=8, pady=8)
                return

            theme = self._get_theme()
            try:
                self.home_list_canvas.configure(bg=theme['window_bg'])
            except Exception:
                pass
            try:
                if getattr(self, 'home_focus_label', None):
                    self.home_focus_label.configure(bg=theme['card_bg'], fg=theme['accent'])
            except Exception:
                pass
            for idx, task in enumerate(active_items):
                row_locked = bool(self.running) and self._active_task_id is not None and int(task.get('id', -1)) != int(self._active_task_id)
                row_bg = theme['card_bg'] if idx % 2 == 0 else theme['card_bg_alt']
                if row_locked:
                    row_bg = '#EEF2F6'
                row_fg = theme['muted'] if row_locked else theme['text']
                spent_fg = '#9AA8B8' if row_locked else theme['muted']
                row = tk.Frame(self.home_list_container, bg=row_bg, highlightthickness=1, highlightbackground=theme['border'])
                row.grid(row=idx, column=0, sticky='ew', pady=4)
                row.columnconfigure(0, weight=1)
                inner = tk.Frame(row, bg=row_bg)
                inner.pack(fill='x', padx=8, pady=8)
                inner.columnconfigure(1, weight=1)
                inner.columnconfigure(3, minsize=34)
                inner.columnconfigure(4, minsize=34)

                overstrike = bool(task.get('completed', False))
                task_font = tkfont.Font(family='Segoe UI', size=11, overstrike=overstrike)
                done_var = tk.BooleanVar(value=overstrike)
                chk = ttk.Checkbutton(inner, variable=done_var, command=lambda tid=task.get('id'), v=done_var: self._toggle_task_completed(tid, v.get()))
                chk.grid(row=0, column=0, sticky='w', padx=(0, 6))
                if row_locked:
                    try:
                        chk.state(['disabled'])
                    except Exception:
                        pass
                try:
                    Tooltip(chk, '确认完成')
                except Exception:
                    pass

                width_now = int(getattr(self, 'home_list_canvas', self.root).winfo_width() or self.root.winfo_width() or 420)
                task_name_max_px = max(140, width_now - 220)
                task_label = tk.Label(inner, text=task.get('name', '任务'), font=task_font, bg=row_bg, fg=row_fg, cursor='arrow' if row_locked else 'hand2', wraplength=task_name_max_px, justify='left', anchor='w')
                task_label.grid(row=0, column=1, sticky='w')
                if not row_locked:
                    task_label.bind('<Button-1>', lambda e, tid=task.get('id'): self._show_task_timer(tid))

                spent_label = tk.Label(inner, text=f"耗时：{self._format_focus_time(int(task.get('spent_min', 0)))}", font=self.small_font, bg=row_bg, fg=spent_fg)
                spent_label.grid(row=0, column=2, padx=(12, 10), sticky='e')

                # Edit button: use same compact sizing model as delete button
                try:
                    edit_btn = tk.Button(inner, text='✎', bg=theme.get('accent_cyan', '#0B79FF'), fg='#ffffff', font=self.small_font, relief='flat', bd=0, padx=0, pady=0, width=2, command=lambda tid=task.get('id'): self._edit_task(tid), cursor='hand2', anchor='center', justify='center')
                    edit_btn.grid(row=0, column=3, padx=(0, 2), sticky='ew')
                    if row_locked:
                        edit_btn.configure(state='disabled', bg='#C7D2DE', disabledforeground='#EEF3F8', cursor='arrow')
                except Exception:
                    edit_btn = ttk.Button(inner, text='✎', style='Ghost.TButton', command=lambda tid=task.get('id'): self._edit_task(tid), width=3)
                    edit_btn.grid(row=0, column=3, padx=(0, 2), sticky='ew')
                    if row_locked:
                        try:
                            edit_btn.state(['disabled'])
                        except Exception:
                            pass

                # tooltip for edit button
                try:
                    Tooltip(edit_btn, '编辑')
                except Exception:
                    pass

                # per-item delete button: keep compact size consistent with edit button
                try:
                    del_btn = tk.Button(inner, text='✖', bg=theme.get('danger', '#FF5C5C'), fg='#ffffff', font=self.small_font, relief='flat', bd=0, padx=0, pady=0, width=2, command=lambda tid=task.get('id'): self._confirm_delete_task(tid), cursor='hand2', anchor='center', justify='center')
                    del_btn.grid(row=0, column=4, padx=(4, 2), sticky='ew')
                    if row_locked:
                        del_btn.configure(state='disabled', bg='#D8C5C5', disabledforeground='#F5EEEE', cursor='arrow')
                except Exception:
                    del_btn = ttk.Button(inner, text='✖', style='Danger.TButton', command=lambda tid=task.get('id'): self._confirm_delete_task(tid), width=3)
                    del_btn.grid(row=0, column=4, padx=(4, 2), sticky='ew')
                    if row_locked:
                        try:
                            del_btn.state(['disabled'])
                        except Exception:
                            pass

                # tooltip for delete button
                try:
                    Tooltip(del_btn, '删除')
                except Exception:
                    pass

                for widget in (row, inner, chk, task_label, spent_label, edit_btn, del_btn):
                    self._bind_home_list_mousewheel(widget)
        except Exception:
            pass

    def _input_dialog(self, title, prompt, initial='', allow_delete=False):
        """
        Themed modal input dialog.
        Returns a tuple: (value_or_None, deleted_bool).
        If `prompt` is falsy, the prompt label will be omitted (used for edit dialog per request).
        If `allow_delete` is True, a 删除 button is shown which marks the item as deleted (does not remove file).
        """
        try:
            dlg = tk.Toplevel(self.root)
            dlg.transient(self.root)
            dlg.grab_set()
            dlg.title(title)
            theme = self._get_theme()
            try:
                dlg.configure(bg=theme['window_bg'])
            except Exception:
                pass
            frm = ttk.Frame(dlg, padding=12, style='Card.TFrame')
            frm.pack(fill='both', expand=True)
            # optional prompt label (omit for edit as requested)
            if prompt:
                lbl = ttk.Label(frm, text=prompt, font=self.small_font)
                lbl.pack(anchor='w')
            var = tk.StringVar(value=initial or '')
            entry = ttk.Entry(frm, textvariable=var, font=self.small_font)
            entry.pack(fill='x', pady=8)
            entry.focus_set()
            result = {'value': None, 'deleted': False}

            def on_ok():
                v = (var.get() or '').strip()
                if not v:
                    try:
                        messagebox.showwarning(title, '请输入内容。', parent=dlg)
                    except Exception:
                        pass
                    return
                result['value'] = v
                try:
                    dlg.destroy()
                except Exception:
                    pass

            def on_cancel():
                try:
                    dlg.destroy()
                except Exception:
                    pass

            def on_delete():
                # mark as deleted (caller will interpret)
                result['deleted'] = True
                try:
                    dlg.destroy()
                except Exception:
                    pass

            # buttons
            btns = ttk.Frame(frm)
            btns.pack(fill='x', pady=(6,0))
            left = ttk.Frame(btns)
            left.pack(side='left')
            right = ttk.Frame(btns)
            right.pack(side='right')
            cancel_btn = ttk.Button(right, text='取消', style='Ghost.TButton', command=on_cancel)
            cancel_btn.pack(side='right', padx=(0,6))
            ok_btn = ttk.Button(right, text='保存', style='Accent.TButton', command=on_ok)
            ok_btn.pack(side='right')
            if allow_delete:
                del_btn = ttk.Button(left, text='删除', style='Danger.TButton', command=on_delete)
                del_btn.pack(side='left')

            dlg.bind('<Return>', lambda e: on_ok())
            dlg.bind('<Escape>', lambda e: on_cancel())

            # center over parent
            try:
                dlg.update_idletasks()
                dw = dlg.winfo_width()
                dh = dlg.winfo_height()
                rx = self.root.winfo_rootx()
                ry = self.root.winfo_rooty()
                rw = self.root.winfo_width()
                rh = self.root.winfo_height()
                x = rx + max(0, (rw - dw) // 2)
                y = ry + max(0, (rh - dh) // 2)
                dlg.geometry(f'+{x}+{y}')
            except Exception:
                pass

            self.root.wait_window(dlg)
            return (result['value'], result['deleted'])
        except Exception:
            return (None, False)

    def _add_task(self):
        name = None
        try:
            name, deleted = self._input_dialog('添加任务', '请输入任务内容：')
        except Exception:
            try:
                name = simpledialog.askstring('添加任务', '请输入任务内容：', parent=self.root)
                deleted = False
            except Exception:
                name = None
                deleted = False
        if not name:
            return
        task_name = name.strip()
        if not task_name:
            return
        item = {
            'id': int(self._next_task_id),
            'name': task_name,
            'spent_min': 0,
            'completed': False,
            'completed_time': ''
        }
        self._next_task_id += 1
        self._task_items.append(item)
        self._save_tasks()
        self._render_task_home()

    def _edit_task(self, task_id):
        task = self._get_task(task_id)
        if task is None:
            return
        name = None
        deleted = False
        try:
            name, deleted = self._input_dialog('编辑任务', '', initial=task.get('name', ''))
        except Exception:
            try:
                name = simpledialog.askstring('编辑任务', '请输入新的任务内容：', initialvalue=task.get('name', ''), parent=self.root)
                deleted = False
            except Exception:
                name = None
                deleted = False
        # if user chose 删除 in modal, mark as completed (move to completed list) and hide from 今日任务
        if deleted:
            try:
                task['completed'] = True
                task['completed_time'] = datetime.now().isoformat(timespec='seconds')
                task['hide_from_home'] = True
                self._save_tasks()
                try:
                    self._render_task_home()
                except Exception:
                    pass
                try:
                    if getattr(self, 'tasks_frame', None):
                        self._show_today_tasks()
                except Exception:
                    pass
                return
            except Exception:
                return
        if not name:
            return
        task_name = name.strip()
        if not task_name:
            return
        task['name'] = task_name
        if self._active_task_id == task_id:
            try:
                self.work_name_var.set(task_name)
            except Exception:
                pass
        self._save_tasks()
        self._render_task_home()

    def _toggle_task_completed(self, task_id, is_completed):
        task = self._get_task(task_id)
        if task is None:
            return
        task['completed'] = bool(is_completed)
        if bool(is_completed):
            task['completed_time'] = datetime.now().isoformat(timespec='seconds')
            # hide completed tasks from 今日任务 so they appear only in 完成列表
            task['hide_from_home'] = True
        else:
            task['completed_time'] = ''
            task['hide_from_home'] = False
        self._save_tasks()
        self._render_task_home()

    def _get_task(self, task_id):
        for task in self._task_items:
            if int(task.get('id', -1)) == int(task_id):
                return task
        return None

    def _load_tasks(self):
        try:
            if not os.path.exists(self._tasks_file):
                self._task_items = []
                self._focus_sessions = []
                self._save_tasks()
                return
            with open(self._tasks_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if isinstance(data, dict) and isinstance(data.get('task_items'), list):
                source = data.get('task_items', [])
                sessions = data.get('focus_sessions', []) if isinstance(data.get('focus_sessions', []), list) else []
            else:
                source = []
                sessions = []
                legacy = []
                if isinstance(data, dict) and isinstance(data.get('tasks'), list):
                    legacy = data.get('tasks', [])
                elif isinstance(data, list):
                    legacy = data
                if legacy:
                    merged = {}
                    for entry in legacy:
                        name = (entry.get('task') or '任务').strip()
                        dur = int(entry.get('duration_min', 0) or 0)
                        merged[name] = merged.get(name, 0) + dur
                        sessions.append({'time': str(entry.get('time', '') or ''), 'duration_min': dur})
                    task_id = 1
                    for name, spent in merged.items():
                        source.append({'id': task_id, 'name': name, 'spent_min': spent, 'completed': False, 'completed_time': ''})
                        task_id += 1

            self._task_items = []
            max_id = 0
            for item in source:
                try:
                    task_id = int(item.get('id', 0))
                except Exception:
                    task_id = 0
                if task_id <= 0:
                    task_id = max_id + 1
                max_id = max(max_id, task_id)
                self._task_items.append({
                    'id': task_id,
                    'name': str(item.get('name', '任务') or '任务'),
                    'spent_min': int(item.get('spent_min', 0) or 0),
                    'completed': bool(item.get('completed', False)),
                    'completed_time': str(item.get('completed_time', '') or ''),
                    'hide_from_home': bool(item.get('hide_from_home', False))
                })
            self._next_task_id = max_id + 1
            self._focus_sessions = []
            for sess in sessions:
                try:
                    dur = int(sess.get('duration_min', 0) or 0)
                except Exception:
                    dur = 0
                ts = str(sess.get('time', '') or '')
                if dur > 0:
                    self._focus_sessions.append({'time': ts, 'duration_min': dur})
            self._save_tasks()
        except Exception:
            self._task_items = []
            self._focus_sessions = []
            self._next_task_id = 1

    def _rollover_to_today_if_needed(self):
        try:
            current_day = date.today().isoformat()
            if current_day == self._today:
                return
            self._today = current_day
            self._update_today_focus()
            try:
                if getattr(self, 'home_frame', None) and self.home_frame.winfo_ismapped():
                    self._render_task_home()
            except Exception:
                pass
            try:
                if getattr(self, 'tasks_frame', None):
                    self._show_today_tasks()
            except Exception:
                pass
        except Exception:
            pass

    def _schedule_day_rollover_check(self):
        try:
            if getattr(self, '_day_rollover_job', None):
                try:
                    self.root.after_cancel(self._day_rollover_job)
                except Exception:
                    pass
            now = datetime.now()
            next_midnight = datetime.combine(date.today() + timedelta(days=1), datetime.min.time())
            delay_ms = max(1000, int((next_midnight - now).total_seconds() * 1000) + 300)
            self._day_rollover_job = self.root.after(delay_ms, self._on_day_rollover_tick)
        except Exception:
            self._day_rollover_job = None

    def _on_day_rollover_tick(self):
        try:
            self._rollover_to_today_if_needed()
        finally:
            self._schedule_day_rollover_check()

    def _save_tasks(self):
        try:
            data = {'task_items': self._task_items, 'focus_sessions': self._focus_sessions}
            with open(self._tasks_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _sum_today_focus(self):
        try:
            today = date.today()
            total = 0
            for entry in self._focus_sessions:
                t = entry.get('time')
                if not t:
                    continue
                try:
                    d = datetime.fromisoformat(t).date()
                except Exception:
                    continue
                if d == today:
                    total += int(entry.get('duration_min', 0) or 0)
            return total
        except Exception:
            return 0

    def _update_today_focus(self):
        try:
            total = self._sum_today_focus()
            if getattr(self, 'today_focus_var', None):
                self.today_focus_var.set(self._format_focus_time(total))
            if getattr(self, 'home_focus_label', None):
                self.home_focus_label.configure(text=f"今日专注：{self._format_focus_time(total)}")
        except Exception:
            pass

    def _record_completed_task(self):
        duration_min = self._safe_int_var(self.work_var, 25)
        now_ts = datetime.now().isoformat(timespec='seconds')
        task = self._get_task(self._active_task_id) if self._active_task_id is not None else None
        if task is None:
            name = self.work_name_var.get() or '任务'
            task = {
                'id': int(self._next_task_id),
                'name': name,
                'spent_min': 0,
                'completed': False,
                'completed_time': ''
            }
            self._next_task_id += 1
            self._task_items.append(task)
            self._active_task_id = task['id']
        task['spent_min'] = int(task.get('spent_min', 0) or 0) + int(duration_min)
        self._focus_sessions.append({'time': now_ts, 'duration_min': int(duration_min)})
        self._save_tasks()
        try:
            self._update_today_focus()
            self._render_task_home()
        except Exception:
            pass

    def _show_today_tasks(self):
        try:
            self.canvas.grid_remove()
            self.controls.grid_remove()
            self.settings.grid_remove()
            if getattr(self, 'home_frame', None):
                self.home_frame.grid_remove()
        except Exception:
            pass
        try:
            if getattr(self, 'timer_back_btn', None):
                self.timer_back_btn.place_forget()
        except Exception:
            pass

        try:
            if getattr(self, 'tasks_frame', None):
                self.tasks_frame.destroy()
        except Exception:
            pass

        self.tasks_frame = ttk.Frame(self.root, padding=8, style='Card.TFrame')
        self.tasks_frame.grid(row=0, column=0, rowspan=3, sticky='nsew')

        header = ttk.Frame(self.tasks_frame, style='Card.TFrame')
        header.grid(row=0, column=0, sticky='ew', pady=(0, 6))
        header.columnconfigure(1, weight=1)
        ttk.Button(header, text='返回', style='Ghost.TButton', command=self._hide_today_tasks).grid(row=0, column=0, sticky='w')
        ttk.Label(header, text='完成列表', font=self.title_font).grid(row=0, column=1, sticky='w', padx=(8, 0))

        cols = ('task', 'duration', 'done_time')
        self.tasks_frame.columnconfigure(0, weight=1)
        self.tasks_frame.rowconfigure(1, weight=1)

        tree_container = ttk.Frame(self.tasks_frame)
        tree_container.grid(row=1, column=0, sticky='nsew')
        tree_container.columnconfigure(0, weight=1)
        tree_container.rowconfigure(0, weight=1)
        tree_container.rowconfigure(1, weight=0)

        tree = ttk.Treeview(tree_container, columns=cols, show='headings')
        tree.heading('task', text='任务')
        tree.heading('duration', text='耗时')
        tree.heading('done_time', text='完成时间')
        tree.column('task', width=150, minwidth=120, anchor='w', stretch=True)
        tree.column('duration', width=88, minwidth=78, anchor='center', stretch=False)
        tree.column('done_time', width=136, minwidth=128, anchor='w', stretch=False)

        tree.grid(row=0, column=0, sticky='nsew')
        vsb = ttk.Scrollbar(tree_container, orient='vertical', command=tree.yview, style='Vertical.TScrollbar')
        vsb.grid(row=0, column=1, sticky='ns')

        hsb = ttk.Scrollbar(tree_container, orient='horizontal', command=tree.xview, style='Horizontal.TScrollbar')
        hsb.grid(row=1, column=0, sticky='ew')
        tree.configure(yscroll=vsb.set, xscroll=hsb.set)

        def _resize_completed_columns(event=None):
            try:
                total_width = max(tree_container.winfo_width() - 14, 320)
                duration_width = 88
                done_width = 136
                task_width = max(120, total_width - duration_width - done_width)
                tree.column('task', width=task_width)
                tree.column('duration', width=duration_width)
                tree.column('done_time', width=done_width)
            except Exception:
                pass

        tree_container.bind('<Configure>', _resize_completed_columns)
        self.root.after(0, _resize_completed_columns)

        completed_items = [item for item in self._task_items if bool(item.get('completed', False))]
        def _done_sort_key(item):
            try:
                return datetime.fromisoformat(item.get('completed_time', '') or '')
            except Exception:
                return datetime.min
        completed_items.sort(key=_done_sort_key, reverse=True)
        for item in completed_items:
            tree.insert('', 'end', values=(
                item.get('name', '任务'),
                self._format_focus_time(int(item.get('spent_min', 0) or 0)),
                self._format_datetime_display(item.get('completed_time', '') or '')
            ))

        btn_frame = ttk.Frame(self.tasks_frame, style='Card.TFrame')
        btn_frame.grid(row=3, column=0, sticky='ew', pady=(8, 0))
        # left side tools
        left_tools = ttk.Frame(btn_frame, style='Card.TFrame')
        left_tools.pack(side='left')
        ttk.Button(left_tools, text='导入', style='Ghost.TButton', command=lambda: self._import_tasks(self.tasks_frame)).pack(side='left', padx=(0,6))
        ttk.Button(left_tools, text='导出', style='Accent.TButton', command=lambda: self._export_tasks(self.tasks_frame)).pack(side='left', padx=(0,6))
        # right side clear button aligned to bottom-right of page
        right_tools = ttk.Frame(btn_frame, style='Card.TFrame')
        right_tools.pack(side='right')
        ttk.Button(right_tools, text='清空完成列表', style='Danger.TButton', command=lambda: self._clear_completed_tasks(tree)).pack(side='right')

    def _clear_completed_tasks(self, tree=None):
        if not messagebox.askyesno('确认清空', '确认清空已完成任务吗？'):
            return
        try:
            self._task_items = [item for item in self._task_items if not bool(item.get('completed', False))]
            self._save_tasks()
            self._render_task_home()
            if tree is not None:
                for iid in tree.get_children():
                    tree.delete(iid)
        except Exception:
            pass

    def _confirm_delete_task(self, task_id):
        try:
            if not messagebox.askyesno('删除任务', '确认删除该任务吗？此操作不可撤销。'):
                return
        except Exception:
            return
        self._delete_task(task_id)

    def _delete_task(self, task_id):
        try:
            tid = int(task_id)
        except Exception:
            try:
                tid = int(str(task_id))
            except Exception:
                return
        try:
            self._task_items = [t for t in self._task_items if int(t.get('id', -1)) != tid]
            self._save_tasks()
            try:
                self._render_task_home()
            except Exception:
                pass
            try:
                if getattr(self, 'tasks_frame', None):
                    self._show_today_tasks()
            except Exception:
                pass
        except Exception:
            pass

    def _export_tasks(self, parent):
        try:
            completed_items = [item for item in self._task_items if bool(item.get('completed', False))]
            if not completed_items:
                messagebox.showinfo('导出', '没有已完成任务可导出。')
                return
            path = filedialog.asksaveasfilename(
                parent=parent,
                defaultextension='.xlsx',
                filetypes=[('Excel 文件', '*.xlsx')]
            )
            if not path:
                return
            try:
                from openpyxl import Workbook
            except Exception:
                messagebox.showerror('导出失败', '未检测到 openpyxl，无法导出 Excel。')
                return
            wb = Workbook()
            ws = wb.active
            ws.title = 'completed_tasks'
            ws.append(['id', 'name', 'spent_min', 'completed_time'])
            for item in completed_items:
                ws.append([
                    item.get('id', ''),
                    item.get('name', ''),
                    item.get('spent_min', 0),
                    self._format_datetime_display(item.get('completed_time', '') or '')
                ])
            wb.save(path)
            messagebox.showinfo('导出', f'已导出到：{path}')
        except Exception as ex:
            try:
                messagebox.showerror('导出失败', str(ex))
            except Exception:
                pass

    def _export_tasks(self, parent):
        try:
            completed_items = [item for item in self._task_items if bool(item.get('completed', False))]
            if not completed_items:
                messagebox.showinfo('导出', '没有已完成任务可导出。')
                return

            excel_available = True
            try:
                from openpyxl import Workbook
            except Exception:
                excel_available = False

            path = filedialog.asksaveasfilename(
                parent=parent,
                defaultextension='.xlsx' if excel_available else '.csv',
                filetypes=[('Excel 文件', '*.xlsx'), ('CSV 文件', '*.csv')]
            )
            if not path:
                return

            rows = [
                [
                    item.get('id', ''),
                    item.get('name', ''),
                    item.get('spent_min', 0),
                    self._format_datetime_display(item.get('completed_time', '') or '')
                ]
                for item in completed_items
            ]

            _, ext = os.path.splitext(path)
            ext = ext.lower()
            if ext == '.xlsx' and excel_available:
                wb = Workbook()
                ws = wb.active
                ws.title = 'completed_tasks'
                ws.append(['id', 'name', 'spent_min', 'completed_time'])
                for row in rows:
                    ws.append(row)
                wb.save(path)
                messagebox.showinfo('导出', f'已导出到：{path}')
                return

            if ext != '.csv':
                path = os.path.splitext(path)[0] + '.csv'
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['id', 'name', 'spent_min', 'completed_time'])
                writer.writerows(rows)

            if excel_available:
                messagebox.showinfo('导出', f'已导出到：{path}')
            else:
                messagebox.showinfo('导出', f'未检测到 openpyxl，已自动改为 CSV 导出：{path}')
        except Exception as ex:
            try:
                messagebox.showerror('导出失败', str(ex))
            except Exception:
                pass

    def _import_tasks(self, parent):
        try:
            path = filedialog.askopenfilename(
                parent=parent,
                filetypes=[('Excel 文件', '*.xlsx')]
            )
            if not path:
                return

            imported_items = []
            try:
                from openpyxl import load_workbook
            except Exception:
                messagebox.showerror('导入失败', '未检测到 openpyxl，无法导入 Excel。')
                return
            wb = load_workbook(path, data_only=True)
            ws = wb.active
            rows = ws.iter_rows(min_row=2, values_only=True)
            for row in rows:
                if not row:
                    continue
                rid = row[0] if len(row) > 0 else 0
                name = row[1] if len(row) > 1 else '任务'
                spent = row[2] if len(row) > 2 else 0
                completed_time = row[3] if len(row) > 3 else ''
                try:
                    rid = int(rid or 0)
                except Exception:
                    rid = 0
                try:
                    spent = int(float(spent or 0))
                except Exception:
                    spent = 0
                completed_time = str(completed_time or '').strip()
                if completed_time:
                    try:
                        completed_time = datetime.strptime(completed_time, '%Y-%m-%d %H:%M:%S').isoformat(timespec='seconds')
                    except Exception:
                        try:
                            completed_time = datetime.fromisoformat(completed_time).isoformat(timespec='seconds')
                        except Exception:
                            completed_time = datetime.now().isoformat(timespec='seconds')
                else:
                    completed_time = datetime.now().isoformat(timespec='seconds')
                imported_items.append({
                    'id': rid,
                    'name': str(name or '任务'),
                    'spent_min': spent,
                    'completed': True,
                    'completed_time': completed_time
                })

            merged = []
            max_id = 0
            for item in imported_items:
                try:
                    task_id = int(item.get('id', 0) or 0)
                except Exception:
                    task_id = 0
                if task_id <= 0:
                    task_id = max_id + 1
                max_id = max(max_id, task_id)
                merged.append({
                    'id': task_id,
                    'name': str(item.get('name', '任务') or '任务'),
                    'spent_min': int(item.get('spent_min', 0) or 0),
                    'completed': bool(item.get('completed', False)),
                    'completed_time': str(item.get('completed_time', '') or '')
                })

            self._task_items = merged
            # Excel 仅包含已完成列表，不覆盖已有专注明细

            self._next_task_id = max_id + 1 if max_id > 0 else 1
            self._save_tasks()
            self._update_today_focus()
            self._render_task_home()
            try:
                if getattr(self, 'tasks_frame', None):
                    self._show_today_tasks()
            except Exception:
                pass
            messagebox.showinfo('导入', '任务数据导入完成。')
        except Exception as ex:
            try:
                messagebox.showerror('导入失败', str(ex))
            except Exception:
                pass

    def _import_tasks(self, parent):
        try:
            path = filedialog.askopenfilename(
                parent=parent,
                filetypes=[('Excel 文件', '*.xlsx'), ('CSV 文件', '*.csv')]
            )
            if not path:
                return

            imported_items = []
            _, ext = os.path.splitext(path)
            ext = ext.lower()

            if ext == '.csv':
                with open(path, 'r', newline='', encoding='utf-8-sig') as f:
                    reader = csv.reader(f)
                    next(reader, None)
                    for row in reader:
                        if not row:
                            continue
                        imported_items.append(row[:4])
            else:
                try:
                    from openpyxl import load_workbook
                except Exception:
                    messagebox.showerror('导入失败', '未检测到 openpyxl，无法导入 Excel。')
                    return
                wb = load_workbook(path, data_only=True)
                ws = wb.active
                for row in ws.iter_rows(min_row=2, values_only=True):
                    if not row:
                        continue
                    imported_items.append(list(row[:4]))

            existing_items = list(self._task_items)
            existing_ids = set()
            existing_completed_keys = set()
            max_id = 0
            for item in existing_items:
                try:
                    task_id = int(item.get('id', 0) or 0)
                except Exception:
                    task_id = 0
                if task_id > 0:
                    existing_ids.add(task_id)
                    max_id = max(max_id, task_id)
                if bool(item.get('completed', False)):
                    existing_completed_keys.add((
                        str(item.get('name', '') or ''),
                        int(item.get('spent_min', 0) or 0),
                        str(item.get('completed_time', '') or '')
                    ))

            imported_count = 0
            skipped_count = 0
            for row in imported_items:
                rid = row[0] if len(row) > 0 else 0
                name = row[1] if len(row) > 1 else '任务'
                spent = row[2] if len(row) > 2 else 0
                completed_time = row[3] if len(row) > 3 else ''

                try:
                    rid = int(rid or 0)
                except Exception:
                    rid = 0
                try:
                    spent = int(float(spent or 0))
                except Exception:
                    spent = 0

                if isinstance(completed_time, datetime):
                    completed_time = completed_time.isoformat(timespec='seconds')
                else:
                    completed_time = str(completed_time or '').strip()
                    if completed_time:
                        try:
                            completed_time = datetime.strptime(completed_time, '%Y-%m-%d %H:%M:%S').isoformat(timespec='seconds')
                        except Exception:
                            try:
                                completed_time = datetime.fromisoformat(completed_time).isoformat(timespec='seconds')
                            except Exception:
                                completed_time = datetime.now().isoformat(timespec='seconds')
                    else:
                        completed_time = datetime.now().isoformat(timespec='seconds')

                item_key = (str(name or '任务'), spent, completed_time)
                if item_key in existing_completed_keys:
                    skipped_count += 1
                    continue

                if rid <= 0 or rid in existing_ids:
                    rid = max_id + 1
                existing_ids.add(rid)
                max_id = max(max_id, rid)
                existing_completed_keys.add(item_key)

                existing_items.append({
                    'id': rid,
                    'name': str(name or '任务'),
                    'spent_min': spent,
                    'completed': True,
                    'completed_time': completed_time,
                    'hide_from_home': True
                })
                imported_count += 1

            self._task_items = existing_items
            self._next_task_id = max_id + 1 if max_id > 0 else 1
            self._save_tasks()
            self._update_today_focus()
            self._render_task_home()
            try:
                if getattr(self, 'tasks_frame', None):
                    self._show_today_tasks()
            except Exception:
                pass

            if imported_count and skipped_count:
                messagebox.showinfo('导入', f'导入完成，新增 {imported_count} 条，跳过 {skipped_count} 条重复记录。')
            elif imported_count:
                messagebox.showinfo('导入', f'导入完成，新增 {imported_count} 条记录。')
            else:
                messagebox.showinfo('导入', '没有新的记录可导入。')
        except Exception as ex:
            try:
                messagebox.showerror('导入失败', str(ex))
            except Exception:
                pass

    def _hide_today_tasks(self, tree=None):
        try:
            if getattr(self, 'tasks_frame', None):
                self.tasks_frame.destroy()
                self.tasks_frame = None
        except Exception:
            pass
        self._show_task_home()

    def _on_close(self):
        # 当任务视图打开时，点击窗口 X 将返回主界面；否则退出应用
        try:
            if getattr(self, 'tasks_frame', None):
                self._hide_today_tasks()
                return
        except Exception:
            pass
        try:
            if getattr(self, '_day_rollover_job', None):
                self.root.after_cancel(self._day_rollover_job)
                self._day_rollover_job = None
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            try:
                import sys
                sys.exit(0)
            except Exception:
                pass


def main():
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        style.theme_use('clam')
    except Exception:
        pass
    app = PomodoroApp(root)
    # center the window on the screen after widgets are created
    try:
        root.update_idletasks()
        win_w = root.winfo_width()
        win_h = root.winfo_height()
        try:
            root.minsize(win_w, win_h)
            root.maxsize(win_w, win_h)
        except Exception:
            pass
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = max(0, (screen_w - win_w) // 2)
        y = max(0, (screen_h - win_h) // 2)
        root.geometry(f"+{x}+{y}")
    except Exception:
        pass
    root.mainloop()


if __name__ == '__main__':
    main()
