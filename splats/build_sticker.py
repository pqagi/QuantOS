#!/usr/bin/env python3
"""Playroom + sticker: a picture hung on the far wall (z=-4.6, fitted
from the splat data itself), projected every frame with the viewer's
own camera maths, warped by a homography onto a DOM frame. A shadow
iframe rides under it, offset and blurred. Tap the picture when
close and the frozen game wakes (the LittleJS gate, inlined)."""
import base64, io, json, pathlib
from PIL import Image

HERE = pathlib.Path(__file__).parent
viewer = (HERE / 'playroom-splat-viewer.html').read_text()
gate = (HERE / 'littlejs-gate.html').read_text()

img = Image.open(pathlib.Path.home() / 'workspace/user/files/1000072442_3_896v.jpg').convert('RGB')
img.thumbnail((560, 560))
buf = io.BytesIO(); img.save(buf, 'JPEG', quality=72)
pic_uri = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
print('picture:', img.size, len(buf.getvalue()), 'bytes ->', len(pic_uri), 'chars')

CSS = """
#picWrap{position:fixed;left:0;top:0;width:190px;height:135px;transform-origin:0 0;
border:7px solid #6b4a2b;border-radius:3px;background:#111;overflow:hidden;
box-shadow:inset 0 0 0 2px #2c1e10;cursor:pointer}
#picWrap img{width:100%;height:100%;object-fit:cover;display:block}
#picWrap iframe{width:100%;height:100%;border:0;display:block}
#shadowFrame{position:fixed;left:0;top:0;width:190px;height:135px;transform-origin:0 0;
border:0;pointer-events:none;filter:blur(7px);opacity:.5}
"""
DOM = """
<iframe id="shadowFrame" title="picture shadow"></iframe>
<div id="picWrap" title="a picture on the wall"><img id="picImg" alt="pictures on the wall"></div>
"""
STICKER = """
<script>
"use strict";
// --- The sticker: a picture on the far wall ---
// Anchor fitted from the splat data: the densest wall plane in the
// central room is z=-4.6 (1,772 of the top-80k splats in one 0.2 bin);
// floor at y=-2.4, so the picture hangs centred at standing height.
var PIC_C = [-0.3, -0.9, -4.55], PIC_W = 1.9, PIC_H = 1.35, PIC_N = [0, 0, 1];
var picWrap = document.getElementById('picWrap'), picImg = document.getElementById('picImg');
var shadowFrame = document.getElementById('shadowFrame');
picImg.src = __PIC__;
shadowFrame.srcdoc = '<!doctype html><html><body style="margin:0;background:#000;border-radius:6px"></body></html>';
var picLive = false;
function persp(src, dst){
  var A = [];
  for (var i = 0; i < 4; i++){
    var x = src[i][0], y = src[i][1], u = dst[i][0], v = dst[i][1];
    A.push([x,y,1,0,0,0,-u*x,-u*y,u]); A.push([0,0,0,x,y,1,-v*x,-v*y,v]);
  }
  for (var c = 0; c < 8; c++){
    var p = c; for (var r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    var tmp = A[c]; A[c] = A[p]; A[p] = tmp;
    var d = A[c][c]; for (var j = c; j < 9; j++) A[c][j] /= d;
    for (var r2 = 0; r2 < 8; r2++){ if (r2 === c) continue; var f = A[r2][c];
      for (var j2 = c; j2 < 9; j2++) A[r2][j2] -= f * A[c][j2]; }
  }
  var h = A.map(function(row){ return row[8]; });
  return [h[0],h[3],0,h[6], h[1],h[4],0,h[7], 0,0,1,0, h[2],h[5],0,1];
}
var SRC_CORNERS = [[0,0],[190,0],[190,135],[0,135]];
function projectPt(P, eye, right, up, fwd, w, h, focal){
  var dx = P[0]-eye[0], dy = P[1]-eye[1], dz = P[2]-eye[2];
  var cx = right[0]*dx+right[1]*dy+right[2]*dz;
  var cy = up[0]*dx+up[1]*dy+up[2]*dz;
  var cz = fwd[0]*dx+fwd[1]*dy+fwd[2]*dz;
  if (cz < 0.25) return null;
  var nx = (cx*focal/cz)/(0.5*w), ny = (cy*focal/cz)/(0.5*h);
  return [(nx+1)/2*w, (1-ny)/2*h, cz];
}
function drawSticker(eye, right, up, fwd, w, h, dpr){
  var focal = h/(2*Math.tan(0.96/2));
  var hw = PIC_W/2, hh = PIC_H/2;
  var corners = [
    [PIC_C[0]-hw, PIC_C[1]+hh, PIC_C[2]], [PIC_C[0]+hw, PIC_C[1]+hh, PIC_C[2]],
    [PIC_C[0]+hw, PIC_C[1]-hh, PIC_C[2]], [PIC_C[0]-hw, PIC_C[1]-hh, PIC_C[2]]];
  var vx = eye[0]-PIC_C[0], vy = eye[1]-PIC_C[1], vz = eye[2]-PIC_C[2];
  var vl = Math.hypot(vx, vy, vz) || 1;
  var facing = (PIC_N[0]*vx + PIC_N[1]*vy + PIC_N[2]*vz)/vl;
  var pts = [], ok = facing > 0.12;
  if (ok) for (var i = 0; i < 4; i++){
    var s = projectPt(corners[i], eye, right, up, fwd, w, h, focal);
    if (!s){ ok = false; break; }
    pts.push([s[0]/dpr, s[1]/dpr]);
  }
  if (!ok){ picWrap.style.display = 'none'; shadowFrame.style.display = 'none'; return; }
  picWrap.style.display = 'block'; shadowFrame.style.display = 'block';
  var m = persp(SRC_CORNERS, pts);
  picWrap.style.transform = 'matrix3d(' + m.join(',') + ')';
  var widthPx = Math.hypot(pts[1][0]-pts[0][0], pts[1][1]-pts[0][1]);
  picWrap.dataset.w = widthPx;
  var off = [10 + 26*(1-facing), 14 + 30*(1-facing)];
  var spts = pts.map(function(p){ return [p[0]+off[0], p[1]+off[1]]; });
  var ms = persp(SRC_CORNERS, spts);
  shadowFrame.style.transform = 'matrix3d(' + ms.join(',') + ')';
  shadowFrame.style.opacity = (0.28 + 0.34*facing).toFixed(3);
}
function wakePicture(){
  if (picLive) return;
  picLive = true;
  picImg.style.display = 'none';
  var f = document.createElement('iframe');
  f.id = 'picGame'; f.title = 'the frozen game, awake';
  f.srcdoc = __GATE__;
  picWrap.appendChild(f);
  document.getElementById('picBtn').textContent = 'Freeze the picture';
}
function freezePicture(){
  if (!picLive) return;
  picLive = false;
  var f = document.getElementById('picGame'); if (f) f.remove();
  picImg.style.display = 'block';
  document.getElementById('picBtn').textContent = 'Wake the picture';
}
picWrap.addEventListener('click', function(){
  if (!picLive && parseFloat(picWrap.dataset.w || 0) > 130) wakePicture();
});
var hud = document.getElementById('hud');
var note = document.createElement('div');
note.innerHTML = 'a picture hangs on the far wall — drag to face it, tap it when close to wake the game';
hud.appendChild(note);
var btn = document.createElement('button');
btn.id = 'picBtn'; btn.textContent = 'Wake the picture';
btn.onclick = function(){ picLive ? freezePicture() : wakePicture(); };
hud.appendChild(btn);

// --- Controls: motion skew, hold-pinch, double-tap enter ---
var modeLine = document.createElement('div');
modeLine.id = 'modeLine'; hud.appendChild(modeLine);
// Press-and-hold anywhere: after 260ms held still, vertical drag is pinch.
var holdTimer = 0, holdStart = null;
canvas.addEventListener('pointerdown', function(e){
  holdStart = {y: e.clientY, dist: QOS_CAM.dist, moved: 0};
  clearTimeout(holdTimer);
  holdTimer = setTimeout(function(){
    if (holdStart && holdStart.moved < 8){
      window.QOS_HOLDZOOM = true;
      modeLine.textContent = 'holding — slide up to pinch in, down to pinch out';
    }
  }, 260);
});
canvas.addEventListener('pointermove', function(e){
  if (!holdStart) return;
  if (window.QOS_HOLDZOOM){
    var dy = holdStart.y - e.clientY;
    QOS_CAM.dist = Math.max(2, Math.min(30, holdStart.dist * Math.exp(-dy/220)));
  } else {
    holdStart.moved = Math.max(holdStart.moved, Math.abs(e.clientY - holdStart.y));
  }
});
var lastMoved = 0;
function holdEnd(){ lastMoved = holdStart ? holdStart.moved : 0; holdStart = null; window.QOS_HOLDZOOM = false; clearTimeout(holdTimer); modeLine.textContent = ''; }
canvas.addEventListener('pointerup', holdEnd);
canvas.addEventListener('pointercancel', holdEnd);
// Motion sensors: tilt the phone to skew the view. Tap is the unlock.
var motionOn = false, mBase = null, mBtn = document.createElement('button');
mBtn.textContent = 'Motion skew: off';
mBtn.onclick = function(){
  function start(){
    motionOn = true; mBase = null; QOS_CAM.auto = false;
    mBtn.textContent = 'Motion skew: on';
    modeLine.textContent = 'tilt the phone to look — the view skews with it';
  }
  if (!motionOn){
    if (typeof DeviceOrientationEvent !== 'undefined' && DeviceOrientationEvent.requestPermission){
      DeviceOrientationEvent.requestPermission().then(function(r){ if (r === 'granted') start(); });
    } else if (typeof DeviceOrientationEvent !== 'undefined'){ start(); }
    else { modeLine.textContent = 'no motion sensor on this device'; }
  } else {
    motionOn = false; mBase = null; mBtn.textContent = 'Motion skew: off'; modeLine.textContent = '';
  }
};
hud.appendChild(mBtn);
window.addEventListener('deviceorientation', function(e){
  if (!motionOn || e.beta === null) return;
  if (!mBase){ mBase = {beta: e.beta, gamma: e.gamma, yaw: QOS_CAM.yaw, pitch: QOS_CAM.pitch}; return; }
  var ang = (screen.orientation && screen.orientation.angle) || 0;
  var dYaw, dPitch;
  if (ang === 90){ dYaw = (e.beta - mBase.beta); dPitch = (e.gamma - mBase.gamma); }
  else if (ang === -90 || ang === 270){ dYaw = -(e.beta - mBase.beta); dPitch = -(e.gamma - mBase.gamma); }
  else { dYaw = (e.gamma - mBase.gamma); dPitch = (e.beta - mBase.beta); }
  var tYaw = mBase.yaw + dYaw * 0.030;
  var tPitch = Math.max(-1.4, Math.min(1.4, mBase.pitch + dPitch * 0.020));
  QOS_CAM.yaw += (tYaw - QOS_CAM.yaw) * 0.35;
  QOS_CAM.pitch += (tPitch - QOS_CAM.pitch) * 0.35;
});
// Double tap anywhere: enter the picture. Double tap again: back to the wall, frozen.
var entered = false, enterLayer = null, lastTap = 0;
function enterPicture(){
  if (entered) return;
  entered = true;
  enterLayer = document.createElement('div');
  enterLayer.style.cssText = 'position:fixed;inset:0;z-index:40;background:#000';
  var f = document.createElement('iframe');
  f.style.cssText = 'width:100%;height:100%;border:0;display:block';
  f.src = __ENTER__;
  var back = document.createElement('button');
  back.textContent = '\u27f2 back to the wall';
  back.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:41;background:#1b2635;color:#e8ecf1;border:1px solid #3a4a5f;border-radius:8px;padding:8px 12px;font-size:14px';
  back.onclick = exitPicture;
  enterLayer.appendChild(f); enterLayer.appendChild(back);
  document.body.appendChild(enterLayer);
}
function exitPicture(){
  if (!entered) return;
  entered = false;
  if (enterLayer) enterLayer.remove(); enterLayer = null;
  freezePicture();
}
function tapAnywhere(){
  if (lastMoved > 10){ lastTap = 0; return; }
  var now = performance.now();
  if (now - lastTap < 320){ entered ? exitPicture() : enterPicture(); lastTap = 0; }
  else lastTap = now;
}
canvas.addEventListener('dblclick', function(){ entered ? exitPicture() : enterPicture(); });
canvas.addEventListener('pointerup', function(){ setTimeout(tapAnywhere, 0); });
</script>
"""
enter_url = (pathlib.Path.home() / 'workspace/records/git-digest-enter-2026-12-19/corrected-url.txt').read_text().strip()
sticker = STICKER.replace('__PIC__', json.dumps(pic_uri)).replace('__GATE__', json.dumps(gate).replace('</script', '<\\/script'))
sticker = sticker.replace('__ENTER__', json.dumps(enter_url))

# Camera bridge: expose yaw/pitch/dist/auto to the sticker script, and
# let a press-and-hold claim vertical drags as pinch before the viewer's
# own orbit handler sees them.
bridge_anchor = "let yaw=0.6, pitch=0.18, dist=7.0, shown=0, t0=performance.now();"
assert viewer.count(bridge_anchor) == 1
viewer = viewer.replace(bridge_anchor, bridge_anchor +
  "\nwindow.QOS_CAM={get yaw(){return yaw},set yaw(v){yaw=v},"
  "get pitch(){return pitch},set pitch(v){pitch=v},"
  "get dist(){return dist},set dist(v){dist=v},"
  "get auto(){return auto},set auto(v){auto=v}};", 1)
move_anchor = "canvas.addEventListener('pointermove',e=>{if(!dragging)return;"
assert viewer.count(move_anchor) == 1
viewer = viewer.replace(move_anchor,
  "canvas.addEventListener('pointermove',e=>{if(!dragging||window.QOS_HOLDZOOM)return;", 1)

anchor = "  requestAnimationFrame(frame);\n}"
assert viewer.count(anchor) == 1, viewer.count(anchor)
out = viewer.replace(anchor, "  drawSticker(eye,right,up,fwd,w,h,dpr);\n" + anchor, 1)
out = out.replace('</style>', CSS + '</style>', 1)
out = out.replace('</body>', DOM + sticker + '</body>', 1)
dest = HERE / 'playroom-sticker.html'
dest.write_text(out)
print('written:', dest, len(out), 'bytes')
