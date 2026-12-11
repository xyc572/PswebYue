# -*- coding: utf-8 -*-
"""
从 app/index.html 生成 GitHub Pages 发布副本 index.html。

    python build_pages_index.py

- 本地服务始终读取 app/index.html；根目录副本只给 GitHub Pages 用。
- 副本内嵌全部预设的清单与内容，并短路所有 /api/* 请求，在线版不会
  再打到 github.io 站点根、拿到 404 HTML 当成错误文案显示。
- 改动 app/index.html 或 presets/*.json 后，重跑本脚本再提交即可。
"""
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
APP_HTML = os.path.join(ROOT, "app", "index.html")
OUT_HTML = os.path.join(ROOT, "index.html")
PRESET_DIR = os.path.join(ROOT, "presets")

TIP = "在线预览模式：生成 / 试听 / 日志需在本机运行 start.bat 后访问 http://127.0.0.1:8765"

BANNER = """<div style="padding:9px 16px;background:#2a2118;color:#ffcf8a;font:13px/1.6 system-ui,-apple-system,sans-serif;text-align:center;border-bottom:1px solid #5c4a2e">
  <b>在线预览模式</b> · 这是 GitHub Pages 上的静态演示页：可浏览界面与全部预设的完整提示词；生成 / 试听 / 日志需在本机运行 <code style="color:#ffe0ad">start.bat</code> 后访问 <a href="http://127.0.0.1:8765" style="color:#ffd18a">http://127.0.0.1:8765</a>。
</div>"""


def load_presets():
    items, data = [], {}
    for fn in sorted(os.listdir(PRESET_DIR)):
        # request-*.json 是本地测试保存的请求快照（.gitignore 已忽略），不是预设
        if not fn.endswith(".json") or fn.startswith("request-"):
            continue
        with open(os.path.join(PRESET_DIR, fn), encoding="utf-8") as fh:
            d = json.load(fh)
        grp = d.get("_group") or ("器乐" if d.get("adapters") else "人声")
        order = {"人声": 0, "器乐": 1, "翻唱": 2}.get(grp, 3)
        items.append({
            "name": os.path.splitext(fn)[0],
            "file": "/presets/" + fn,
            "note": d.get("_note", ""),
            "label": d.get("_label", os.path.splitext(fn)[0]),
            "style": d.get("style", ""),
            "group": grp,
            "_order": (order, fn),
        })
        data[fn] = d
    items.sort(key=lambda x: x["_order"])
    for it in items:
        it.pop("_order")
    return items, data


def js_json(obj):
    # 防止内容里出现 </script> 提前关闭脚本标签
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def main():
    items, data = load_presets()
    with open(APP_HTML, encoding="utf-8") as fh:
        s = fh.read()

    shim = """/* ==== GitHub Pages 静态预览模式（仅发布副本，由 build_pages_index.py 生成） ==== */
const PREVIEW_LIST = %s;
const PREVIEW_DATA = %s;
const PREVIEW_TIP = %s;
(function(){
  const rawFetch = window.fetch.bind(window);
  const ok = (o) => new Response(JSON.stringify(o), {status:200, headers:{'Content-Type':'application/json; charset=utf-8'}});
  window.fetch = async function(url, opts){
    const u = String(url);
    if (u === '/api/presets') return ok(PREVIEW_LIST);
    if (u.startsWith('/presets/')) {
      const d = PREVIEW_DATA[u.slice('/presets/'.length)];
      return d ? ok(d) : new Response('{}', {status:404});
    }
    if (u.startsWith('/api/')) {
      return new Response(JSON.stringify({error: PREVIEW_TIP}), {status:503, headers:{'Content-Type':'application/json; charset=utf-8'}});
    }
    return rawFetch(url, opts);
  };
  window.EventSource = class { constructor(){ setTimeout(()=>{ this.onopen && this.onopen(); },0); } close(){} };
})();
""" % (js_json(items), js_json(data), json.dumps(TIP, ensure_ascii=False))

    init = """/* ==== 在线预览初始化：不连引擎、不心跳，只渲染静态内容 ==== */
async function previewInit(){
  $('engineStatus').textContent='在线预览 · 生成功能需本机运行 start.bat';
  $('dot').classList.remove('on');
  $('logState').textContent='在线预览 · 引擎日志不可用';
  $('logToggle').disabled=true;
  $('runBtn').title=PREVIEW_TIP;
  $('batchBtn').title=PREVIEW_TIP;
  log('在线预览模式：界面与 '+PREVIEW_LIST.length+' 个预设均可浏览；'+PREVIEW_TIP,'wn');
  await loadPresets();
  bindSliders();
  renderHistory();
}
previewInit();"""

    assert "<body>" in s and "<script>" in s and "init();" in s, "app/index.html 结构变化，请检查生成脚本"
    s = s.replace("<body>", "<body>\n" + BANNER, 1)
    s = s.replace("<script>", "<script>\n" + shim, 1)
    s = s.replace("init();", init, 1)
    with open(OUT_HTML, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print("generated %s (%d bytes, %d presets)" % (OUT_HTML, os.path.getsize(OUT_HTML), len(items)))


if __name__ == "__main__":
    main()
