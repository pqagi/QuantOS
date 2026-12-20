#!/usr/bin/env python3
"""validate_tv_object: the sketch-first check for TV objects.

Usage: validate_tv_object.py object.json --blobs dir

Rules (TV-OBJECTS.md): an object whose software face is present is
valid only when both sketch faces are present AND all three faces
carry the same qos-object id. Sketches are drawn from the plan
(sketchgen.py) before the software exists; the id is the coherence
thread - a triple that does not cohere is not an object.
Reference segments ({"r": name}) resolve from .b62 files in --blobs
or, when absent there, from the repo's raw edge.
"""
import json, re, sys, pathlib, urllib.request

B62 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
LONG_URL = re.compile(r'^https://quantos\.one/ht_([0-9A-Za-z]+)/he_([0-9A-Za-z]+)/bo_([0-9A-Za-z]+)/fo_([0-9A-Za-z]+)/base\.html$')

def dec(s):
    n = 0
    for c in s: n = n * 62 + B62.index(c)
    zeros = len(s) - len(s.lstrip('0'))
    b = n.to_bytes((n.bit_length() + 7) // 8, 'big') if n else b''
    return b'\x00' * zeros + b

def face_text(url, blobs_dir):
    m = LONG_URL.match(url or '')
    if not m: return None
    out = []
    for seg in m.groups():
        obj = json.loads(dec(seg).decode('utf-8'))
        if set(obj.keys()) == {'r'}:
            p = pathlib.Path(blobs_dir, obj['r'] + '.b62')
            if p.exists(): raw = dec(p.read_text().strip())
            else:
                with urllib.request.urlopen('https://raw.githubusercontent.com/pqagi/QuantOS/main/blobs/' + obj['r'] + '.b62') as r:
                    raw = dec(r.read().decode().strip())
            obj = json.loads(raw.decode('utf-8'))
        out.append(' '.join(str(v) for v in obj.values()))
    return ' '.join(out)

def face_id(url, blobs_dir):
    t = face_text(url, blobs_dir)
    if t is None: return None
    m = re.search(r'qos-object" content="([^"]+)"', t) or re.search(r'data-qos-id="([^"]+)"', t)
    return m.group(1) if m else None

def main():
    obj = json.load(open(sys.argv[1]))
    blobs_dir = sys.argv[sys.argv.index('--blobs') + 1] if '--blobs' in sys.argv else 'blobs'
    urls = obj.get('urls', {})
    ok = True
    def verdict(cond, msg):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + msg)
        ok = ok and cond
    sw = urls.get('software') or ''
    for face in ('shot_portrait', 'shot_landscape'):
        u = urls.get(face) or ''
        verdict(bool(u) or not sw, face + (': present' if u else ': empty' + (' (software present - sketches must come first)' if sw else '')))
        if u: verdict('sketch' in (face_text(u, blobs_dir) or ''), face + ': is a sketch (drawn from a plan)')
    ids = {}
    for face in ('shot_portrait', 'software', 'shot_landscape'):
        if urls.get(face): ids[face] = face_id(urls[face], blobs_dir)
    verdict(all(ids.values()), 'every present face carries a qos-object id: ' + json.dumps(ids))
    verdict(len(set(ids.values())) <= 1, 'all faces cohere on one id')
    print('OBJECT VALID' if ok else 'OBJECT INVALID')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
