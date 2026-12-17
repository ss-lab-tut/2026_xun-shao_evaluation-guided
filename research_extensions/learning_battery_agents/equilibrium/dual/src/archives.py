from pathlib import Path
D=Path('dual/results')
for n in ['main','more']:
 a=(D/f'game_{n}.csv').read_text().splitlines(keepends=True)
 assert len(a)==3361
 for y in ('11','12'):
    b=[l for l in a[1:] if l.startswith(y+',')]
    assert len(b)==1680
    (D/f'game_{n}_{y}.csv').write_text(a[0]+''.join(b))
