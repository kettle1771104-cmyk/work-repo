"""Create public synthetic files and independently record their expected hashes."""
import hashlib
import json
from pathlib import Path

root=Path('artifact-fixture')
root.mkdir(exist_ok=False)
payloads={'hello.txt':b'work-repo fixture v1\n','binary.bin':hashlib.shake_256(b'work-repo-artifact-v1').digest(1048576)}
manifest=[]
for name,data in sorted(payloads.items()):
    (root/name).write_bytes(data)
    manifest.append({'path':name,'size':len(data),'sha256':hashlib.sha256(data).hexdigest()})
print('EXPECTED_MANIFEST='+json.dumps(manifest,separators=(',',':')))
