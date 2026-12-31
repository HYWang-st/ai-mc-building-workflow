from importer import *
import os, subprocess, tempfile, env
def verify(config):
    folder=config.parent
    cfg=json.loads(config.read_text())
    stats=json.loads((folder/'采集记录.json').read_text())
    with tempfile.TemporaryDirectory(dir=env.CACHE) as tmp:
        cp=env.classpath(work=tmp)
        subprocess.run([env._java_tool('javac'),'-cp',cp,'-d',tmp,Path(__file__).resolve().with_name('ReadScene.java')],cwd=tmp,check=True)
        subprocess.run([env._java_tool('java'),'-Xmx1536m',*env.JAVA_OPTS,f'-Dmc.dv={env.DATA_VERSION}','-cp',cp,'ReadScene',(folder/cfg['input']).resolve(),'result'],cwd=tmp,check=True)
        count,digest=(Path(tmp)/'result').read_text().split()
    with np.load(folder/'体素.npz') as p:
        sha=hashlib.sha256(p['grid'].astype('>u2')).hexdigest()
    if sha!=digest or int(count)!=stats['nonAir']: raise ValueError('Java 与 Python 结果不同')
    write_json(folder/'独立校验.json',dict(indexSHA256BE16=sha,nonAir=int(count),engine=f'LitematicaBitArray {env.LITEMATICA.name if env.LITEMATICA else ""} + Minecraft Java {env.VERSION}',states=stats['palette']))
    print('Java / Python OK',count,digest)

if __name__=='__main__':verify(Path(sys.argv[1]))
