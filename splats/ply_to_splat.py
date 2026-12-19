#!/usr/bin/env python3
"""Convert a 3DGS point_cloud.ply (INRIA layout) to antimatter15 .splat.

.splat record = 32 bytes: position xyz f32, scale xyz f32,
colour rgba u8 (RGB from the SH DC term, A from sigmoid(opacity)),
rotation quaternion 4 x u8 (component * 128 + 128).

Writes two files beside the input:
  <name>-full.splat    every Gaussian, sorted by importance
  <name>-stream.splat  the top STREAM_KEEP by importance
Importance = alpha * (sx*sy*sz)  (contribution weight, as in the
reference converter's volume-weighted ordering).
"""
import sys, math
import numpy as np

STREAM_KEEP = 350_000
SH_C0 = 0.28209479177387814

def read_ply(path):
    with open(path, 'rb') as f:
        header = b''
        while not header.endswith(b'end_header\n'):
            chunk = f.readline()
            if not chunk:
                raise ValueError('no end_header')
            header += chunk
        text = header.decode('ascii', 'replace')
        assert 'binary_little_endian' in text, 'expected binary LE ply'
        count = None
        props = []
        in_vertex = False
        for line in text.splitlines():
            parts = line.split()
            if parts[:2] == ['element', 'vertex']:
                count = int(parts[2]); in_vertex = True
            elif parts and parts[0] == 'element':
                in_vertex = False
            elif in_vertex and parts and parts[0] == 'property':
                props.append(parts[-1])
        dtype = np.dtype([(p, '<f4') for p in props])
        data = np.fromfile(f, dtype=dtype, count=count)
    return data, props

def main(path, out_full, out_stream):
    data, props = read_ply(path)
    n = len(data)
    print(f'vertices: {n}, properties: {len(props)}')
    pos = np.stack([data['x'], data['y'], data['z']], axis=1).astype(np.float32)
    rgb = 0.5 + SH_C0 * np.stack([data['f_dc_0'], data['f_dc_1'], data['f_dc_2']], axis=1)
    rgb = np.clip(rgb, 0.0, 1.0)
    alpha = 1.0 / (1.0 + np.exp(-data['opacity'].astype(np.float64)))
    scale = np.exp(np.stack([data['scale_0'], data['scale_1'], data['scale_2']], axis=1).astype(np.float64))
    rot = np.stack([data['rot_0'], data['rot_1'], data['rot_2'], data['rot_3']], axis=1).astype(np.float64)
    rot /= (np.linalg.norm(rot, axis=1, keepdims=True) + 1e-12)

    importance = alpha * (scale[:, 0] * scale[:, 1] * scale[:, 2])
    order = np.argsort(-importance)
    pos, rgb, scale, rot = pos[order], rgb[order], scale[order].astype(np.float32), rot[order]
    alpha = alpha[order]

    def pack(idx):
        m = len(idx)
        out = np.empty((m, 32), dtype=np.uint8)
        out[:, 0:12] = pos[idx].view(np.uint8).reshape(m, 12)
        out[:, 12:24] = scale[idx].view(np.uint8).reshape(m, 12)
        rgba = np.empty((m, 4), dtype=np.uint8)
        rgba[:, 0:3] = (rgb[idx] * 255).astype(np.uint8)
        rgba[:, 3] = (alpha[idx] * 255).astype(np.uint8)
        out[:, 24:28] = rgba
        out[:, 28:32] = np.clip(rot[idx] * 128 + 128, 0, 255).astype(np.uint8)
        return out

    all_idx = np.arange(n)
    pack(all_idx).tofile(out_full)
    keep = min(STREAM_KEEP, n)
    pack(all_idx[:keep]).tofile(out_stream)
    print(f'full:   {n} splats -> {out_full} ({n*32/1e6:.1f} MB)')
    print(f'stream: {keep} splats -> {out_stream} ({keep*32/1e6:.1f} MB)')
    print('position bounds: min', pos.min(axis=0), 'max', pos.max(axis=0))
    print('alpha: mean %.3f  max %.3f' % (alpha.mean(), alpha.max()))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
