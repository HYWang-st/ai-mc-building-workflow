"""Offline integration smoke test using an existing capture and a disposable target."""
import sys,tempfile,contextlib,io,json
from pathlib import Path
import capture,build
cfg=Path(sys.argv[1]).resolve()
data=json.loads(cfg.read_text())
with tempfile.TemporaryDirectory(dir=capture.ROOT/'.cache') as t:
    base=Path(t).resolve()/'scene'
    argv=['capture.py',str(cfg.parent/data['input']),'采集测试','01',*[str(i) for c in data['corners'] for i in c],'--dir',str(base)]
    sys.argv=argv
    with contextlib.redirect_stdout(io.StringIO()):capture.main()
    dest=base/'01'
    build.make(dest/'场景.json')
    if (dest/'体素.npz').read_bytes()!=(cfg.parent/'体素.npz').read_bytes():raise ValueError('体素复现差异')
    try:
        sys.argv=argv
        with contextlib.redirect_stderr(io.StringIO()):capture.main()
    except SystemExit as exc:
        if exc.code!=2:raise
    else:raise Exception('没有拒绝重复批次')
    print('fresh project, NPZ reproducibility and duplicate guard OK')
