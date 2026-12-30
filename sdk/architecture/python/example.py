"""雨后画舍 · 运行 python example.py。已有 plan.json 时不会覆盖。"""

from pathlib import Path
from dream import House, catalog


def build():
    house = House("雨后画舍", roof={"kind": "hip", "color": "moss", "pitch": 23})
    first = house.add_floor(facade="lime", variant=1)
    upper = house.add_floor(height=3, facade="cedar")

    # 先完成结构。门洞只在共享墙的一侧写一次。
    hall = first.room("楼梯与玄关", 0, 0, 3, 6)
    living = first.room("午茶起居室", 3, 0, 6, 6)
    kitchen = first.room("折角餐厨", points=[(9, 0), (12, 0), (13, 1), (13, 6), (9, 6)])
    gallery = upper.room("画廊", 0, 0, 3, 6)
    bedroom = upper.room("朝南卧室", 3, 0, 6, 6)
    bath = upper.room("浴室", 9, 0, 4, 3)
    terrace = upper.room("露台画室", 9, 3, 4, 3)
    upper.stair(1.08, 3, turn=0)
    for space in (hall, gallery):
        space.door(3, 4.5, "passage").window(0, 2.3, "small")
        space.wallpaper("panel", 1).flooring("oak")
    living.door(5.7, 6, opened=True).door(9, 4.4, "passage")
    for x in (4.35, 7.65):
        living.window(x, 0, "small", True)
    kitchen.window(13, 2.7, "small").window(11.45, 6, "small")
    bedroom.door(9, 1.5).door(9, 4.5, "passage").window(5.3, 6, "classic", True)
    bath.window(10.93, 0, "small")
    terrace.railing("south", "iron").railing("east", "iron")

    # 模型以实际占地框对齐，保留人工选择的造型和配色。
    living.wallpaper("panel").wallpaper("bower", 1, side="north").flooring("herringbone")
    living.patch(4.7, 5.1, 2, 0.9, "checker", 1)
    sofa = living.add(100, variant="sage").against("north", gap=0.24)
    tea = living.add(102, variant="walnut").in_front_of(sofa, gap=0.48)
    living.add(160, tea.x, tea.z, variant="coast")
    living.add(105, 7.98, 2.9, -50, "walnut")
    living.add(166).corner("northwest").avoid()
    living.add(16, 7.7, 5.53, 180)
    living.add(164).corner("southwest").avoid()

    kitchen.flooring("checker", 1).wallpaper("tile")
    kitchen.add(7, 9.55, 1.88, 90)
    kitchen.add(8, 10.55, 0.58)
    kitchen.add(9, 11.54, 0.57)
    table = kitchen.add(130, 11.44, 4.38, variant="mist")
    kitchen.add(131, variant="mist").in_front_of(table, 0.11)
    chairs = [kitchen.add(133, angle=0, variant="mist") for _ in range(2)]
    kitchen.distribute(chairs, axis="x", gap=0.36, center=(table.x, 3.38))

    bedroom.flooring("oak", 1).wallpaper("paint", 1).wallpaper("floral", 1, side=0)
    bed = bedroom.add(109, variant="forest").against("north")
    bedroom.add(112, variant="sage").left_of(bed, 0.12).align(bed, "north")
    bedroom.add(112, variant="sage").right_of(bed, 0.12).align(bed, "north")
    bedroom.add(111).in_front_of(bed, 0.08)
    bedroom.add(161, 6, 4.24)
    bedroom.add(110).corner("northwest")
    desk = bedroom.add(26, 7.56, 5.4).face("north")
    bedroom.add(27, 7.56, 4.46, variant="tan").face(desk)

    bath.flooring("octagon").wallpaper("tile", 1)
    bath.add(121).corner("northeast")
    bath.add(122, 9.84, 0.55)
    bath.add(120, 12.25, 2.37, 180)
    bath.add(125, 10.05, 2.36)
    terrace.flooring("basket", 1)
    terrace.add(152, 11.65, 4.0, 18)
    terrace.add(10, 11.12, 5.19, 170)
    terrace.add(11, 12.28, 5.33)
    terrace.add(164).corner("northwest").avoid()

    # 楼梯间只指定意向位置，让工具在已知楼梯与门口附近选可用空位。
    hall.place(143, near=(2.6, 5.6))
    hall.add(145, variant="sage").face("west").against("east", fraction=0.22).avoid()
    gallery.place(165, near=(2.4, 5.55))
    return house


if __name__ == "__main__":
    print("书房素材示例", catalog.search("复古", category="书房"))
    house = build()
    print(house.inspect().summary())
    print("已导出", house.export(Path("plan.json")))
