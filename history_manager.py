# history_manager.py
# AI 对话历史管理模块（SQLite 存储）
# 数据库文件：开发环境 database/chat_history.db；打包后优先 exe 同级，不可写回落 %APPDATA%
import sqlite3
import os
import sys
from datetime import datetime


def get_chat_db_path():
    """获取聊天历史数据库路径，兼容开发环境与 PyInstaller 打包环境"""
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
        db_path = os.path.join(base_dir, "chat_history.db")
        try:
            test_file = os.path.join(base_dir, "test_write.tmp")
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            return db_path
        except Exception:
            appdata = os.getenv('APPDATA', os.path.expanduser("~"))
            app_folder = os.path.join(appdata, "SatLinkBudget")
            os.makedirs(app_folder, exist_ok=True)
            return os.path.join(app_folder, "chat_history.db")
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base_dir, "database", "chat_history.db")


class ChatHistoryManager:
    """聊天历史管理器：保存、查询、删除 AI 对话记录"""

    def __init__(self, db_path=None):
        self.db_path = db_path or get_chat_db_path()
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.current_session_id = None
        self._init_db()

    # ---------------- 内部 ----------------
    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp TEXT NOT NULL,
                role TEXT,
                content TEXT
            )
        """)
        conn.commit()
        conn.close()

    @staticmethod
    def _new_session_id():
        return datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    # ---------------- 写入 ----------------
    def save_message(self, role, content, session_id=None):
        """保存一条消息；session_id 为空时自动归入当前（或新建）会话，返回 session_id"""
        if not session_id:
            session_id = self.current_session_id or self._new_session_id()
        self.current_session_id = session_id
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_history (session_id, timestamp, role, content) VALUES (?, ?, ?, ?)",
            (session_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), role, content)
        )
        conn.commit()
        conn.close()
        return session_id

    # ---------------- 查询 ----------------
    def load_recent(self, limit=100):
        """读取最近 limit 条消息（按时间正序返回）"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, session_id, timestamp, role, content FROM chat_history "
            "ORDER BY id DESC LIMIT ?", (limit,)
        )
        rows = cursor.fetchall()
        conn.close()
        return list(reversed(rows))

    def list_sessions(self):
        """列出所有会话：[(session_id, 消息数, 最近时间, 首条用户消息摘要), ...]"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT session_id, COUNT(*) AS cnt, MAX(timestamp) AS last_ts
            FROM chat_history
            GROUP BY session_id
            ORDER BY last_ts DESC
        """)
        sessions = cursor.fetchall()

        result = []
        for sid, cnt, last_ts in sessions:
            cursor.execute(
                "SELECT content FROM chat_history WHERE session_id = ? AND role = 'user' "
                "ORDER BY id ASC LIMIT 1", (sid,)
            )
            row = cursor.fetchone()
            preview = (row[0][:30] + "…") if row and len(row[0]) > 30 else (row[0] if row else "(无用户消息)")
            result.append((sid, cnt, last_ts, preview))
        conn.close()
        return result

    def load_session(self, session_id):
        """读取指定会话的全部消息（按时间正序）"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, session_id, timestamp, role, content FROM chat_history "
            "WHERE session_id = ? ORDER BY id ASC", (session_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return rows

    def search(self, keyword):
        """按关键字模糊搜索消息内容"""
        if not keyword:
            return []
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, session_id, timestamp, role, content FROM chat_history "
            "WHERE content LIKE ? ORDER BY id DESC", (f"%{keyword}%",)
        )
        rows = cursor.fetchall()
        conn.close()
        return rows

    # ---------------- 删除 ----------------
    def delete_session(self, session_id):
        """删除指定会话"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_history WHERE session_id = ?", (session_id,))
        conn.commit()
        conn.close()
        if self.current_session_id == session_id:
            self.current_session_id = None

    def clear_all(self):
        """清空全部聊天历史"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM chat_history")
        conn.commit()
        conn.close()
        self.current_session_id = None
