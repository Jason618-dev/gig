#!/usr/bin/env python3
"""
Zero-token HTML report renderer for Career Compass 30+.
Reads a structured JSON report and renders a single-mode (Visual Card / image-friendly) HTML file.
"""

import html
import json
import sys
from pathlib import Path


def esc(text: str) -> str:
    return html.escape(str(text or ""))


def render_html(data: dict) -> str:
    meta = data["meta"]
    q = data["quadrants"]

    def render_q_items(items):
        return "".join(f"<li>{esc(i)}</li>" for i in items)

    evidence_html = "".join(
        f"""
        <div class="ev-card">
          <span class="ev-stage">{esc(e['stage'])}</span>
          <p class="ev-quote">{esc(e['quote'])}</p>
          <div class="ev-signal">→ 提取信号：{esc(e['signal'])}</div>
        </div>
        """
        for e in data.get("interview_evidence", [])
    )

    assets_html = "".join(
        f"""
        <div class="asset-card">
          <div class="asset-head">
            <h3>{idx}. {esc(a['name'])}</h3>
            <span class="badge {'badge-strong' if a['confidence']=='强证据' else 'badge-mid'}">{esc(a['confidence'])}</span>
          </div>
          <p><strong>底层本质：</strong>{esc(a['essence'])}</p>
          <p><strong>真实证据：</strong>{esc(a['evidence'])}</p>
          <p class="env-tip"><strong>最佳发挥 vs 失效环境：</strong>{esc(a['env'])}</p>
        </div>
        """
        for idx, a in enumerate(data.get("assets", []), 1)
    )

    paths_html = "".join(
        f"""
        <div class="path-card">
          <div class="path-top">
            <span class="path-tag">{esc(p['tag'])}</span>
            <span class="reuse-pill">能力复用率 {esc(p['reuse'])}</span>
          </div>
          <h3>{esc(p['title'])}</h3>
          <p><strong>落地打法：</strong>{esc(p['how'])}</p>
          <p class="risk-note"><strong>现实门槛：</strong>{esc(p['risk'])}</p>
        </div>
        """
        for p in data.get("paths", [])
    )

    plan_html = "".join(
        f"""
        <div class="step-card">
          <div class="step-phase">{esc(s['phase'])}</div>
          <p><strong>核心动作：</strong>{esc(s['actions'])}</p>
          <div class="step-goal">✓ 验收标准：{esc(s['goal'])}</div>
        </div>
        """
        for s in data.get("plan_30d", [])
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(meta['title'])} - {esc(meta['user_name'])}</title>
<style>
  :root {{
    --bg: #f6f7fb;
    --card: #ffffff;
    --ink: #111827;
    --muted: #6b7280;
    --line: #e5e7eb;
    --primary: #2563eb;
    --accent: #0f172a;
    --green-bg: #ecfdf5; --green-bd: #10b981; --green-tx: #065f46;
    --red-bg: #fef2f2; --red-bd: #ef4444; --red-tx: #991b1b;
    --amber-bg: #fffbeb; --amber-bd: #f59e0b; --amber-tx: #92400e;
    --slate-bg: #f8fafc; --slate-bd: #94a3b8; --slate-tx: #334155;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.65;
  }}
  .wrap {{
    max-width: 920px;
    margin: 0 auto;
    padding: 28px 18px 64px;
  }}
  .topbar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 18px;
    flex-wrap: wrap;
  }}
  .brand {{
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--primary);
    text-transform: uppercase;
  }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #fff;
    border-radius: 20px;
    padding: 30px 28px;
    margin-bottom: 22px;
    box-shadow: 0 12px 30px rgba(15, 23, 42, 0.16);
  }}
  .hero h1 {{
    margin: 0 0 8px;
    font-size: 24px;
    line-height: 1.3;
  }}
  .hero-meta {{
    font-size: 13px;
    color: #cbd5e1;
    margin-bottom: 20px;
  }}
  .one-liner-box {{
    background: rgba(255,255,255,0.1);
    border-left: 4px solid #38bdf8;
    border-radius: 10px;
    padding: 16px 18px;
    font-size: 16px;
    font-weight: 500;
    color: #f8fafc;
  }}
  .one-liner-label {{
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #7dd3fc;
    margin-bottom: 6px;
    font-weight: 700;
  }}
  .scope-note {{
    margin-top: 14px;
    font-size: 12px;
    color: #94a3b8;
  }}
  .section {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 20px;
  }}
  .section h2 {{
    margin: 0 0 14px;
    font-size: 18px;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .theory-box {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 12px;
    padding: 14px 16px;
    font-size: 14px;
    color: #1e3a8a;
    margin-bottom: 18px;
  }}
  /* Quadrant visual grid */
  .quad-wrapper {{
    position: relative;
    padding: 26px 16px 26px 34px;
    background: #fafafa;
    border-radius: 14px;
    border: 1px solid var(--line);
  }}
  .axis-y-top, .axis-y-bottom, .axis-x-left, .axis-x-right {{
    position: absolute;
    font-size: 11px;
    font-weight: 700;
    color: var(--muted);
  }}
  .axis-y-top {{ top: 6px; left: 50%; transform: translateX(-50%); color: var(--green-tx); }}
  .axis-y-bottom {{ bottom: 6px; left: 50%; transform: translateX(-50%); color: var(--red-tx); }}
  .axis-x-left {{ left: 6px; top: 50%; transform: translateY(-50%) rotate(-90deg); }}
  .axis-x-right {{ right: -10px; top: 50%; transform: translateY(-50%) rotate(90deg); }}
  .quad-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }}
  @media (max-width: 680px) {{
    .quad-grid {{ grid-template-columns: 1fr; }}
    .axis-x-left, .axis-x-right {{ display: none; }}
    .quad-wrapper {{ padding: 24px 12px; }}
  }}
  .q-box {{
    border-radius: 12px;
    padding: 16px;
    border: 1.5px solid;
  }}
  .q-tr {{ background: var(--green-bg); border-color: var(--green-bd); }}
  .q-br {{ background: var(--red-bg); border-color: var(--red-bd); }}
  .q-tl {{ background: var(--amber-bg); border-color: var(--amber-bd); }}
  .q-bl {{ background: var(--slate-bg); border-color: var(--slate-bd); }}
  .q-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
  }}
  .q-title {{ font-weight: 800; font-size: 15px; }}
  .q-axis {{ font-size: 11px; font-weight: 700; opacity: 0.8; }}
  .q-motto {{
    display: inline-block;
    font-size: 12px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    margin-bottom: 10px;
    background: rgba(255,255,255,0.75);
  }}
  .q-box ul {{ margin: 0; padding-left: 18px; font-size: 14px; }}
  .q-box li {{ margin-bottom: 4px; }}
  /* Evidence */
  .ev-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }}
  @media (max-width: 680px) {{ .ev-grid {{ grid-template-columns: 1fr; }} }}
  .ev-card {{
    background: #f8fafc;
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 14px;
  }}
  .ev-stage {{
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    background: #e0e7ff;
    color: #3730a3;
    padding: 2px 8px;
    border-radius: 999px;
    margin-bottom: 6px;
  }}
  .ev-quote {{ margin: 0 0 8px; font-size: 13px; color: #374151; }}
  .ev-signal {{ font-size: 12px; font-weight: 700; color: var(--primary); }}
  /* Assets & Paths */
  .asset-card, .path-card, .step-card {{
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 12px;
    background: #fff;
  }}
  .asset-head, .path-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
    margin-bottom: 8px;
  }}
  .asset-card h3, .path-card h3 {{ margin: 0; font-size: 16px; }}
  .badge {{
    font-size: 12px;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 999px;
  }}
  .badge-strong {{ background: #dcfce7; color: #166534; }}
  .badge-mid {{ background: #fef3c7; color: #92400e; }}
  .env-tip, .risk-note {{ font-size: 13px; color: var(--muted); margin-bottom: 0; }}
  .path-tag {{
    font-size: 12px;
    font-weight: 700;
    color: var(--primary);
  }}
  .reuse-pill {{
    font-size: 12px;
    font-weight: 700;
    background: #eff6ff;
    color: #1d4ed8;
    padding: 2px 10px;
    border-radius: 999px;
  }}
  .step-phase {{
    font-weight: 800;
    color: var(--primary);
    margin-bottom: 6px;
  }}
  .step-goal {{
    margin-top: 8px;
    font-size: 13px;
    font-weight: 700;
    color: var(--green-tx);
    background: var(--green-bg);
    padding: 6px 10px;
    border-radius: 8px;
  }}
  /* Download button */
  .dl-btn {{
    position: fixed;
    top: 14px;
    right: 14px;
    z-index: 9999;
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    color: #fff;
    border: none;
    border-radius: 24px;
    padding: 10px 18px;
    font-size: 14px;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 4px 16px rgba(37,99,235,0.35);
    display: flex;
    align-items: center;
    gap: 6px;
    -webkit-tap-highlight-color: transparent;
  }}
  .dl-btn:active {{ transform: scale(0.95); opacity: 0.9; }}
  .dl-spinner {{
    display: none;
    width: 16px;
    height: 16px;
    border: 2px solid rgba(255,255,255,0.3);
    border-top-color: #fff;
    border-radius: 50%;
    animation: spin 0.6s linear infinite;
  }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  /* Hide download button during capture */
  .capturing .dl-btn {{ display: none; }}
</style>
<script src="https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js"></script>
</head>
<body>
<button id="dlBtn" class="dl-btn" onclick="downloadAsImage()">
  <span id="dlIcon">📥</span>
  <span id="dlText">保存到相册</span>
  <div id="dlSpinner" class="dl-spinner"></div>
</button>
<div class="wrap" id="reportWrap">
  <div class="topbar">
    <div class="brand">Career Compass 30+ · 个人能力资产导航</div>
  </div>

  <div class="hero">
    <h1>{esc(meta['title'])}</h1>
    <div class="hero-meta">{esc(meta['user_name'])} · {esc(meta['profile_tag'])} · 生成日期：{esc(meta['generated_date'])}</div>
    <div class="one-liner-box">
      <div class="one-liner-label">一句话核心诊断</div>
      {esc(data['one_liner'])}
    </div>
    <div class="scope-note">能力边界说明：{esc(meta['scope_note'])}</div>
  </div>

  <div class="section">
    <h2>一、能力-能量四象限（看清你的“印钞机”与“吸能黑洞”）</h2>
    <div class="theory-box">
      <strong>{esc(data['realise2_intro']['title'])}</strong><br/>
      {esc(data['realise2_intro']['summary'])}
    </div>
    <div class="quad-wrapper">
      <div class="axis-y-top">▲ 高能量 / 越做越回血</div>
      <div class="axis-y-bottom">▼ 低能量 / 做完被掏空</div>
      <div class="axis-x-left">◀ 低熟练度</div>
      <div class="axis-x-right">高熟练度 ▶</div>
      <div class="quad-grid">
        <div class="q-box q-tl">
          <div class="q-header"><span class="q-title">{esc(q['top_left']['label'])}</span><span class="q-axis">{esc(q['top_left']['axis'])}</span></div>
          <div class="q-motto">{esc(q['top_left']['motto'])}</div>
          <ul>{render_q_items(q['top_left']['items'])}</ul>
        </div>
        <div class="q-box q-tr">
          <div class="q-header"><span class="q-title">{esc(q['top_right']['label'])}</span><span class="q-axis">{esc(q['top_right']['axis'])}</span></div>
          <div class="q-motto">{esc(q['top_right']['motto'])}</div>
          <ul>{render_q_items(q['top_right']['items'])}</ul>
        </div>
        <div class="q-box q-bl">
          <div class="q-header"><span class="q-title">{esc(q['bottom_left']['label'])}</span><span class="q-axis">{esc(q['bottom_left']['axis'])}</span></div>
          <div class="q-motto">{esc(q['bottom_left']['motto'])}</div>
          <ul>{render_q_items(q['bottom_left']['items'])}</ul>
        </div>
        <div class="q-box q-br">
          <div class="q-header"><span class="q-title">{esc(q['bottom_right']['label'])}</span><span class="q-axis">{esc(q['bottom_right']['axis'])}</span></div>
          <div class="q-motto">{esc(q['bottom_right']['motto'])}</div>
          <ul>{render_q_items(q['bottom_right']['items'])}</ul>
        </div>
      </div>
    </div>
  </div>

  <div class="section">
    <h2>二、访谈关键证据回放（你的原话 → 底层信号）</h2>
    <div class="ev-grid">{evidence_html}</div>
  </div>

  <div class="section">
    <h2>三、3 项可迁移核心能力资产</h2>
    {assets_html}
  </div>

  <div class="section">
    <h2>四、3 条“不归零”快速现金流切入路径</h2>
    {paths_html}
  </div>

  <div class="section">
    <h2>五、30 天快速现金流验证计划</h2>
    {plan_html}
  </div>
</div> <!-- /reportWrap -->

<script>
async function downloadAsImage() {{
  const btn = document.getElementById('dlBtn');
  const icon = document.getElementById('dlIcon');
  const text = document.getElementById('dlText');
  const spinner = document.getElementById('dlSpinner');
  const wrap = document.getElementById('reportWrap');

  btn.style.pointerEvents = 'none';
  icon.style.display = 'none';
  spinner.style.display = 'block';
  text.textContent = '生成中...';

  try {{
    // Small delay for reflow
    await new Promise(r => setTimeout(r, 150));

    const canvas = await html2canvas(wrap, {{
      scale: 2,
      useCORS: true,
      backgroundColor: '#f6f7fb',
      logging: false,
      allowTaint: false,
    }});

    // Convert to blob and trigger download
    canvas.toBlob(function(blob) {{
      const url = URL.createObjectURL(blob);

      // Try Web Share API first (best for mobile photo album)
      if (navigator.share && navigator.canShare) {{
        const file = new File([blob], 'CareerCompass30plus_Report.png', {{ type: 'image/png' }});
        if (navigator.canShare({{ files: [file] }})) {{
          navigator.share({{ files: [file], title: '能力资产导航报告' }}).catch(() => fallbackDownload(url));
        }} else {{
          fallbackDownload(url);
        }}
      }} else {{
        fallbackDownload(url);
      }}

      function fallbackDownload(url) {{
        const a = document.createElement('a');
        a.href = url;
        a.download = 'CareerCompass30plus_能力资产导航报告.png';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        // Also open in new tab for iOS long-press save
        setTimeout(() => window.open(url, '_blank'), 300);
      }}
    }}, 'image/png', 0.95);

  }} catch (e) {{
    alert('图片生成失败：' + e.message + '\\n请尝试截图保存。');
  }} finally {{
    btn.style.pointerEvents = 'auto';
    icon.style.display = 'inline';
    spinner.style.display = 'none';
    text.textContent = '保存到相册';
  }}
}}
</script>
</body>
</html>
"""


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 render_report.py <input.json> <output.html>")
        sys.exit(1)
    in_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    data = json.loads(in_path.read_text(encoding="utf-8"))
    out_path.write_text(render_html(data), encoding="utf-8")
    print(f"Rendered: {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
