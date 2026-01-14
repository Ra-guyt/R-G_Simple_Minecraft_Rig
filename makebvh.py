from pathlib import Path
import re

blend = Path(r"c:\Users\dance\REPO\visualize\RAGURIG\R-G_Rig_v1.0.blend")
data = blend.read_bytes()

# extract candidate strings (ascii and utf-8-ish) from binary
# keep runs of printable chars (including common japanese utf-8 bytes will be filtered out later)
printables = set(range(0x20, 0x7f))
strings = []
cur = bytearray()
for b in data:
    if b in printables:
        cur.append(b)
    else:
        if len(cur) >= 3:
            strings.append(cur.decode('ascii', errors='ignore'))
        cur.clear()
if len(cur) >= 3:
    strings.append(cur.decode('ascii', errors='ignore'))

# filter likely bone/armature-related names
pat = re.compile(r"(?i)(bone|armature|rig|spine|head|neck|shoulder|upper|lower|forearm|hand|thigh|calf|shin|foot|toe|hips|pelvis|root|ik|fk|ctrl|def|pole)")
hits = [s for s in strings if pat.search(s)]

# de-dupe while preserving order
seen=set(); uniq=[]
for s in hits:
    if s not in seen:
        seen.add(s); uniq.append(s)

print("total strings:", len(strings))
print("hits:", len(uniq))
for s in uniq[:250]:
    print(s)
