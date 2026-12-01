# config_manager.py
# 配置与 API Key 管理模块
# - 系统参数配置（config/system_params.yaml）与用户配置（user_config.json）分离
# - DeepSeek API Key 使用 cryptography 的 Fernet 加密落盘，明文绝不落盘
# - Fernet 密钥由「随机 salt + 机器绑定信息」经 PBKDF2 派生，salt 保存在用户配置文件中
import os
import sys
import json
import base64
import uuid
import platform
import hashlib

import yaml
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# 默认主题
DEFAULT_THEME = "dark"
# PBKDF2 迭代次数
PBKDF2_ITERATIONS = 200_000


def resource_path(relative_path):
    """获取资源文件的绝对路径，兼容开发环境与 PyInstaller 打包环境"""
    if getattr(sys, 'frozen', False):
        base_path = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def _user_config_dir():
    """用户配置目录：打包后放 %APPDATA%\\SatLinkBudget，开发环境放项目 config 目录"""
    if getattr(sys, 'frozen', False):
        appdata = os.getenv('APPDATA', os.path.expanduser("~"))
        folder = os.path.join(appdata, "SatLinkBudget")
    else:
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")
    return folder


class ConfigManager:
    """配置管理器：负责 YAML 系统参数和加密的用户配置（API Key / 主题 / AI 开关）"""

    def __init__(self, config_path=None):
        # 系统参数 YAML 路径
        self.config_path = config_path or resource_path(os.path.join("config", "system_params.yaml"))
        # 用户配置文件路径
        self.user_config_path = os.path.join(_user_config_dir(), "user_config.json")
        # 机器绑定信息（salt 之外的第二因子）
        self._machine_info = self._build_machine_info()
        # 加载用户配置
        self.user_config = self._load_user_config()
        # 派生 Fernet 加密器
        self._fernet = self._build_fernet()

    # ---------------- 内部工具 ----------------
    @staticmethod
    def _build_machine_info():
        """由 CPU/操作系统/MAC 等信息构造机器绑定字符串（不落盘）"""
        parts = [
            platform.system(),
            platform.machine(),
            platform.processor(),
            str(uuid.getnode()),  # MAC 地址（十六进制整数）
        ]
        return "|".join(parts).encode("utf-8")

    def _load_user_config(self):
        """加载用户配置文件；不存在（或损坏）时创建带随机 salt 的初始配置"""
        data = None
        if os.path.exists(self.user_config_path):
            try:
                with open(self.user_config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception as e:
                print(f"⚠️ 用户配置文件读取失败，将重建: {e}")
                data = None

        if not isinstance(data, dict):
            data = {}

        # 保证 salt 存在（随机 salt，落盘保存在用户配置中）
        if not data.get("salt"):
            data["salt"] = base64.urlsafe_b64encode(os.urandom(16)).decode("ascii")
            self.user_config = data
            self._save_user_config()
        data.setdefault("theme", DEFAULT_THEME)
        data.setdefault("ai_enabled", False)
        data.setdefault("api_key_enc", "")
        return data

    def _save_user_config(self):
        """持久化用户配置到 JSON 文件"""
        folder = os.path.dirname(self.user_config_path)
        os.makedirs(folder, exist_ok=True)
        with open(self.user_config_path, "w", encoding="utf-8") as f:
            json.dump(self.user_config, f, ensure_ascii=False, indent=2)

    def _build_fernet(self):
        """由 salt + 机器绑定信息经 PBKDF2 派生 Fernet 密钥"""
        salt = base64.urlsafe_b64decode(self.user_config["salt"].encode("ascii"))
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=PBKDF2_ITERATIONS,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self._machine_info))
        return Fernet(key)

    # ---------------- YAML 系统参数 ----------------
    def load_yaml(self):
        """读取 system_params.yaml，返回字典；失败时返回空字典并打印告警"""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                loaded = yaml.safe_load(f)
            return loaded if isinstance(loaded, dict) else {}
        except Exception as e:
            print(f"⚠️ YAML加载失败，使用默认配置: {e}")
            return {}

    def save_yaml(self, data):
        """将字典写入 system_params.yaml（保留中文，不排序键）"""
        try:
            folder = os.path.dirname(self.config_path)
            os.makedirs(folder, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False, default_flow_style=False)
            return True
        except Exception as e:
            print(f"⚠️ YAML保存失败: {e}")
            return False

    # ---------------- API Key（加密存储） ----------------
    def get_api_key(self):
        """解密读取 API Key；无 Key 或解密失败时返回 None（明文绝不落盘）"""
        token = self.user_config.get("api_key_enc") or ""
        if not token:
            return None
        try:
            plain = self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
            return plain or None
        except InvalidToken:
            print("⚠️ API Key 解密失败（可能更换了机器），请重新保存 API Key")
            # 密钥已不可用，清除密文，避免反复失败
            self.user_config["api_key_enc"] = ""
            self._save_user_config()
            return None
        except Exception as e:
            print(f"⚠️ API Key 读取异常: {e}")
            return None

    def set_api_key(self, api_key):
        """加密保存 API Key 到用户配置；空值等同于清除"""
        api_key = (api_key or "").strip()
        if not api_key:
            self.clear_api_key()
            return True
        try:
            token = self._fernet.encrypt(api_key.encode("utf-8")).decode("ascii")
            self.user_config["api_key_enc"] = token
            self._save_user_config()
            return True
        except Exception as e:
            print(f"⚠️ API Key 保存失败: {e}")
            return False

    def clear_api_key(self):
        """清除本地保存的 API Key"""
        self.user_config["api_key_enc"] = ""
        self._save_user_config()
        return True

    def has_api_key(self):
        """是否存在有效的 API Key"""
        return bool(self.get_api_key())

    # ---------------- 主题 ----------------
    def get_theme(self):
        """返回主题名：dark / light"""
        theme = self.user_config.get("theme", DEFAULT_THEME)
        return theme if theme in ("dark", "light") else DEFAULT_THEME

    def set_theme(self, theme):
        """设置主题并持久化"""
        if theme not in ("dark", "light"):
            theme = DEFAULT_THEME
        self.user_config["theme"] = theme
        self._save_user_config()

    # ---------------- AI 开关 ----------------
    def get_ai_enabled(self):
        """返回是否启用 AI 分析"""
        return bool(self.user_config.get("ai_enabled", False))

    def set_ai_enabled(self, enabled):
        """设置 AI 分析开关并持久化"""
        self.user_config["ai_enabled"] = bool(enabled)
        self._save_user_config()
