"""云溪镇 · 一池两岸。用公开住宅快照和四座独立庭院组装。"""
from pathlib import Path
import argparse
import math
from world import World, Catalog

HERE=Path(__file__).resolve().parent
HOUSES=('maple','rain','dot-floating-sound','moon','tide','studio','rose','fold','terracotta')


def build(catalog,owners=None):
    town=World(152,seed=4018)
    town.zone('北坡家园',(-44,-54,44,-28))
    town.zone('白鹭湖畔',(-73,-35,-44,34))
    town.zone('花钟广场',(-22,-25,22,24))
    town.zone('南岸艺廊',(-42,4,44,28))
    town.zone('云溪绿道',(44,-58,73,48))
    town.zone('樱川公园',(-44,30,43,71))
    # Individually placed lots. Leave room for their complete gardens and paths.
    sites=[
        ('maple','枫糖农舍',-31,-41,0,.031,''),
        ('rain','听雨小院',-11,-40,0,-.265,''),
        ('courtyard','松竹别院',10,-42,0,0,''),
        ('dot-floating-sound','浮声小筑',31,-40,0,-.037,''),
        ('moon','月下小楼',-32,-14,0,-.306,''),
        ('bakery','麦穗面包房',-15.5,-14,0,0,''),
        ('tide','潮汐书屋',15.5,-14,0,.005,''),
        ('studio','雨后画舍',33,-14,0,-.047,''),
        ('fold','折页小院',-32,15,0,0,''),
        ('salon','长桌会客厅',-13.2,16.5,180,0,''),
        ('art','溪岸画坊',13.2,16.5,180,0,''),
        ('rose','蔷薇画邸',32,14,180,0,''),
        ('terracotta','赤瓦餐厅',-2,42,180,.06,'')]
    for key,name,px,pz,angle,offset,owner in sites:
        home=catalog.get(key) if key in HOUSES else HERE/'venues'/(key+'.json')
        if key=='terracotta':
            # A garden terrace opens onto the cherry walk; the dining room itself is unmodified.
            lot=dict(x=-6.5,z=-7.5,size=15,ground='grass',items=[],objects=[],patches=[])
            for material,x,z,w,depth in [('stone',1.9,4.25,1.7,6.5),('wood',5.3,4.25,4.6,5.4),('gravel',-2,5.65,5,2.6)]:
                lot['patches'].append(dict(material=material,x=x,z=z,w=w,d=depth,shape='rect'))
            for kind,x,z,w,depth,h in [('bench',-2,5.5,2.3,.74,.82),('pine',-5,5.4,1.9,1.9,3.7),
                     ('bamboo',7.4,-1.5,1.1,1.4,3),('pine',-5.45,-5.5,1.68,1.68,4),
                     ('bamboo',-5.47,-1,1.3,2.8,2.9),('rock',-3.6,6.4,.7,.86,.54)]:
                lot['objects'].append(dict(kind=kind,x=x,z=z,w=w,d=depth,h=h,angle=0))
            lot['items']=[[30,5.3,4.15,0,1,1,1]]
            home.update(lot=lot,version=21)
        town.place(home,px,pz,name=name,owner=(owners or {}).get(key,owner),angle=angle,gate=(0,offset))

    # A closed market ring, two residential mews and a footpath through the park.
    ring=[(0,-9),(9,0),(0,9),(-9,0),(0,-9)]
    for a,b in zip(ring,ring[1:]): town.road('stone',a,b,2.636)
    town.route('stone',(-46,0),(-9,0))
    town.route('stone',(9,0),(45,0))
    town.route('brick',(0,-9),(0,-28))
    town.route('brick',(0,9),(0,29))
    town.route('brick',(-44,-28),(0,-28),(44,-28))
    town.route('brick',(-43,29),(0,29),(42,29))
    for a,b,d in [((-46,0),(-44,-28),1.4),((-44,-28),(-42,-54),.35),
                  ((44,-28),(45,0),1.1),((45,0),(42,29),1.1),
                  ((-43,29),(-46,0),1.4),((42,29),(38,42),1.5),
                  ((38,42),(13,53),4),((13,53),(-17,54),2.7),
                  ((-17,54),(-43,29),5),((44,-28),(42,-53),-.65),
                  ((-17,54),(-16,29),3.4),((13,53),(16,29),-2.45)]:
        town.road('path',a,b,d)
    # Route the two forest lanes into a loop. A separate path hugs the west shore.
    for a,b,bend in [((-42,-54),(0,-57),4),((0,-57),(42,-53),3),
                     ((-44,-28),(-71,-14),-4),((-71,-14),(-70,11),-2.5),
                     ((-70,11),(-43,29),-4)]:
        town.road('path',a,b,bend)
    # The stream skirts the entire road network. No invisible bridge crossings.
    def meander(z):
        return (round(57+3.4*math.sin(z*.105)+2.1*math.sin(z*.18),2),z)
    stream=[meander(z) for z in range(-72,73,2)]
    town.river(stream,width=6.8)
    for x,z,r in [(57,-51,10),(55,-44,6),(60,-27,5),(61,8,8),(57,14,5.4),
                  (57,55,9),(54,61,7),(-59,-4,10),(-58,5,8.3),(-60,12,6.4),
                  (-56,-13,5.8),(0,0,3.8),(25,39,5.6),(29,37,3.3),(-28,40,3.1)]:
        town.pond(x,z,r)
    town.paint('forest',[(-65,-47),(-35,-59),(25,-60),(56,-58)],radius=15,soft=.85)
    town.paint('forest',[(-66,32),(-48,55),(6,66),(62,60)],radius=14,soft=.8)
    town.paint('meadow',[(-38,35),(-22,46),(23,41),(40,27)],radius=12)
    town.paint('sand',stream,radius=6,soft=.86)
    town.paint('sand',[(-58,-8),(-58,7)],radius=12)
    town.paint('sand',[(24,39),(28,37)],radius=7.5)
    town.paint('gravel',[(0,0)],radius=10.3,soft=.14)
    town.paint('grass',[(0,0)],radius=6,soft=.15)
    town.paint('earth',[(-42,-55),(-44,-40),(-42,-27)],radius=3)
    town.paint('rock',[(64,-35),(62,-47)],radius=6)
    # Blossoms around the old fountain, then avenues, woods and understory.
    for i in range(16):
        a=i*math.pi/8
        town.plant('flowers' if i%2 else 'bush',round(5*math.cos(a),3),round(5*math.sin(a),3),scale=.86,angle=i*21)
    for i in range(8):
        a=(i+.5)*math.pi/4
        town.plant('cherry',round(13.4*math.cos(a),3),round(13.4*math.sin(a),3),scale=.94,angle=i*43)
    for x in range(-39,41,5):
        for z in (-31,32):
            if abs(x)>3: town.plant('birch' if z<0 else 'cherry',x,z,scale=.85,angle=(x*5)%360)
    for x in (-6,6):
        for z in (-24,-20,20,24):
            town.plant('cherry',x,z,scale=1.03)
            for dx in (-1.8,1.8):
                town.plant('flowers',x+dx,z+.6)
    for z in range(-22,26,4):
        town.plant('birch',47.5,z,scale=.84)
        town.plant('bush',46.7,z+1.8)
    woods=['pine','camphor','pine','birch','bush']
    for x,z,rx,rz,n in [
        (-46,-55,20,14,76),(-10,-59,32,12,92),(31,-58,17,11,52),
        (-57,-30,12,18,58),(-55,27,17,15,65),(-46,49,16,19,70),
        (36,56,19,14,54),(65,32,9,26,48),(67,-13,8,25,38),
        (69,-49,6,22,37),(-11,65,29,8,40),(45,-17,5,18,20)]:
        town.grove(woods,x,z,rx,rz,n)
    for x,z,rx,rz,n in [(-22,42,12,10,34),(23,42,14,12,34),(-16,17,10,14,16),
                         (16,10,11,12,15),(37,-5,10,11,15),(1,53,14,8,25)]:
        town.grove(['cherry','cherry','flowers','bush','birch'],x,z,rx,rz,n,scale=(.66,1.1))
    for x in (-31,-14,13,32):
        town.grove(['bush','flowers','flowers'],x,-1,11,4,19,scale=(.65,.95))
    return town


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=HERE/'house-cache')
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--out',type=Path,default=Path('yunxi'))
    args=parser.parse_args()
    town=build(Catalog(args.cache,offline=args.offline))
    report=town.inspect()
    print(report.summary())
    town.export(args.out/'town.json',strict=True)
    town.preview(args.out/'map.svg')
