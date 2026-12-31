"""Build a portable release from this checkout, including only the nine example houses."""
from pathlib import Path
import argparse
import json
import subprocess
import zipfile
from yunxi import HOUSES, HERE
from houses import Catalog


def pack(cache,out):
    catalog=Catalog(cache)
    catalog.list()
    for key in HOUSES:
        catalog.get(key)
    arch=HERE.parent/'architecture'
    js="""const f=require('./dream.cjs').catalog().furniture
    console.log(JSON.stringify(Object.fromEntries(Object.entries(f).map(([k,v])=>[k,{size:v.size}]))))"""
    sizes=subprocess.check_output(['node','-e',js],cwd=arch)
    if not json.loads(sizes): raise ValueError('Missing furniture measurements')
    out.parent.mkdir(exist_ok=True,parents=True)
    root='Dream-World-v0.40/'
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for key in ('START_HERE.md','world.py','routes.py','view.py','yunxi.py','houses.py',
                    'test_world.py','render.py','overview.js','yards.cjs'):
            z.write(HERE/key,root+key)
        for key in ('art','bakery','salon','courtyard'):
            for ext in (['.json'] if key=='courtyard' else ['.json','.plan.json']):
                file='venues/'+key+ext
                z.write(HERE/file,root+file)
        for key in ('lot.cjs','renderer/THREE-LICENSE.txt','renderer/graphics.js','renderer/lot-scene.js'):
            z.write(arch/key,root+key)
        z.writestr(root+'sizes.json',sizes)
        for key in HOUSES:
            for file in ('house.json','meta.json'):
                rel=f'{key}/v1/{file}'
                z.write(cache/rel,root+'house-cache/'+rel)
        # Preserve the full catalog for discovery. Only the example itself is guaranteed offline.
        z.write(cache/'index.json',root+'house-cache/index.json')
    print(out,out.stat().st_size,'bytes')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,default=HERE/'house-cache')
    p.add_argument('--out',type=Path,default=Path('dist/Dream-World-v0.40.zip'))
    args=p.parse_args()
    pack(args.cache,args.out)
