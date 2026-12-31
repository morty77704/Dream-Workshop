"""Offline regression checks. Run from either the checkout or the release ZIP."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest
from houses import read, Catalog
from world import World

HOME=Path(__file__).with_name('venues')/'bakery.json'


class TestWorld(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir=Path(folder.name)
        self.src=self.dir/'old.json'
        self.dst=self.dir/'new.json'
        self.t=World()
        self.t.road('stone',(-35,0),(35,0))
        self.t.place(HOME,-15,-14,name='面包房')

    def test_cross_and_link(self):
        self.t.road('path',(6,-30),(6,30))
        v=self.t.inspect()
        v.check()
        self.assertEqual((len(v.links),len(v.components)),(1,1))
        self.assertGreaterEqual(len(v.network['edges']),5)

    def test_collision_blocks_export(self):
        self.t.place(HOME,-14,-14,name='重复')
        with self.assertRaisesRegex(ValueError,'重叠'):
            self.t.export(self.dst)
        self.assertFalse(self.dst.exists())

    @unittest.skipUnless(shutil.which('node'),'needs Node')
    def test_yard_collision(self):
        objects=self.t.data['plots'][0]['home']['lot']['objects']
        objects.append(objects[0].copy())
        self.assertIn('面包房',self.t.inspect().errors[0])

    def test_water_and_road(self):
        self.t.pond(25,0,2)
        self.assertIn('穿过水域',self.t.inspect().summary())

    def test_road_and_house(self):
        self.t.road('brick',(-35,-15),(22,-15))
        self.assertIn('侵入',self.t.inspect().summary())

    def test_disconnected(self):
        self.t.road('path',(-15,24),(24,24))
        with self.assertRaisesRegex(ValueError,'互不相通'):
            self.t.export(self.dst,strict=True)

    def test_scope_preserves_previous_work(self):
        t=World.load(self.t.export(self.src),scope=(5,5,45,45))
        t.paint('meadow',[(15,20)])
        self.assertTrue(t.plant('cherry',15,20))
        t.pond(30,30,4)
        self.assertFalse(t.plant('pine',30,30))
        new=read(t.export(self.dst))
        for k in ('plots','roads','network'):
            self.assertEqual(new[k],read(self.src)[k])
        self.assertEqual(World.load(self.dst).data,t.data)

    def test_protection(self):
        self.t.export(self.src)
        with self.assertRaisesRegex(ValueError,'只读'):
            World.load(self.src).plant('cherry',12,12)
        t=World.load(self.src,scope=(5,5,45,45))
        with self.assertRaisesRegex(ValueError,'另存'):
            t.export(self.src,overwrite=True)
        with self.assertRaisesRegex(ValueError,'超出'):
            t.move(1,18,18)
        t.data['plots'][0]['owner']='X'
        with self.assertRaisesRegex(ValueError,'范围外'):
            t.export(self.dst)

    def test_keep_original_driveway(self):
        t=World.load(self.t.export(self.src),scope=(-30,-6,-1,-1))
        t.road('path',(-22,-4),(-8,-4))
        with self.assertRaisesRegex(ValueError,'入户路线'):
            t.export(self.dst)

    def test_authorized_move(self):
        t=World.load(self.t.export(self.src),scope=(-38,-30,38,10))
        t.move(1,10,-14)
        self.assertEqual(read(t.export(self.dst))['plots'][0]['x'],10)

    def test_cloud_cache_integrity(self):
        catalog=Catalog(self.dir,offline=True)
        base=self.dir/'demo'/'v1'
        base.mkdir(parents=True)
        (base/'meta.json').write_text('{"files":{"house.json":"invalid"}}')
        shutil.copyfile(HOME,base/'house.json')
        with self.assertRaisesRegex(ValueError,'校验'):
            catalog.get('demo')

    def test_seed(self):
        a,b=World(seed=9),World(seed=9)
        for t in (a,b):
            t.grove(['pine','cherry'],0,0,20,20,50)
        self.assertEqual(a.env,b.env)


if __name__=='__main__':
    unittest.main()
