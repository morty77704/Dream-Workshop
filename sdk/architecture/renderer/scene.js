// A read-only scene. Only validated, compiled data enters this context.
(() => {
  const {shell, furniture, cover, buildConnections, containsXZ} = DreamGraphics
  const T=DreamGraphics.Tfull||DreamGraphics.T
  const canvas = document.createElement('canvas')
  const gpu = new T.WebGLRenderer({canvas, antialias:true, preserveDrawingBuffer:true})
  gpu.localClippingEnabled = true
  gpu.shadowMap.enabled = true
  gpu.shadowMap.type = T.PCFShadowMap
  const lowWall = new T.Plane(new T.Vector3(0,-1,0), .48)
  let project, models, counts, active

  // Keep openings placed from either side of a shared wall.
  function isolate(level, index, sizes) {
    const spec = level.room, room = (spec.rooms || [spec])[index]
    function belongs(a,b) {
      const ps = room.points
      return ps.some(([x,z],i) => {
        const [u,v] = ps[(i+1)%ps.length]
        const len = (u-x)**2+(v-z)**2
        return [a,b].every(([s,t]) => {
          const d = (s-x)*(u-x)+(t-z)*(v-z)
          return d >= -1e-6 && d <= len+1e-6 && Math.abs((s-x)*(v-z)-(t-z)*(u-x)) < 1e-6
        })
      })
    }
    const start = sizes.slice(0,index).reduce((s,n)=>s+n,0)
    const openings = rows => (rows||[]).filter(o=>belongs(o.a,o.b))
    const floors = level.finishes.floors.filter(f=>f.room===index).map(f=>({...f,room:0}))
    return {...level, room:{...room, doors:openings(spec.doors), windows:openings(spec.windows),
        railings:(spec.railings||[]).filter(([a,b])=>belongs(a,b))},
      finishes:{...level.finishes,floors}, items:level.items.slice(start,start+sizes[index])}
  }

  function assemble({floor,roomIndex}) {
    const world = new T.Scene()
    world.background = new T.Color(0xf5f2eb)
    const layers = [], levels = project.levels
    let y = 0
    for (const [i,original] of levels.entries()) {
      if (floor && i !== floor-1) continue
      const data = roomIndex===null ? original : isolate(original,roomIndex,counts[i])
      const group = new T.Group()
      group.position.y = y
      world.add(group)
      const walls = shell(group,data,i,levels,models)
      for (const item of data.items) group.add(furniture(item))
      const connections = buildConnections(i,!!floor)
      if (roomIndex!==null) {
        for (const obj of [...connections.children]) {
          if (!containsXZ(data.room.points,obj.position.x,obj.position.z)) obj.removeFromParent()
        }
      }
      group.add(connections)
      if (!floor) group.add(cover(data,walls,project.roof,levels[i+1]))
      layers.push({walls,height:data.height})
      y += data.height+.187
    }
    if(project.lot&&roomIndex===null&&(!floor||floor===1))world.add(DreamLotScene.build(T,project.lot,furniture))
    const box = new T.Box3().setFromObject(world)
    const center = box.getCenter(new T.Vector3())
    const radius = box.getSize(new T.Vector3()).length()/2+1
    const sun = new T.DirectionalLight(0xfff5e8,2.12)
    sun.position.copy(center).add(new T.Vector3(radius,2*radius,radius))
    sun.target.position.copy(center)
    sun.castShadow = true
    sun.shadow.mapSize.set(1536,1536)
    sun.shadow.bias = -.0002
    sun.shadow.normalBias = .009
    Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius,near:.1,far:4*radius})
    sun.shadow.camera.updateProjectionMatrix()
    const fill = new T.DirectionalLight(0xedefff,.64)
    fill.position.set(-3,4,-2)
    world.add(sun,sun.target,fill,new T.HemisphereLight(0xfff9f1,0xdecdbb,1.62))
    return {world,layers,center,radius,sun}
  }

  function cutaway(walls,height,x,z,top) {
    for (const w of Object.values(walls)) {
      if (w===walls.base) continue
      const {shared,normal,cap,railing} = w.userData
      w.visible = top || shared || railing || !normal || normal[0]*x+normal[1]*z>.001
      if (shared && !railing) w.traverse(obj=>{
        if (!obj.isMesh || obj===cap) return
        for (const m of [obj.material].flat()) {
          m.clippingPlanes = top ? null : [lowWall]
          m.clipShadows = !top
        }
      })
      if (cap) {
        cap.position.y = shared && !top ? .48-height : 0
        cap.visible = !!shared || top
        cap.material.opacity = .88
      }
    }
  }

  window.initDream = data => {
    project=data.project
    models=data.models
    counts=data.counts
  }
  window.renderDream = ({camera,width,height}) => {
    const {floor,roomIndex,view,angle,zoom} = camera
    const key = JSON.stringify([floor,roomIndex])
    if (key!==active?.key) {
      if (active) {
        active.sun.shadow.dispose()
        active.world.traverse(o=>{
          o.geometry?.dispose()
          if (o.material) for (const m of [o.material].flat()) m.dispose()
        })
      }
      active = {...assemble(camera),key}
    }
    const {world,layers,center,radius} = active
    const top = view==='top'
    const yaw = angle*Math.PI/180, pitch = top ? Math.PI/2 : floor ? .59 : .41
    const x = Math.sin(yaw), z = Math.cos(yaw)
    // Only the landing belongs in an oblique upper-floor cutaway.
    DreamGraphics.landingClip.constant = top ? 1.15 : .18
    if (floor) for (const l of layers) cutaway(l.walls,l.height,x,z,top)
    const eye = new T.OrthographicCamera()
    eye.rotation.set(-pitch,yaw,0,'YXZ')
    eye.position.set(0,0,3*radius).applyQuaternion(eye.quaternion).add(center)
    eye.updateMatrixWorld()
    // Bound each visible mesh in camera space, keeping roof and stair tops in frame.
    const frame = new T.Box3()
    world.updateMatrixWorld(true)
    world.traverseVisible(o=>{
      if (!o.isMesh || o.material===undefined) return
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox()
      frame.union(o.geometry.boundingBox.clone().applyMatrix4(eye.matrixWorldInverse.clone().multiply(o.matrixWorld)))
    })
    const size = frame.getSize(new T.Vector3()), mid = frame.getCenter(new T.Vector3())
    const unit = Math.max(size.x/width,size.y/height)*1.1/zoom
    if (!(unit>0 && Number.isFinite(unit))) throw Error('Invalid camera bounds')
    Object.assign(eye,{left:mid.x-width*unit/2,right:mid.x+width*unit/2,
      top:mid.y+height*unit/2,bottom:mid.y-height*unit/2,near:.01,far:6*radius})
    eye.updateProjectionMatrix()
    gpu.setSize(width,height,false)
    gpu.render(world,eye)
    if (gpu.getContext().isContextLost()) throw Error('WebGL context lost')
    return canvas.toDataURL('image/png').split(',')[1]
  }
})()
