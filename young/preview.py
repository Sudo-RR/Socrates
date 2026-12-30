"""Build an offline detector viewer from the four independent reference cases."""
import json
from pathlib import Path
from lab import sample, check

root = Path(__file__).parent
rows = []
for name in ('near','edge','ready','far'):
    spec = json.loads((root/'cases'/f'{name}.json').read_text())
    row = dict(name=name, **spec, **check(spec))
    if row['sampling'] and row['coverage']:
        row['counts'] = sample(spec,42)
    rows.append(row)
template = (root/'viewer.html').read_text()
Path('preview.html').write_text(template.replace('/*DATA*/[]', json.dumps(rows)))
