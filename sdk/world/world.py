"""Dream World 0.40: create a community or make scoped additions to an editor save."""
from copy import deepcopy
from pathlib import Path
from math import ceil, cos, sin, tau, dist, isfinite
import json
import random

from houses import Catalog, footprint, home_save, read
import routes as geo


def finite(*values):
    return all(type(x) in (int,float) and isfinite(x) for x in values)


def bounds_of(data):
    return tuple(data['bounds'][k] for k in ('left','top','right','bottom'))


def rect(p):
    r = footprint(p['home'])[0]/2
    return p['x']-r,p['z']-r,p['x']+r,p['z']+r


def contains(outer,inner):
    return geo.inside(outer,inner[:2]) and geo.inside(outer,inner[2:])


def coord(p):
    if len(p)!=2 or not finite(*p):
        raise ValueError(f'需要有限的 (x,z) 坐标，收到 {p!r}')
    return list(p)


def samples(points,step):
    yield points[0]
    for a,b in zip(points,points[1:]):
        n = max(1,ceil(dist(a,b)/step))
        for i in range(1,n+1):
            yield (a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n)


def opening(side=0,offset=0):
    if type(side)!=int or not 0<=side<=3 or not finite(offset) or abs(offset)>.45:
        raise ValueError('入口 side 取 0–3，offset 取 -0.45 至 0.45')
    return dict(side=side,offset=offset)


def title(name):
    if not isinstance(name,str) or not name.strip() or len(name.strip())>32:
        raise ValueError('名称需要 1–32 个字符')
    return name.strip()


def plants_clear(p,r,boxes,lines,water):
    if water.wet(p,r) or any(geo.box_gap(p,b)<r for b in boxes.values()): return False
    for line in lines:
        gap = r+geo.WIDTH[line['kind']]/2
        for a,b in geo.segments(line):
            if min(a[0],b[0])-gap<=p[0]<=max(a[0],b[0])+gap and min(a[1],b[1])-gap<=p[1]<=max(a[1],b[1])+gap:
                if dist(p,geo.nearest(p,a,b))<gap: return False
    return True


class Review:
    def __init__(self):
        self.errors,self.warnings,self.links = [],[],[]
        self.network,self.components = {'nodes':[],'edges':[]},[]
        self.hidden = []
        self.stats = {}

    def summary(self):
        return '\n'.join([f'{len(self.errors)} 错误 · {len(self.warnings)} 提醒',
                          ' · '.join(f'{k} {v}' for k,v in self.stats.items())] +
                         ['错误 '+x for x in self.errors]+['提醒 '+x for x in self.warnings])

    def check(self,strict=False):
        if self.errors or (strict and self.warnings):
            raise ValueError(self.summary())


class World:
    def __init__(self, size=100, seed=40):
        if type(size)!=int or size%2 or not 100<=size<=2000:
            raise ValueError('地图边长须为 100–2000 的偶数米')
        h=size//2
        self.data = dict(format='dream-town/1',name='云溪镇',world=None,
                         bounds=dict(left=-h,right=h,top=-h,bottom=h),next=1,
                         plots=[],templates=[],roads=[],environment=dict(
                             height=None,bridges=[],water=[],paint=[],plants=[]))
        self.scope = bounds_of(self.data)
        self.rng = random.Random(seed)
        self._source = self._base = None
        self.zones = []

    @classmethod
    def load(cls,path,*,scope=None,seed=40):
        """Without a scope an imported town is read-only. Never overwrite its original."""
        t=cls(seed=seed)
        t._source=Path(path).resolve()
        d=read(path)
        if d.get('format')!='dream-town/1':
            raise ValueError('请选择社区 JSON，单栋住宅请用 place')
        d.setdefault('environment',t.data['environment'])
        d.setdefault('roads',[])
        d.setdefault('world',None)
        d.pop('network',None)
        for p in d['plots']:
            p.setdefault('gate',opening())
        t.data=d
        t.scope=None
        t.inspect().check()
        if scope is not None:
            if len(scope)!=4 or not all(type(n)==int for n in scope) or scope[0]>=scope[2] or scope[1]>=scope[3] or not contains(bounds_of(d),scope):
                raise ValueError('scope 需在地图内，按 西、北、东、南 提供整数米')
            t.scope=tuple(scope)
        t._base=deepcopy(d)
        return t

    @property
    def env(self):
        return self.data['environment']

    def _allow(self,p,r=0):
        if self.scope is None: raise ValueError('载入时没有指定 scope，当前为只读')
        if not geo.inside(self.scope,p,r):
            raise ValueError(f'{tuple(p)} 连同半径 {r:g} 米超出可编辑范围 {self.scope}')

    def zone(self,name,box):
        """Named design region for the map and scripts. The editor keeps its native schema."""
        if not contains(bounds_of(self.data),box) or box[0]>=box[2] or box[1]>=box[3]:
            raise ValueError('分区范围无效')
        self.zones.append((title(name),tuple(box)))
        return tuple(box)

    def place(self,home,x,z,*,name,owner='',angle=0,gate=(0,0),link=True):
        if isinstance(home,(str,Path)): home=read(home)
        size=footprint(home_save(home))[0]
        self._allow(coord((x,z)),size/2)
        if type(angle)!=int or angle not in (0,90,180,270): raise ValueError('角度应为 0/90/180/270')
        d=self.data
        p=dict(id=d['next'],x=x,z=z,name=title(name),owner=title(owner) if owner else '',
               angle=angle,gate=opening(*gate),link=bool(link),home=deepcopy(home))
        d['plots'].append(p)
        d['next']+=1
        return p['id']

    def move(self,number,x,z,*,angle=None,gate=None):
        p=next((o for o in self.data['plots'] if o['id']==number),None)
        if p is None: raise KeyError(number)
        radius=footprint(p['home'])[0]/2
        self._allow((p['x'],p['z']),radius)
        self._allow(coord((x,z)),radius)
        if angle is not None and (type(angle)!=int or angle not in (0,90,180,270)):
            raise ValueError('角度应为 0/90/180/270')
        p.update(x=x,z=z,angle=p['angle'] if angle is None else angle,
                 gate=opening(*gate) if gate is not None else p['gate'])

    def road(self,kind,a,b,bend=0):
        k=geo.ROADS.index(kind)
        line=dict(kind=k,a=coord(a),b=coord(b),bend=bend)
        length=dist(a,b)
        if not finite(bend) or length<1 or abs(bend)>min(150,length):
            raise ValueError(f'道路长度 {length:g}，弯曲量需 ≤ min(长度,150)，长度至少 1 米')
        for q in geo.path(line): self._allow(q,geo.WIDTH[k]/2)
        self.data['roads'].append(line)
        return len(self.data['roads'])-1

    def route(self,kind,*points):
        for a,b in zip(points,points[1:]): self.road(kind,a,b)

    def paint(self,kind,points,*,radius=4,soft=.55):
        if not finite(radius,soft) or not .5<=radius<=15 or not 0<=soft<=1 or not points:
            raise ValueError('地表需要笔迹点，半径 0.5–15 米，柔和度 0–1')
        pts=[coord(p) for p in points]
        for q in pts: self._allow(q)
        self.env['paint'].append(dict(kind=geo.LAND.index(kind),points=pts,r=radius,soft=soft,clip=list(self.scope)))

    def river(self,points,*,width=5,erase=False):
        if not finite(width) or not 1<=width<=30 or not points: raise ValueError('水域宽度 1–30 米')
        water=geo.Water(self.env['water'])
        pts=[coord(p) for p in points]
        for q in pts: self._allow(q,width/2)
        for q in samples(pts,min(.45,width/6)):
            water.circle(q,width/2,erase)
        self.env['water']=water.rows()

    def pond(self,x,z,radius):
        self.river([(x,z)],width=2*radius)

    def _obstacles(self):
        d=self.data
        boxes={p['id']:rect(p) for p in d['plots']}
        water=geo.Water(self.env['water'])
        links={}
        for p in d['plots']:
            if p.get('link'):
                a,b,c,e=boxes[p['id']]
                link=geo.driveway(p,c-a,d['roads'],boxes,bounds_of(d),water)
                if link: links[p['id']]=link
        return boxes,water,links

    def _scatter(self,candidates):
        boxes,water,links=self._obstacles()
        roads=self.data['roads']+list(links.values())
        plants=self.env['plants']
        n=len(plants)
        for k,x,z,scale,angle in candidates:
            if len(plants)>=1800: break
            r=geo.CROWN[k]*scale
            if not geo.inside(self.scope,(x,z),r) or not plants_clear((x,z),r,boxes,roads,water): continue
            if any((x-o['x'])**2+(z-o['z'])**2<(.87*(r+geo.CROWN[o['kind']]*o['scale']))**2 for o in plants): continue
            plants.append(dict(kind=k,x=x,z=z,scale=scale,angle=angle))
        return len(plants)-n

    def plant(self,kind,x,z,*,scale=1,angle=0):
        k=geo.TREES.index(kind)
        if not finite(x,z,scale,angle) or not .5<=scale<=2: raise ValueError('植被缩放需在 0.5–2 倍之间')
        self._allow((x,z),scale*geo.CROWN[k])
        return bool(self._scatter([(k,x,z,scale,angle%360)]))

    def grove(self,kinds,x,z,rx,rz,count,*,scale=(.7,1.3)):
        """Elliptical mixed grove. Returns the number actually planted."""
        if isinstance(kinds,str): kinds=[kinds]
        ks=[geo.TREES.index(k) for k in kinds]
        if not ks or not finite(x,z,rx,rz,*scale) or min(rx,rz)<=0 or not .5<=scale[0]<=scale[1]<=2 or type(count)!=int or not 1<=count<=1800:
            raise ValueError('请检查品种、种植半径、数量及缩放范围')
        self._allow((x-rx,z-rz));self._allow((x+rx,z+rz))
        rng=self.rng
        start=len(self.env['plants'])
        def seeds():
            for _ in range(count*9):
                if len(self.env['plants'])>=start+count: break
                a=rng.random()*tau
                d=rng.random()**.5
                yield (rng.choice(ks),round(x+d*rx*cos(a),3),round(z+d*rz*sin(a),3),
                       round(rng.uniform(*scale),3),rng.randrange(360))
        return self._scatter(seeds())

    def _guard(self,links):
        old=self._base
        if old is None: return
        if self.scope is None:
            if self.data!=old: raise ValueError('只读社区发生了修改')
            return
        d=self.data
        for k in old:
            if k not in ('plots','roads','environment','next') and d[k]!=old[k]:
                raise ValueError(f'受保护的原始字段 {k} 发生变化')
        oe=old['environment']
        for left,right in [(old['roads'],d['roads']),(oe['plants'],self.env['plants']),(oe['paint'],self.env['paint'])]:
            if left!=right[:len(left)]: raise ValueError('不得改写已有路段、植被或地表笔触')
        for p in self.env['plants'][len(oe['plants']):]:
            self._allow((p['x'],p['z']),geo.CROWN[p['kind']]*p['scale'])
        for r in d['roads'][len(old['roads']):]:
            for q in geo.path(r): self._allow(q,geo.WIDTH[r['kind']]/2)
        for s in self.env['paint'][len(oe['paint']):]:
            if not contains(self.scope,s['clip']): raise ValueError('地表超出范围')
        def outer(rows):
            l,t,r,b=[n*4 for n in self.scope]
            for j,a,c in rows:
                if not t<=j<b: yield (j,a,c)
                else:
                    if a<l: yield (j,a,min(c,l))
                    if c>r: yield (j,max(a,r),c)
        if list(outer(oe['water']))!=list(outer(self.env['water'])): raise ValueError('水域超出范围')
        plots={p['id']:p for p in d['plots']}
        if not all(o['id'] in plots for o in old['plots']): raise ValueError('原房产缺失')
        before=World()
        before.data=old
        old_links=before._obstacles()[2]
        for o in old['plots']:
            i=o['id']
            p=plots.pop(i)
            if not contains(self.scope,rect(o)):
                if o!=p or links.get(i)!=old_links.get(i):
                    raise ValueError(f'{o["name"]} 在范围外，原住宅或入户路线将改变')
            elif not contains(self.scope,rect(p)) or o['home']!=p['home']:
                raise ValueError('不可移动到范围外或更换原住宅内部')
        for p in plots.values():
            if not contains(self.scope,rect(p)): raise ValueError('新增地皮超出范围')
        for i,line in links.items():
            if line!=old_links.get(i):
                for q in geo.path(line): self._allow(q,.75)

    def inspect(self):
        review=Review()
        try:
            self._inspect(review)
        except (TypeError,ValueError,KeyError,IndexError,OverflowError,AttributeError) as exc:
            review.errors.append(f'数据或范围校验失败 · {exc}')
        return review

    def _inspect(self,v):
        d=self.data
        geo_map=bounds_of(d)
        l,t,r,b=geo_map
        env=self.env
        if d['format']!='dream-town/1' or d.get('world') is not None or env.get('height') is not None or env.get('bridges'):
            raise ValueError('仅支持平面社区 dream-town/1')
        if not all(type(n)==int and abs(n)<=1000 for n in geo_map) or r-l<100 or b-t<100:
            raise ValueError('地图范围无效')
        for key,limit in [('plots',120),('templates',120),('roads',200),('plants',1800),('paint',1600),('water',60000)]:
            seq=(d if key in d else env)[key]
            if not isinstance(seq,list) or len(seq)>limit: raise ValueError(f'{key} 超出 {limit}')
        for template in d['templates']: home_save(template['data'])
        j0=-10**6
        end=0
        for j,a,c in env['water']:
            if not all(type(n)==int for n in (j,a,c)) or not (t*4<=j<b*4 and l*4<=a<c<=r*4 and (j>j0 or (j==j0 and a>end))):
                raise ValueError('水域行格式或范围无效')
            j0,end=j,c
        total=0
        for s in env['paint']:
            clip=s.get('clip',geo_map)
            if not contains(geo_map,clip) or not all(type(n)==int for n in clip) or not clip[0]<clip[2] or not clip[1]<clip[3]:
                raise ValueError('地表裁剪范围无效')
            if type(s['kind'])!=int or s['kind'] not in range(7) or not .5<=s['r']<=15 or not 0<=s['soft']<=1 or not s['points']:
                raise ValueError('地表笔触参数无效')
            total+=len(s['points'])
            if total>80000 or any(not geo.inside(geo_map,coord(p)) for p in s['points']): raise ValueError('地表笔迹超限')
        for line in d['roads']:
            length=dist(coord(line['a']),coord(line['b']))
            if type(line['kind'])!=int or line['kind'] not in range(4) or not finite(line['bend']) or length<.9999 or abs(line['bend'])>min(150,length):
                raise ValueError('道路参数无效')
        pp=d['plots']
        names={}
        for p in pp:
            i=p['id']
            if type(i)!=int or i in names or not 1<=i<=999999: raise ValueError('房产编号无效或重复')
            names[i]=title(p['name'])
            if not finite(p['x'],p['z']) or type(p['angle'])!=int or p['angle'] not in (0,90,180,270) or type(p.get('link',False))!=bool:
                raise ValueError(f'{p["name"]} 的位置、朝向或连接标记无效')
            g=p.get('gate',dict(side=0,offset=0))
            opening(g['side'],g['offset'])
            home_save(p['home'])
        if type(d['next'])!=int or not max(names,default=0)<d['next']<=1000000: raise ValueError('下一个房产 ID 无效')
        yards=[{'name':p['name'],'home':p['home']} for p in pp if p['home'].get('lot')]
        if yards:
            import subprocess,shutil
            if not shutil.which('node'):
                v.warnings.append('缺少 Node.js，未复核庭院内部碰撞')
            else:
                proc=subprocess.run(['node',str(Path(__file__).with_name('yards.cjs'))],
                                    input=json.dumps(yards).encode(),capture_output=True,timeout=30)
                if proc.returncode: raise ValueError('庭院检查无法运行 · '+proc.stderr.decode('utf8','replace')[:160])
                result=json.loads(proc.stdout)
                v.errors.extend(result['errors'])
                v.warnings.extend(result['warnings'])
        boxes,water,links=self._obstacles()
        self._guard(links)
        for i,box in boxes.items():
            if not contains(geo_map,box): v.errors.append(f'{names[i]} 地皮越界 {box}')
            x,z=(box[0]+box[2])/2,(box[1]+box[3])/2
            if water.wet((x,z),(box[2]-box[0])/2,True): v.errors.append(f'{names[i]} 地皮下有水域')
            for k,o in boxes.items():
                if k>=i: continue
                depth=min(min(box[j+2],o[j+2])-max(box[j],o[j]) for j in (0,1))
                if depth>1e-6: v.errors.append(f'{names[k]} 与 {names[i]} 重叠，至少错开 {depth:.2f} 米')
        for i,line in enumerate(d['roads']):
            label=f'路段 {i} {line["a"]} → {line["b"]}'
            if not all(geo.inside(geo_map,q,geo.WIDTH[line['kind']]/2-1e-5) for q in geo.path(line)):
                v.errors.append(label+' 路面越界')
            if water.floods(line): v.errors.append(label+' 穿过水域')
            for k,box in boxes.items():
                if geo.crosses(line,box): v.errors.append(label+' 侵入 '+names[k])
        v.links=list(links.values())
        for p in pp:
            if p.get('link') and p['id'] not in links:
                v.warnings.append(p['name']+' 入口前方无可直连的道路')
        lines=d['roads']+v.links
        v.network,v.components=geo.graph(lines)
        if len(v.components)>1: v.warnings.append(f'路网有 {len(v.components)} 个互不相通的片区')
        for i,p in enumerate(env['plants']):
            q=(p['x'],p['z'])
            if type(p['kind'])!=int or p['kind'] not in range(6) or not finite(*q,p['scale'],p['angle']) or not (0<=p['angle']<360 and .5<=p['scale']<=2):
                raise ValueError(f'植被 {i} 参数无效')
            radius=geo.CROWN[p['kind']]*p['scale']
            if not geo.inside(geo_map,q,radius): v.errors.append(f'植被 {i} 超出地图')
            if not plants_clear(q,radius,boxes,lines,water): v.hidden.append(i)
        if v.hidden: v.warnings.append(f'{len(v.hidden)} 株植被被建筑、道路或水遮挡')
        v.stats={'住宅及场馆':len(pp),'接通':len(links),'路段':len(d['roads']),
                 '路网分区':len(v.components),'植被':len(env['plants']),
                 '水域㎡':round(sum(c-a for j,a,c in env['water'])/16,1)}
        if len(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf8'))>4_500_000:
            v.warnings.append('大型存档可能超过浏览器自动保存容量，请手动保存')

    def export(self,path,*,strict=False,overwrite=False):
        v=self.inspect()
        v.check(strict)
        out=Path(path)
        if out.resolve()==self._source: raise ValueError('请另存为新文件，保留原社区')
        content=json.dumps(dict(self.data,network=v.network),ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        if len(content)>64_000_000: raise ValueError('存档超过 64 MB')
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('wb' if overwrite else 'xb') as f: f.write(content)
        return out

    def preview(self,output):
        from view import map_svg
        v=self.inspect()
        v.check()
        return map_svg(self,v,Path(output))
