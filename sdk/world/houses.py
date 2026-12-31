"""Read-only Dream-Furniture house catalog. No Git credentials or editor required."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
import json
import re

SNAPSHOT = '1632a7ec7e74a7fefb67fba6ab11b24108418df1'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def home_save(value):
    if not isinstance(value, dict) or value.get('version') not in (15, 17, 18, 19, 20, 21):
        raise ValueError('需要 V0.39 可读的单宅存档（15、17–21）。请先将 plan.json 编译成住宅。')
    floors = value.get('levels', [value])
    if not floors or not all(isinstance(f.get('room'), dict) and isinstance(f.get('items'), list) for f in floors):
        raise ValueError('住宅缺少楼层、房间或家具清单')
    if value['version'] == 21 and not value.get('lot'):
        raise ValueError('住宅缺少地皮数据')
    return value


def polygons(room):
    if room.get('rooms'):
        return [p for child in room['rooms'] for p in polygons(child)]
    if room.get('points'):
        return [room['points']]
    x, z = room['width']/2, room['depth']/2
    c = room.get('cutout')
    corner = [[x, z]]
    if c:
        a, b = x-c['width'], z-c['depth']
        corner = [[x, b], [a, b], [a, z]]
    return [[[-x, -z], [x, -z], *corner, [-x, z]]]


def footprint(home):
    from math import ceil, isfinite
    lot = home.get('lot')
    if lot:
        side = lot['size']
        result = (side, lot['x']+side/2, lot['z']+side/2)
    else:
        pts = []
        for level in home.get('levels', [home]):
            room = level['room']
            for poly in polygons(room):
                pts.extend(poly)
            for line in room.get('wallLines', []):
                pts.extend(line[:2])
        x, z = zip(*pts)
        result = (ceil(max(max(x)-min(x), max(z)-min(z))+4), (max(x)+min(x))/2, (max(z)+min(z))/2)
    if not all(isfinite(i) for i in result) or not 1 <= result[0] <= 100:
        raise ValueError('住宅地皮或坐标无效')
    return result


class Catalog:
    def __init__(self, root='house-cache', revision=SNAPSHOT, offline=False):
        if not re.fullmatch(r'main|[a-f0-9]{40}', revision):
            raise ValueError('revision 使用 main 或完整提交号')
        self.root = Path(root)
        self.offline = offline
        self.url = 'https://raw.githubusercontent.com/morty77704/Dream-Furniture/'+revision+'/houses/'

    def _get(self, key, refresh=False):
        file = self.root / key
        if file.exists() and not refresh:
            return file.read_bytes()
        if self.offline:
            raise FileNotFoundError(f'离线目录缺少 {key}')
        with urlopen(self.url+key, timeout=30) as response:
            content = response.read(32_000_001)
        if len(content)>32_000_000:
            raise ValueError('单文件超过 32 MB')
        return content

    def _cache(self, key, data):
        path = self.root / key
        if not self.offline and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def list(self, refresh=False):
        data = self._get('index.json', refresh)
        doc = json.loads(data)
        if doc.get('format') != 'dream-houses/1':
            raise ValueError('住宅索引格式错误')
        self._cache('index.json', data)
        if refresh:
            (self.root / 'index.json').write_bytes(data)
        return [row for row in doc['items'] if row['kind']=='house']

    def get(self, key, version=1):
        if not re.fullmatch('[a-z0-9-]{1,70}', key) or type(version) is not int or version < 1:
            raise ValueError('无效住宅 ID 或版本')
        base = f'{key}/v{version}/'
        meta = self._get(base+'meta.json')
        raw = self._get(base+'house.json')
        if sha256(raw).hexdigest() != json.loads(meta)['files']['house.json']:
            raise ValueError(f'{key} 的住宅内容与索引校验值不符，请重新获取')
        home = home_save(json.loads(raw))
        self._cache(base+'meta.json', meta)
        self._cache(base+'house.json', raw)
        return home


if __name__ == '__main__':
    for row in Catalog().list():
        print(row['id'], 'v'+str(row['version']), row['name'], row['floors'], '层', row['author'])
