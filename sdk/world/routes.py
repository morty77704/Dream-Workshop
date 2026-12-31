"""Metric geometry and walking graph for dream-town/1. X east, Z south."""
from math import dist, hypot, sqrt, ceil, floor
from functools import lru_cache
from collections import defaultdict

ROADS = ('path','brick','stone','asphalt')
WIDTH = (1.5,2,4,7)
LAND = ('grass','forest','meadow','earth','sand','gravel','rock')
TREES = ('camphor','pine','cherry','birch','bush','flowers')
CROWN = (1.48,1.05,1.5,.94,.72,.46)


def limit(x,lo,hi):
    return max(lo,min(hi,x))


def nearest(p,a,b):
    x,z = b[0]-a[0], b[1]-a[1]
    t = limit(((p[0]-a[0])*x+(p[1]-a[1])*z)/(x*x+z*z or 1),0,1)
    return a[0]+x*t, a[1]+z*t


@lru_cache(maxsize=1024)
def sample(a,b,bend):
    if not bend:
        return a,b
    n = 2*ceil(sqrt(abs(bend)/.04))
    dx,dz = b[0]-a[0], b[1]-a[1]
    k = 4*bend/hypot(dx,dz)
    return tuple((a[0]+dx*t+dz*t*(1-t)*k,a[1]+dz*t-dx*t*(1-t)*k)
                 for t in (j/n for j in range(n+1)))


def path(line):
    return sample(tuple(line['a']),tuple(line['b']),line['bend'])


def segments(line):
    pts = path(line)
    return zip(pts,pts[1:])


def hit(a,b,c,d):
    u,v = b[0]-a[0],b[1]-a[1]
    x,z = d[0]-c[0],d[1]-c[1]
    det = u*z-v*x
    if abs(det)<1e-9:
        return None
    i,j = c[0]-a[0],c[1]-a[1]
    t,s = (i*z-j*x)/det,(i*v-j*u)/det
    if -1e-7<=t<=1.0000001 and -1e-7<=s<=1.0000001:
        return a[0]+t*u,a[1]+t*v


def box_gap(p,box):
    l,t,r,b = box
    return hypot(max(0,l-p[0],p[0]-r),max(0,t-p[1],p[1]-b))


def crosses(line,box):
    l,t,r,u = box
    width = WIDTH[line['kind']]/2-1e-5
    corners = [(l,t),(r,t),(r,u),(l,u)]
    for a,b in segments(line):
        if max(a[0],b[0])<l-width or min(a[0],b[0])>r+width or max(a[1],b[1])<t-width or min(a[1],b[1])>u+width:
            continue
        if min(box_gap(a,box),box_gap(b,box))<width:
            return True
        for i,p in enumerate(corners):
            if hit(a,b,p,corners[i-1]) or dist(p,nearest(p,a,b))<width:
                return True
    return False


def gate(plot,size):
    g = plot['gate']
    nx,nz = ((0,1),(1,0),(0,-1),(-1,0))[(g['side']+plot['angle']//90)%4]
    x = plot['x']+size*(nx/2+nz*g['offset'])
    z = plot['z']+size*(nz/2-nx*g['offset'])
    return (x,z),(nx,nz)


def inside(box,p,r=0):
    l,t,x,z = box
    return l+r<=p[0]<=x-r and t+r<=p[1]<=z-r


class Water:
    def __init__(self,rows):
        self.bank = defaultdict(list)
        for z,l,r in rows:
            self.bank[z].append((l,r))

    def circle(self,p,r,erase=False):
        x,z = p
        for row in range(ceil(4*(z-r)-.5),ceil(4*(z+r)-.5)):
            half = sqrt(max(0,r*r-((row+.5)/4-z)**2))
            l,u = ceil(4*(x-half)-.5),ceil(4*(x+half)-.5)
            if l>=u:
                continue
            rest = []
            for a,b in self.bank[row]:
                if a>u or b<l:
                    rest.append((a,b))
                elif erase:
                    if a<l: rest.append((a,l))
                    if b>u: rest.append((u,b))
                else:
                    l,u = min(l,a),max(u,b)
            if not erase: rest.append((l,u))
            self.bank[row] = sorted(rest)

    def rows(self):
        return [[z,a,b] for z in sorted(self.bank) for a,b in self.bank[z]]

    def wet(self,p,r,square=False):
        if not self.bank: return False
        x,z = p
        for j in range(floor(4*(z-r)),ceil(4*(z+r))):
            if j not in self.bank: continue
            dz = max(0,j/4-z,z-(j+1)/4)
            s = r if square else sqrt(max(0,r*r-dz*dz))
            if any(x+s>a/4+1e-6 and x-s<b/4-1e-6 for a,b in self.bank[j]):
                return True
        return False

    def floods(self,line):
        if not self.bank: return False
        for a,b in segments(line):
            n = max(1,ceil(dist(a,b)*4))
            for j in range(n+1):
                p = (a[0]+(b[0]-a[0])*j/n, a[1]+(b[1]-a[1])*j/n)
                if self.wet(p,WIDTH[line['kind']]/2+.012):
                    return True
        return False


def driveway(plot,size,roads,boxes,bounds,water):
    p,(nx,nz) = gate(plot,size)
    if not inside(bounds,p,.75): return None
    best,link = float('inf'),None
    for road in roads:
        for a,b in segments(road):
            q = nearest(p,a,b)
            d = dist(p,q)
            if not d or d>=best or (q[0]-p[0])*nx+(q[1]-p[1])*nz < d*.18: continue
            trial = dict(a=list(p),b=list(q),kind=0,bend=0,plot=plot['id'])
            if not inside(bounds,q,.75) or any(crosses(trial,box) for i,box in boxes.items() if i!=plot['id']):
                continue
            if not water.floods(trial):
                best,link = d,trial
    return link


def graph(lines):
    nodes,edges,lookup = [],[],{}
    def node(p):
        key = tuple(floor(x*1000+.5) for x in p)
        if key not in lookup:
            lookup[key] = len(nodes)
            nodes.append(dict(at=list(p),links=[]))
        return lookup[key]
    pieces = []
    for i,line in enumerate(lines):
        if 'plot' in line:
            nodes[node(line['a'])]['plot'] = line['plot']
        for a,b in segments(line):
            pieces.append((min(a[0],b[0]),max(a[0],b[0]),i,a,b,[a,b]))
    pieces.sort(key=lambda row:row[0])
    for j,(_,right,i,a,b,points) in enumerate(pieces):
        for m in range(j+1,len(pieces)):
            left,_,k,c,d,others = pieces[m]
            if left>right+1e-7: break
            if k==i or max(c[1],d[1])<min(a[1],b[1])-1e-7 or max(a[1],b[1])<min(c[1],d[1])-1e-7: continue
            point = hit(a,b,c,d)
            if point:
                points.append(point)
                others.append(point)
            else:
                points.extend(p for p in (c,d) if dist(p,nearest(p,a,b))<1e-6)
                others.extend(p for p in (a,b) if dist(p,nearest(p,c,d))<1e-6)
        start = node(a)
        for p in sorted(points,key=lambda q:dist(q,a)):
            end = node(p)
            if start!=end and end not in nodes[start]['links']:
                edges.append(dict(a=start,b=end,road=i,meters=dist(nodes[start]['at'],p)))
                nodes[start]['links'].append(end)
                nodes[end]['links'].append(start)
            start = end
    unseen = set(range(len(nodes)))
    groups = []
    while unseen:
        group = [unseen.pop()]
        for key in group:
            for adj in nodes[key]['links']:
                if adj in unseen:
                    unseen.remove(adj)
                    group.append(adj)
        groups.append(group)
    return dict(nodes=nodes,edges=edges),groups
