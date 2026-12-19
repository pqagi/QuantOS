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

// --- Software fallback renderer ---
// If WebGL2 never produced a context (Firefox driver paths, blocked
// GPUs), the room still renders: top splats as flat 2D squares,
// projected with the same camera maths, sorted far-to-near on move.
// The picture, shadow and enter layers are DOM and work unchanged.
(function(){
  function basis(cam){
    var eye = [cam.tx + cam.dist*Math.cos(cam.pitch)*Math.sin(cam.yaw),
               cam.ty + cam.dist*Math.sin(cam.pitch),
               cam.tz + cam.dist*Math.cos(cam.pitch)*Math.cos(cam.yaw)];
    var fwd = [cam.tx-eye[0], cam.ty-eye[1], cam.tz-eye[2]];
    var fl = Math.hypot(fwd[0], fwd[1], fwd[2]); fwd = fwd.map(function(v){ return v/fl; });
    var right = [fwd[2], 0, -fwd[0]]; var rl = Math.hypot(right[0], right[1], right[2]) || 1;
    right = right.map(function(v){ return v/rl; });
    var up = [right[1]*fwd[2]-right[2]*fwd[1], right[2]*fwd[0]-right[0]*fwd[2], right[0]*fwd[1]-right[1]*fwd[0]];
    return {eye: eye, right: right, up: up, fwd: fwd};
  }
  function startFallback(){
    if (window.__fbOn) return; window.__fbOn = true;
    var err = document.getElementById('err'); if (err) err.textContent = '';
    var raw = Uint8Array.from(atob(window.QOS_B64), function(ch){ return ch.charCodeAt(0); });
    var total = raw.length/32, N = Math.min(total, 20000);
    var f32 = new Float32Array(raw.buffer);
    var px = new Float32Array(N), py = new Float32Array(N), pz = new Float32Array(N);
    var sc = new Float32Array(N), cl = new Uint8Array(N*4);
    for (var i = 0; i < N; i++){
      px[i] = f32[i*8]; py[i] = -f32[i*8+1]; pz[i] = -f32[i*8+2];
      sc[i] = (f32[i*8+3] + f32[i*8+4] + f32[i*8+5])/3;
      for (var k = 0; k < 4; k++) cl[i*4+k] = raw[i*32+24+k];
    }
    var cv = document.createElement('canvas');
    cv.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;touch-action:none';
    document.body.insertBefore(cv, document.getElementById('hud'));
    var ctx = cv.getContext('2d');
    var cam = {tx: -0.3, ty: -0.8, tz: -1.1, yaw: 0.6, pitch: 0.18, dist: 7.0, auto: true};
    window.QOS_CAMX = cam;
    var dragging = false, lx = 0, ly = 0, pinchD = 0, dirty = true, lastSort = 0;
    var order = new Uint32Array(N);
    cv.addEventListener('pointerdown', function(e){ dragging = true; cam.auto = false; lx = e.clientX; ly = e.clientY; cv.setPointerCapture(e.pointerId); });
    cv.addEventListener('pointermove', function(e){
      if (!dragging) return;
      if (window.QOS_HOLDZOOM){ return; }
      cam.yaw -= (e.clientX-lx)*0.005; cam.pitch += (e.clientY-ly)*0.005;
      cam.pitch = Math.max(-1.4, Math.min(1.4, cam.pitch)); lx = e.clientX; ly = e.clientY; dirty = true;
    });
    cv.addEventListener('pointerup', function(){ dragging = false; });
    cv.addEventListener('wheel', function(e){ e.preventDefault(); cam.auto = false;
      cam.dist = Math.max(2, Math.min(30, cam.dist*(1 + Math.sign(e.deltaY)*0.08))); dirty = true; }, {passive: false});
    cv.addEventListener('touchmove', function(e){
      if (e.touches.length === 2){ e.preventDefault(); cam.auto = false;
        var d = Math.hypot(e.touches[0].clientX-e.touches[1].clientX, e.touches[0].clientY-e.touches[1].clientY);
        if (pinchD) { cam.dist = Math.max(2, Math.min(30, cam.dist*pinchD/d)); dirty = true; }
        pinchD = d; }
    }, {passive: false});
    cv.addEventListener('touchend', function(){ pinchD = 0; });
    cv.addEventListener('pointerup', function(){ setTimeout(tapAnywhere, 0); });
    var statEl = document.getElementById('stat');
    function draw(now){
      var dpr = Math.min(devicePixelRatio || 1, 2);
      var w = cv.clientWidth*dpr|0, h = cv.clientHeight*dpr|0;
      if (cv.width !== w || cv.height !== h){ cv.width = w; cv.height = h; dirty = true; }
      if (cam.auto && !dragging){ cam.yaw += 0.0012; dirty = true; }
      var b = basis(cam);
      if (dirty && now - lastSort > 120){
        lastSort = now; dirty = false;
        var depths = new Float32Array(N);
        for (var i = 0; i < N; i++) depths[i] = (px[i]-b.eye[0])*b.fwd[0] + (py[i]-b.eye[1])*b.fwd[1] + (pz[i]-b.eye[2])*b.fwd[2];
        var idx = Array.from({length: N}, function(_, i){ return i; });
        idx.sort(function(a, c){ return depths[c] - depths[a]; });
        for (var j = 0; j < N; j++) order[j] = idx[j];
        ctx.fillStyle = '#0b0e13'; ctx.fillRect(0, 0, w, h);
        var focal = h/(2*Math.tan(0.96/2));
        var drawn = 0;
        for (var j2 = 0; j2 < N; j2++){
          var i2 = order[j2];
          var dx = px[i2]-b.eye[0], dy = py[i2]-b.eye[1], dz = pz[i2]-b.eye[2];
          var cz = dx*b.fwd[0] + dy*b.fwd[1] + dz*b.fwd[2];
          if (cz < 0.3) continue;
          var cx = dx*b.right[0] + dy*b.right[1] + dz*b.right[2];
          var cy = dx*b.up[0] + dy*b.up[1] + dz*b.up[2];
          var sx = (cx*focal/cz + w/2), sy = (h/2 - cy*focal/cz);
          var s = Math.max(1, sc[i2]*focal/cz*1.6);
          if (sx < -s || sx > w+s || sy < -s || sy > h+s) continue;
          var a = cl[i2*4+3]/255;
          ctx.fillStyle = 'rgba(' + cl[i2*4] + ',' + cl[i2*4+1] + ',' + cl[i2*4+2] + ',' + (a*0.85).toFixed(3) + ')';
          ctx.fillRect(sx - s/2, sy - s/2, s, s);
          drawn++;
        }
        if (statEl) statEl.textContent = drawn.toLocaleString() + ' splats - software renderer (WebGL2 unavailable in this browser)';
      }
      if (window.drawSticker) drawSticker(b.eye, b.right, b.up, b.fwd, w, h, dpr);
      requestAnimationFrame(draw);
    }
    requestAnimationFrame(draw);
  }
  setTimeout(function(){
    if (location.hash.indexOf('fallback') >= 0 || sessionStorage.qosCtxLost || !window.QOS_GL) startFallback();
  }, 900);
})();

// --- Boot line + kicks: name the GPU, re-kick the sort whenever the
// page's visibility or size settles after a cold load. ---
(function(){
  var line = document.createElement('div');
  try {
    var g = window.QOS_GL, rn = 'unknown';
    if (g){
      var ext = g.getExtension('WEBGL_debug_renderer_info');
      rn = ext ? g.getParameter(ext.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER);
      line.textContent = 'graphics: ' + g.getParameter(g.VERSION) + ' - ' + rn;
    } else line.textContent = 'graphics: no context';
  } catch (e) { line.textContent = 'graphics: probe failed'; }
  hud.appendChild(line);
  function kick(){ if (window.QOS_KICK) QOS_KICK(); }
  addEventListener('load', kick);
  addEventListener('resize', kick);
  document.addEventListener('visibilitychange', function(){ if (!document.hidden) kick(); });
  setTimeout(kick, 600); setTimeout(kick, 2000);
})();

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
  enterLayer.style.cssText = 'position:fixed;inset:0;z-index:40;background:rgba(5,8,12,.92);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px';
  var head = document.createElement('div');
  head.textContent = 'the tv — choose a game';
  head.style.cssText = 'color:#e8ecf1;font-family:system-ui,sans-serif;font-size:17px;margin-bottom:6px';
  enterLayer.appendChild(head);
  function choice(label, fn){
    var b = document.createElement('button');
    b.textContent = label;
    b.style.cssText = 'width:78vw;max-width:340px;padding:18px 14px;font-size:19px;background:#1b2635;color:#e8ecf1;border:1px solid #3a4a5f;border-radius:12px';
    b.onclick = fn;
    enterLayer.appendChild(b);
  }
  choice('\u{1F6AA} The Gate', function(){ enterWith('gate'); });
  choice('\u{1F309} Bridge Run \u{1F697}', function(){ enterWith('bridge'); });
  var back0 = document.createElement('button');
  back0.textContent = '\u27f2 back to the wall';
  back0.style.cssText = 'margin-top:8px;background:none;border:0;color:#9fb2c8;font-size:15px';
  back0.onclick = exitPicture;
  enterLayer.appendChild(back0);
  document.body.appendChild(enterLayer);
}
function enterWith(which){
  if (!enterLayer) return;
  enterLayer.innerHTML = '';
  enterLayer.style.background = '#000';
  enterLayer.style.display = 'block';
  var f = document.createElement('iframe');
  f.style.cssText = 'width:100%;height:100%;border:0;display:block';
  if (which === 'bridge'){ f.src = __BRIDGE__; f.setAttribute('allow', 'accelerometer;gyroscope;magnetometer'); }
  else { f.srcdoc = __GATE__; }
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
bridge_url = (pathlib.Path.home() / 'workspace/records/git-digest-tv-2026-12-19/shortened-url.txt').read_text().strip()
sticker = STICKER.replace('__PIC__', json.dumps(pic_uri))
for _tok in ('dist', 'auto', 'yaw', 'pitch'):
    sticker = sticker.replace('QOS_CAM.' + _tok, 'CAM().' + _tok)
sticker = sticker.replace('"use strict";', '"use strict";\nfunction CAM(){ return window.QOS_CAM || window.QOS_CAMX; }', 1).replace('__GATE__', json.dumps(gate).replace('</script', '<\\/script'))
sticker = sticker.replace('__ENTER__', json.dumps(enter_url))
sticker = sticker.replace('__BRIDGE__', json.dumps(bridge_url))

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


# --- Boot hardening (2026-12-19, his field report) ---
# Chrome Android: cold load black, reload/mode-switch fixes it.
# Firefox Android: never starts. Trap every error into the HUD, guard
# the graphics context, expose a kick that forces a re-sort, and print
# the GPU line so the failing stage names itself.
trap_anchor = '<div id="err"></div></div>'
assert viewer.count(trap_anchor) == 1
viewer = viewer.replace(trap_anchor, trap_anchor +
  "<script>window.__errs=[];addEventListener('error',function(e){"
  "__errs.push(e.message);var d=document.getElementById('err');"
  "if(d)d.textContent='\\u26a0 '+e.message;});</script>", 1)
gl_anchor = "if(!gl){document.getElementById('err').textContent='WebGL2 unavailable in this browser.';throw 0;}"
assert viewer.count(gl_anchor) == 1
viewer = viewer.replace(gl_anchor, gl_anchor +
  "\ncanvas.addEventListener('webglcontextlost',function(e){e.preventDefault();"
  "document.getElementById('err').textContent='graphics context lost - restoring';});"
  "\ncanvas.addEventListener('webglcontextrestored',function(){"
  "sessionStorage.qosCtxLost=1;if(!sessionStorage.qosCtxReload){sessionStorage.qosCtxReload=1;location.reload();}});", 1)
bridge2_anchor = "get auto(){return auto},set auto(v){auto=v}};"
assert viewer.count(bridge2_anchor) == 1
b64_anchor = 'const B64 = "'
assert viewer.count(b64_anchor) == 1
viewer = viewer.replace(b64_anchor, 'const B64 = window.QOS_B64 = "', 1)
viewer = viewer.replace(bridge2_anchor, bridge2_anchor +
  "\nwindow.QOS_KICK=function(){sortedFor='';lastSort=0;};window.QOS_GL=gl;", 1)

anchor = "  requestAnimationFrame(frame);\n}"
assert viewer.count(anchor) == 1, viewer.count(anchor)
out = viewer.replace(anchor, "  if (window.drawSticker) drawSticker(eye,right,up,fwd,w,h,dpr);\n" + anchor, 1)
out = out.replace('</style>', CSS + '</style>', 1)
out = out.replace('</body>', DOM + sticker + '</body>', 1)
dest = HERE / 'playroom-sticker.html'
dest.write_text(out)
print('written:', dest, len(out), 'bytes')
