"""Portable massing preview and optional verification with the installed editor."""
from pathlib import Path
import argparse
import json


def render(editor, town, output, *, browser=None, width=1728, height=1180, zoom=1, details=()):
    from playwright.sync_api import sync_playwright
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    source = Path(town).resolve(strict=True)
    d = json.loads(source.read_bytes())
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=browser, args=['--enable-unsafe-swiftshader'])
        p = b.new_page(viewport={'width':width,'height':height}, offline=True,
                       reduced_motion='reduce', accept_downloads=True)
        p.set_default_timeout(60000)
        errors = []
        p.on('pageerror',lambda e: errors.append(str(e)[:220]))
        p.on('console',lambda m: errors.append(m.text[:220]) if 'Shader Error' in m.text else None)
        p.goto(Path(editor).resolve(strict=True).as_uri())
        p.click('#townOpen')
        p.locator('#townFile').set_input_files(source)
        p.wait_for_function("document.querySelector('#townToast').textContent.length>0")
        msg=p.text_content('#townToast')
        if '已载入' not in msg:
            raise ValueError('编辑器未接受存档 · '+msg)
        p.click('#roadMode')
        linked=int(p.inner_text('#roadHomes').split('/')[0])
        from world import World
        expected = len(World.load(source).inspect().links)
        if linked != expected:
            raise ValueError(f'编辑器接通 {linked} 户，与开发包预测的 {expected} 户不一致')
        p.click('#homeMode')
        if p.locator('#townList button').count()!=len(d['plots']):
            raise ValueError('房产数量不一致')
        p.click('#townGrid')
        p.click('#townNames')
        # Hide UI chrome only. Geometry, camera transforms and shading are the editor's.
        p.add_style_tag(content="""
        #town .townBar,#town .townSide{display:none}
        #town .townBody{height:100%}
        #townView > :not(#townMap){visibility:hidden!important}
        """)
        def frames():
            p.evaluate('()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
        def button(key):
            p.locator('#'+key).evaluate('el=>el.click()')
            frames()
        def wheel(value):
            p.mouse.move(width/2,height/2)
            while abs(value)>.2:
                step=max(-220,min(value,220))
                p.mouse.wheel(0,step)
                p.wait_for_timeout(180)
                frames()
                value-=step
        def save(label):
            frames()
            p.locator('#townMap').screenshot(path=output/(label+'.png'),timeout=60000)
        import math
        frames()
        button('townFit')
        wheel(-math.log(zoom)/.0015)
        save('perspective')
        button('townTop')
        button('townAll')
        wheel(-135)
        save('overhead')
        button('townIso')
        for i in details:
            idx=next(n for n,h in enumerate(d['plots']) if h['id']==i)
            p.locator('#townList button').nth(idx).evaluate('el=>el.click()')
            button('plotClose')
            save('plot-'+str(i))
        b.close()
        if errors: raise RuntimeError(errors)
        print(f'编辑器已实测导入 · {len(d["plots"])} 栋 · {linked} 栋接通 · {output}')
        return linked


def overview(town,output,*,browser=None,width=1500,height=1100):
    """Preview the massing in an isolated browser using only the public renderer."""
    from world import World
    from view import map_svg
    from houses import footprint
    from playwright.sync_api import sync_playwright
    here=Path(__file__).resolve().parent
    lib=here/'renderer'
    if not lib.exists(): lib=here.parent/'architecture'/'renderer'
    w=World.load(town)
    report=w.inspect()
    sites=[]
    for p in w.data['plots']:
        h=p['home']
        size,cx,cz=footprint(h)
        levels=[dict(level,items=[]) for level in h.get('levels',[h])]
        sites.append(dict(x=p['x'],z=p['z'],angle=p['angle'],cx=cx,cz=cz,
                          size=size,roof=h.get('roof'),levels=levels,lot=h.get('lot')))
    out=Path(output)
    out.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=browser,args=['--enable-unsafe-swiftshader'])
        page=b.new_page(viewport={'width':width,'height':height},offline=True)
        page.set_content('<style>body{margin:0}</style><canvas></canvas>')
        script=(lib/'graphics.js').read_text('utf8')
        page.add_script_tag(content=script.replace('globalThis.DreamGraphics={shell:', 'globalThis.DreamGraphics={Tfull:fs,shell:'))
        page.add_script_tag(path=lib/'lot-scene.js')
        page.evaluate((here/'overview.js').read_text('utf8'),
                      dict(ground=map_svg(w,report,None,terrain=True),sites=sites,
                           bounds=w.data['bounds'],width=width,height=height,
                           plants=[p for i,p in enumerate(w.env['plants']) if i not in report.hidden]))
        page.screenshot(path=out/'model.png')
        page.evaluate('drawTown(true)')
        page.screenshot(path=out/'model-top.png')
        b.close()
    print('公开建筑模型预览 ·',out)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('town')
    p.add_argument('--editor')
    p.add_argument('--out',default='views')
    p.add_argument('--browser')
    p.add_argument('--zoom',type=float,default=1)
    p.add_argument('--detail',nargs='*',type=int,default=[])
    args=p.parse_args()
    if not args.editor:
        overview(args.town,args.out,browser=args.browser)
    else:
        render(args.editor,args.town,args.out,browser=args.browser,zoom=args.zoom,details=args.detail)
