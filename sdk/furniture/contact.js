// Runs inside the offline renderer. Use actual tessellated surfaces, in metres.
// A face pair is separated if any separating axis has a gap above tolerance.
(tolerance => {
  const {Vector3: Vec, Box3: Box} = window.Kit3D
  const meshes = window.reviewMeshes()
  const sub = (a,b) => new Vec().subVectors(a,b)
  const cross = (a,b) => new Vec().crossVectors(a,b)
  let budget = 2500000
  const gap = (a,b) => Math.max(a.min.x-b.max.x,b.min.x-a.max.x,
    a.min.y-b.max.y,b.min.y-a.max.y,a.min.z-b.max.z,b.min.z-a.max.z)
  function separated(a,b,n) {
    const epsilon = tolerance*n.length()
    if(epsilon<1e-17) return false
    const p=a[0].dot(n),q=a[1].dot(n),r=a[2].dot(n)
    const x=b[0].dot(n),y=b[1].dot(n),z=b[2].dot(n)
    return Math.min(p,q,r)-Math.max(x,y,z)>epsilon || Math.min(x,y,z)-Math.max(p,q,r)>epsilon
  }
  function touch(a,b) {
    const edges = q => [sub(q[1],q[0]),sub(q[2],q[1]),sub(q[0],q[2])]
    const e=edges(a),f=edges(b),n=cross(e[0],e[1]),m=cross(f[0],f[1])
    if(separated(a,b,n)||separated(a,b,m))return false
    // Include in-plane normals for coplanar triangles.
    for(const v of e){
      if(separated(a,b,cross(n,v)))return false
      for(const w of f)if(separated(a,b,cross(v,w)))return false
    }
    return !f.some(w=>separated(a,b,cross(m,w)))
  }
  function node(rows) {
    const box=new Box()
    for(const r of rows)box.union(r.box)
    if(rows.length<=6)return {box,rows}
    const s=box.getSize(new Vec())
    const k=s.x>=s.y&&s.x>=s.z?'x':s.y>=s.z?'y':'z'
    rows.sort((a,b)=>a.box.min[k]+a.box.max[k]-b.box.min[k]-b.box.max[k])
    const i=rows.length>>1
    return {box,left:node(rows.slice(0,i)),right:node(rows.slice(i))}
  }
  function tree(mesh) {
    const g=mesh.geometry,positions=g.attributes.position
    const vertices=Array.from({length:positions.count},(_,i)=>
      new Vec().fromBufferAttribute(positions,i).applyMatrix4(mesh.matrixWorld))
    const idx=g.index?.array, rows=[]
    for(let i=0;i<(idx?.length??vertices.length);i+=3){
      const pts=[0,1,2].map(k=>vertices[idx?idx[i+k]:i+k])
      if(cross(sub(pts[0],pts[1]),sub(pts[0],pts[2])).lengthSq()<1e-30)continue
      rows.push({pts,box:new Box().setFromPoints(pts)})
    }
    if(!rows.length)throw new Error('部件没有有效三角面，请检查尺寸和路径')
    return node(rows)
  }
  function intersect(a,b) {
    if(--budget<0)throw new Error('接触检测超出计算预算，请简化模型或分件审查')
    if(gap(a.box,b.box)>tolerance)return false
    if(!a.rows)return intersect(b,a.left)||intersect(b,a.right)
    if(!b.rows)return intersect(a,b.left)||intersect(a,b.right)
    for(const i of a.rows)for(const j of b.rows){
      if(gap(i.box,j.box)<=tolerance && touch(i.pts,j.pts))return true
    }
    return false
  }
  const trees=meshes.map(tree), roots=trees.map((_,i)=>i)
  const find=i=>roots[i]===i?i:(roots[i]=find(roots[i]))
  for(let i=0;i<trees.length;i++)for(let j=0;j<i;j++){
    if(find(i)!==find(j)&&intersect(trees[i],trees[j]))roots[find(i)]=find(j)
  }
  const groups=new Map(),total=new Box()
  trees.forEach(({box},i)=>{
    const key=find(i)
    if(!groups.has(key))groups.set(key,{ids:[],box:new Box()})
    const group=groups.get(key)
    group.ids.push(i)
    group.box.union(box)
    total.union(box)
  })
  return {size:total.getSize(new Vec()).toArray(),groups:[...groups.values()].map(({ids,box})=>
    ({ids,min:box.min.toArray(),max:box.max.toArray()}))}
})
