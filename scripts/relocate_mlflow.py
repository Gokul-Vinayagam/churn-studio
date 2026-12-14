"""Repair bundled MLflow file-store URIs after copying this project elsewhere."""
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
for path in (ROOT/'mlruns').glob('*/meta.yaml'):
    meta=yaml.safe_load(path.read_text())
    if 'artifact_location' in meta:
        meta['artifact_location']=path.parent.as_uri()
        path.write_text(yaml.safe_dump(meta))
for path in (ROOT/'mlruns').glob('*/*/meta.yaml'):
    meta=yaml.safe_load(path.read_text())
    if 'artifact_uri' in meta:
        meta['artifact_uri']=(path.parent/'artifacts').as_uri()
        path.write_text(yaml.safe_dump(meta))
print('Local experiment paths updated.')
