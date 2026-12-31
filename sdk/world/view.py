"""Self-contained, north-up survey sheet. Only SVG text and shapes, no external requests."""
from html import escape
from math import cos,sin,radians
from houses import polygons,footprint
from routes import path,WIDTH,CROWN


def points(poly):
    return ' '.join(f'{x:.2f},{z:.2f}' for x,z in poly)


def map_svg(town,report,out,terrain=False):
    d=town.data
    b=d['bounds']
    l,t,r,h=[b[k] for k in ('left','top','right','bottom')]
    x,z=r-l,h-t
    side=1032
    scale=side/max(x,z)
    ox,oz=44+(side-x*scale)/2,114+(side-z*scale)/2
    height=max(1200,310+len(d['plots'])*47+len(town.zones)*36)
    name=escape(d['name'])
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="{height}" viewBox="0 0 1500 {height}">',
       """<style>text{font-family:"Microsoft YaHei",sans-serif;fill:#224e42} .sm{font-size:15px;letter-spacing:1px}.en{font:600 13px Georgia;letter-spacing:2px}.id{font:700 14px Georgia;fill:#fffdf4;text-anchor:middle} .head{font:700 36px SimSun;letter-spacing:4px}</style>
       <rect width="100%" height="100%" fill="#faf8ee"/>""",
       f'<text x="44" y="64" class="head">{name} · 总平面图</text>',
       f'<text x="1075" y="63" text-anchor="end" class="sm">北 ↑　　{x} × {z} 米　　{len(d["plots"])} 栋　　{len(report.links)} 户接通</text>',
       f'<svg x="{ox}" y="{oz}" width="{x*scale}" height="{z*scale}" viewBox="{l} {t} {x} {z}" overflow="hidden">',
       f'<rect x="{l}" y="{t}" width="{x}" height="{z}" fill="#c3d7a5"/>']
    if terrain:
        s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{max(1,round(2048*x/max(x,z)))}" height="{max(1,round(2048*z/max(x,z)))}" viewBox="{l} {t} {x} {z}">',s[-1]]
    put=s.append
    for idx,row in enumerate(d['environment']['paint']):
        left,top,right,bottom=row.get("clip",(l,t,r,h))
        put(f'<clipPath id="c{idx}"><rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}"/></clipPath><g clip-path="url(#c{idx})">')
        color=['#c3d7a5','#85ad79','#ddd990','#c09e78','#f2dbad','#d5cdbc','#a5a795'][row['kind']]
        pts=row['points']
        if len(pts)==1:
            put(f'<circle cx="{pts[0][0]}" cy="{pts[0][1]}" r="{row["r"]}" fill="{color}"/>')
        else:
            put(f'<polyline stroke="{color}" stroke-width="{2*row["r"]}" points="{points(pts)}" fill="none" stroke-linejoin="round" stroke-linecap="round" opacity=".72"/>')
        put('</g>')
    water=''.join(f'M{a/4} {j/4}H{c/4}v.28H{a/4}Z' for j,a,c in d['environment']['water'])
    if water: put(f'<path d="{water}" fill="#61aaa5" stroke="#61aaa5" stroke-width=".14"/>')
    for i,p in enumerate(d['environment']['plants']):
        if terrain or i in report.hidden: continue
        tint=['#528252','#35675b','#edaba8','#90ac45','#74934c','#fff2cb'][p['kind']]
        rr=CROWN[p['kind']]*p['scale']
        put(f'<circle cx="{p["x"]}" cy="{p["z"]}" r="{rr:.2f}" fill="{tint}" stroke="#335934" stroke-width=".08"/>')
    for edge in (True,False):
        for line in report.links+d['roads']:
            k=line['kind']
            color='#a39572' if edge else ['#fbefce','#e0a285','#eee7d7','#7d8582'][k]
            put(f'<polyline points="{points(path(line))}" stroke="{color}" stroke-width="{WIDTH[k]+(.25 if edge else 0)}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    if terrain: return ''.join(s)+'</svg>'
    for node in report.network['nodes']:
        if len(node['links'])>=3:
            put(f'<circle cx="{node["at"][0]}" cy="{node["at"][1]}" r=".47" fill="#e09a3b" stroke="#875f19" stroke-width=".09"/>')
    for p in d['plots']:
        size,cx,cz=footprint(p['home'])
        a=size/2
        put(f'<g transform="translate({p["x"]},{p["z"]}) rotate({-p["angle"]})">')
        put(f'<rect x="{-a}" y="{-a}" width="{size}" height="{size}" fill="#dae1b7" stroke="#fffce5" stroke-width=".26"/>')
        put(f'<g transform="translate({-cx},{-cz})">')
        color={'moss':'#477163','slate':'#56626b','coffee':'#936448','clay':'#c5724a'}.get((p['home'].get('roof') or {}).get('color'),'#a47954')
        for level in p['home'].get('levels',[p['home']]):
            for poly in polygons(level['room']):
                put(f'<polygon points="{points(poly)}" fill="{color}" stroke="#fff7df" stroke-width=".16"/>')
        g=p['gate']
        put(f'</g><g transform="rotate({-g["side"]*90})"><path d="M{g["offset"]*size-1} {a}h2" stroke="#166456" stroke-width=".65"/></g></g>')
    put('</svg>')
    for i,p in enumerate(d['plots'],1):
        px=ox+(p['x']-l)*scale
        pz=oz+(p['z']-t)*scale
        put(f'<circle cx="{px}" cy="{pz}" r="14" stroke="white" stroke-width="1.5" fill="#204f44"/><text x="{px}" y="{pz+5}" class="id">{i:02d}</text>')
    put('<path d="M1108 44V1148" stroke="#c9caba"/><text x="1142" y="55" class="en">DREAM WORKSHOP　/　0.40</text>')
    put('<text x="1142" y="105" font-size="23" font-weight="bold">地点索引</text>')
    for i,p in enumerate(d['plots'],1):
        y=110+47*i
        put(f'<text x="1142" y="{y}" class="en">{i:02d}</text><text x="1180" y="{y}" font-size="18">{escape(p["name"][:11])}</text>')
        put(f'<text x="1450" y="{y}" text-anchor="end" class="sm">{escape(p.get("owner","")[:6])}</text>')
    y=175+len(d['plots'])*47
    put(f'<path d="M1142 {y-28}h306" stroke="#c9caba"/>')
    for label,area in town.zones:
        put(f'<text x="1142" y="{y}" class="sm">{escape(label)}</text>')
        put(f'<text x="1450" y="{y}" text-anchor="end" class="sm">{area[0]}, {area[1]} → {area[2]}, {area[3]}</text>')
        y+=36
    put(f'<text x="1142" y="{y+30}" class="sm">金色圆点为路口，深绿短线为入口</text>')
    put(f'<path d="M44 1170h{10*scale}" stroke="#244e43" stroke-width="4"/><text x="{60+10*scale}" y="1176" class="sm">10 米</text>')
    put('<text x="1076" y="1176" text-anchor="end" class="sm">建筑轮廓与地皮示意　·　东为 +X，南为 +Z</text></svg>')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(s),encoding='utf8')
    return out
