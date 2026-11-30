# ai_chat.py
# DeepSeek AI 对话模块：API 调用、上下文构建、错误处理
import requests

# DeepSeek 官方对话接口
API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-chat"
# 请求超时（连接, 读取）秒
TIMEOUT = (10, 90)

# AI 人设预设（系统提示词固定，一字不改）
SYSTEM_PROMPT = "你是一名资深的星地链路预算专家，精通卫星地面站指标与卫星载荷指标，能对链路预算结果给出专业、量化的分析与优化建议。"

# 链路键 -> 中文名称
_LINK_NAME = {
    "TTC": "遥控上行 (TTC 上行)",
    "Data_Uplink": "上注上行 (Data Uplink)",
    "Telemetry": "遥测下行 (Telemetry)",
    "Data_Downlink": "数传下行 (Data Downlink)",
}


def _fmt(value, unit="", precision=3):
    """安全格式化数值，缺失时返回“--”"""
    if value is None:
        return "--"
    try:
        return f"{float(value):.{precision}f}{unit}"
    except (TypeError, ValueError):
        return f"{value}{unit}"


class DeepSeekChat:
    """DeepSeek 对话客户端：负责调用接口、维护上下文、组织链路结果摘要"""

    def __init__(self, api_key=None, model=MODEL):
        self.api_key = api_key
        self.model = model
        # 多轮对话历史（不含 system 消息）
        self.history = []

    # ---------------- 上下文管理 ----------------
    def set_api_key(self, api_key):
        self.api_key = (api_key or "").strip() or None

    def clear_context(self):
        """清空多轮对话上下文"""
        self.history = []

    def add_history(self, role, content):
        """手动注入一条历史消息（用于加载历史会话）"""
        if role in ("user", "assistant") and content:
            self.history.append({"role": role, "content": content})

    # ---------------- 结果摘要 ----------------
    def build_result_context(self, results: dict) -> str:
        """把四条链路的计算结果整理成中文摘要文本，供 AI 当上下文"""
        if not results:
            return "当前暂无链路预算计算结果。"

        lines = ["【当前星地链路预算计算结果】"]
        altitude = results.get("altitude_km")
        elevation = results.get("elevation_deg")
        distance = results.get("distance_km")
        lines.append(
            f"轨道高度：{_fmt(altitude, ' km', 1)}    "
            f"地面站仰角：{_fmt(elevation, ' deg', 2)}    "
            f"星地距离：{_fmt(distance, ' km', 2)}"
        )
        freq = results.get("frequency_ghz")
        if freq:
            lines.append(
                "链路频率 (GHz)：" +
                "   ".join(f"{k}={_fmt(v, '', 4)}" for k, v in freq.items())
            )
        lines.append("")
        lines.append("各链路结果：")

        links = results.get("links", {}) or {}
        for key in ("TTC", "Data_Uplink", "Telemetry", "Data_Downlink"):
            info = links.get(key)
            if not info:
                continue
            name = _LINK_NAME.get(key, key)
            lines.append(f"· {name}")
            lines.append(
                f"    速率：{_fmt(info.get('rate_label'), '', 4)}    "
                f"状态：{info.get('status', '--')}"
            )
            if key == "Data_Downlink":
                lines.append(
                    f"    P/N0_Real：{_fmt(info.get('pn0_real'), ' dBHz')}    "
                    f"P/N0_Need：{_fmt(info.get('pn0_need'), ' dBHz')}"
                )
            else:
                lines.append(
                    f"    C/N0：{_fmt(info.get('cn0'), ' dBHz')}    "
                    f"Eb/N0：{_fmt(info.get('en0'), ' dB')}"
                )
            lines.append(f"    链路余量：{_fmt(info.get('margin'), ' dB')}")
        lines.append("")
        lines.append("请基于以上结果，分析各链路余量是否充足，并给出量化、可执行的优化建议。")
        return "\n".join(lines)

    # ---------------- 请求发送 ----------------
    def send(self, user_text, context_text=None):
        """发送一条消息，返回 {'content': str, 'usage': dict, 'error': None 或中文错误串}"""
        if not self.api_key:
            return {"content": "", "usage": {}, "error": "尚未保存 DeepSeek API Key，请先在主界面填写并保存。"}

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if context_text:
            # 首次打开对话框时，以系统消息形式带入计算结果摘要
            messages.append({"role": "system", "content": context_text})
        messages.extend(self.history)
        messages.append({"role": "user", "content": user_text})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }

        try:
            resp = requests.post(API_URL, headers=headers, json=payload, timeout=TIMEOUT)
        except requests.exceptions.Timeout:
            return {"content": "", "usage": {}, "error": "网络连接失败，请检查网络后重试"}
        except requests.exceptions.ConnectionError:
            return {"content": "", "usage": {}, "error": "网络连接失败，请检查网络后重试"}
        except requests.exceptions.RequestException as e:
            return {"content": "", "usage": {}, "error": f"网络连接失败，请检查网络后重试（{e}）"}
        except Exception as e:
            return {"content": "", "usage": {}, "error": f"请求发送失败：{e}"}

        # 状态码友好中文提示
        code = resp.status_code
        if code == 401:
            return {"content": "", "usage": {}, "error": "API Key 无效，请检查后重新保存"}
        if code == 402:
            return {"content": "", "usage": {}, "error": "API 额度已用尽，请充值或更换 Key"}
        if code == 429:
            return {"content": "", "usage": {}, "error": "请求过于频繁，请稍后重试"}
        if 500 <= code < 600:
            return {"content": "", "usage": {}, "error": "DeepSeek 服务暂时不可用，请稍后重试"}
        if code != 200:
            return {"content": "", "usage": {}, "error": f"请求失败（HTTP {code}），请稍后重试"}

        try:
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {}) or {}
        except Exception as e:
            return {"content": "", "usage": {}, "error": f"响应解析失败：{e}"}

        # 成功则写入多轮上下文
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": content})
        return {"content": content, "usage": usage, "error": None}
