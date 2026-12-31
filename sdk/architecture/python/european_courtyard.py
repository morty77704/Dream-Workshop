"""欧式原生构件示例：白石公馆（法式古典三开间与开放柱廊）。"""
from dream import House,catalog
from pathlib import Path
import sys
def build():
    house=House("白石公馆 · 欧式构件试验宅",roof=dict(kind="hip",pitch=30,color="slate",axis="auto"))
    floor=house.add_floor().facade_component("facade.euro-limestone",variant=0)
    hall=floor.room("公馆前厅",-4.5,-5.5,9,6)
    hall.component("door.euro-panel",x=0,z=.5)
    hall.component("window.euro-arch",x=-2.65,z=.5)
    hall.component("window.euro-arch",x=2.65,z=.5)
    hall.component("window.euro-arch",x=-2.55,z=-5.5)
    hall.component("window.euro-arch",x=2.55,z=-5.5)
    hall.component("wall.euro-colonnade",side="west")
    hall.component("wall.euro-boiserie",variant=0)
    hall.component("floor.euro-marble",variant=0)
    hall.add(10,-2.5,-2.8,0)
    hall.add(11,-.8,-2.8,0)
    hall.add(10,1.0,-2.8,180)
    annex=floor.room("露台花厅",5.6,-4.5,3.6,4.5)
    annex.component("door.euro-panel",x=7.4,z=0,opened=True)
    annex.component("railing.euro-balustrade",side="east")
    annex.component("wall.euro-colonnade",side="north")
    annex.component("floor.euro-marble",variant=2)
    annex.component("wall.euro-boiserie",variant=1)
    annex.add(10,7.4,-2.5,0)
    house.set_lot(-11,-10,23,ground="grass")
    house.lot_patch("stone",0,5.1,2.4,9.2)
    house.lot_patch("stone",7.4,2.5,2.1,5)
    return house
if __name__=="__main__":
    home=build()
    print(home.inspect().summary())
    home.export(Path(sys.argv[1] if len(sys.argv)>1 else "european-plan.json"))
