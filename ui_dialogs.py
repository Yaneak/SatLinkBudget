# ui_dialogs.py
# 对话框模块：登录对话框、DeepSeek AI 对话对话框（聊天气泡 + Markdown 渲染 + 后台线程请求）
import html as _html
from datetime import datetime

import markdown2
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QMessageBox, QTextBrowser, QTextEdit, QScrollArea, QFrame, QWidget,
    QListWidget, QListWidgetItem, QSizePolicy,
)

from ai_chat import MODEL, DeepSeekChat

# 气泡最大宽度
BUBBLE_MAX_WIDTH = 560


# ==================== 后台请求线程 ====================
class _ChatWorker(QThread):
    """在后台线程中调用 DeepSeek 接口，避免界面卡死"""
    finished_result = Signal(dict)

    def __init__(self, chat: DeepSeekChat, text: str, context_text=None, parent=None):
        super().__init__(parent)
        self._chat = chat
        self._text = text
        self._context = context_text

    def run(self):
        try:
            result = self._chat.send(self._text, context_text=self._context)
        except Exception as e:  # 兜底，绝不把异常抛到 UI 线程外
            result = {"content": "", "usage": {}, "error": f"请求异常：{e}"}
        self.finished_result.emit(result)


# ==================== 登录对话框 ====================
class LoginDialog(QDialog):
    """用户登录对话框：admin / 123456，回车提交，失败提示作者邮箱"""
    AUTHOR_EMAIL = "yxj2001213@163.com"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.authenticated = False
        self.setWindowTitle("🔐 用户登录")
        self.setFixedSize(420, 300)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 24, 36, 24)
        layout.setSpacing(10)

        title = QLabel("🔐 用户登录")
        title.setObjectName("dialogTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        layout.addWidget(QLabel("用户名"))
        self.username_entry = QLineEdit()
        self.username_entry.setObjectName("loginInput")
        self.username_entry.setPlaceholderText("请输入用户名")
        self.username_entry.setMinimumHeight(38)
        layout.addWidget(self.username_entry)

        layout.addWidget(QLabel("密码"))
        self.password_entry = QLineEdit()
        self.password_entry.setObjectName("loginInput")
        self.password_entry.setPlaceholderText("请输入密码")
        self.password_entry.setEchoMode(QLineEdit.Password)
        self.password_entry.setMinimumHeight(38)
        layout.addWidget(self.password_entry)

        btn_row = QHBoxLayout()
        self.login_btn = QPushButton("登录")
        self.login_btn.setObjectName("primaryButton")
        self.login_btn.setMinimumHeight(40)
        self.login_btn.clicked.connect(self.check_login)
        self.exit_btn = QPushButton("退出")
        self.exit_btn.setObjectName("ghostButton")
        self.exit_btn.setMinimumHeight(40)
        self.exit_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.login_btn)
        btn_row.addWidget(self.exit_btn)
        layout.addLayout(btn_row)

        layout.addStretch(1)

        self.username_entry.returnPressed.connect(self.password_entry.setFocus)
        self.password_entry.returnPressed.connect(self.check_login)
        self.username_entry.setFocus()

    def check_login(self):
        username = self.username_entry.text()
        password = self.password_entry.text()
        if username == "admin" and password == "123456":
            self.authenticated = True
            self.accept()
        else:
            QMessageBox.critical(
                self,
                "登录失败",
                "用户名或密码错误，请联系作者获得正确的用户名和密码。\n"
                f"作者邮箱：{self.AUTHOR_EMAIL}。",
            )
            self.password_entry.clear()


# ==================== AI 对话对话框 ====================
class AIChatDialog(QDialog):
    """DeepSeek AI 对话窗口：置顶显示、气泡布局、Markdown 渲染、历史管理"""

    def __init__(self, config_manager, chat: DeepSeekChat, results_context: str,
                 history_manager, parent=None):
        super().__init__(parent)
        # 聊天窗口必须置顶
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setWindowTitle("🤖 DeepSeek AI 链路分析助手")
        self.resize(820, 720)

        self.config = config_manager
        self.chat = chat
        self.history = history_manager
        self.results_context = results_context or ""
        self._first_message = True
        self._worker = None
        self._session_id = None
        self.total_tokens = 0
        # 本轮对话消息（role, content），关闭时整体落库
        self._session_messages = []

        self._build_ui()
        # 首次打开自动带入当前链路结果摘要作为上下文
        if self.results_context:
            self._append_info("已自动带入当前链路预算结果作为对话上下文，可直接提问或点击“发送当前结果”。")

    # ---------------- 界面 ----------------
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # 顶部状态条：模型名 + tokens + 主题
        top = QHBoxLayout()
        self.model_label = QLabel(f"模型：{MODEL}")
        self.model_label.setObjectName("metaLabel")
        self.token_label = QLabel("累计 tokens：0")
        self.token_label.setObjectName("metaLabel")
        top.addWidget(self.model_label)
        top.addWidget(self.token_label)
        top.addStretch(1)
        layout.addLayout(top)

        # 消息滚动区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setObjectName("chatScroll")
        self.msg_container = QWidget()
        self.msg_container.setObjectName("chatContainer")
        self.msg_layout = QVBoxLayout(self.msg_container)
        self.msg_layout.setContentsMargins(6, 6, 6, 6)
        self.msg_layout.setSpacing(10)
        self.msg_layout.addStretch(1)
        self.scroll.setWidget(self.msg_container)
        layout.addWidget(self.scroll, 1)

        # 输入区
        self.input_edit = QTextEdit()
        self.input_edit.setObjectName("chatInput")
        self.input_edit.setPlaceholderText("输入你的问题…（Ctrl+Enter 发送）")
        self.input_edit.setFixedHeight(90)
        layout.addWidget(self.input_edit)

        btn_row = QHBoxLayout()
        self.send_btn = QPushButton("发送")
        self.send_btn.setObjectName("primaryButton")
        self.send_btn.clicked.connect(self._on_send_clicked)

        self.send_result_btn = QPushButton("发送当前结果")
        self.send_result_btn.setObjectName("accentButton")
        self.send_result_btn.clicked.connect(self._on_send_result)

        self.clear_ctx_btn = QPushButton("清空上下文")
        self.clear_ctx_btn.setObjectName("ghostButton")
        self.clear_ctx_btn.clicked.connect(self._on_clear_context)

        self.load_hist_btn = QPushButton("加载历史")
        self.load_hist_btn.setObjectName("ghostButton")
        self.load_hist_btn.clicked.connect(self._on_load_history)

        for b in (self.send_btn, self.send_result_btn, self.clear_ctx_btn, self.load_hist_btn):
            b.setMinimumHeight(38)
            btn_row.addWidget(b)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        # Ctrl+Enter 发送
        self.input_edit.installEventFilter(self)

    def eventFilter(self, obj, event):
        from PySide6.QtCore import QEvent
        if obj is self.input_edit and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter) and (event.modifiers() & Qt.ControlModifier):
                self._on_send_clicked()
                return True
        return super().eventFilter(obj, event)

    # ---------------- 气泡 --------------------
    def _add_bubble(self, role, content):
        """添加一个聊天气泡：用户右对齐、AI 左对齐，不同底色"""
        is_user = (role == "user")
        bubble = QFrame()
        bubble.setObjectName("userBubble" if is_user else "aiBubble")
        bubble.setMaximumWidth(BUBBLE_MAX_WIDTH)
        b_layout = QVBoxLayout(bubble)
        b_layout.setContentsMargins(2, 2, 2, 2)

        browser = QTextBrowser()
        browser.setObjectName("userBubbleText" if is_user else "aiBubbleText")
        browser.setFrameShape(QFrame.NoFrame)
        browser.setOpenExternalLinks(True)
        browser.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        browser.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        browser.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

        if is_user:
            safe = _html.escape(content).replace("\n", "<br>")
            body = f"<div style='font-family:\"Microsoft YaHei\";font-size:13px;'>{safe}</div>"
        else:
            try:
                md = markdown2.markdown(
                    content, extras=["fenced-code-blocks", "tables", "break-on-newline", "cuddled-lists"]
                )
            except Exception:
                md = _html.escape(content).replace("\n", "<br>")
            body = f"<div style='font-family:\"Microsoft YaHei\";font-size:13px;'>{md}</div>"
        browser.setHtml(body)

        # 依据文档高度自适应气泡高度
        browser.document().setTextWidth(BUBBLE_MAX_WIDTH - 40)
        h = int(browser.document().size().height()) + 14
        browser.setFixedHeight(max(36, h))
        b_layout.addWidget(browser)

        row = QHBoxLayout()
        row.setContentsMargins(2, 0, 2, 0)
        if is_user:
            row.addStretch(1)
            row.addWidget(bubble)
        else:
            row.addWidget(bubble)
            row.addStretch(1)
        # 插入到末尾 stretch 之前
        self.msg_layout.insertLayout(self.msg_layout.count() - 1, row)
        self._scroll_to_bottom()
        return bubble

    def _append_info(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("infoLabel")
        lbl.setWordWrap(True)
        lbl.setAlignment(Qt.AlignCenter)
        self.msg_layout.insertWidget(self.msg_layout.count() - 1, lbl)
        self._scroll_to_bottom()

    def _scroll_to_bottom(self):
        from PySide6.QtCore import QTimer
        QTimer.singleShot(30, lambda: self.scroll.verticalScrollBar().setValue(
            self.scroll.verticalScrollBar().maximum()))

    # ---------------- 收发 ----------------
    def _on_send_clicked(self):
        text = self.input_edit.toPlainText().strip()
        if not text:
            return
        if self._worker is not None and self._worker.isRunning():
            return
        self.input_edit.clear()
        self._dispatch(text, force_context=False)

    def _on_send_result(self):
        if self._worker is not None and self._worker.isRunning():
            return
        if not self.results_context:
            self._append_info("当前暂无链路预算结果，请先在主界面执行一次计算。")
            return
        self._append_info("（已附带当前链路预算结果作为上下文）")
        self._dispatch("请针对以上当前链路预算结果进行分析，指出各链路余量是否充足，并给出量化、可执行的优化建议。",
                       force_context=True)

    def _dispatch(self, text, force_context=False):
        # 展示用户气泡 + 落库
        self._add_bubble("user", text)
        self._session_messages.append(("user", text))
        self._save_msg("user", text)

        thinking = self._add_bubble("assistant", "… 正在思考，请稍候 …")
        self.send_btn.setEnabled(False)
        self.send_result_btn.setEnabled(False)

        context = self.results_context if (self._first_message or force_context) else None
        self._first_message = False

        self._worker = _ChatWorker(self.chat, text, context_text=context, parent=self)
        self._worker.finished_result.connect(lambda res, b=thinking: self._on_reply(res, b))
        self._worker.start()

    def _on_reply(self, result: dict, thinking_bubble):
        # 移除“思考中”气泡
        try:
            thinking_bubble.setParent(None)
            thinking_bubble.deleteLater()
        except Exception:
            pass
        self.send_btn.setEnabled(True)
        self.send_result_btn.setEnabled(True)

        err = result.get("error")
        if err:
            # 402/429/401 等错误以友好中文提示直接显示在气泡里
            self._add_bubble("assistant", f"⚠️ {err}")
            self._session_messages.append(("assistant", f"⚠️ {err}"))
            self._save_msg("assistant", f"⚠️ {err}")
            return

        content = result.get("content", "") or "(空回复)"
        self._add_bubble("assistant", content)
        self._session_messages.append(("assistant", content))
        self._save_msg("assistant", content)

        usage = result.get("usage", {}) or {}
        total = usage.get("total_tokens")
        if total:
            self.total_tokens += int(total)
            self.token_label.setText(
                f"累计 tokens：{self.total_tokens}（本次 {total}，prompt {usage.get('prompt_tokens', '-')} / "
                f"completion {usage.get('completion_tokens', '-')}）"
            )

    def _save_msg(self, role, content):
        try:
            self._session_id = self.history.save_message(role, content, session_id=self._session_id)
        except Exception as e:
            print(f"⚠️ 聊天历史保存失败: {e}")

    # ---------------- 上下文 / 历史 ----------------
    def _on_clear_context(self):
        self.chat.clear_context()
        self._first_message = True
        self._append_info("已清空 AI 上下文（下次发送将重新带入当前链路结果）。")

    def _on_load_history(self):
        sessions = self.history.list_sessions()
        if not sessions:
            self._append_info("暂无历史会话。")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("历史会话")
        dlg.resize(520, 420)
        v = QVBoxLayout(dlg)
        v.addWidget(QLabel("选择要浏览的历史会话（双击加载）："))
        lst = QListWidget()
        for sid, cnt, last_ts, preview in sessions:
            item = QListWidgetItem(f"[{last_ts}] {cnt} 条  |  {preview}")
            item.setData(Qt.UserRole, sid)
            lst.addItem(item)
        v.addWidget(lst)

        btn_row = QHBoxLayout()
        load_btn = QPushButton("加载选中会话")
        load_btn.setObjectName("primaryButton")
        del_btn = QPushButton("删除选中会话")
        del_btn.setObjectName("ghostButton")
        close_btn = QPushButton("关闭")
        close_btn.setObjectName("ghostButton")
        btn_row.addWidget(load_btn)
        btn_row.addWidget(del_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(close_btn)
        v.addLayout(btn_row)

        def load_selected():
            it = lst.currentItem()
            if not it:
                return
            self._render_session(it.data(Qt.UserRole))
            dlg.accept()

        def del_selected():
            it = lst.currentItem()
            if not it:
                return
            sid = it.data(Qt.UserRole)
            if QMessageBox.question(dlg, "确认删除", "确定删除该会话吗？") == QMessageBox.Yes:
                self.history.delete_session(sid)
                lst.takeItem(lst.row(it))

        load_btn.clicked.connect(load_selected)
        lst.itemDoubleClicked.connect(lambda _: load_selected())
        del_btn.clicked.connect(del_selected)
        close_btn.clicked.connect(dlg.reject)
        dlg.exec()

    def _render_session(self, session_id):
        rows = self.history.load_session(session_id)
        if not rows:
            return
        self._append_info(f"—— 加载历史会话 {session_id}（{len(rows)} 条）——")
        for _id, _sid, ts, role, content in rows:
            self._add_bubble("user" if role == "user" else "assistant", content)

    def closeEvent(self, event):
        """关闭时自动保存完整对话历史"""
        try:
            pending = list(self._session_messages)
            # 逐条落库（增量保存已写入，这里做一次兜底确保完整）
            if pending and self._session_id is None:
                for role, content in pending:
                    self._save_msg(role, content)
        except Exception as e:
            print(f"⚠️ 关闭时保存聊天历史失败: {e}")
        super().closeEvent(event)
