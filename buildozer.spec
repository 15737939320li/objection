[app]

# 应用名称（手机桌面显示）
title = 自动化学习工具
# 包名，全部小写，无空格
package.name = autolearntool
# 域名反向，随便写，格式正确即可
package.domain = org.autolearn

source.dir = .
source.include_exts = py,png,jpg,jpeg,svg,ttf,txt
source.exclude_dirs = .git,.github,__pycache__,*.buildozer,bin,venv,.venv
source.exclude_patterns = *.pyc,*.log,*.keystore

# 依赖：只写kivy，不要写uiautomator2（安卓apk环境无法使用uiautomator2）
requirements = python3,kivy==2.3.0

# python‑for‑android版本锁定，防止github actions随机更新炸包
p4a.version = 2024.12.04

# 安卓SDK版本配置
android.api = 34
android.minapi = 24
android.ndk = 25b

# 编译目标CPU架构，现在手机都是arm64‑v8a；删掉armeabi‑v7a可以缩小apk
android.archs = arm64‑v8a

# 屏幕方向：portrait竖屏，all横竖都支持
android.orientation = portrait
android.allow_backup = False

# 权限，这里只保留基础；如果你后续需要存储等权限再开启
android.permissions = INTERNET

# 全屏设置，0=不强制全屏
android.fullscreen = 0

# 关闭android app的白屏闪屏（kivy）
android.presplash_color = #1a202a

# 图标（没有就注释掉，buildozer会生成默认图标）
# icon.filename = icon.png

# 不要尝试加载本地cnfont.ttf打包进apk，main.py内部会优先读取系统字体
# 不要写 android.add_assets = cnfont.ttf

[buildozer]
# 日志等级，github看日志用
log_level = 2
warn_on_root = 0
