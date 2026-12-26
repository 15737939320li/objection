# -*- coding: utf-8 -*-
"""
微信公众号自动化控制面板（Kivy）
修改点：
- 取消日志功能，删除日志区域
- 增加第二组：启动任务2、停止任务2，两套独立任务
功能：
1. 日期下拉框：自动生成「今天往前 30 天」的日期（YYYY-MM-DD），默认今天
2. 两套独立任务：任务1 / 任务2，各自后台子线程，独立停止标志
3. 状态指示：分别显示任务1、任务2状态
"""
import os
import threading
import time
from datetime import datetime, timedelta

# ============================================================
# 中文字体注册（必须在 import 其他 kivy 控件之前完成）
# ============================================================
from kivy.core.text import LabelBase
from kivy.resources import resource_add_path

FONT_NAME = "CNFont"
FONT = "Roboto"

FONT_CANDIDATES = [
    # 安卓系统字体
    "/system/fonts/DroidSansFallback.ttf",
    "/system/fonts/NotoSansCJK-Regular.ttc",
    "/system/fonts/NotoSerifCJK-Regular.ttc",
    # Linux / 云主机常见字体
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
]
# 脚本同目录下的 cnfont.ttf 作为最后兜底
_LOCAL_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cnfont.ttf")
if os.path.exists(_LOCAL_FONT):
    FONT_CANDIDATES.append(_LOCAL_FONT)

for _path in FONT_CANDIDATES:
    if os.path.exists(_path):
        try:
            LabelBase.register(name=FONT_NAME, fn_regular=_path)
            FONT = FONT_NAME
            break
        except Exception:
            continue

# ============================================================
# 其余 kivy 导入
# ============================================================
from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import mainthread

# ============================================================
# 配色方案（深色卡片风）
# ============================================================
COLOR_BG = (0.10, 0.12, 0.16, 1)  # 页面背景
COLOR_CARD = (0.17, 0.20, 0.26, 1)  # 卡片背景
COLOR_TEXT = (0.95, 0.96, 0.98, 1)  # 主文字
COLOR_TEXT_SUB = (0.60, 0.65, 0.72, 1)  # 次要文字
COLOR_PRIMARY = (0.18, 0.55, 0.94, 1)  # 启动按钮蓝
COLOR_PRIMARY_D = (0.13, 0.42, 0.75, 1)
COLOR_DANGER = (0.88, 0.32, 0.32, 1)  # 停止按钮红
COLOR_DANGER_D = (0.70, 0.24, 0.24, 1)
COLOR_IDLE = (0.60, 0.65, 0.72, 1)
COLOR_RUNNING = (0.25, 0.80, 0.45, 1)
COLOR_STOPPED = (0.90, 0.65, 0.20, 1)


class CNSpinnerOption(SpinnerOption):
    """下拉列表项：统一使用中文字体，避免选项中文乱码。"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.font_name = FONT
        self.color = COLOR_TEXT


class Card(BoxLayout):
    """带圆角背景的卡片容器。"""
    def __init__(self, bg=COLOR_CARD, radius=18, **kwargs):
        super().__init__(**kwargs)
        self.radius = radius
        self.bg = bg
        with self.canvas.before:
            Color(*self.bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
        self.bind(pos=self._on_change, size=self._on_change)

    def _on_change(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class MainUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = 24
        self.spacing = 18

        # ========== 任务1 状态 ==========
        self.task1_thread = None
        self.task1_stop_event = threading.Event()
        self.task1_running = False

        # ========== 任务2 状态 ==========
        self.task2_thread = None
        self.task2_stop_event = threading.Event()
        self.task2_running = False

        # ---------- 标题区 ----------
        title_box = BoxLayout(orientation="vertical", size_hint=(1, 0.12), spacing=6)
        title_box.add_widget(Label(
            text="自动化学习工具",
            font_name=FONT, font_size=30, color=COLOR_TEXT,
            size_hint=(1, 0.65), halign="left",
        ))
        title_box.add_widget(Label(
            text="选择日期后启动任务，两组任务独立运行",
            font_name=FONT, font_size=15, color=COLOR_TEXT_SUB,
            size_hint=(1, 0.35), halign="left",
        ))
        self.add_widget(title_box)

        # ---------- 日期选择卡片 ----------
        date_card = Card(size_hint=(1, 0.14), padding=18, spacing=14)
        date_card.add_widget(Label(
            text="选择日期", font_name=FONT, font_size=20, color=COLOR_TEXT,
            size_hint=(0.32, 1), halign="left",
        ))

        # 生成今天往前 30 天的日期（倒序：今天在最前）
        today = datetime.now().date()
        date_list = [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(30)]

        self.date_spinner = Spinner(
            text=date_list[0],
            values=date_list,
            option_cls=CNSpinnerOption,
            font_name=FONT,
            font_size=19,
            color=COLOR_TEXT,
            background_color=COLOR_PRIMARY_D,
            size_hint=(0.68, 1),
        )
        date_card.add_widget(self.date_spinner)
        self.add_widget(date_card)

        # ---------- 第一组按钮卡片：任务1 ----------
        btn1_card = Card(size_hint=(1, 0.14), padding=18, spacing=16)
        btn1_card.add_widget(Label(
            text="任务1", font_name=FONT, font_size=20, color=COLOR_TEXT,
            size_hint=(0.2, 1), halign="left"
        ))
        self.btn_start1 = Button(
            text="固定任务",
            font_name=FONT, font_size=21, color=COLOR_TEXT,
            background_color=COLOR_PRIMARY,
            size_hint=(0.4, 1),
        )
        self.btn_start1.bind(on_press=self.on_start_task1)

        self.btn_stop1 = Button(
            text="停止任务",
            font_name=FONT, font_size=21, color=COLOR_TEXT,
            background_color=COLOR_DANGER,
            size_hint=(0.4, 1),
            disabled=True,
        )
        self.btn_stop1.bind(on_press=self.on_stop_task1)
        btn1_card.add_widget(self.btn_start1)
        btn1_card.add_widget(self.btn_stop1)
        self.add_widget(btn1_card)

        # ---------- 第二组按钮卡片：任务2 ----------
        btn2_card = Card(size_hint=(1, 0.14), padding=18, spacing=16)
        btn2_card.add_widget(Label(
            text="任务2", font_name=FONT, font_size=20, color=COLOR_TEXT,
            size_hint=(0.2, 1), halign="left"
        ))
        self.btn_start2 = Button(
            text="随时任务",
            font_name=FONT, font_size=21, color=COLOR_TEXT,
            background_color=COLOR_PRIMARY,
            size_hint=(0.4, 1),
        )
        self.btn_start2.bind(on_press=self.on_start_task2)

        self.btn_stop2 = Button(
            text="停止任务2",
            font_name=FONT, font_size=21, color=COLOR_TEXT,
            background_color=COLOR_DANGER,
            size_hint=(0.4, 1),
            disabled=True,
        )
        self.btn_stop2.bind(on_press=self.on_stop_task2)
        btn2_card.add_widget(self.btn_start2)
        btn2_card.add_widget(self.btn_stop2)
        self.add_widget(btn2_card)

        # ---------- 双状态栏 ----------
        status_box = BoxLayout(size_hint=(1, 0.12), spacing=40)
        self.status_label1 = Label(
            text="任务1：● 空闲",
            font_name=FONT, font_size=17, color=COLOR_IDLE,
            size_hint=(0.5, 1), halign="left",
        )
        self.status_label2 = Label(
            text="任务2：● 空闲",
            font_name=FONT, font_size=17, color=COLOR_IDLE,
            size_hint=(0.5, 1), halign="left",
        )
        status_box.add_widget(self.status_label1)
        status_box.add_widget(self.status_label2)
        self.add_widget(status_box)

    # ----------------------------------------------------------
    # UI 更新（主线程装饰器）
    # ----------------------------------------------------------
    @mainthread
    def set_status1(self, text, color):
        self.status_label1.text = f"任务1：● {text}"
        self.status_label1.color = color

    @mainthread
    def set_status2(self, text, color):
        self.status_label2.text = f"任务2：● {text}"
        self.status_label2.color = color

    @mainthread
    def refresh_buttons1(self):
        self.btn_start1.disabled = self.task1_running
        self.btn_stop1.disabled = not self.task1_running
        self.btn_start1.background_color = COLOR_PRIMARY if not self.task1_running else COLOR_PRIMARY_D
        self.btn_stop1.background_color = COLOR_DANGER if self.task1_running else COLOR_DANGER_D

    @mainthread
    def refresh_buttons2(self):
        self.btn_start2.disabled = self.task2_running
        self.btn_stop2.disabled = not self.task2_running
        self.btn_start2.background_color = COLOR_PRIMARY if not self.task2_running else COLOR_PRIMARY_D
        self.btn_stop2.background_color = COLOR_DANGER if self.task2_running else COLOR_DANGER_D

    # ----------------------------------------------------------
    # 任务1逻辑（后台子线程）
    # TODO: 替换为你的 uiautomator2 微信自动化代码
    # ----------------------------------------------------------
    def task1_logic(self, choose_date):
        self.set_status1("运行中", COLOR_RUNNING)
        total_steps = 10
        for step in range(1, total_steps + 1):
            if self.task1_stop_event.is_set():
                self.set_status1("已停止", COLOR_STOPPED)
                return
            # 自动化操作写在这里
            time.sleep(1.0)
        self.set_status1("已完成", COLOR_RUNNING)

    def _task1_wrapper(self, choose_date):
        try:
            self.task1_logic(choose_date)
        except Exception:
            self.set_status1("异常", COLOR_DANGER)
        finally:
            self.task1_running = False
            self.refresh_buttons1()

    # ----------------------------------------------------------
    # 任务2逻辑（后台子线程）
    # TODO: 替换为任务2独立自动化逻辑
    # ----------------------------------------------------------
    def task2_logic(self, choose_date):
        self.set_status2("运行中", COLOR_RUNNING)
        total_steps = 10
        for step in range(1, total_steps + 1):
            if self.task2_stop_event.is_set():
                self.set_status2("已停止", COLOR_STOPPED)
                return
            # 自动化操作写在这里
            time.sleep(1.0)
        self.set_status2("已完成", COLOR_RUNNING)

    def _task2_wrapper(self, choose_date):
        try:
            self.task2_logic(choose_date)
        except Exception:
            self.set_status2("异常", COLOR_DANGER)
        finally:
            self.task2_running = False
            self.refresh_buttons2()

    # ----------------------------------------------------------
    # 按钮回调：任务1
    # ----------------------------------------------------------
    def on_start_task1(self, _instance):
        if self.task1_running:
            return
        selected = self.date_spinner.text
        self.task1_stop_event.clear()
        self.task1_running = True
        self.refresh_buttons1()
        self.set_status1("运行中", COLOR_RUNNING)
        self.task1_thread = threading.Thread(
            target=self._task1_wrapper, args=(selected,), daemon=True
        )
        self.task1_thread.start()

    def on_stop_task1(self, _instance):
        if not self.task1_running:
            return
        self.task1_stop_event.set()

    # ----------------------------------------------------------
    # 按钮回调：任务2
    # ----------------------------------------------------------
    def on_start_task2(self, _instance):
        if self.task2_running:
            return
        selected = self.date_spinner.text
        self.task2_stop_event.clear()
        self.task2_running = True
        self.refresh_buttons2()
        self.set_status2("运行中", COLOR_RUNNING)
        self.task2_thread = threading.Thread(
            target=self._task2_wrapper, args=(selected,), daemon=True
        )
        self.task2_thread.start()

    def on_stop_task2(self, _instance):
        if not self.task2_running:
            return
        self.task2_stop_event.set()


class WechatAutoApp(App):
    def build(self):
        self.title = "自动化学习工具"
        Window.clearcolor = COLOR_BG
        return MainUI()


if __name__ == "__main__":
    WechatAutoApp().run()
