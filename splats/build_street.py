#!/usr/bin/env python3
"""Build the QuantOS form of the street splat scene.

Input:  a .splat file of 32-byte records (position xyz f32, scale xyz
        f32, colour rgba u8, rotation quaternion 4 x u8, 128-centred),
        in any order.
Output, beside this script:
  ../data/street-stream.splat   the records sorted by importance
        (alpha x volume, descending) -- the stream set.
  chunks/street-NN.b62          the stream set in the repo chunk
        format: blocks of 512 records (16,384 bytes); each block is
        one line of big-number base62 (alphabet 0-9A-Za-z, one
        leading '0' per leading 0x00 byte, per url.md section 2);
        57 lines per file, the last file's last line holds the
        remainder. Concatenating the decoded lines in file order
        reproduces the stream set exactly.
  street-splat-viewer.html      a self-contained viewer: the top
        80,000 records of the stream set embedded as base64,
        following build_viewer.py.
  street-topology.html          the topology frame for layered
        packages: the same viewer, but it loads the chunk files
        itself, in stream order, decoding each 512-record line as it
        arrives and revealing in stream order.
"""
import base64, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).parent
SRC = HERE.parent / "data" / "street-full.splat"
STREAM = HERE.parent / "data" / "street-stream.splat"
CHUNK_DIR = HERE / "chunks"
VIEWER_OUT = HERE / "street-splat-viewer.html"
TOPOLOGY_OUT = HERE / "street-topology.html"

RECORDS_PER_LINE = 512
LINES_PER_FILE = 57
EMBED_N = 80_000
B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
POW62_19 = 62 ** 19


def b62_encode_block(block: bytes) -> str:
    """One block -> one base62 line (big number, url.md section 2)."""
    zeros = 0
    for byte in block:
        if byte == 0:
            zeros += 1
        else:
            break
    n = int.from_bytes(block, "big")
    if n == 0:
        return "0" * max(zeros, 1)
    groups = []
    while n:
        n, r = divmod(n, POW62_19)
        groups.append(r)
    # render each 62**19 group as exactly 19 base62 digits, top group unpadded
    def render(v, width):
        out = []
        for _ in range(width):
            v, r = divmod(v, 62)
            out.append(B62[r])
        return "".join(reversed(out))
    top = groups[-1]
    top_digits = []
    v = top
    if v == 0:
        top_digits = ["0"]
    while v:
        v, r = divmod(v, 62)
        top_digits.append(B62[r])
    text = "".join(reversed(top_digits))
    for g in reversed(groups[:-1]):
        text += render(g, 19)
    return "0" * zeros + text


def main():
    raw = SRC.read_bytes()
    assert len(raw) % 32 == 0, "input is not a whole number of records"
    n = len(raw) // 32
    rec = np.frombuffer(raw, dtype=np.uint8).reshape(n, 32)
    f32 = np.frombuffer(raw, dtype="<f4").reshape(n, 8)
    scale = f32[:, 3:6].astype(np.float64)
    alpha = rec[:, 27].astype(np.float64) / 255.0
    importance = alpha * (scale[:, 0] * scale[:, 1] * scale[:, 2])

    violations = int(np.sum(importance[:-1] < importance[1:]))
    print(f"records: {n}")
    print(f"input order: importance violations (i < i+1): {violations}")
    print(f"zero alpha: {int(np.sum(rec[:, 27] == 0))}, "
          f"zero importance: {int(np.sum(importance == 0))}")

    order = np.argsort(-importance, kind="stable")
    sorted_rec = rec[order]
    STREAM.parent.mkdir(parents=True, exist_ok=True)
    sorted_rec.tofile(STREAM)
    print(f"stream set: {n} records -> {STREAM} ({n * 32} bytes)")

    # ---- chunks ----
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    stream_bytes = sorted_rec.tobytes()
    blocks = [stream_bytes[i * 16384:(i + 1) * 16384]
              for i in range((len(stream_bytes) + 16383) // 16384)]
    lines = [b62_encode_block(b) for b in blocks]
    files = [lines[i:i + LINES_PER_FILE]
             for i in range(0, len(lines), LINES_PER_FILE)]
    for fi, flines in enumerate(files):
        p = CHUNK_DIR / f"street-{fi:02d}.b62"
        p.write_text("\n".join(flines))
        print(f"chunk {p.name}: {len(flines)} lines, {p.stat().st_size} bytes")
    total_b62 = sum((CHUNK_DIR / f"street-{fi:02d}.b62").stat().st_size
                    for fi in range(len(files)))
    print(f"chunks: {len(files)} files, {total_b62} bytes total")

    # ---- self-contained viewer (top EMBED_N embedded as base64) ----
    data = stream_bytes[: EMBED_N * 32]
    assert len(data) == EMBED_N * 32
    b64 = base64.b64encode(data).decode()
    html = VIEWER_TEMPLATE.replace("__B64__", b64)
    VIEWER_OUT.write_text(html)
    print(f"viewer: {VIEWER_OUT} ({len(html)} bytes, top {EMBED_N} embedded)")

    # ---- topology viewer (loads the chunks itself) ----
    topo = (TOPOLOGY_TEMPLATE
            .replace("__TOTAL__", str(n))
            .replace("__CHUNKS__", str(len(files))))
    TOPOLOGY_OUT.write_text(topo)
    print(f"topology: {TOPOLOGY_OUT} ({len(topo)} bytes, "
          f"loads {len(files)} chunk files)")


# The viewer body shared by both pages: the repo viewer from
# build_viewer.py (WebGL2, full covariance projection, counting-sort
# depth sort, rank + reveal progressive streaming), with the street
# scene's camera framing and provenance line.
VIEWER_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Street — Gaussian splat stream</title>
<style>
html,body{margin:0;height:100%;background:#0b0e13;color:#e8ecf1;font-family:system-ui,sans-serif;overflow:hidden}
canvas{display:block;width:100%;height:100%;touch-action:none}
#hud{position:fixed;left:12px;top:12px;background:rgba(10,14,20,.72);border:1px solid #2a3442;
border-radius:12px;padding:10px 12px;font-size:14px;line-height:1.45;max-width:78vw}
#hud b{font-size:15px}
button{background:#1b2635;color:#e8ecf1;border:1px solid #3a4a5f;border-radius:8px;
padding:6px 10px;margin:6px 6px 0 0;font-size:13px}
#err{color:#ff9c9c}
</style></head><body>
<canvas id="c"></canvas>
<div id="hud"><b>Street — real trained splats</b><br>
<span id="stat">streaming…</span><br>
drag to orbit · pinch or scroll to zoom<br>
<button id="replay">Replay stream</button><button id="reset">Reset view</button>
<div id="err"></div><div style="font-size:11px;opacity:.8;margin-top:6px">Street scene: <a style="color:#cfe0f5" href="https://huggingface.co/datasets/cfahlgren1/tesla-fsd-street-splat">cfahlgren1/tesla-fsd-street-splat</a> · CC BY 4.0</div></div>
<script>
"use strict";
const B64 = "__B64__";
const raw = Uint8Array.from(atob(B64), ch => ch.charCodeAt(0));
const N = raw.length / 32;
const f32 = new Float32Array(raw.buffer);
// Per-splat fields, decoded once. View space flips y/z (COLMAP -> viewer).
const pos = new Float32Array(N*3), scl = new Float32Array(N*3);
const col = new Uint8Array(N*4), rot = new Float32Array(N*4);
for (let i=0;i<N;i++){
  pos[i*3]=f32[i*8]; pos[i*3+1]=-f32[i*8+1]; pos[i*3+2]=-f32[i*8+2];
  scl[i*3]=f32[i*8+3]; scl[i*3+1]=f32[i*8+4]; scl[i*3+2]=f32[i*8+5];
  for(let k=0;k<4;k++) col[i*4+k]=raw[i*32+24+k];
  let w=(raw[i*32+28]-128)/128, x=(raw[i*32+29]-128)/128,
      y=(raw[i*32+30]-128)/128, z=(raw[i*32+31]-128)/128;
  // Flip y/z axes: quaternion under diag(1,-1,-1) conjugation.
  const l=Math.hypot(w,x,y,z)||1;
  rot[i*4]=w/l; rot[i*4+1]=x/l; rot[i*4+2]=-y/l; rot[i*4+3]=-z/l;
}
__RENDER_CORE__
</script></body></html>
"""

# The render core shared by both viewers: shaders, buffers, counting
# sort, camera, frame loop. The topology viewer differs only in where
# pos/scl/col/rot come from and in drawing `loaded` of TOTAL records.
RENDER_CORE = r"""
const canvas=document.getElementById('c'), stat=document.getElementById('stat');
const gl=canvas.getContext('webgl2',{antialias:false,alpha:false});
if(!gl){document.getElementById('err').textContent='WebGL2 unavailable in this browser.';throw 0;}

const VS=`#version 300 es
layout(location=0) in vec2 corner;
layout(location=1) in vec3 iPos;
layout(location=2) in vec3 iScale;
layout(location=3) in vec4 iCol;
layout(location=4) in vec4 iRot;
layout(location=5) in float iRank;
uniform mat4 view; uniform vec2 focal; uniform vec2 viewport; uniform float reveal;
out vec4 vCol; out vec2 vP;
void main(){
  vec4 cam = view * vec4(iPos,1.0);
  float w= iRot.x, x=iRot.y, y=iRot.z, z=iRot.w;
  mat3 R = mat3(
    1.0-2.0*(y*y+z*z), 2.0*(x*y+w*z),     2.0*(x*z-w*y),
    2.0*(x*y-w*z),     1.0-2.0*(x*x+z*z), 2.0*(y*z+w*x),
    2.0*(x*z+w*y),     2.0*(y*z-w*x),     1.0-2.0*(x*x+y*y));
  mat3 M = R * mat3(iScale.x,0.,0., 0.,iScale.y,0., 0.,0.,iScale.z);
  mat3 Sigma = M * transpose(M);
  mat3 W = mat3(view);
  float t = max(cam.z, 0.1);
  mat3 J = mat3(focal.x/t,0.,0., 0.,focal.y/t,0.,
                -focal.x*cam.x/(t*t), -focal.y*cam.y/(t*t), 0.);
  mat3 cov = J * W * Sigma * transpose(W) * transpose(J);
  float a=cov[0][0]+0.3, b=cov[0][1], c=cov[1][1]+0.3;
  float mid=0.5*(a+c), det=a*c-b*b;
  float disc=sqrt(max(mid*mid-det,0.0));
  float l1=mid+disc, l2=max(mid-disc,0.0);
  vec2 e1 = abs(b)>1e-6 ? normalize(vec2(b,l1-a)) : vec2(1.,0.);
  vec2 e2 = vec2(-e1.y,e1.x);
  vec2 axes = 3.0*vec2(sqrt(l1),sqrt(l2));
  vec2 offset = corner.x*e1*axes.x + corner.y*e2*axes.y;
  vec2 ndc = vec2(cam.x*focal.x/t, cam.y*focal.y/t) / (0.5*viewport);
  gl_Position = vec4(ndc + 2.0*offset/viewport, 0.0, 1.0);
  if (cam.z < 0.1 || axes.x > viewport.x || iRank > reveal) gl_Position = vec4(2.,2.,2.,1.);
  vP = corner * 3.0;
  vCol = vec4(iCol.rgb, iCol.a);
}`;
const FS=`#version 300 es
precision highp float;
in vec4 vCol; in vec2 vP; out vec4 outCol;
void main(){
  float g = exp(-0.5*dot(vP,vP));
  float a = min(0.99, vCol.a*g);
  if (a < 1.0/255.0) discard;
  outCol = vec4(vCol.rgb*a, a);
}`;
function shader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));return s;}
const prog=gl.createProgram();
gl.attachShader(prog,shader(gl.VERTEX_SHADER,VS));
gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(prog); gl.useProgram(prog);
const uView=gl.getUniformLocation(prog,'view'),
      uFocal=gl.getUniformLocation(prog,'focal'),
      uVp=gl.getUniformLocation(prog,'viewport'),
      uReveal=gl.getUniformLocation(prog,'reveal');

const vao=gl.createVertexArray(); gl.bindVertexArray(vao);
function buf(data,loc,size,type,norm,divisor){
  const b=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,b);
  gl.bufferData(gl.ARRAY_BUFFER,data,divisor?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc,size,type,norm,0,0);
  if(divisor) gl.vertexAttribDivisor(loc,1);
  return b;
}
buf(new Float32Array([-1,-1,1,-1,-1,1,1,1]),0,2,gl.FLOAT,false,0);
const bPos=buf(new Float32Array(TOTAL*3),1,3,gl.FLOAT,false,1);
const bScl=buf(new Float32Array(TOTAL*3),2,3,gl.FLOAT,false,1);
const bCol=buf(new Uint8Array(TOTAL*4),3,4,gl.UNSIGNED_BYTE,true,1);
const bRot=buf(new Float32Array(TOTAL*4),4,4,gl.FLOAT,false,1);
const bRank=buf(new Float32Array(TOTAL),5,1,gl.FLOAT,false,1);

// Depth sort (counting sort) into instance buffers, throttled.
const order=new Uint32Array(TOTAL), depths=new Float32Array(TOTAL);
const sPos=new Float32Array(TOTAL*3), sScl=new Float32Array(TOTAL*3);
const sCol=new Uint8Array(TOTAL*4), sRot=new Float32Array(TOTAL*4), sRank=new Float32Array(TOTAL);
let sortedFor='';
function resort(eye,fwd){
  const N=loaded;
  let mn=1e9,mx=-1e9;
  for(let i=0;i<N;i++){
    const d=(pos[i*3]-eye[0])*fwd[0]+(pos[i*3+1]-eye[1])*fwd[1]+(pos[i*3+2]-eye[2])*fwd[2];
    depths[i]=d; if(d<mn)mn=d; if(d>mx)mx=d;
  }
  const B=4096, cnt=new Uint32Array(B+1), span=(mx-mn)||1;
  for(let i=0;i<N;i++) cnt[Math.min(B-1,((depths[i]-mn)/span*B)|0)+1]++;
  for(let b=0;b<B;b++) cnt[b+1]+=cnt[b];
  for(let i=0;i<N;i++) order[cnt[Math.min(B-1,((depths[i]-mn)/span*B)|0)]++]=i;
  // order is near->far; blending needs far->near, so fill reversed.
  for(let j=0;j<N;j++){
    const i=order[N-1-j];
    sPos.set(pos.subarray(i*3,i*3+3),j*3);
    sScl.set(scl.subarray(i*3,i*3+3),j*3);
    sCol.set(col.subarray(i*4,i*4+4),j*4);
    sRot.set(rot.subarray(i*4,i*4+4),j*4); sRank[j]=i/TOTAL;
  }
  for(const [b,d] of [[bPos,sPos],[bScl,sScl],[bCol,sCol],[bRot,sRot],[bRank,sRank]]){
    gl.bindBuffer(gl.ARRAY_BUFFER,b); gl.bufferSubData(gl.ARRAY_BUFFER,0,d);
  }
}

// Camera: orbit around the street centre (framing from the scene's
// normalised bounds).
const target=[0.046,-0.02,-0.173];
let yaw=0.6, pitch=0.62, dist=1.75, shown=0, t0=performance.now();
let dragging=false,lastX=0,lastY=0,pinchD=0,lastSort=0,auto=true;
function reset(){yaw=0.6;pitch=0.62;dist=1.75;auto=true;}
document.getElementById('reset').onclick=reset;
document.getElementById('replay').onclick=()=>{t0=performance.now();shown=0;};
canvas.addEventListener('pointerdown',e=>{dragging=true;auto=false;
  lastX=e.clientX;lastY=e.clientY;canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!dragging)return;
  yaw-=(e.clientX-lastX)*0.005; pitch+=(e.clientY-lastY)*0.005;
  pitch=Math.max(-1.4,Math.min(1.4,pitch)); lastX=e.clientX;lastY=e.clientY;});
canvas.addEventListener('pointerup',()=>dragging=false);
canvas.addEventListener('wheel',e=>{e.preventDefault();auto=false;
  dist=Math.max(0.15,Math.min(6,dist*(1+Math.sign(e.deltaY)*0.08)));},{passive:false});
canvas.addEventListener('touchmove',e=>{
  if(e.touches.length===2){e.preventDefault();auto=false;
    const d=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,
                       e.touches[0].clientY-e.touches[1].clientY);
    if(pinchD) dist=Math.max(0.15,Math.min(6,dist*pinchD/d));
    pinchD=d;}
},{passive:false});
canvas.addEventListener('touchend',()=>pinchD=0);

function frame(now){
  const dpr=Math.min(devicePixelRatio||1,2);
  const w=canvas.clientWidth*dpr|0, h=canvas.clientHeight*dpr|0;
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
  gl.viewport(0,0,w,h);
  if(auto && !dragging) yaw+=0.0012;
  // Progressive reveal in stream (importance) order over ~3.5s.
  const p=Math.min(1,(now-t0)/3500);
  shown=Math.min(loaded, Math.floor(TOTAL*(1-Math.pow(1-p,2))));
  const eye=[target[0]+dist*Math.cos(pitch)*Math.sin(yaw),
             target[1]+dist*Math.sin(pitch),
             target[2]+dist*Math.cos(pitch)*Math.cos(yaw)];
  const fwd=[target[0]-eye[0],target[1]-eye[1],target[2]-eye[2]];
  const fl=Math.hypot(...fwd); fwd.forEach((v,i)=>fwd[i]=v/fl);
  const right=[fwd[2],0,-fwd[0]]; const rl=Math.hypot(...right)||1;
  right.forEach((v,i)=>right[i]=v/rl);
  const up=[right[1]*fwd[2]-right[2]*fwd[1],
            right[2]*fwd[0]-right[0]*fwd[2],
            right[0]*fwd[1]-right[1]*fwd[0]];
  // View matrix rows: right, up, fwd (camera looks down +z in shader).
  const view=new Float32Array([
    right[0],up[0],fwd[0],0, right[1],up[1],fwd[1],0,
    right[2],up[2],fwd[2],0,
    -(right[0]*eye[0]+right[1]*eye[1]+right[2]*eye[2]),
    -(up[0]*eye[0]+up[1]*eye[1]+up[2]*eye[2]),
    -(fwd[0]*eye[0]+fwd[1]*eye[1]+fwd[2]*eye[2]),1]);
  const key=yaw.toFixed(2)+'/'+pitch.toFixed(2)+'/'+loaded;
  if(loaded && key!==sortedFor && now-lastSort>160){resort(eye,fwd);sortedFor=key;lastSort=now;}
  const focalY=h/(2*Math.tan(0.96/2));
  gl.uniformMatrix4fv(uView,false,view);
  gl.uniform2f(uFocal,focalY,focalY);
  gl.uniform2f(uVp,w,h);
  gl.clearColor(0.043,0.055,0.075,1); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
  gl.disable(gl.DEPTH_TEST);
  // Reveal by stream rank in the shader; buffers stay depth-sorted.
  gl.uniform1f(uReveal, TOTAL?shown/TOTAL:0);
  if(loaded) gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,loaded);
  stat.textContent = shown.toLocaleString()+' / '+TOTAL.toLocaleString()+
    ' splats'+(loaded<TOTAL?' streaming…':'__SUFFIX__');
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
"""

# The embedded viewer: everything already loaded.
EMBED_LOADED = "const TOTAL = N; const loaded = N;\n"

# The topology viewer: fetch the chunk files in stream order, decode
# each 512-record base62 line as it arrives, append the records, and
# let the render core reveal what has landed.
TOPOLOGY_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Street — Gaussian splat stream</title>
<style>
html,body{margin:0;height:100%;background:#0b0e13;color:#e8ecf1;font-family:system-ui,sans-serif;overflow:hidden}
canvas{display:block;width:100%;height:100%;touch-action:none}
#hud{position:fixed;left:12px;top:12px;background:rgba(10,14,20,.72);border:1px solid #2a3442;
border-radius:12px;padding:10px 12px;font-size:14px;line-height:1.45;max-width:78vw}
#hud b{font-size:15px}
button{background:#1b2635;color:#e8ecf1;border:1px solid #3a4a5f;border-radius:8px;
padding:6px 10px;margin:6px 6px 0 0;font-size:13px}
#err{color:#ff9c9c}
</style></head><body>
<canvas id="c"></canvas>
<div id="hud"><b>Street — real trained splats</b><br>
<span id="stat">streaming…</span><br>
drag to orbit · pinch or scroll to zoom<br>
<button id="replay">Replay stream</button><button id="reset">Reset view</button>
<div id="err"></div><div style="font-size:11px;opacity:.8;margin-top:6px">Street scene: <a style="color:#cfe0f5" href="https://huggingface.co/datasets/cfahlgren1/tesla-fsd-street-splat">cfahlgren1/tesla-fsd-street-splat</a> · CC BY 4.0</div></div>
<script>
"use strict";
// Topology frame: the stream set lives in chunk files (chunks/
// street-NN.b62), 57 lines per file, each line the big-number base62
// of one 512-record block (url.md section 2). Chunks are fetched in
// stream order; records are appended as they land and revealed in
// stream (importance) order by the render core below.
const TOTAL = __TOTAL__, CHUNKS = __CHUNKS__;
const raw = new Uint8Array(TOTAL*32);
const f32 = new Float32Array(raw.buffer);
const pos = new Float32Array(TOTAL*3), scl = new Float32Array(TOTAL*3);
const col = new Uint8Array(TOTAL*4), rot = new Float32Array(TOTAL*4);
let loaded = 0;
const B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
const B62V = {}; for (let i=0;i<62;i++) B62V[B62[i]] = BigInt(i);
const POW62 = []; for (let i=0;i<=8;i++) POW62.push(62n ** BigInt(i));
function b62dec(line){
  let zeros = 0;
  while (zeros < line.length && line.charCodeAt(zeros) === 48) zeros++;
  let n = 0n;
  for (let i = zeros; i < line.length; i += 8){
    const g = line.slice(i, i + 8);
    let v = 0n;
    for (let j = 0; j < g.length; j++) v = v * 62n + B62V[g[j]];
    n = n * POW62[g.length] + v;
  }
  if (n === 0n) return new Uint8Array(zeros);
  let hex = n.toString(16);
  if (hex.length % 2) hex = '0' + hex;
  const nb = hex.length / 2;
  const out = new Uint8Array(zeros + nb);
  for (let i = 0; i < nb; i++) out[zeros + i] = parseInt(hex.slice(i*2, i*2+2), 16);
  return out;
}
function addRecords(bytes){
  const from = loaded, count = bytes.length / 32;
  raw.set(bytes, from*32);
  // Per-splat fields for the new range. View space flips y/z.
  for (let i=from;i<from+count;i++){
    pos[i*3]=f32[i*8]; pos[i*3+1]=-f32[i*8+1]; pos[i*3+2]=-f32[i*8+2];
    scl[i*3]=f32[i*8+3]; scl[i*3+1]=f32[i*8+4]; scl[i*3+2]=f32[i*8+5];
    for(let k=0;k<4;k++) col[i*4+k]=raw[i*32+24+k];
    let w=(raw[i*32+28]-128)/128, x=(raw[i*32+29]-128)/128,
        y=(raw[i*32+30]-128)/128, z=(raw[i*32+31]-128)/128;
    // Flip y/z axes: quaternion under diag(1,-1,-1) conjugation.
    const l=Math.hypot(w,x,y,z)||1;
    rot[i*4]=w/l; rot[i*4+1]=x/l; rot[i*4+2]=-y/l; rot[i*4+3]=-z/l;
  }
  loaded += count;
}
async function loadChunks(){
  const err = document.getElementById('err');
  for (let c = 0; c < CHUNKS; c++){
    const name = 'chunks/street-' + String(c).padStart(2, '0') + '.b62';
    try {
      const r = await fetch(name);
      if (!r.ok) throw new Error(name + ': HTTP ' + r.status);
      const text = await r.text();
      for (const line of text.split('\\n')){
        if (line) addRecords(b62dec(line));
      }
    } catch (e) {
      err.textContent = 'stream stopped: ' + e.message;
      return;
    }
  }
}
__RENDER_CORE__
loadChunks();
</script></body></html>
"""

VIEWER_TEMPLATE = (VIEWER_TEMPLATE
                   .replace("__RENDER_CORE__", EMBED_LOADED + RENDER_CORE)
                   .replace("__SUFFIX__", " — top of the 700k stream set"))
TOPOLOGY_TEMPLATE = (TOPOLOGY_TEMPLATE
                     .replace("__RENDER_CORE__", RENDER_CORE)
                     .replace("__SUFFIX__",
                              " — the 700k stream set, top of the 2.67M street splats"))

if __name__ == "__main__":
    main()
