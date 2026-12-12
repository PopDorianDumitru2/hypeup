"""Local, read-only review of completed clips: python3 -m account_pilot.review."""

import argparse
import contextlib
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import stat


PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HypeUp · Clip review</title>
<style>
:root{color-scheme:dark;--ink:#f5f5ee;--muted:#a6a9a1;--lime:#ccfa78;--line:#363a33;--panel:#171a16}*{box-sizing:border-box}
body{margin:0;background:#10120f;color:var(--ink);font:16px/1.5 system-ui,-apple-system,sans-serif}
main,header{width:min(1088px,calc(100% - 48px));margin:auto}header{height:76px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}
.brand{font-size:23px;letter-spacing:-1.4px;font-weight:850}.brand b{color:var(--lime)}.badge,.kicker,.num{font:600 11px/1.3 ui-monospace,SFMono-Regular,monospace;text-transform:uppercase;letter-spacing:.12em}
.badge{border:1px solid var(--line);border-radius:20px;padding:7px 12px;color:var(--muted)}main{padding:48px 0 60px}.kicker{margin:0 0 10px;color:var(--lime)}
h1{font-size:clamp(40px,7vw,74px);line-height:1.04;letter-spacing:-.06em;margin:0}#subtitle{margin:14px 0 34px;color:var(--muted)}
.subhead{display:flex;align-items:center;justify-content:space-between;border-top:1px solid var(--line);padding:17px 0}.subhead h2{font-size:16px;margin:0;font-weight:600}.num{color:var(--muted)}
.empty{border:1px dashed #40463b;border-radius:12px;display:grid;place-content:center;justify-items:center;padding:60px 22px;text-align:center;background:var(--panel)}
.indicator{height:6px;width:34px;background:var(--lime);border-radius:6px;margin-bottom:18px}.empty h3{font-size:22px;letter-spacing:-.04em;margin:0}
.empty p{max-width:42ch;margin:6px 0 0;color:var(--muted)}[hidden]{display:none!important}
#clips{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,308px),1fr));gap:18px}
article{min-width:0;max-width:690px;border-radius:12px;overflow:hidden;background:var(--panel);border:1px solid var(--line)}
video{display:block;width:100%;aspect-ratio:16/9;background:#050604;object-fit:contain}
.body{padding:18px 20px 21px}.body .kicker{margin:0}.body h3{font-size:24px;letter-spacing:-.04em;margin:7px 0 5px}.body p:last-child{margin:0;color:var(--muted);overflow-wrap:anywhere}
.body blockquote{margin:14px 0 6px;padding-left:12px;border-left:2px solid var(--lime);font-size:19px;line-height:1.4;overflow-wrap:anywhere}.body .provenance{font-size:13px}
@media(max-width:540px){main,header{width:calc(100% - 32px)}header{height:60px}main{padding-top:30px}.empty{padding:40px 16px}}
</style></head><body><header><span class="brand">Hype<b>Up</b></span><span class="badge" id="mode">No session</span></header>
<main><p class="kicker">Event Clip Studio</p><h1>Clip review</h1><p id="subtitle">Waiting for a session.</p>
<div class="subhead"><h2>Candidate clips</h2><span class="num" id="count" aria-live="polite">0 clips</span></div>
<section class="empty" id="empty"><span class="indicator" aria-hidden="true"></span><h3 id="empty-title">No clips yet</h3><p id="empty-detail">Finished clips will appear here when a session starts.</p></section>
<section id="clips" aria-label="Playable candidate clips"></section></main>
<script>
'use strict';
const byId=id=>document.getElementById(id), cards=new Map();
let session;
const modeNames={'live feed':'Live feed','recording replay':'Recording replay','synthetic replay':'Synthetic replay'};
const statusText={opening:'Opening the source.',receiving:'Listening for candidate moments.',completed:'Session complete.',stopped:'Session stopped.',source_or_render_error:'Session interrupted.',waiting:'Waiting for a session.'};
function text(tag,value,cls){const el=document.createElement(tag);el.textContent=value;if(cls)el.className=cls;return el;}
function clock(sec){const s=Math.floor(sec);return Math.floor(s/60)+':'+String(s%60).padStart(2,'0');}
function show(data){
  const key=data.started_at_utc||'';
  if(key!==session){byId('clips').replaceChildren();cards.clear();session=key;}
  const mode=modeNames[data.source_mode]||'No session', status=data.status||'waiting';
  byId('mode').textContent=mode;
  byId('subtitle').textContent=(data.account_label?data.account_label+' · ':'')+(statusText[status]||'Checking session status.');
  const seen=new Set();
  for(const c of Array.isArray(data.candidates)?data.candidates:[]){
    if(!c||typeof c.file!=='string'||!/^candidate-[0-9]{2}\.mp4$/.test(c.file)||!Number.isFinite(c.start_sec)||!Number.isFinite(c.end_sec)||c.end_sec<=c.start_sec||seen.has(c.file))continue;
    seen.add(c.file);
    if(cards.has(c.file))continue; // preserve the player, currentTime and focus across polls
    const card=document.createElement('article'), video=document.createElement('video'), body=document.createElement('div');
    const title='Candidate '+c.file.slice(10,12);
    video.controls=true;video.playsInline=true;video.preload='metadata';video.src='/'+c.file;video.setAttribute('aria-label',title);
    const kind=c.kind==='spoken_cta'?'Spoken call to action':c.kind==='acoustic_peak'?'Audio peak':'';
    body.className='body';body.append(text('p',title+(kind?' · '+kind:''),'kicker'),text('h3',clock(c.start_sec)+' – '+clock(c.end_sec)));
    if(typeof c.reason==='string'&&c.reason)body.append(text('p',c.reason));
    if(typeof c.quote==='string'&&c.quote.trim()){
      const source=c.speech_source==='labeled_replay'?'Scripted rehearsal transcript':c.speech_source==='deepgram_nova3'?'Deepgram Nova-3 transcription':'Transcript source unspecified';
      body.append(text('blockquote',c.quote),text('p',source,'provenance'));
    }
    card.append(video,body);byId('clips').append(card);cards.set(c.file,card);
  }
  for(const [name,card] of cards){if(!seen.has(name)){card.remove();cards.delete(name);}}
  const n=cards.size;
  byId('count').textContent=n+' clip'+(n===1?'':'s');byId('empty').hidden=n!==0;
  const ended=['completed','stopped','source_or_render_error'].includes(status);
  byId('empty-title').textContent=ended?'No candidate clips':'No clips yet';
  byId('empty-detail').textContent=ended?'No clips were exported in this session.':status==='waiting'?'Finished clips will appear here when a session starts.':'Finished clips will appear here if a candidate is detected.';
}
async function poll(){
  try{const r=await fetch('/session.json',{cache:'no-store'});if(r.status===404){show({});}else if(r.ok){show(await r.json());}else{throw Error();}}
  catch{byId('subtitle').textContent='Review connection interrupted. Reconnecting…';}
  finally{setTimeout(poll,1500);}
}
poll();
</script></body></html>
'''.encode("utf-8")


CLIP = re.compile(r"candidate-[0-9]{2}\.mp4")
MAX_MANIFEST = 128 * 1024


def slice_range(value, size):
    """Single inclusive byte range. Return None when unsupported/unsatisfiable."""
    match = re.fullmatch(r"bytes=(\d{0,20})-(\d{0,20})", value.strip(), re.ASCII)
    if not match or not size:
        return None
    first, last = match.groups()
    if not first:
        return (max(0, size - int(last)), size - 1) if last and int(last) else None
    start, end = int(first), min(size - 1, int(last)) if last else size - 1
    return (start, end) if start <= end else None


@contextlib.contextmanager
def open_file(directory_fd, name):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise OSError("not a regular file")
        yield file, info.st_size


class ReviewHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, output, **kwargs):
        self.output = output
        super().__init__(*args, **kwargs)

    def headers_for(self, code, mime, length, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; media-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        for key, value in extra:
            self.send_header(key, value)
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def send_error(self, code, message=None, explain=None):
        if code == 501:
            return self.headers_for(405, "text/plain", 0, [("Allow", "GET, HEAD")])
        return super().send_error(code, message, explain)

    def do_GET(self):
        if self.headers.get("Host", "").partition(":")[0].lower() not in ("127.0.0.1", "localhost"):
            return self.headers_for(403, "text/plain", 0)
        target = self.path.partition("?")[0]
        try:
            if target == "/":
                self.headers_for(200, "text/html; charset=utf-8", len(PAGE))
                if self.command == "GET":
                    self.wfile.write(PAGE)
                return
            name = target[1:]
            if target != "/session.json" and not (target.startswith("/") and CLIP.fullmatch(name)):
                return self.headers_for(404, "text/plain", 0)
            # Pin the session directory for both lookups. Do not serve symlinks,
            # unfinished exports, or even a final filename absent from the manifest.
            directory = os.open(self.output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                with open_file(directory, "session.json") as (manifest, size):
                    if size > MAX_MANIFEST:
                        raise ValueError("manifest too large")
                    raw = manifest.read(MAX_MANIFEST + 1)
                    if len(raw) > MAX_MANIFEST:
                        raise ValueError("manifest too large")
                    state = json.loads(raw)
                    if not isinstance(state, dict) or not isinstance(state.get("candidates"), list):
                        raise ValueError("invalid manifest")
                if name == "session.json":
                    self.headers_for(200, "application/json", len(raw))
                    if self.command == "GET":
                        self.wfile.write(raw)
                    return
                if not any(isinstance(c, dict) and c.get("file") == name for c in state["candidates"]):
                    return self.headers_for(404, "text/plain", 0)
                with open_file(directory, name) as (clip, size):
                    self.send_clip(clip, size)
            finally:
                os.close(directory)
        except (BrokenPipeError, ConnectionResetError):
            pass  # seeking or closing the player can cancel an in-flight read
        except (OSError, ValueError):
            self.headers_for(404, "text/plain", 0)

    def send_clip(self, clip, size):
        extra = [("Accept-Ranges", "bytes")]
        requested = self.headers.get("Range")
        if requested is not None:
            region = slice_range(requested, size)
            if region is None:
                return self.headers_for(416, "video/mp4", 0, extra + [("Content-Range", f"bytes */{size}")])
            start, end = region
            extra.append(("Content-Range", f"bytes {start}-{end}/{size}"))
        else:
            start, end = 0, size - 1
        remaining = end - start + 1
        self.headers_for(206 if requested is not None else 200, "video/mp4", remaining, extra)
        if self.command == "HEAD":
            return
        clip.seek(start)
        while remaining:
            block = clip.read(min(64 * 1024, remaining))
            if not block:
                break
            self.wfile.write(block)
            remaining -= len(block)

    def log_request(self, code="-", size="-"):
        pass  # don't log polling requests, arbitrary request paths or query strings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="session directory to watch (may not exist yet)")
    parser.add_argument("--port", type=int, default=8765, help="local port (default: 8765)")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be 1..65535")
    handler = partial(ReviewHandler, output=args.output.absolute())
    try:
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"Clip review: http://127.0.0.1:{args.port}/", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as err:
        parser.exit(1, f"Cannot serve clip review: {err}\n")


if __name__ == "__main__":
    main()
