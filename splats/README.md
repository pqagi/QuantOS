# splats — Gaussian splat streaming experiments

Pre-trained 3D Gaussian splat scenes, converted to the compact
`.splat` layout and streamed into web pages in importance order.

## Contents

- `ply_to_splat.py` — converts an INRIA-layout `point_cloud.ply`
  (binary little-endian, 62 float properties) to `.splat` records of
  32 bytes: position xyz f32, scale xyz f32, colour rgba u8 (RGB from
  the SH DC term, alpha from sigmoid(opacity)), rotation quaternion
  4 x u8. Writes a full file and a top-N stream file, both sorted by
  importance (alpha x volume).
- `playroom-stream.splat` — the top 350,000 Gaussians of the playroom
  scene, ready to stream.
- `playroom-splat-viewer.html` — a self-contained viewer: the top
  80,000 splats embedded, arriving in importance order, rendered with
  full covariance projection. Drag to orbit, pinch to zoom.
- `room2-synthetic.html` — a procedurally generated interior in the
  same stream shape, for rooms that are generated rather than captured.
- `temple-shell.html` + `build_temple.py` — a two-room temple shell:
  rooms as iframes under integer addresses, switched by a room bar.
  `build_temple.py` produces the one-file build (rooms inlined as
  srcdoc) for contexts where relative file references cannot resolve.
- `build_viewer.py` — the viewer generator used to embed a `.splat`
  stream set into a standalone page.

## Data provenance

The playroom splats derive from the `Voxel51/gaussian_splatting`
dataset (Apache-2.0), which distributes trained models of the Deep
Blending scenes. Conversion and decimation were done locally with
`ply_to_splat.py`.
