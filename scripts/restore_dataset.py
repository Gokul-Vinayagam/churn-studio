"""Optional explicit redownload. Startup never downloads a dataset."""
import hashlib
import json
import urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
meta=json.loads((ROOT/'data/provenance.json').read_text())
content=urllib.request.urlopen(meta['download_url'],timeout=30).read()
if hashlib.sha256(content).hexdigest()!=meta['sha256']:
    raise SystemExit('Upstream checksum changed; existing dataset was not overwritten.')
(ROOT/'data/raw/telco.csv').write_bytes(content)
print('Verified IBM dataset restored.')
