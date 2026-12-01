# main.py
# 程序入口：QApplication + 主题 QSS + 登录对话框 → 主窗口
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from config_manager import ConfigManager
from ui_main import MainWindow, build_qss
from ui_dialogs import LoginDialog


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Satellite-To-Ground Link Budget")
    app.setApplicationDisplayName("Satellite-To-Ground Link Budget")

    # 全局无衬线字体（微软雅黑）
    app.setFont(QFont("Microsoft YaHei", 10))

    # 读取用户配置（主题 / AI 开关 / API Key）
    config = ConfigManager()

    # 应用主题 QSS
    app.setStyleSheet(build_qss(config.get_theme()))

    # 先弹登录对话框，成功后显示主窗口
    login = LoginDialog()
    if login.exec() != LoginDialog.Accepted:
        return 0

    window = MainWindow(config)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
