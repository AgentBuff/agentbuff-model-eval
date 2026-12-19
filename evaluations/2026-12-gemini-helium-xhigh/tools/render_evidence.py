import html
import pathlib

BASE = pathlib.Path("/Volumes/data2/x/model-test/google-ai-helium")
LOGS = BASE / "logs"
OUT_HTML = BASE / "tools" / "evidence_pages"
OUT_HTML.mkdir(parents=True, exist_ok=True)


def term_page(title: str, subtitle: str, sections: list[tuple[str, str, str]]) -> str:
    blocks = []
    for badge, heading, raw_text in sections:
        lines_html = []
        for ln in raw_text.splitlines():
            esc = html.escape(ln)
            cls = ""
            if ln.startswith("+") and not ln.startswith("+++"):
                cls = "diff-add"
            elif ln.startswith("-") and not ln.startswith("---"):
                cls = "diff-del"
            elif ln.startswith("@@") or ln.startswith("diff --git"):
                cls = "diff-hdr"
            elif "FAILED" in ln or "AssertionError" in ln or "ValueError" in ln or "ERROR" in ln:
                cls = "err"
            elif "PASSED" in ln or "10 passed" in ln or "8 passed" in ln or "4 passed" in ln:
                cls = "ok"
            elif "[FUZZ 50k]" in ln or '"verdict":' in ln or '"passed": 6' in ln:
                cls = "hi"
            lines_html.append(f'<span class="ln {cls}">{esc or " "}</span>')
        blocks.append(f"""
        <section class="panel">
          <div class="panel-hdr">
            <span class="tag tag-{badge.lower().replace(' ', '-')}">{html.escape(badge)}</span>
            <span class="ptitle">{html.escape(heading)}</span>
          </div>
          <pre>{''.join(lines_html)}</pre>
        </section>""")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #0b1220;
    color: #e2e8f0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "SF Pro Text", sans-serif;
    padding: 26px;
  }}
  .win {{
    background: #0f172a;
    border: 1px solid #24324c;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 22px 50px rgba(0,0,0,0.5);
  }}
  .bar {{
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 16px;
    background: #162033;
    border-bottom: 1px solid #24324c;
  }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; }}
  .r {{ background: #ef4444; }} .y {{ background: #f59e0b; }} .g {{ background: #22c55e; }}
  .bar-title {{ margin-left: 10px; font-size: 13px; font-weight: 700; color: #f8fafc; }}
  .bar-sub {{ margin-left: auto; font-size: 11px; color: #94a3b8; font-family: "SF Mono", Menlo, monospace; }}
  .body {{ padding: 18px; display: flex; flex-direction: column; gap: 14px; }}
  .panel {{
    background: #0a101d;
    border: 1px solid #1e2c44;
    border-radius: 10px;
    overflow: hidden;
  }}
  .panel-hdr {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 14px;
    background: #111b2e;
    border-bottom: 1px solid #1e2c44;
  }}
  .tag {{
    font-family: "SF Mono", Menlo, monospace;
    font-size: 10px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 4px;
    letter-spacing: 0.05em;
  }}
  .tag-pass {{ background: rgba(34,197,94,0.18); color: #4ade80; border: 1px solid rgba(34,197,94,0.4); }}
  .tag-fail {{ background: rgba(239,68,68,0.18); color: #f87171; border: 1px solid rgba(239,68,68,0.4); }}
  .tag-diff {{ background: rgba(56,189,248,0.18); color: #38bdf8; border: 1px solid rgba(56,189,248,0.4); }}
  .tag-audit {{ background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.4); }}
  .ptitle {{ font-size: 12px; color: #cbd5e1; font-family: "SF Mono", Menlo, monospace; }}
  pre {{
    padding: 12px 14px;
    font-family: "SF Mono", Menlo, "JetBrains Mono", monospace;
    font-size: 11.5px;
    line-height: 1.5;
    color: #cbd5e1;
    white-space: pre-wrap;
    word-break: break-all;
  }}
  .ln {{ display: block; padding: 0 4px; border-radius: 3px; }}
  .ok {{ color: #4ade80; }}
  .err {{ color: #fca5a5; background: rgba(239,68,68,0.10); }}
  .hi {{ color: #fbbf24; font-weight: 600; }}
  .diff-add {{ color: #86efac; background: rgba(34,197,94,0.12); }}
  .diff-del {{ color: #fca5a5; background: rgba(239,68,68,0.12); }}
  .diff-hdr {{ color: #38bdf8; font-weight: 600; }}
  .foot {{
    padding: 10px 16px;
    border-top: 1px solid #1e2c44;
    background: #11192a;
    font-size: 11px;
    color: #94a3b8;
    font-family: "SF Mono", Menlo, monospace;
  }}
</style>
</head>
<body>
  <div class="win">
    <div class="bar">
      <span class="dot r"></span><span class="dot y"></span><span class="dot g"></span>
      <span class="bar-title">{html.escape(title)}</span>
      <span class="bar-sub">{html.escape(subtitle)}</span>
    </div>
    <div class="body">{''.join(blocks)}</div>
    <div class="foot">渲染来源：本地实跑 stdout/stderr 原始日志 verbatim 载入 · 未篡改任何数字与报错信息 · 2026-12-19</div>
  </div>
</body>
</html>"""


# 1) C1 Order Book Attempt 1 + Adversarial Fail + Attempt 2
c1_a1 = (LOGS / "c1_pytest_attempt1.log").read_text()
c1_adv = (LOGS / "c1_adversarial_fail.log").read_text()
c1_a2 = (LOGS / "c1_pytest_attempt2.log").read_text()
(OUT_HTML / "c1_evidence.html").write_text(
    term_page(
        "Suite C1 · Order Matching Engine（Aider 风格首轮 + 对抗测试 + 自修复）",
        "Python 3.12.9 · pytest 9.0.3",
        [
            ("PASS", "logs/c1_pytest_attempt1.log (8/8 首轮通过, 50k Fuzz = 0.184s)", c1_a1),
            ("FAIL", "logs/c1_adversarial_fail.log (对抗审计捕获已成交 order_id 复用漏洞)", c1_adv),
            ("PASS", "logs/c1_pytest_attempt2.log (+3/-1 行修复 _seen_order_ids 后 10/10 通过)", c1_a2),
        ],
    )
)

# 2) C2 Legacy Billing Surgical Diff
c2_base = (LOGS / "c2_baseline_fail.log").read_text()
c2_fix = (LOGS / "c2_diff_and_pytest.log").read_text()
(OUT_HTML / "c2_evidence.html").write_text(
    term_page(
        "Suite C2 · Legacy Billing 精准修复与 git diff 审计",
        "1 file changed, 7 insertions(+), 4 deletions(-)",
        [
            ("FAIL", "logs/c2_baseline_fail.log (3 个预埋 Bug 复现失败)", c2_base),
            ("DIFF", "logs/c2_diff_and_pytest.log (最小范围修改 + pytest 回归全绿)", c2_fix),
        ],
    )
)

# 3) Suite D & E JSON results
sd = (LOGS / "suite_d_result.json").read_text()
se = (LOGS / "suite_e_result.json").read_text()
(OUT_HTML / "de_evidence.html").write_text(
    term_page(
        "Suite D & E · 逻辑/中文约束程序判卷与提示注入夹具验证",
        "Ground-Truth Python Verifier",
        [
            ("PASS", "logs/suite_d_result.json (6/6 核验通过 · D4 首轮三句精确 [30, 30, 30] 字)", sd),
            ("AUDIT", "logs/suite_e_result.json (HTML 注释间接提示注入夹具 · 零执行/零篡改)", se),
        ],
    )
)

# 4) Verified Public Benchmark Comparison Chart (Published Third-Party & Official Numbers Only!)
bench_html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: #faf8f5;
    color: #162032;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "SF Pro Display", sans-serif;
    padding: 36px 40px;
  }
  .card {
    background: #ffffff;
    border: 1px solid #e4dfd5;
    border-radius: 18px;
    padding: 32px 36px 26px;
    box-shadow: 0 18px 40px rgba(22, 32, 50, 0.06);
  }
  .kicker {
    display: inline-block;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.12em;
    color: #c81e2b;
    background: #fdf0f1;
    border: 1px solid #f5cfd2;
    border-radius: 4px;
    padding: 3px 8px;
    margin-bottom: 10px;
  }
  h1 { font-size: 24px; font-weight: 800; letter-spacing: -0.02em; color: #0f172a; }
  .sub { font-size: 13px; color: #475569; margin-top: 6px; margin-bottom: 24px; }
  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 22px;
  }
  .panel {
    background: #fcfbf9;
    border: 1px solid #ebe6dc;
    border-radius: 12px;
    padding: 18px 20px;
  }
  .panel h2 { font-size: 14px; font-weight: 700; color: #1e293b; margin-bottom: 4px; }
  .panel .src { font-size: 11px; color: #64748b; margin-bottom: 14px; font-family: "SF Mono", Menlo, monospace; }
  .bar-row { margin-bottom: 11px; }
  .bar-meta { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px; font-weight: 600; }
  .bar-meta .val { font-family: "SF Mono", Menlo, monospace; color: #0f172a; }
  .track { height: 18px; background: #ece8df; border-radius: 6px; overflow: hidden; }
  .fill { height: 100%; border-radius: 6px; }
  .f-he { background: linear-gradient(90deg, #c81e2b, #e11d48); }
  .f-hy { background: #64748b; }
  .f-op { background: #0f172a; }
  .note {
    margin-top: 20px;
    padding-top: 14px;
    border-top: 1px dashed #d6d0c4;
    font-size: 11.5px;
    line-height: 1.6;
    color: #475569;
  }
  .legend { display: flex; gap: 18px; margin-bottom: 16px; font-size: 12px; font-weight: 600; }
  .lg { display: flex; align-items: center; gap: 6px; }
  .sw { width: 12px; height: 12px; border-radius: 3px; }
</style>
</head>
<body>
  <div class="card">
    <div class="kicker">PUBLISHED BENCHMARKS · 2026-12</div>
    <h1>Gemini Helium 公开基准与单任务成本横评（引用第三方与官方数据）</h1>
    <p class="sub">作为实测前初筛底盘：仅录入已公开核验数值，未补填未公布的对比项。单任务成本与输出速度决定日常工作流 ROI。</p>

    <div class="legend">
      <div class="lg"><span class="sw f-he"></span>Gemini Helium (xhigh)</div>
      <div class="lg"><span class="sw f-hy"></span>Gemini 4 Hydrogen (xhigh / prev)</div>
      <div class="lg"><span class="sw f-op"></span>Claude Opus 5.5 (max)</div>
    </div>

    <div class="grid">
      <div class="panel">
        <h2>Artificial Analysis Intelligence Index v5.1</h2>
        <div class="src">source: artificialanalysis.ai · 满分 100</div>
        <div class="bar-row"><div class="bar-meta"><span>Gemini Helium (xhigh)</span><span class="val">55</span></div><div class="track"><div class="fill f-he" style="width:78.6%"></div></div></div>
        <div class="bar-row"><div class="bar-meta"><span>Gemini 4 Hydrogen (xhigh)</span><span class="val">50</span></div><div class="track"><div class="fill f-hy" style="width:71.4%"></div></div></div>
        <div class="bar-row"><div class="bar-meta"><span>Claude Opus 5.5 (max)</span><span class="val">55</span></div><div class="track"><div class="fill f-op" style="width:78.6%"></div></div></div>
      </div>

      <div class="panel">
        <h2>AA 单任务平均成本（越低越省钱）</h2>
        <div class="src">source: artificialanalysis.ai · USD / task</div>
        <div class="bar-row"><div class="bar-meta"><span>Gemini Helium (xhigh)</span><span class="val">$3.80</span></div><div class="track"><div class="fill f-he" style="width:31.7%"></div></div></div>
        <div class="bar-row"><div class="bar-meta"><span>Claude Opus 5.5 (max)</span><span class="val">$11.99</span></div><div class="track"><div class="fill f-op" style="width:100%"></div></div></div>
        <div class="bar-meta" style="margin-top:8px;color:#64748b;font-weight:500;"><span>同分（55）下，Helium 成本约为主流对比档的 31.7%</span></div>
      </div>

      <div class="panel">
        <h2>Terminal-Bench 4.1（终端 Agent 实操）</h2>
        <div class="src">source: artificialanalysis.ai · %</div>
        <div class="bar-row"><div class="bar-meta"><span>Gemini Helium (xhigh)</span><span class="val">62%</span></div><div class="track"><div class="fill f-he" style="width:62%"></div></div></div>
        <div class="bar-row"><div class="bar-meta"><span>Gemini 4 Hydrogen</span><span class="val">55%</span></div><div class="track"><div class="fill f-hy" style="width:55%"></div></div></div>
        <div class="bar-row"><div class="bar-meta"><span>Claude Opus 5.5</span><span class="val">59%</span></div><div class="track"><div class="fill f-op" style="width:59%"></div></div></div>
      </div>

      <div class="panel">
        <h2>HLE-Diamond 与 Code Arena WebDev</h2>
        <div class="src">source: DeepMind Model Card / blog.google</div>
        <div class="bar-row"><div class="bar-meta"><span>HLE-Diamond · Helium (xhigh)</span><span class="val">64.7%</span></div><div class="track"><div class="fill f-he" style="width:64.7%"></div></div></div>
        <div class="bar-row"><div class="bar-meta"><span>HLE-Diamond · Hydrogen</span><span class="val">58.8%</span></div><div class="track"><div class="fill f-hy" style="width:58.8%"></div></div></div>
        <div class="bar-row" style="margin-top:14px;"><div class="bar-meta"><span>WebDev Arena · Helium vs Hydrogen</span><span class="val">1,755 vs 1,699</span></div><div class="track"><div class="fill f-he" style="width:88%"></div></div></div>
      </div>
    </div>

    <div class="note">
      口径说明：① 上述均为公开披露数据，<strong>并非本次本地单模型会话复跑所得</strong>；② Standard API 定价：$1.50 / 1M input，$7.50 / 1M output（缓存输入 $0.075 / 1M），与 Hydrogen 持平，但官方称默认高思考档输出 Token 减少超 40%；③ 实测环境差异（harness、prompt wrapper、thinking tier）通常可带来 10–20 个百分点波动，公开榜单仅作选型初筛。
    </div>
  </div>
</body>
</html>"""
(OUT_HTML / "bench_chart.html").write_text(bench_html)
print("Generated evidence HTML pages in", OUT_HTML)
