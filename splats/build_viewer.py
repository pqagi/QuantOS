#!/usr/bin/env python3
"""Embed the top-N importance-ordered playroom splats into a standalone
WebGL2 viewer. Progressive reveal follows the file order, which is the
stream order: most important Gaussian first."""
import base64, pathlib

SRC = pathlib.Path.home() / "workspace/records/splat-playroom/playroom-stream.splat"
OUT = pathlib.Path(__file__).parent / "playroom-splat-viewer.html"
N = 80_000

data = SRC.read_bytes()[: N * 32]
assert len(data) == N * 32
b64 = base64.b64encode(data).decode()

html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Playroom — Gaussian splat stream</title>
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
<div id="hud"><b>Playroom — real trained splats</b><br>
<span id="stat">streaming…</span><br>
drag to orbit · pinch or scroll to zoom<br>
<button id="replay">Replay stream</button><button id="reset">Reset view</button>
<div id="err"></div></div>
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
const bPos=buf(new Float32Array(N*3),1,3,gl.FLOAT,false,1);
const bScl=buf(new Float32Array(N*3),2,3,gl.FLOAT,false,1);
const bCol=buf(new Uint8Array(N*4),3,4,gl.UNSIGNED_BYTE,true,1);
const bRot=buf(new Float32Array(N*4),4,4,gl.FLOAT,false,1);
const bRank=buf(new Float32Array(N),5,1,gl.FLOAT,false,1);

// Depth sort (counting sort) into instance buffers, throttled.
const order=new Uint32Array(N), depths=new Float32Array(N);
const sPos=new Float32Array(N*3), sScl=new Float32Array(N*3);
const sCol=new Uint8Array(N*4), sRot=new Float32Array(N*4), sRank=new Float32Array(N);
let sortedFor='';
function resort(eye,fwd){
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
    sRot.set(rot.subarray(i*4,i*4+4),j*4); sRank[j]=i/N;
  }
  for(const [b,d] of [[bPos,sPos],[bScl,sScl],[bCol,sCol],[bRot,sRot],[bRank,sRank]]){
    gl.bindBuffer(gl.ARRAY_BUFFER,b); gl.bufferSubData(gl.ARRAY_BUFFER,0,d);
  }
}

// Camera: orbit around the room centre.
const target=[-0.3,-0.8,-1.1];
let yaw=0.6, pitch=0.18, dist=7.0, shown=0, t0=performance.now();
let dragging=false,lastX=0,lastY=0,pinchD=0,lastSort=0,auto=true;
function reset(){yaw=0.6;pitch=0.18;dist=7.0;auto=true;}
document.getElementById('reset').onclick=reset;
document.getElementById('replay').onclick=()=>{t0=performance.now();shown=0;};
canvas.addEventListener('pointerdown',e=>{dragging=true;auto=false;
  lastX=e.clientX;lastY=e.clientY;canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!dragging)return;
  yaw-=(e.clientX-lastX)*0.005; pitch+=(e.clientY-lastY)*0.005;
  pitch=Math.max(-1.4,Math.min(1.4,pitch)); lastX=e.clientX;lastY=e.clientY;});
canvas.addEventListener('pointerup',()=>dragging=false);
canvas.addEventListener('wheel',e=>{e.preventDefault();auto=false;
  dist=Math.max(2,Math.min(30,dist*(1+Math.sign(e.deltaY)*0.08)));},{passive:false});
canvas.addEventListener('touchmove',e=>{
  if(e.touches.length===2){e.preventDefault();auto=false;
    const d=Math.hypot(e.touches[0].clientX-e.touches[1].clientX,
                       e.touches[0].clientY-e.touches[1].clientY);
    if(pinchD) dist=Math.max(2,Math.min(30,dist*pinchD/d));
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
  shown=Math.floor(N*(1-Math.pow(1-p,2)));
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
  const key=yaw.toFixed(2)+'/'+pitch.toFixed(2);
  if(key!==sortedFor && now-lastSort>160){resort(eye,fwd);sortedFor=key;lastSort=now;}
  const focalY=h/(2*Math.tan(0.96/2));
  gl.uniformMatrix4fv(uView,false,view);
  gl.uniform2f(uFocal,focalY,focalY);
  gl.uniform2f(uVp,w,h);
  gl.clearColor(0.043,0.055,0.075,1); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
  gl.disable(gl.DEPTH_TEST);
  // Reveal by stream rank in the shader; buffers stay depth-sorted.
  gl.uniform1f(uReveal, shown/N);
  gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,N);
  stat.textContent = shown.toLocaleString()+' / '+N.toLocaleString()+
    ' splats'+(p<1?' streaming…':' — top of the 350k stream set');
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
</script></body></html>
"""
html = html.replace("__B64__", b64)
OUT.write_text(html)
print(OUT, len(html))
