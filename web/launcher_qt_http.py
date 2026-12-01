# -*- coding: utf-8 -*-
"""Satellite-To-Ground Link Budget —— QtWebEngine 外壳 + 本地 HTTP 服务

不依赖系统 Edge：渲染由 PyInstaller 内置的 Chromium（QtWebEngine）完成。
本地 HTTP 服务提供 site 静态资源，并处理 /api/save（导出 xlsx 到 exe 目录）
与 /api/ai（代理 OpenAI 兼容请求，绕开 CORS）。
"""
import base64
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow


def exe_dir():
    """exe 所在目录（导出文件写这里）。"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def res_dir():
    return getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))


# --------------------------------------------------------------------------- #
# 本地 API 服务
# --------------------------------------------------------------------------- #
class ApiHandler(SimpleHTTPRequestHandler):
    root = None
    out_dir = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=self.root, **kwargs)

    def log_message(self, *args):
        pass

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length') or 0)
            raw = self.rfile.read(length) if length else b'{}'
            data = json.loads(raw.decode('utf-8') or '{}')
        except Exception:
            self._json({'ok': False, 'error': 'bad json'})
            return

        if self.path.startswith('/api/save'):
            self._json(self.api_save(data))
        elif self.path.startswith('/api/ai'):
            self._json(self.api_ai(data))
        else:
            self.send_error(404)

    def api_save(self, data):
        try:
            name = os.path.basename(data.get('name') or 'LinkBudget.xlsx')
            out = os.path.join(self.out_dir, name)
            with open(out, 'wb') as f:
                f.write(base64.b64decode(data.get('b64') or ''))
            return {'ok': True, 'path': out}
        except Exception as e:
            return {'ok': False, 'error': '%s: %s' % (type(e).__name__, e)}

    def api_ai(self, data):
        try:
            payload = (data.get('body') or '').encode('utf-8')
            req = urllib.request.Request(
                data.get('url') or '',
                data=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + (data.get('key') or ''),
                },
                method='POST',
            )
            with urllib.request.urlopen(req, timeout=180) as r:
                return {'ok': True, 'body': r.read().decode('utf-8', 'ignore')}
        except urllib.error.HTTPError as e:
            detail = ''
            try:
                detail = e.read().decode('utf-8', 'ignore')[:400]
            except Exception:
                pass
            return {'ok': False, 'error': 'HTTP %s %s' % (e.code, detail)}
        except Exception as e:
            return {'ok': False, 'error': '%s: %s' % (type(e).__name__, e)}

    def _json(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_server(site_dir):
    ApiHandler.root = site_dir
    ApiHandler.out_dir = exe_dir()
    ApiHandler.extensions_map.update({
        '.js': 'application/javascript',
        '.mjs': 'application/javascript',
        '.mp3': 'audio/mpeg',
        '.woff2': 'font/woff2',
        '.ico': 'image/x-icon',
    })
    srv = ThreadingHTTPServer(('127.0.0.1', 0), ApiHandler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


# --------------------------------------------------------------------------- #
# 窗口
# --------------------------------------------------------------------------- #
class Shell(QMainWindow):
    def __init__(self, url):
        super().__init__()
        self.setWindowTitle('Satellite-To-Ground Link Budget')
        self.resize(1600, 1000)
        self.setMinimumSize(1180, 720)

        for cand in ('assets/app.ico', 'app.ico'):
            p = os.path.join(res_dir(), cand)
            if os.path.exists(p):
                self.setWindowIcon(QIcon(p))
                break
        self.view = QWebEngineView(self)
        s = self.view.settings()
        s.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
        s.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.ScrollAnimatorEnabled, True)
        self.setCentralWidget(self.view)
        self.view.setUrl(QUrl(url))


def set_app_user_model_id():
    """让 Windows 任务栏按独立应用分组，并使用本程序图标而不是 python 的。"""
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Hermes.LinkBudget.App')
    except Exception:
        pass


def find_icon():
    for cand in ('assets/app.ico', 'app.ico'):
        p = os.path.join(res_dir(), cand)
        if os.path.exists(p):
            return p
    return None


def main():
    set_app_user_model_id()

    base = res_dir()
    site = os.path.join(base, 'site')
    if not os.path.isdir(site):
        site = os.path.join(base, 'site-kokonut')
    if not os.path.isdir(site):
        raise SystemExit('缺少 site 目录：' + site)

    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
    app = QApplication(sys.argv)
    app.setApplicationName('Satellite-To-Ground Link Budget')
    _ico = find_icon()
    if _ico:
        app.setWindowIcon(QIcon(_ico))

    srv, port = start_server(site)
    win = Shell('http://127.0.0.1:%d/index.html' % port)
    win.show()
    code = app.exec()
    srv.shutdown()
    sys.exit(code)


if __name__ == '__main__':
    main()
