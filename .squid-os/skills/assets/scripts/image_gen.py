#!/usr/bin/env python3
"""
image_gen CLI — deterministic ChatGPT image generation driver.
(Copied from the html-game sprite-gen skill; sprite-sheet state tracking removed.)

Talks to the browser-harness daemon's IPC socket (already running, single
persistent CDP connection) so we never re-trigger Chrome's "Allow remote
debugging" popup.

Used by the presentations assets skill for ai-image assets (art, icons, charts).
See references/generate.md for the full procedure (prereqs, session reuse,
verification, failure table).

Subcommands:
  new-chat   [--chat-url URL]              navigate to chatgpt.com (fresh chat) or an existing conversation
  upload     --file /abs/path.png          attach ONE reference image to the composer (clears stale chips first)
  send       --prompt "..." [--chat-url URL]
  wait       [--timeout 90] [--max-total 270] [--expected-srcs N]
  download   --output /path/file.png
  screenshot --output /tmp/shot.png
"""
import argparse, base64, json, os, shutil, socket, sys, time

def _daemon_sock():
    d = os.path.expanduser("~/.config/browser-harness/runtime")
    try:
        for f in sorted(os.listdir(d)):
            if f.endswith(".sock"):
                return os.path.join(d, f)
    except OSError:
        pass
    return None


class Harness:
    """Thin client for the browser-harness daemon IPC socket."""

    def __init__(self):
        self.sock_path = _daemon_sock()
        if not self.sock_path:
            raise RuntimeError(
                "browser-harness daemon socket not found. "
                "Run the browser-use bootstrap first."
            )

    def cdp(self, method, params=None, session_id=None, timeout=15):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(self.sock_path)
        req = {"method": method, "params": params or {}}
        if session_id:
            req["sessionId"] = session_id
        s.sendall((json.dumps(req) + "\n").encode())
        data = b""
        while not data.endswith(b"\n"):
            chunk = s.recv(1 << 16)
            if not chunk:
                break
            data += chunk
        s.close()
        resp = json.loads(data or b"{}")
        if "error" in resp:
            raise RuntimeError(f"{method}: {resp['error']}")
        return resp.get("result", {})

    def js(self, expression, session_id=None, timeout=30):
        r = self.cdp("Runtime.evaluate",
                     {"expression": expression, "returnByValue": True, "awaitPromise": True},
                     session_id=session_id, timeout=timeout)
        res = r.get("result", {})
        if "value" in res:
            return res["value"]
        if res.get("subtype") == "error":
            raise RuntimeError(f"JS error: {res.get('description')}")
        return None

    def attach_chatgpt(self, chat_url=None):
        """Attach to the ChatGPT page (or navigate there). Returns sessionId."""
        targets = self.cdp("Target.getTargets")["targetInfos"]
        pages = [t for t in targets if t.get("type") == "page"]

        if chat_url:
            short = chat_url.split("/c/")[-1][:8] if "/c/" in chat_url else ""
            target = next((p for p in pages if short in p.get("url", "")), None)
            if target is None and pages:
                target = next((p for p in pages if "chatgpt.com" in p.get("url", "")), pages[0])
            if target is None:
                target = self.cdp("Target.createTarget", {"url": chat_url})
                time.sleep(4)
            sid = self.cdp("Target.attachToTarget",
                           {"targetId": target["targetId"], "flatten": True})["sessionId"]
            if short and short not in target.get("url", ""):
                self.cdp("Page.navigate", {"url": chat_url}, session_id=sid)
                time.sleep(4)
            return sid

        target = next((p for p in pages if "chatgpt.com" in p.get("url", "")),
                      pages[-1] if pages else None)
        if target is None:
            raise RuntimeError("No page tab found.")
        return self.cdp("Target.attachToTarget",
                        {"targetId": target["targetId"], "flatten": True})["sessionId"]


# ---------------------------------------------------------------------------
# Page-side JS helpers
# ---------------------------------------------------------------------------

JS_FIND_COMPOSER = r"""
(() => {
  const cands = [...document.querySelectorAll('[contenteditable="true"],textarea,[role="textbox"]')];
  const vis = cands.filter(el => el.getBoundingClientRect().width > 50);
  const el = vis[0] || cands[cands.length-1];
  if (!el) return 'NO_INPUT';
  el.focus();
  return el.tagName === 'TEXTAREA' ? 'TEXTAREA' : 'DIV_CE';
})()
"""

JS_TYPE = r"""
(async (text) => {
  const cands = [...document.querySelectorAll('[contenteditable="true"],textarea,[role="textbox"]')];
  const vis = cands.filter(el => el.getBoundingClientRect().width > 50);
  const el = vis[0] || cands[cands.length-1];
  if (!el) return 'NO_INPUT';
  el.focus();
  if (el.tagName === 'TEXTAREA') { el.value = ''; }
  else { el.innerHTML = ''; }
  let ok = false;
  try { ok = document.execCommand('insertText', false, text); } catch (e) {}
  if (!ok) {
    el.textContent = text;
    el.dispatchEvent(new InputEvent('input', {bubbles:true, inputType:'insertText', data:text}));
  }
  el.dispatchEvent(new Event('change', {bubbles:true}));
  return 'SET:' + ((el.innerText||el.value||'').length);
})
"""

JS_VERIFY = r"""
(() => {
  const cands = [...document.querySelectorAll('[contenteditable="true"],textarea,[role="textbox"]')];
  const vis = cands.filter(el => el.getBoundingClientRect().width > 50);
  const el = vis[0] || cands[cands.length-1];
  return el ? (el.innerText||el.value||'').slice(0,80) : 'EMPTY';
})()
"""

JS_SEND = r"""
(() => {
  const b = document.querySelector('button[data-testid="send-button"]')
         || [...document.querySelectorAll('button')].find(x => /send/i.test(x.getAttribute('aria-label')||''));
  if (b && !b.disabled) { b.click(); return 'CLICKED_SEND'; }
  const cands = [...document.querySelectorAll('[contenteditable="true"],textarea')];
  const el = cands.find(e=>e.getBoundingClientRect().width>50) || cands[cands.length-1];
  if (el) {
    el.focus();
    el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,cancelable:true}));
    return 'ENTER_FALLBACK';
  }
  return 'NO_SEND_TARGET';
})()
"""

JS_SENT_STATE = r"""
(() => {
  const cands = [...document.querySelectorAll('[contenteditable="true"],textarea')];
  const el = cands.find(e=>e.getBoundingClientRect().width>50) || cands[cands.length-1];
  const txt = el ? (el.innerText||el.value||'').trim() : '';
  const generating = !!document.querySelector('.stop-button, [data-testid*="generating"], button[aria-label*="Stop"], [data-testid*="stop"]');
  return JSON.stringify({inputLen: txt.length, generating});
})()
"""

JS_IMG_COUNT = r"""
(() => {
  const imgs=[...document.querySelectorAll('img')].filter(i=>{const r=i.getBoundingClientRect();return r.width>80&&r.height>80;});
  const srcs=new Set(imgs.map(i=>i.src));
  // 'generating' via stop-button is UNRELIABLE (ChatGPT DOM changes) — kept for
  // reference only. Completion is detected by: a new unique image present AND
  // the composer input empty (see cmd_wait). Do not gate on this flag alone.
  const generating=!!document.querySelector('.stop-button, [data-testid*="generating"], button[aria-label*="Stop"], [data-testid*="stop"]');
  const el=document.querySelector('[contenteditable="true"],textarea');
  const inputLen=el?(el.innerText||el.value||'').length:0;
  return JSON.stringify({count:imgs.length, uniqueSrcs:srcs.size, generating, inputLen});
})()
"""

JS_NEWEST_SRC = r"""
(() => {
  const imgs=[...document.querySelectorAll('img')].filter(i=>{const r=i.getBoundingClientRect();return r.width>80&&r.height>80;});
  const srcs=[...new Set(imgs.map(i=>i.src))];
  return srcs[srcs.length-1] || '';
})()
"""

JS_FETCH_B64 = r"""
(async (url) => {
  try {
    const r = await fetch(url, {credentials:'include'});
    if (!r.ok) return 'HTTP:'+r.status;
    const b = await r.blob();
    return await new Promise(res => { const fr=new FileReader(); fr.onload=()=>res(fr.result); fr.readAsDataURL(b); });
  } catch(e) { return 'ERR:'+e.message; }
})
"""

# --- upload helpers ---------------------------------------------------------
# The composer form contains several hidden file inputs (image-only, image+video,
# etc.). We pick the FIRST input whose accept starts with "image/*" and does NOT
# include video — that is the plain image attach. Fallback: first image-accepting input.

JS_COMPOSER_FILE_INPUT = r"""
(() => {
  const inputs = [...document.querySelectorAll("form input[type='file']")];
  if (!inputs.length) return 'NO_INPUTS';
  const imgOnly = inputs.find(i => /^image\/\*/.test(i.accept || ''));
  const el = imgOnly || inputs.find(i => (i.accept || '').includes('image'));
  if (!el) return 'NO_IMAGE_INPUT';
  window.__composerFileInput = el;
  return 'FOUND:' + (el.id || 'no-id') + ':' + (el.accept || '');
})()
"""

JS_COUNT_CHIPS = r"""
(() => {
  const f = document.querySelector('form');
  if (!f) return -1;
  return [...f.querySelectorAll('button')].filter(b => /^Remove /.test(b.getAttribute('aria-label') || '')).length;
})()
"""

JS_REMOVE_ONE_CHIP = r"""
(() => {
  const f = document.querySelector('form');
  if (!f) return 'NO_FORM';
  const btns = [...f.querySelectorAll('button')].filter(b => /^Remove /.test(b.getAttribute('aria-label') || ''));
  if (!btns.length) return 'CLEAR';
  btns[0].click();
  return 'CLICKED:' + btns.length;
})()
"""


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def cmd_new_chat(args):
    """Navigate to a fresh ChatGPT chat (or an existing conversation if --chat-url)."""
    h = Harness()
    targets = h.cdp("Target.getTargets")["targetInfos"]
    pages = [t for t in targets if t.get("type") == "page" and "chatgpt.com" in t.get("url", "")]
    url = args.chat_url or "https://chatgpt.com/"
    if pages:
        target = pages[0]
        sid = h.cdp("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True})["sessionId"]
        h.cdp("Page.navigate", {"url": url}, session_id=sid)
    else:
        target = h.cdp("Target.createTarget", {"url": url})
        time.sleep(4)
        sid = h.cdp("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True})["sessionId"]
    time.sleep(3)
    cur = h.js("location.href", sid)
    print(f"NAVIGATED: {cur}")
    if "/auth/login_with" in cur:
        print("ERROR: Not logged in. Log in via the visible Chrome window, then re-run.", file=sys.stderr)
        sys.exit(1)
    # Report the current conversation URL so it can be saved to meta.
    print(f"CHAT_URL: {cur}")


def cmd_upload(args):
    """Attach ONE reference image to the composer.

    Deterministic single-shot flow:
      1. find the composer's image file input
      2. clear any stale attachment chips (loud log per chip removed)
      3. setFileInputFiles EXACTLY ONCE
      4. sleep 5s (mandatory — GPT needs time to render the chip)
      5. verify exactly ONE chip; hard-error otherwise
    """
    path = os.path.abspath(os.path.expanduser(args.file))
    if not os.path.exists(path):
        print(f"ERROR: file not found: {path}", file=sys.stderr); sys.exit(1)
    h = Harness()
    sid = h.attach_chatgpt()

    found = h.js(JS_COMPOSER_FILE_INPUT, sid)
    print(f"INPUT: {found}")
    if not found or found.startswith("NO"):
        print("ERROR: no composer image input found — is the ChatGPT composer visible?", file=sys.stderr)
        sys.exit(1)

    doc = h.cdp("DOM.getDocument", session_id=sid)["root"]
    # Enumerate all form file inputs and pick the same one JS would:
    # first with accept starting "image/*" and no video; fallback any image-accepting.
    r_all = h.cdp("DOM.querySelectorAll",
                  {"nodeId": doc["nodeId"], "selector": "form input[type='file']"},
                  session_id=sid)
    node_ids = r_all.get("nodeIds", [])

    def _attrs(nid):
        desc = h.cdp("DOM.describeNode", {"nodeId": nid}, session_id=sid)
        # attributes come back flat: [name, value, name, value, ...]
        flat = desc.get("node", {}).get("attributes", []) or []
        return dict(zip(flat[0::2], flat[1::2]))

    ref = None
    for nid in node_ids:
        a = _attrs(nid)
        if a.get("accept", "").startswith("image/*") and "video" not in a.get("accept", ""):
            ref = nid; break
    if ref is None:
        for nid in node_ids:
            if "image" in _attrs(nid).get("accept", ""):
                ref = nid; break
    if ref is None:
        print("ERROR: could not resolve composer file input nodeId.", file=sys.stderr); sys.exit(1)

    # Step 2: clear stale chips (max 10, loud log) — skipped with --keep so
    # multiple references can stack in the same composer
    if not getattr(args, "keep", False):
        for i in range(10):
            res = h.js(JS_REMOVE_ONE_CHIP, sid)
            if res == "CLEAR":
                break
            print(f"CLEARING stale chip: {res}")
            time.sleep(1)
        else:
            print("ERROR: too many stale chips (>10); aborting to avoid confusion.", file=sys.stderr)
            sys.exit(1)
        time.sleep(1)

    # Step 3: set the file EXACTLY ONCE
    h.cdp("DOM.setFileInputFiles", {"files": [path], "nodeId": ref}, session_id=sid)
    print(f"SET ONCE: {os.path.basename(path)}")

    # Step 4: mandatory sleep
    time.sleep(5)

    # Step 5: verify exactly one chip (fresh upload) or N+1 chips (--keep stacking)
    n = int(h.js(JS_COUNT_CHIPS, sid) or 0)
    print(f"CHIPS: {n}")
    if getattr(args, "keep", False):
        if n < 1:
            print("ERROR: no attachment chips found after --keep upload.", file=sys.stderr)
            sys.exit(1)
        print(f"DONE: stacked upload, {n} chip(s) total.")
    else:
        if n != 1:
            print(f"ERROR: expected exactly 1 attachment chip, found {n}. "
                  f"Composer state unknown — inspect manually before sending.", file=sys.stderr)
            sys.exit(1)
        print("DONE: one reference image attached.")

def cmd_send(args):
    h = Harness()
    sid = h.attach_chatgpt(args.chat_url)
    kind = h.js(JS_FIND_COMPOSER, sid)
    print(f"COMPOSER: {kind}")
    if kind == "NO_INPUT":
        print("ERROR: No composer input found.", file=sys.stderr); sys.exit(1)
    time.sleep(0.5)
    typed = h.js(f"({JS_TYPE})({json.dumps(args.prompt)})", sid)
    print(f"TYPE: {typed}")
    if not typed or typed.startswith("NO"):
        print("ERROR: Could not type.", file=sys.stderr); sys.exit(1)
    time.sleep(1.5)
    verify = h.js(JS_VERIFY, sid)
    print(f"VERIFY: {verify}")
    if not verify or verify == "EMPTY":
        print("ERROR: Text did not land.", file=sys.stderr); sys.exit(1)
    send_res = h.js(JS_SEND, sid)
    print(f"SEND: {send_res}")
    time.sleep(3)
    state = json.loads(h.js(JS_SENT_STATE, sid))
    print(f"AFTER SEND: {state}")
    if state.get("inputLen", -1) > 0 and not state.get("generating"):
        print("WARNING: send may have failed.", file=sys.stderr); sys.exit(2)
    print("DONE: Prompt sent.")


def cmd_wait(args):
    expected = args.expected_srcs or 999
    h = Harness()
    sid = h.attach_chatgpt()
    start = time.time()
    poll = 0
    while time.time() - start < args.max_total:
        poll += 1
        info = h.js(JS_IMG_COUNT, sid)
        d = json.loads(info) if info else {}
        elapsed = int(time.time() - start)
        print(f"poll {poll} ({elapsed}s): {info}", flush=True)
        # Completion = a new unique image is present AND the composer is empty.
        # (The 'generating' stop-button flag is unreliable in current ChatGPT DOM.)
        if d.get("uniqueSrcs", 0) >= expected and d.get("inputLen", 99) <= 2:
            print(f"DONE: Generation complete after {elapsed}s"); return
        time.sleep(5)
    print(f"GAVE UP after {args.max_total}s total - image may still be generating; re-run wait.", file=sys.stderr); sys.exit(1)


def cmd_download(args):
    h = Harness()
    sid = h.attach_chatgpt()
    newest = h.js(JS_NEWEST_SRC, sid)
    if not newest:
        print("ERROR: No images on page", file=sys.stderr); sys.exit(1)
    print("Downloading newest image...")
    b64 = h.js(f"({JS_FETCH_B64})({json.dumps(newest)})", sid, timeout=60)
    if not b64 or not isinstance(b64, str) or not b64.startswith("data:"):
        print(f"ERROR: {str(b64)[:200]}", file=sys.stderr); sys.exit(1)
    raw = b64.split(",", 1)[1]
    data = base64.b64decode(raw)
    outdir = os.path.dirname(args.output)
    if outdir: os.makedirs(outdir, exist_ok=True)
    with open(args.output, "wb") as f:
        f.write(data)
    print(f"SAVED: {args.output} ({len(data)} bytes)")


def cmd_screenshot(args):
    h = Harness()
    sid = h.attach_chatgpt()
    r = h.cdp("Page.captureScreenshot", {"format": "png"}, session_id=sid)
    data = base64.b64decode(r["data"])
    outdir = os.path.dirname(args.output)
    if outdir: os.makedirs(outdir, exist_ok=True)
    with open(args.output, "wb") as f:
        f.write(data)
    print(f"SAVED: {args.output} ({len(data)} bytes)")


def main():
    parser = argparse.ArgumentParser(description="ChatGPT image generation CLI")
    sub = parser.add_subparsers(dest="cmd")
    p = sub.add_parser("new-chat"); p.add_argument("--chat-url")
    p = sub.add_parser("upload"); p.add_argument("--file", required=True)
    p.add_argument("--keep", action="store_true",
                   help="Keep existing attachments (stack multiple references); default clears them first")
    p = sub.add_parser("send"); p.add_argument("--prompt", required=True); p.add_argument("--chat-url")
    p = sub.add_parser("wait"); p.add_argument("--timeout", type=int, default=90); p.add_argument("--max-total", type=int, default=270); p.add_argument("--expected-srcs", type=int)
    p = sub.add_parser("download"); p.add_argument("--output", required=True)
    p = sub.add_parser("screenshot"); p.add_argument("--output", required=True)
    args = parser.parse_args()
    if not args.cmd:
        parser.print_help(); sys.exit(1)
    {"new-chat": cmd_new_chat, "upload": cmd_upload, "send": cmd_send, "wait": cmd_wait,
     "download": cmd_download, "screenshot": cmd_screenshot}[args.cmd](args)


if __name__ == "__main__":
    main()
