#!/usr/bin/env python3
"""Build the one-file temple: shell + both rooms inlined as srcdoc.

The multi-file shell failed on the phone because the shell arrived via a
content:// download, where relative iframe srcs have no siblings. This
build embeds each room's full HTML as a JSON string in the shell; at
load, the shell assigns them to the iframes' srcdoc. One file, no
relatives, iframes intact.
"""
import json, hashlib, pathlib

HERE = pathlib.Path(__file__).parent
viewer = (HERE / 'playroom-splat-viewer.html').read_text()
room2 = (HERE / 'room2-synthetic.html').read_text()

def js_string(s):
    # JSON string literal safe to sit inside a <script> block.
    return json.dumps(s).replace('</script', '<\\/script')

SHELL = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>QuantOS Temple — from the inside</title>
<style>
html,body{margin:0;height:100%;background:#07090d;color:#e8ecf1;font-family:system-ui,sans-serif;overflow:hidden}
.stage{position:absolute;inset:0;bottom:64px}
.stage iframe{position:absolute;inset:0;width:100%;height:100%;border:0;visibility:hidden}
.stage iframe.on{visibility:visible;z-index:2}
#bar{position:absolute;left:0;right:0;bottom:0;height:64px;display:flex;align-items:center;gap:10px;padding:0 12px;background:#0d1117;border-top:1px solid #232a35;box-sizing:border-box}
.room{width:46px;height:46px;border-radius:10px;border:1px solid #2c3644;background:#131922;color:#e8ecf1;font-size:19px;font-weight:600}
.room.on{background:#e8ecf1;color:#0b0e13;border-color:#e8ecf1}
#label{font-size:13px;line-height:1.35;opacity:.9}
#label b{font-size:14px}
</style></head><body>
<div class="stage">
  <iframe id="f1" class="on" title="Room 1 — playroom"></iframe>
  <iframe id="f2" title="Room 2 — synthetic interior"></iframe>
</div>
<div id="bar">
  <button class="room on" id="b1" onclick="go(1)">1</button>
  <button class="room" id="b2" onclick="go(2)">2</button>
  <div id="label"><b>Room 1</b> · playroom — a trained interior<br>two rooms, one temple, built from the inside</div>
</div>
<script>
"use strict";
var ROOM1 = __ROOM1__;
var ROOM2 = __ROOM2__;
document.getElementById('f1').srcdoc = ROOM1;
document.getElementById('f2').srcdoc = ROOM2;
var names = { 1: '<b>Room 1</b> · playroom — a trained interior<br>two rooms, one temple, built from the inside',
              2: '<b>Room 2</b> · synthetic — a generated interior<br>two rooms, one temple, built from the inside' };
function go(n){
  document.getElementById('f1').classList.toggle('on', n === 1);
  document.getElementById('f2').classList.toggle('on', n === 2);
  document.getElementById('b1').classList.toggle('on', n === 1);
  document.getElementById('b2').classList.toggle('on', n === 2);
  document.getElementById('label').innerHTML = names[n];
}
</script>
</body></html>
"""

out = SHELL.replace('__ROOM1__', js_string(viewer)).replace('__ROOM2__', js_string(room2))
dest = HERE / 'temple-one-file.html'
dest.write_text(out)
print('written:', dest, len(out), 'bytes')
print('viewer sha:', hashlib.sha256(viewer.encode()).hexdigest()[:16], len(viewer))
print('room2  sha:', hashlib.sha256(room2.encode()).hexdigest()[:16], len(room2))
