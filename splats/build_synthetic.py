#!/usr/bin/env python3
"""Build the synthetic street splat for QuantOS.

A procedurally generated toy street scene -- two crossing roads with
dashed centre lines and zebra crossings, pavements, grey building
blocks, green plots with trees, and one red car at the junction --
emitted as gaussian splat records in the repo format (the chunked
form recovered in the street build, see ../../street-splat-quantos):

  ../data/synthetic-stream.splat  records sorted by importance
        (alpha x volume, descending) -- the stream set.
  chunks/synthetic-NN.b62         blocks of 512 records (16,384
        bytes); each block is one line of big-number base62
        (alphabet 0-9A-Za-z, one leading '0' per leading 0x00 byte,
        per url.md section 2); 57 lines per file.
  synthetic-topology.html         the topology frame: the repo
        viewer's render core, loading the chunk files itself in
        stream order, with TOP / SIDE / SELF camera presets for the
        drive gamemode view types.

The scene is designed in view space (x east, y up, z south; the
viewer flips y/z from file space) and converted on write: file
position (x, -y, -z), file quaternion (w, x, -y, -z).
"""
import pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).parent
STREAM = HERE.parent / "data" / "synthetic-stream.splat"
CHUNK_DIR = HERE / "chunks"
TOPOLOGY_OUT = HERE / "synthetic-topology.html"
STREET_DIR = (HERE.parent.parent / "street-splat-quantos" / "splats")

RECORDS_PER_LINE = 512
LINES_PER_FILE = 57
RNG = np.random.default_rng(20261223)

# ---------------------------------------------------------------- scene
# Accumulate gaussians in view space: pos (n,3), scl (n,3), col (n,4)
# rgba 0..255, quat (n,4) as (w, x, y, z).
_parts = []

def _push(pos, scl, col, quat):
    pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
    n = len(pos)
    scl = np.broadcast_to(np.asarray(scl, dtype=np.float64), (n, 3)).copy()
    col = np.broadcast_to(np.asarray(col, dtype=np.float64), (n, 4)).copy()
    quat = np.broadcast_to(np.asarray(quat, dtype=np.float64), (n, 4)).copy()
    _parts.append((pos, scl, col, quat))

def _jitter(col, amt):
    c = np.asarray(col, dtype=np.float64)
    c[:3] = np.clip(c[:3] + RNG.integers(-amt, amt + 1, size=3), 0, 255)
    return c

IDENT = (1.0, 0.0, 0.0, 0.0)
WALL_X = (np.sqrt(0.5), 0.0, 0.0, np.sqrt(0.5))   # thin axis -> x
WALL_Z = (np.sqrt(0.5), np.sqrt(0.5), 0.0, 0.0)   # thin axis -> z

def flat_grid(x0, x1, z0, z1, sp, y, scale, col, alpha=255, jitter=5):
    """Flat gaussians tiling a ground rectangle."""
    xs = np.arange(x0, x1 + sp * 0.5, sp)
    zs = np.arange(z0, z1 + sp * 0.5, sp)
    gx, gz = np.meshgrid(xs, zs)
    pos = np.stack([gx.ravel(), np.full(gx.size, y), gz.ravel()], axis=1)
    pos[:, 0] += RNG.uniform(-sp * 0.15, sp * 0.15, len(pos))
    pos[:, 2] += RNG.uniform(-sp * 0.15, sp * 0.15, len(pos))
    cols = np.zeros((len(pos), 4))
    cols[:, :3] = col
    if jitter:
        cols[:, :3] = np.clip(cols[:, :3] +
                              RNG.integers(-jitter, jitter + 1, (len(pos), 3)),
                              0, 255)
    cols[:, 3] = alpha
    _push(pos, scale, cols, IDENT)

def wall_x(cx, z0, z1, y0, y1, sp, scale, col, jitter=5):
    """Vertical gaussians on a wall of constant x (normal +/-x)."""
    zs = np.arange(z0, z1 + sp * 0.5, sp)
    ys = np.arange(y0, y1 + sp * 0.5, sp)
    gz, gy = np.meshgrid(zs, ys)
    pos = np.stack([np.full(gz.size, cx), gy.ravel(), gz.ravel()], axis=1)
    cols = np.zeros((len(pos), 4))
    cols[:, :3] = col
    if jitter:
        cols[:, :3] = np.clip(cols[:, :3] +
                              RNG.integers(-jitter, jitter + 1, (len(pos), 3)),
                              0, 255)
    cols[:, 3] = 255
    _push(pos, scale, cols, WALL_X)

def wall_z(cz, x0, x1, y0, y1, sp, scale, col, jitter=5):
    """Vertical gaussians on a wall of constant z (normal +/-z)."""
    xs = np.arange(x0, x1 + sp * 0.5, sp)
    ys = np.arange(y0, y1 + sp * 0.5, sp)
    gx, gy = np.meshgrid(xs, ys)
    pos = np.stack([gx.ravel(), gy.ravel(), np.full(gx.size, cz)], axis=1)
    cols = np.zeros((len(pos), 4))
    cols[:, :3] = col
    if jitter:
        cols[:, :3] = np.clip(cols[:, :3] +
                              RNG.integers(-jitter, jitter + 1, (len(pos), 3)),
                              0, 255)
    cols[:, 3] = 255
    _push(pos, scale, cols, WALL_Z)

def blob(pos, scl, col, quat=IDENT):
    _push([pos], scl, col, quat)

def building(cx, cz, w, d, h, col):
    x0, x1, z0, z1 = cx - w / 2, cx + w / 2, cz - d / 2, cz + d / 2
    sp = 0.011
    flat_grid(x0, x1, z0, z1, sp, h, (0.0085, 0.0028, 0.0085),
              _jitter(col, 4), jitter=4)                       # roof
    wall_x(x0, z0, z1, sp / 2, h - sp / 2, sp, (0.0085, 0.0085, 0.0032), col)
    wall_x(x1, z0, z1, sp / 2, h - sp / 2, sp, (0.0085, 0.0085, 0.0032), col)
    wall_z(z0, x0, x1, sp / 2, h - sp / 2, sp, (0.0085, 0.0085, 0.0032), col)
    wall_z(z1, x0, x1, sp / 2, h - sp / 2, sp, (0.0085, 0.0085, 0.0032), col)

def tree(cx, cz):
    blob((cx, 0.018, cz), (0.007, 0.020, 0.007), (107, 74, 47, 255))
    blob((cx, 0.042, cz), (0.006, 0.018, 0.006), (107, 74, 47, 255))
    greens = [(78, 143, 58), (93, 162, 68), (111, 180, 87), (63, 125, 51)]
    for _ in range(12):
        off = RNG.normal(0, 0.016, 3)
        s = RNG.uniform(0.020, 0.034)
        c = greens[RNG.integers(0, len(greens))]
        blob((cx + off[0], 0.095 + off[1] * 0.7, cz + off[2]),
             (s, s * RNG.uniform(0.75, 0.95), s),
             (c[0], c[1], c[2], 232))

_marks = []

def mark(name):
    _marks.append((name, sum(len(p[0]) for p in _parts)))

def build_scene():
    mark('start')
    # quadrant ground (pale) under everything off-road
    for sx in (-1, 1):
        for sz in (-1, 1):
            flat_grid(min(0.325 * sx, 0.995 * sx), max(0.325 * sx, 0.995 * sx),
                      min(0.325 * sz, 0.995 * sz), max(0.325 * sz, 0.995 * sz),
                      0.017, -0.001, (0.013, 0.0012, 0.013),
                      (201, 205, 200), jitter=4)
    mark('quadrant ground')
    # roads: A along x (full), B along z (outside A's band)
    flat_grid(-1.0, 1.0, -0.18, 0.18, 0.006, 0.0,
              (0.0052, 0.0016, 0.0052), (53, 57, 63), jitter=5)
    flat_grid(-0.18, 0.18, -1.0, -0.185, 0.006, 0.0,
              (0.0052, 0.0016, 0.0052), (53, 57, 63), jitter=5)
    flat_grid(-0.18, 0.18, 0.185, 1.0, 0.006, 0.0,
              (0.0052, 0.0016, 0.0052), (53, 57, 63), jitter=5)
    mark('roads')
    # pavements (light strips along both roads)
    for a, b in ((0.182, 0.315), (-0.315, -0.182)):
        flat_grid(-1.0, 1.0, a, b, 0.0088, 0.0007,
                  (0.0075, 0.0012, 0.0075), (184, 188, 192), jitter=4)
        flat_grid(a, b, -1.0, 1.0, 0.0088, 0.0007,
                  (0.0075, 0.0012, 0.0075), (184, 188, 192), jitter=4)
    mark('pavements')
    # green plots: NE park, SW lawn
    flat_grid(0.33, 0.99, -0.99, -0.33, 0.0075, 0.0006,
              (0.0064, 0.0012, 0.0064), (111, 166, 84), jitter=10)
    flat_grid(-0.99, -0.33, 0.33, 0.72, 0.0075, 0.0006,
              (0.0064, 0.0012, 0.0064), (117, 172, 88), jitter=10)
    mark('grass plots')
    # dashed centre lines (skip the junction box)
    for c in np.arange(-0.95, 0.96, 0.16):
        if abs(c) < 0.26:
            continue
        for o in (-0.03, -0.01, 0.01, 0.03):
            blob((c + o, 0.0016, 0.0), (0.011, 0.0012, 0.006),
                 (232, 230, 218, 255))
            blob((0.0, 0.0016, c + o), (0.006, 0.0012, 0.011),
                 (232, 230, 218, 255))
    # zebra crossings on all four arms
    for zz in np.linspace(-0.295, -0.225, 5):
        for xx in np.arange(-0.15, 0.151, 0.028):
            blob((xx, 0.0016, zz), (0.012, 0.0012, 0.013), (228, 228, 222, 255))
            blob((xx, 0.0016, -zz), (0.012, 0.0012, 0.013), (228, 228, 222, 255))
    for xx in np.linspace(-0.295, -0.225, 5):
        for zz in np.arange(-0.15, 0.151, 0.028):
            blob((-xx, 0.0016, zz), (0.013, 0.0012, 0.012), (228, 228, 222, 255))
            blob((xx, 0.0016, zz), (0.013, 0.0012, 0.012), (228, 228, 222, 255))
    mark('markings (dashes + zebras)')
    # buildings
    building(-0.63, -0.58, 0.36, 0.32, 0.30, (151, 157, 162))
    building(-0.87, -0.88, 0.20, 0.18, 0.18, (139, 144, 150))
    building(-0.90, -0.55, 0.16, 0.30, 0.14, (168, 173, 177))
    building(0.60, 0.58, 0.38, 0.30, 0.24, (163, 168, 172))
    building(0.62, 0.88, 0.20, 0.20, 0.36, (144, 149, 155))
    building(-0.60, 0.86, 0.36, 0.22, 0.20, (158, 163, 167))
    mark('buildings')
    # trees: park, lawn, pavement rows
    for tx in np.arange(0.42, 0.96, 0.135):
        for tz in np.arange(-0.94, -0.39, 0.135):
            if RNG.random() < 0.82:
                tree(tx + RNG.uniform(-0.03, 0.03), tz + RNG.uniform(-0.03, 0.03))
    for tx in np.arange(-0.93, -0.39, 0.135):
        for tz in np.arange(0.40, 0.68, 0.14):
            if RNG.random() < 0.8:
                tree(tx + RNG.uniform(-0.03, 0.03), tz + RNG.uniform(-0.03, 0.03))
    for t in (-0.9, -0.6, 0.6, 0.9):
        tree(t, 0.375); tree(t, -0.375); tree(0.375, t); tree(-0.375, t)
    mark('trees')
    # the red car, on road B south of the junction, heading -z
    car()
    mark('car')

def car():
    cx, cz = 0.0, 0.30
    blob((cx, 0.0012, cz), (0.036, 0.0009, 0.075), (16, 18, 22, 110))  # shadow
    red = (207, 42, 32)
    x0, x1, z0, z1 = cx - 0.026, cx + 0.026, cz - 0.056, cz + 0.056
    flat_grid(x0, x1, z0, z1, 0.0075, 0.030, (0.0058, 0.0022, 0.0058),
              red, jitter=6)                                            # body top
    wall_x(x0, z0, z1, 0.016, 0.029, 0.0075, (0.0058, 0.0058, 0.0022), red)
    wall_x(x1, z0, z1, 0.016, 0.029, 0.0075, (0.0058, 0.0058, 0.0022), red)
    wall_z(z0, x0, x1, 0.016, 0.029, 0.0075, (0.0058, 0.0058, 0.0022), red)
    wall_z(z1, x0, x1, 0.016, 0.029, 0.0075, (0.0058, 0.0058, 0.0022), red)
    gx0, gx1, gz0, gz1 = cx - 0.021, cx + 0.021, cz - 0.030, cz + 0.024
    glass, roof = (38, 42, 48), (110, 20, 32)
    flat_grid(gx0, gx1, gz0, gz1, 0.007, 0.046, (0.0054, 0.0022, 0.0054),
              roof, jitter=4)                                           # roof
    wall_x(gx0, gz0, gz1, 0.034, 0.044, 0.007, (0.0054, 0.0054, 0.0022), glass)
    wall_x(gx1, gz0, gz1, 0.034, 0.044, 0.007, (0.0054, 0.0054, 0.0022), glass)
    wall_z(gz0, gx0, gx1, 0.034, 0.044, 0.007, (0.0054, 0.0054, 0.0022), glass)
    wall_z(gz1, gx0, gx1, 0.034, 0.044, 0.007, (0.0054, 0.0054, 0.0022), glass)
    for wx in (-0.027, 0.027):
        for wz in (cz - 0.038, cz + 0.038):
            blob((cx + wx, 0.010, wz), (0.0035, 0.0095, 0.0095),
                 (21, 22, 25, 255))                                     # wheels

# ---------------------------------------------------------------- build
def pack_records():
    pos = np.concatenate([p[0] for p in _parts])
    scl = np.concatenate([p[1] for p in _parts])
    col = np.concatenate([p[2] for p in _parts])
    quat = np.concatenate([p[3] for p in _parts])
    n = len(pos)
    # view space -> file space (the viewer flips y/z back)
    fpos = np.stack([pos[:, 0], -pos[:, 1], -pos[:, 2]], axis=1)
    fquat = np.stack([quat[:, 0], quat[:, 1], -quat[:, 2], -quat[:, 3]], axis=1)
    norms = np.linalg.norm(fquat, axis=1, keepdims=True)
    fquat = fquat / np.where(norms == 0, 1, norms)
    rec = np.zeros((n, 32), dtype=np.uint8)
    f32 = np.zeros((n, 8), dtype="<f4")
    f32[:, 0:3] = fpos
    f32[:, 3:6] = scl
    raw = np.frombuffer(f32.tobytes(), dtype=np.uint8).reshape(n, 32)
    rec[:, 0:24] = raw[:, 0:24]
    rec[:, 24:28] = np.clip(np.round(col), 0, 255).astype(np.uint8)
    rec[:, 28:32] = np.clip(np.round(fquat * 128 + 128), 0, 255).astype(np.uint8)
    importance = (col[:, 3] / 255.0) * scl[:, 0] * scl[:, 1] * scl[:, 2]
    order = np.argsort(-importance, kind="stable")
    return rec[order]

def main():
    sys.path.insert(0, str(STREET_DIR))
    from build_street import b62_encode_block, TOPOLOGY_TEMPLATE

    build_scene()
    for (a, na), (b, nb) in zip(_marks, _marks[1:]):
        print(f"element {b}: {nb - na} records")
    rec = pack_records()
    n = len(rec)
    stream = rec.tobytes()
    STREAM.parent.mkdir(parents=True, exist_ok=True)
    STREAM.write_bytes(stream)
    print(f"records: {n} -> {STREAM} ({len(stream)} bytes)")

    blocks = [stream[i * 16384:(i + 1) * 16384]
              for i in range((len(stream) + 16383) // 16384)]
    lines = [b62_encode_block(b) for b in blocks]
    files = [lines[i:i + LINES_PER_FILE]
             for i in range(0, len(lines), LINES_PER_FILE)]
    CHUNK_DIR.mkdir(parents=True, exist_ok=True)
    for old in CHUNK_DIR.glob("synthetic-*.b62"):
        old.unlink()
    for fi, flines in enumerate(files):
        p = CHUNK_DIR / f"synthetic-{fi:02d}.b62"
        p.write_text("\n".join(flines))
        print(f"chunk {p.name}: {len(flines)} lines, {p.stat().st_size} bytes")

    topo = build_topology(TOPOLOGY_TEMPLATE, n, len(files))
    TOPOLOGY_OUT.write_text(topo)
    print(f"topology: {TOPOLOGY_OUT} ({len(topo)} bytes, "
          f"loads {len(files)} chunk files)")

def build_topology(t, total, nchunks):
    t = t.replace("chunks/street-", "chunks/synthetic-")
    t = t.replace("// street-NN.b62", "// synthetic-NN.b62")
    t = t.replace("<title>Street — Gaussian splat stream</title>",
                  "<title>Synthetic Street — Gaussian splat stream</title>")
    t = t.replace("<b>Street — real trained splats</b>",
                  "<b>Synthetic Street — procedural splats</b>")
    t = t.replace(
        "Street scene: <a style=\"color:#cfe0f5\" "
        "href=\"https://huggingface.co/datasets/cfahlgren1/tesla-fsd-street-splat\">"
        "cfahlgren1/tesla-fsd-street-splat</a> · CC BY 4.0",
        "Synthetic street scene — procedurally generated for QuantOS "
        "(original work, no source dataset).")
    t = t.replace(" — the 700k stream set, top of the 2.67M street splats",
                  " — synthetic scene, fully streamed")
    # camera presets in the HUD
    t = t.replace(
        "<button id=\"replay\">Replay stream</button>"
        "<button id=\"reset\">Reset view</button>",
        "<button id=\"replay\">Replay stream</button>"
        "<button id=\"reset\">Reset view</button><br>\n"
        "view: <button id=\"vtop\">TOP</button>"
        "<button id=\"vside\">SIDE</button>"
        "<button id=\"vself\">SELF</button>")
    # camera: mutable target, start at the TOP preset, no auto-orbit
    t = t.replace("const target=[0.046,-0.02,-0.173];",
                  "let target=[0,0,0];")
    t = t.replace("let yaw=0.6, pitch=0.62, dist=1.75, shown=0, t0=performance.now();",
                  "let yaw=Math.PI, pitch=1.42, dist=2.1, shown=0, t0=performance.now();")
    t = t.replace("pinchD=0,lastSort=0,auto=true;", "pinchD=0,lastSort=0,auto=false;")
    t = t.replace("function reset(){yaw=0.6;pitch=0.62;dist=1.75;auto=true;}",
                  "function reset(){target=[0,0,0];yaw=Math.PI;pitch=1.42;dist=2.1;auto=false;}")
    # preset wiring after the reset wiring; resort key gains the target
    t = t.replace(
        "document.getElementById('reset').onclick=reset;",
        "document.getElementById('reset').onclick=reset;\n"
        "function preset(tx,ty,tz,y,p,d){target=[tx,ty,tz];yaw=y;pitch=p;dist=d;auto=false;}\n"
        "document.getElementById('vtop').onclick=()=>preset(0,0,0,Math.PI,1.42,2.1);\n"
        "document.getElementById('vside').onclick=()=>preset(0,0.03,0,Math.PI/2,0.06,0.55);\n"
        "document.getElementById('vself').onclick=()=>preset(0,0.0001,-0.1675,0,0.1,0.5);")
    t = t.replace("const key=yaw.toFixed(2)+'/'+pitch.toFixed(2)+'/'+loaded;",
                  "const key=yaw.toFixed(2)+'/'+pitch.toFixed(2)+'/'+target[0].toFixed(3)+'/'+target[2].toFixed(3)+'/'+loaded;")
    t = t.replace("__TOTAL__", str(total)).replace("__CHUNKS__", str(nchunks))
    return t

if __name__ == "__main__":
    main()
