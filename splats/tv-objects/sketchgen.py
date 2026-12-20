#!/usr/bin/env python3
"""sketchgen: draw a TV object's hand-drawn sketch from its plan.

Usage: sketchgen.py plan.json 8:16|16:8 > sketch.html

The sketch is generated from the plan (the object's logic: which
elements, where, in which frame) - never from a screenshot of the
finished software. Lines are jittered deterministically from the
object id and frame, so the same plan always draws the same sketch.
The page carries the object id (meta qos-object + data-qos-id), the
same id the software URL must carry: the triple coheres or it is
not an object.
"""
import json, sys

def rng(seed_text):
    h = 2166136261
    for ch in seed_text:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    state = [h or 1]
    def nxt():
        state[0] = (state[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return state[0] / 0x7FFFFFFF
    return nxt

def jit(rand, amt):
    return (rand() * 2 - 1) * amt

def rough_rect(rand, x, y, w, h, label):
    j = 3.0
    pts = [(x + jit(rand, j), y + jit(rand, j)), (x + w + jit(rand, j), y + jit(rand, j)),
           (x + w + jit(rand, j), y + h + jit(rand, j)), (x + jit(rand, j), y + h + jit(rand, j))]
    d = 'M %.1f %.1f L %.1f %.1f L %.1f %.1f L %.1f %.1f Z' % (pts[0][0], pts[0][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1], pts[3][0], pts[3][1])
    rot = jit(rand, 1.6)
    return ('<path d="%s" fill="none" stroke="#3a3630" stroke-width="2.4" stroke-linecap="round"/>' % d +
            '<text x="%.1f" y="%.1f" font-size="15" fill="#3a3630" transform="rotate(%.2f %.1f %.1f)">%s</text>'
            % (x + 6, y + 20, rot, x + 6, y + 20, label))

def rough_circle(rand, cx, cy, r, label):
    j = 2.5
    p = 'M %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f A %.1f %.1f 0 1 1 %.1f %.1f' % (
        cx - r + jit(rand, j), cy, r, r, cx + r + jit(rand, j), cy + jit(rand, j), r, r, cx - r, cy)
    return ('<path d="%s" fill="none" stroke="#3a3630" stroke-width="2.4" stroke-linecap="round"/>' % p +
            '<text x="%.1f" y="%.1f" font-size="14" fill="#3a3630">%s</text>' % (cx + r + 6, cy + 5, label))

def main():
    plan = json.load(open(sys.argv[1]))
    frame = sys.argv[2]
    W, H = (400, 800) if frame == '8:16' else (800, 400)
    rand = rng(plan['id'] + frame)
    parts = []
    for el in plan['frames'][frame]:
        x, y = el['x'] / 100 * W, el['y'] / 100 * H
        w, h = el['w'] / 100 * W, el['h'] / 100 * H
        if el.get('kind') == 'coin':
            parts.append(rough_circle(rand, x + w / 2, y + h / 2, min(w, h) / 2, el['label']))
        else:
            parts.append(rough_rect(rand, x, y, w, h, el['label']))
    svg = ''.join(parts)
    html = ('<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta name="qos-object" content="%s"><title>sketch %s - %s</title></head>'
            '<body style="margin:0;background:#f7f3e8;">'
            '<div data-qos-id="%s" style="max-width:%dpx;margin:0 auto;padding:10px;">'
            '<svg viewBox="0 0 %d %d" style="width:100%%;height:auto;display:block;" font-family="monospace">'
            '<text x="14" y="30" font-size="19" fill="#3a3630">%s - sketch %s</text>%s'
            '<text x="14" y="%d" font-size="12" fill="#8a8378">sketch first: drawn from the plan, before the software - %s</text>'
            '</svg></div></body></html>'
            % (plan['id'], frame, plan['name'], plan['id'], W, W, H, plan['name'], frame, svg, H - 12, plan['id']))
    sys.stdout.write(html)

if __name__ == '__main__':
    main()
