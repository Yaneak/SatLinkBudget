# database/db_manager.py
# 链路预算历史记录 SQLite 操作模块（表结构与函数名与原版保持一致）
import sqlite3
import os
import sys
from datetime import datetime


def get_db_path():
    """获取数据库存储路径，自动适配开发环境和打包环境"""
    if getattr(sys, 'frozen', False):
        # 打包成 exe 后，优先放在 exe 同级目录
        base_dir = os.path.dirname(sys.executable)
        db_path = os.path.join(base_dir, "history.db")

        # 如果 exe 所在目录不可写（例如在 Program Files 中），则回退到用户 AppData
        try:
            # 尝试创建测试文件检测是否可写
            test_file = os.path.join(base_dir, "test_write.tmp")
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            return db_path
        except Exception:
            # 回退到 %APPDATA% 目录
            appdata = os.getenv('APPDATA', os.path.expanduser("~"))
            app_folder = os.path.join(appdata, "SatelliteLinkBudget")
            os.makedirs(app_folder, exist_ok=True)
            return os.path.join(app_folder, "history.db")
    else:
        # 开发环境（直接运行 .py），数据库放在项目 database 目录下
        base_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base_dir, "history.db")


DB_PATH = get_db_path()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS calc_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            link_type TEXT,
            altitude REAL,
            elevation REAL,
            frequency REAL,
            eirp REAL,
            gt REAL,
            rate INTEGER,
            decoding_loss REAL,
            distance REAL,
            fspl REAL,
            cn0 REAL,
            en0 REAL,
            margin REAL,
            status TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_record(data):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO calc_history (
            timestamp, link_type, altitude, elevation, frequency, eirp, gt, rate, decoding_loss,
            distance, fspl, cn0, en0, margin, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        data.get('link_type'),
        data.get('altitude'), data.get('elevation'), data.get('frequency'),
        data.get('eirp'), data.get('gt'), data.get('rate'), data.get('decoding_loss'),
        data.get('distance'), data.get('fspl'), data.get('cn0'), data.get('en0'),
        data.get('margin'), data.get('status')
    ))
    conn.commit()
    conn.close()


def fetch_recent(limit=50):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, timestamp, link_type, altitude, elevation, frequency, eirp, gt, rate,
               margin, status, fspl, cn0, en0
        FROM calc_history
        ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def delete_all_records():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM calc_history")
    conn.commit()
    conn.close()


# 程序启动时自动建表
init_db()
