#!/usr/bin/env python3
"""
Career Compass 30+ Mobile H5 Server (Zero third-party dependencies).
- Strict per-session isolation (in-memory SESSIONS keyed by UUID, zero cross-user sharing)
- Dual-model routing (fast model for interview, strong model for final JSON report)
- 0-Token HTML rendering via ../render_report.py
"""

import cgi
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
import zipfile
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SKILL_DIR = BASE_DIR.parent
sys.path.insert(0, str(SKILL_DIR))
from render_report import render_html  # noqa: E402

SKILL_MD = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
INDEX_HTML = (BASE_DIR / "index.html").read_text(encoding="utf-8")

# Strictly isolated per-session storage: {session_id: {...}}
SESSIONS: dict[str, dict] = {}
REPORTS: dict[str, str] = {}

INTERVIEW_MODEL = os.environ.get("CC_INTERVIEW_MODEL", "deepseek/deepseek-chat")
REPORT_MODEL = os.environ.get("CC_REPORT_MODEL", "deepseek/deepseek-v4-pro")
MAX_TURNS = int(os.environ.get("CC_MAX_TURNS", "20"))
OR_BASE = "https://openrouter.ai/api/v1/chat/completions"


def load_openrouter_key() -> str:
    for var in ("OPENROUTER_API_KEY", "OPENAI_API_KEY"):
        key = os.environ.get(var, "").strip()
        if key:
            return key
    env_path = Path.home() / ".hermes" / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if "=" in line:
                k, v = line.split("=", 1)
                if k.strip() in ("OPENROUTER_API_KEY", "OPENAI_API_KEY"):
                    return v.strip().strip('"').strip("'")
    return ""


API_KEY = load_openrouter_key()


def extract_docx_text(raw_bytes: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        xml_data = zf.read("word/document.xml")
    root = ET.fromstring(xml_data)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines = []
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        if texts:
            lines.append("".join(texts))
    return "\n".join(lines)


def call_openrouter(model: str, system_text: str, history: list[dict], json_mode: bool = False) -> str:
    if not API_KEY:
        raise RuntimeError("未检测到 OPENROUTER_API_KEY，请检查 ~/.hermes/.env")

    messages = [{"role": "system", "content": system_text}]
    for m in history:
        messages.append({"role": m["role"], "content": m["content"]})

    payload: dict = {
        "model": model,
        "messages": messages,
        "temperature": 0.3 if json_mode else 0.6,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    req = urllib.request.Request(
        OR_BASE,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenRouter API 错误 ({e.code}): {err_body[:300]}")


REPORT_JSON_PROMPT = f"""
你现在进入最终报告生成阶段。请严格基于上方与当前用户的真实访谈记录（严禁编造、严禁引用任何其他用户），只输出一个合法的 JSON 对象（不要输出任何 Markdown 代码块或多余文字），结构必须严格匹配以下 schema：
{{
  "meta": {{
    "title": "30+ 个人能力资产与不归零转行导航报告",
    "user_name": "用户姓名或称呼（未知则填'受访者'）",
    "profile_tag": "一句话背景标签",
    "generated_date": "{date.today().isoformat()}",
    "scope_note": "本报告适用于有 3~15 年真实职场经历、面临瓶颈或转型决策的职场人；所有结论均锚定真实访谈证据。"
  }},
  "one_liner": "2~3句犀利克制的一句话核心诊断",
  "realise2_intro": {{
    "title": "为什么看“能力-能量四象限”？（Realise2 模型）",
    "summary": "3句话通俗科普：熟练不等于天赋，做得好但耗电的“高耗熟练工陷阱”才是30+倦怠元凶。"
  }},
  "interview_evidence": [
    {{"stage": "阶段标签", "quote": "用户原话摘录", "signal": "提炼出的底层信号"}}
  ],
  "quadrants": {{
    "top_right": {{"label": "核心护城河区", "axis": "高产 + 回血", "motto": "你的印钞机 · 全力放大", "items": ["..."]}},
    "bottom_right": {{"label": "高耗熟练工陷阱", "axis": "高产 + 耗电", "motto": "吸能黑洞 · 坚决逃离", "items": ["..."]}},
    "top_left": {{"label": "潜力探索区", "axis": "低产 + 回血", "motto": "潜力股 · 30天小步试水", "items": ["..."]}},
    "bottom_left": {{"label": "果断绕行区", "axis": "低产 + 耗电", "motto": "果断止损 · 绝不死磕", "items": ["..."]}}
  }},
  "assets": [
    {{"name": "跨行业能力名", "confidence": "强证据或合理假设", "essence": "底层本质", "evidence": "真实证据", "env": "最佳发挥 vs 失效环境"}}
  ],
  "paths": [
    {{"tag": "路径 A · ...", "title": "方向名", "reuse": "85%", "how": "具体落地打法", "risk": "现实门槛与风险"}}
  ],
  "plan_30d": [
    {{"phase": "第 1~10 天 · ...", "actions": "具体动作", "goal": "验收标准"}}
  ]
}}
"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, obj: dict, status: int = 200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_text: str, status: int = 200):
        body = html_text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            return self._send_html(INDEX_HTML)
        if self.path == "/api/health":
            return self._send_json({"ok": True, "api_key_loaded": bool(API_KEY), "sessions": len(SESSIONS)})
        if self.path.startswith("/report/"):
            sid = self.path.split("/report/", 1)[1].split("?", 1)[0]
            if sid in REPORTS:
                return self._send_html(REPORTS[sid])
            return self._send_html("<h3>报告不存在或会话已过期</h3>", 404)
        self.send_error(404)

    def do_POST(self):
        if self.path == "/api/parse-file":
            try:
                ctype, pdict = cgi.parse_header(self.headers.get("content-type", ""))
                if ctype != "multipart/form-data":
                    return self._send_json({"error": "需要 multipart/form-data"}, 400)
                form = cgi.FieldStorage(
                    fp=self.rfile,
                    headers=self.headers,
                    environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": self.headers["Content-Type"]},
                )
                item = form["file"]
                filename = (item.filename or "").lower()
                raw = item.file.read()
                if filename.endswith(".docx"):
                    text = extract_docx_text(raw)
                else:
                    text = raw.decode("utf-8", errors="replace")
                return self._send_json({"text": text[:12000]})
            except Exception as e:
                return self._send_json({"error": str(e)}, 500)

        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/api/start":
            try:
                sid = uuid.uuid4().hex
                goal = body.get("goal", "盘点个人能力资产")
                bg = body.get("background", "").strip()
                has_resume = bool(body.get("has_resume"))
                init_user_msg = (
                    f"【用户开场信息】\n核心目标：{goal}\n"
                    f"是否有简历：{'是' if has_resume else '否'}\n"
                    f"背景材料：\n{bg or '（用户未填写背景材料，请先进行简短背景扫描）'}\n\n"
                    "请严格遵循 SKILL.md 规则，先给出简短反馈/线索提炼，然后只提出第 1 个核心问题（带上进度标识）。"
                )
                history = [{"role": "user", "content": init_user_msg}]
                reply = call_openrouter(INTERVIEW_MODEL, SKILL_MD, history)
                history.append({"role": "assistant", "content": reply})
                expected_turns = 6 if has_resume else 8
                SESSIONS[sid] = {"goal": goal, "history": history, "expected_turns": expected_turns}
                return self._send_json({"session_id": sid, "reply": reply})
            except Exception as e:
                return self._send_json({"error": str(e)}, 500)

        if self.path == "/api/chat":
            try:
                sid = body.get("session_id", "")
                msg = body.get("message", "").strip()
                if sid not in SESSIONS:
                    return self._send_json({"error": "会话不存在，请点击右上角开启新会话"}, 404)
                sess = SESSIONS[sid]
                user_turns = sum(1 for m in sess["history"] if m["role"] == "user")
                if user_turns >= MAX_TURNS:
                    return self._send_json({
                        "reply": "本次访谈收集的信息已经非常充分了，正在为你生成专属导航报告…",
                        "ready_for_report": True,
                    })
                sess["history"].append({"role": "user", "content": msg})
                reply = call_openrouter(INTERVIEW_MODEL, SKILL_MD, sess["history"])
                sess["history"].append({"role": "assistant", "content": reply})
                user_turns = sum(1 for m in sess["history"] if m["role"] == "user")
                ready = user_turns >= sess.get("expected_turns", 6)
                return self._send_json({"reply": reply, "ready_for_report": ready})
            except Exception as e:
                return self._send_json({"error": str(e)}, 500)

        if self.path == "/api/report":
            try:
                sid = body.get("session_id", "")
                if sid not in SESSIONS:
                    return self._send_json({"error": "会话不存在"}, 404)
                sess = SESSIONS[sid]
                req_hist = sess["history"] + [{"role": "user", "content": REPORT_JSON_PROMPT}]
                raw_json = call_openrouter(REPORT_MODEL, SKILL_MD, req_hist, json_mode=True)
                # Strip accidental markdown fences if any
                cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json.strip())
                data = json.loads(cleaned)
                REPORTS[sid] = render_html(data)
                return self._send_json({"report_url": f"/report/{sid}"})
            except Exception as e:
                return self._send_json({"error": str(e)}, 500)

        self.send_error(404)


def main():
    port = int(os.environ.get("PORT", "8899"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Career Compass 30+ Mobile Server listening on http://0.0.0.0:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
