"""Build preview.html from article.md in the current folder.

Run from an output folder: python <skill_dir>/scripts/build_preview.py [--accent "#1F3864"]

- A leading **标题** / **摘要** block in article.md is shown in its own box above the article, with copy
  buttons, and is kept out of the main rich-text copy. The title also becomes the page title.
- **bold** renders as theme-colored <strong class="accent">, *italic* as <em>.
- "## N 标题" renders as a numbered badge heading, a standalone bold line as <h1>.
- Each image plus its "**图N**说明" caption (or a "**表N**标题" line before a table image) renders as a fig-marker block.
- If email.md exists in the folder, the page gets two tabs: 公众号正文 and 推介邮件. email.md holds a
  "**主题**" block and a "**正文**" block. Placeholders written as 【...】 are highlighted, and the subject and
  body each get a plain-text copy button.
"""
import html
import re

TITLE = "公众号文章预览"  # fallback when article.md has no 标题 block
ACCENT = "#1F3864"

HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{ background: #f2f2f2; margin: 0; padding: 24px; font-family: -apple-system, "Microsoft YaHei", sans-serif; }}
  .toolbar {{ max-width: 680px; margin: 0 auto 16px auto; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .toolbar button {{ background: {a}; color: #fff; border: none; border-radius: 6px; padding: 10px 18px; font-size: 14px; cursor: pointer; }}
  .toolbar button:hover {{ opacity: 0.85; }}
  .note {{ font-size: 12px; color: #888; }}
  .canvas {{ max-width: 680px; margin: 0 auto; background: #fff; padding: 24px; box-shadow: 0 0 8px rgba(0,0,0,0.08); }}
  .fig-marker {{ display: block; margin: 16px 0; padding: 8px 12px 16px 12px; background: #fafafa; border: 1px dashed #bbb; border-radius: 4px; }}
  .fig-marker-note {{ font-size: 12px; color: #999; margin-bottom: 8px; }}
  .fig-marker img {{ display: block; max-width: 100%; border-radius: 4px; }}
  .fig-caption {{ text-align: center; font-weight: bold; font-size: 14px; color: #333; margin-top: 10px; }}
  #copy-source p {{ font-size: 16px; line-height: 1.75; color: #333; margin: 0 0 16px 0; }}
  #copy-source h1 {{ font-size: 18px; color: {a}; margin: 24px 0 12px 0; }}
  #copy-source h2 {{ font-size: 16px; color: {a}; margin: 20px 0 10px 0; display: flex; align-items: center; }}
  #copy-source .num-badge {{ display: inline-block; width: 22px; height: 22px; line-height: 22px; flex-shrink: 0; text-align: center; background: {a}; color: #fff; border-radius: 50%; margin-right: 8px; font-size: 13px; font-weight: bold; }}
  #copy-source strong.accent {{ color: {a}; font-weight: bold; }}
  .pubinfo {{ max-width: 680px; margin: 0 auto 16px auto; background: #fff; padding: 16px 24px; box-shadow: 0 0 8px rgba(0,0,0,0.08); border-left: 4px solid {a}; }}
  .pub-row {{ display: flex; gap: 12px; align-items: flex-start; margin: 8px 0; }}
  .pub-label {{ flex-shrink: 0; font-weight: bold; color: {a}; width: 40px; }}
  .pub-text {{ flex: 1; font-size: 15px; line-height: 1.7; color: #333; }}
  .pub-row button {{ flex-shrink: 0; background: #fff; color: {a}; border: 1px solid {a}; border-radius: 6px; padding: 4px 10px; font-size: 13px; cursor: pointer; }}
  .tabs {{ max-width: 680px; margin: 0 auto 16px auto; display: flex; gap: 4px; border-bottom: 2px solid {a}; }}
  .tab {{ background: #e6e9ef; color: #333; border: none; border-radius: 6px 6px 0 0; padding: 10px 22px; font-size: 15px; cursor: pointer; }}
  .tab.active {{ background: {a}; color: #fff; font-weight: bold; }}
  #email-body p {{ font-size: 15px; line-height: 1.8; color: #333; margin: 0 0 14px 0; }}
  #email-body mark {{ background: #fff3c4; color: #8a5a00; padding: 0 2px; }}
  .email-subject {{ font-size: 16px; font-weight: bold; color: #222; }}
</style>
</head>
<body>
  <div class="toolbar">
    <button id="copy-btn" onclick="copyRich()">复制正文，可直接粘贴进秀米或公众号编辑器</button>
    <span class="note">图片与动图请按文中标记，从figures文件夹手动拖入对应位置</span>
  </div>

  <div class="canvas" id="copy-source">
"""

TAIL = """  </div>

<script>
function copyRich() {
  var el = document.getElementById('copy-source');
  var range = document.createRange();
  range.selectNodeContents(el);
  var sel = window.getSelection();
  sel.removeAllRanges();
  sel.addRange(range);
  try {
    document.execCommand('copy');
    var btn = document.getElementById('copy-btn');
    var original = btn.textContent;
    btn.textContent = '已复制';
    setTimeout(function () { btn.textContent = original; }, 1500);
  } catch (e) {
    alert('复制失败，请手动框选正文后复制。' + e);
  }
  sel.removeAllRanges();
}
function copyText(id, btn) {
  var t = document.getElementById(id).innerText;
  function done() { var o = btn.textContent; btn.textContent = '已复制'; setTimeout(function () { btn.textContent = o; }, 1500); }
  if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(done); return; }
  var ta = document.createElement('textarea'); ta.value = t; document.body.appendChild(ta); ta.select();
  try { document.execCommand('copy'); done(); } catch (e) { alert('复制失败，请手动复制。'); }
  document.body.removeChild(ta);
}
function showTab(id, btn) {
  document.querySelectorAll('.tab-pane').forEach(function (p) { p.hidden = p.id !== id; });
  document.querySelectorAll('.tab').forEach(function (b) { b.classList.toggle('active', b === btn); });
}
</script>
</body>
</html>
"""


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r'<strong class="accent">\1</strong>', s)
    return re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", s)


def marker(path, alt, caption):
    label = alt.split(" ")[0] if alt != "封面" else "封面"
    out = ['    <div class="fig-marker">',
           f'      <div class="fig-marker-note">{html.escape(label)}文件{html.escape(path)}</div>',
           f'      <img src="{html.escape(path)}" alt="{html.escape(alt)}">']
    if caption:
        out.append(f'      <div class="fig-caption">{html.escape(caption)}</div>')
    out.append("    </div>")
    return "\n".join(out)


IMG = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")
CAP = re.compile(r"^\*\*((?:图|表|演示)\d+)\*\*(.*)$")


def build(md):
    blocks = [b.strip() for b in md.split("\n\n") if b.strip()]
    out, i = [], 0
    while i < len(blocks):
        b = blocks[i]
        m_img = IMG.match(b)
        m_cap = CAP.match(b)
        if m_cap and m_cap.group(1).startswith("表") and i + 1 < len(blocks) and IMG.match(blocks[i + 1]):
            alt, path = IMG.match(blocks[i + 1]).groups()
            out.append(marker(path, alt, m_cap.group(1) + m_cap.group(2)))
            i += 2
            continue
        if b.startswith("```"):
            code = "\n".join(b.split("\n")[1:-1])
            out.append(f'    <pre style="background:#f5f7fb;border-left:3px solid {ACCENT};padding:12px 14px;'
                       f'font-size:13px;line-height:1.6;overflow-x:auto;margin:0 0 16px 0;">'
                       f'<code>{html.escape(code)}</code></pre>')
            i += 1
            continue
        if m_img:
            alt, path = m_img.groups()
            caption = ""
            if i + 1 < len(blocks):
                m_next = CAP.match(blocks[i + 1])
                if m_next and not m_next.group(1).startswith("表"):
                    caption = m_next.group(1) + m_next.group(2)
                    i += 1
            out.append(marker(path, alt, caption))
        elif b.startswith("## "):
            title = b[3:]
            m = re.match(r"^(\d+)\s+(.*)$", title)
            if m:
                out.append(f'    <h2><span class="num-badge">{m.group(1)}</span>{inline(m.group(2))}</h2>')
            else:
                out.append(f"    <h1>{inline(title)}</h1>")
        elif re.fullmatch(r"\*\*[^*]+\*\*", b) and len(b) < 30:
            out.append(f"    <h1>{html.escape(b[2:-2])}</h1>")
        else:
            out.append(f"    <p>{inline(b)}</p>")
        i += 1
    return "\n\n".join(out) + "\n"


def split_pubinfo(md):
    """Take the leading **标题** / **摘要** blocks off article.md. Returns (title, summary, rest)."""
    blocks = md.split("\n\n")
    title = summary = ""
    i = 0
    while i < len(blocks) and not blocks[i].lstrip().startswith("!["):
        b = blocks[i].strip()
        if b == "**标题**" and i + 1 < len(blocks):
            title = blocks[i + 1].strip()
            i += 2
            continue
        if b == "**摘要**" and i + 1 < len(blocks):
            summary = blocks[i + 1].strip()
            i += 2
            continue
        if not b:
            i += 1
            continue
        break
    return title, summary, "\n\n".join(blocks[i:])


def pubinfo_html(title, summary):
    if not (title or summary):
        return ""
    rows = []
    for key, label, text in (("pub-title", "标题", title), ("pub-summary", "摘要", summary)):
        if text:
            rows.append(
                f'    <div class="pub-row"><div class="pub-label">{label}</div>'
                f'<div class="pub-text" id="{key}">{html.escape(text)}</div>'
                f'<button onclick="copyText(\'{key}\', this)">复制{label}</button></div>'
            )
    return '  <div class="pubinfo">\n' + "\n".join(rows) + "\n  </div>\n\n"


def email_html(md, qr=None):
    """Render email.md (a **主题** block, then a **正文** block) as the second tab pane.

    When qr points to an existing image, it is shown under the paragraph that holds 【二维码】.
    """
    blocks = [b.strip() for b in md.split("\n\n")]
    subject, body, mode = "", [], None
    for b in blocks:
        if b == "**主题**":
            mode = "subject"
            continue
        if b == "**正文**":
            mode = "body"
            continue
        if not b:
            continue
        if mode == "subject" and not subject:
            subject = b
        elif mode == "body":
            body.append(b)

    def para(t):
        t = html.escape(t, quote=False).replace("\n", "<br>")
        return re.sub(r"(【[^】]*】)", r"<mark>\1</mark>", t)

    import os
    out = []
    for b in body:
        out.append(f"      <p>{para(b)}</p>")
        if "【二维码】" in b and qr and os.path.exists(qr):
            out.append(f'      <p><img src="{html.escape(qr)}" alt="公众号二维码" style="width:180px;display:block;">'
                       f'<span class="note">二维码图片需手动拖入邮件</span></p>')
    paras = "\n".join(out)
    return f"""<div id="tab-email" class="tab-pane" hidden>
  <div class="pubinfo">
    <div class="pub-row"><div class="pub-label">主题</div><div class="pub-text email-subject" id="email-subject">{html.escape(subject)}</div><button onclick="copyText('email-subject', this)">复制主题</button></div>
  </div>
  <div class="toolbar">
    <button onclick="copyText('email-body', this)">复制邮件正文</button>
    <span class="note">黄色底标出的【】内容需要发送前补全</span>
  </div>
  <div class="canvas">
    <div id="email-body">
{paras}
    </div>
  </div>
</div>
"""


TABS = """  <div class="tabs">
    <button class="tab active" onclick="showTab('tab-article', this)">公众号正文</button>
    <button class="tab" onclick="showTab('tab-email', this)">推介邮件</button>
  </div>
<div id="tab-article" class="tab-pane">
"""


if __name__ == "__main__":
    import argparse
    import os
    ap = argparse.ArgumentParser()
    ap.add_argument("--accent", default=ACCENT)
    ap.add_argument("--qr", default=None,
                    help="WeChat account QR code shown in the email tab. Default: the project's assets/qrcode.png "
                         "two levels up if it exists, otherwise the skill's own assets/qrcode.png")
    args = ap.parse_args()
    if args.qr is None:
        project_qr = "../../assets/qrcode.png"
        skill_qr = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "qrcode.png")
        args.qr = project_qr if os.path.exists(project_qr) else os.path.relpath(skill_qr).replace(os.sep, "/")
    ACCENT = args.accent
    md = open("article.md", encoding="utf-8").read()
    pub_title, pub_summary, md = split_pubinfo(md)
    head = HEAD.format(title=pub_title or TITLE, a=ACCENT)
    head = head.replace('  <div class="canvas" id="copy-source">',
                        pubinfo_html(pub_title, pub_summary) + '  <div class="canvas" id="copy-source">', 1)
    tail = TAIL
    if os.path.exists("email.md"):
        head = head.replace('  <div class="toolbar">', TABS + '  <div class="toolbar">', 1)
        email = email_html(open("email.md", encoding="utf-8").read(), args.qr)
        tail = TAIL.replace("  </div>\n\n<script>", "  </div>\n</div>\n" + email + "\n<script>", 1)
    page = head + build(md) + tail
    with open("preview.html", "w", encoding="utf-8") as f:
        f.write(page)
    print("preview.html written")
