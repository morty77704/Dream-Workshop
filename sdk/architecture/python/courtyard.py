"""松风茶庭。运行 python courtyard.py；可在命令行指定一个尚不存在的输出文件。"""
import sys
from pathlib import Path

from dream import House


def build():
    house = House("松风茶庭", roof={"kind": "hip", "color": "moss", "pitch": 23})
    room = house.add_floor(facade="lime").room("茶室", -3, -5, 6, 4)
    room.door(0, -1, opened=True).window(-3, -3, "small")
    room.window(1.85, -1, "small").window(-1.85, -1, "small")
    room.wallpaper("panel", 1).flooring("oak")
    room.add(10, -1.6, -3.4, 0)
    room.add(11, -0.4, -3.4)

    # 地皮从 (-7,-7) 到 (7,7)。从正门走到南边界，左右分开布置水景和休憩区。
    house.set_lot(-7, -7, 14, ground="grass")
    house.lot_patch("stone", 0, 3, 1.4, 8)
    house.lot_patch("water", -3.4, 2.5, 4, 2.4, shape="ellipse", angle=30)
    house.lot_object("lotus", -3.4, 2.5, .65, .65, .4)
    house.lot_object("bamboo", -5.2, -3, 1.4, 1.4, 3)
    house.lot_object("pine", 4.9, -2, 2.2, 2.2, 3.5)
    house.lot_object("stone-lantern", -1.2, 5.3, .55, .55, 1)
    house.lot_patch("wood", 3.6, 2.6, 3.8, 3, angle=-15)
    # 藤椅的原始正面为 52°。要望向西边的水池，模型需旋转 -90° - 52°。
    house.lot_furniture(10, 4.1, 2.6, -142, scale=1, variant="original")
    house.lot_furniture(11, 2.9, 2.6)
    for x in (-3.8, 3.8):
        house.lot_object("fence", x, 6.4, 5.3, .2, 1)
    house.lot_object("rock", -5.4, .3, .9, .7, 1.1)
    house.lot_object("bamboo", 5.9, 4.8, 1.1, 1.1, 2.5)
    return house


if __name__ == "__main__":
    house = build()
    print(house.inspect().summary())
    target = Path(sys.argv[1] if len(sys.argv)>1 else "courtyard-plan.json")
    print("已导出", house.export(target))
