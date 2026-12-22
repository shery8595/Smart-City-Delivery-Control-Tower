function cityView(root, {decisions,grid,heat,risk,stops,tracks,colors}) {
  if (!root) return
  const find = s => root.querySelector(s)
  const canvas = find('canvas'), ctx = canvas.getContext('2d')
  const layer = document.createElement('canvas')
  let g = layer.getContext('2d')
  const range = find('input'), play = find('.replay button'), tip = find('.cellDetail')
  const [iso,plan,plus,minus,reset,full] = root.querySelectorAll('.mapCanvas button')
  const N = grid.length, tau = Math.PI*2
  let width,height,unit,ox,oy,cos,sin,tilt,lift,ratio,drag,timer,raf
  let angle=.58, pitch=.68, zoom=1, dx=0, dy=0, flat=false
  const clamp = (n,l,h) => Math.max(l,Math.min(n,h))
  // Orthographic camera. World x is column, y is row, z is elevation.
  function project(x,y,z=0) {
    x-=N/2; y-=N/2
    return [ox+unit*(cos*x-sin*y),oy+unit*((sin*x+cos*y)*tilt-z*lift)]
  }
  function face(points,color,stroke=0) {
    g.beginPath()
    for (const p of points) g.lineTo(...project(...p))
    g.closePath()
    g.fillStyle=color;g.fill()
    if(stroke){g.strokeStyle=color;g.lineWidth=stroke;g.stroke()}
  }
  function patch(x,y,w,d,z,color,stroke=0){
    face([[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]],color,stroke)
  }
  function block(x,y,w,d,z,h,top,left,right) {
    const a=x+(sin>=0?w:0), b=y+(cos>=0?d:0), t=z+h
    if (!flat) {
      face([[a,y,z],[a,y+d,z],[a,y+d,t],[a,y,t]],right,.35)
      face([[x,b,z],[x+w,b,z],[x+w,b,t],[x,b,t]],left,.35)
    }
    patch(x,y,w,d,t,top,.35)
  }
  const buildings=[
    ['#f5faff','#9db3cf','#627fa7'],
    ['#dcebf7','#728eb5','#455f86'],
    ['#f9f5ec','#c4c9d1','#8699b0'],
    ['#c7e3f3','#729cbb','#41658b']
  ]
  function building(x,y,seed){
    const h=flat?0:.45+(seed%6)*.23+(seed%11===0?.85:0)
    block(x+.07,y+.07,.86,.86,0,h,...buildings[seed%4])
    if(!flat) {
      const a=x+(sin>0?.93:.07), b=y+(cos>0?.93:.07)
      for(let z=.15;h-.1>z;z+=.28) {
        const glass=seed%4===3?'#a4d9ed':'#385579aa'
        face([[a,y+.15,z],[a,y+.85,z],[a,y+.85,z+.11],[a,y+.15,z+.11]],glass)
        face([[x+.15,b,z],[x+.85,b,z],[x+.85,b,z+.11],[x+.15,b,z+.11]],glass)
      }
    }
    patch(x+.15,y+.15,.70,.70,h,'#829bb644')
    block(x+.24,y+.21,.30,.36,h,.12,'#fafcff','#94a9c4','#647e9d')
  }
  function tree(x,y,s){
    patch(x-.05,y-.06,.42,.31,0,'#26694d38')
    const [a,b]=project(x,y,.33), r=s*unit
    const leaf=g.createRadialGradient(a-r*.43,b-r*.53,0,a,b,r)
    leaf.addColorStop(0,'#99df8b');leaf.addColorStop(.6,'#47ac78');leaf.addColorStop(1,'#25816a')
    g.fillStyle=leaf;g.beginPath();g.arc(a,b,r,0,tau);g.fill()
  }
  function routes(){
    for(const outline of [true,false]) for(const {v,frames} of tracks){
      g.beginPath()
      for(const [[r,c]] of frames) g.lineTo(...project(c+.5,r+.5,.04))
      g.lineCap=g.lineJoin='round'
      g.strokeStyle=outline?'#fff':colors[v-1]
      g.lineWidth=Math.max(2.5,unit*.27)+(outline?2.8:0)
      g.stroke()
    }
  }
  function scene(){
    const rect=canvas.getBoundingClientRect()
    width=rect.width;height=rect.height
    if(!width||!height)return
    ratio=Math.max(2,window.devicePixelRatio)
    canvas.width=layer.width=Math.round(width*ratio)
    canvas.height=layer.height=Math.round(height*ratio)
    for(const c of [g,ctx]) c.scale(ratio,ratio)
    cos=flat?1:Math.cos(angle);sin=flat?0:Math.sin(angle)
    tilt=flat?1:pitch;lift=Math.sqrt(1-tilt*tilt)
    unit=zoom*Math.min((width-24)/(N*1.0),(height-82)/(N*tilt+lift*1.6))/(Math.abs(cos)+Math.abs(sin))
    ox=width/2+dx;oy=height/2+16+dy
    g.save()
    g.shadowColor='#264d8680';g.shadowBlur=unit*ratio*1.4;g.shadowOffsetY=unit*ratio*.65
    patch(0,0,N,N,-.75,'#6b8caf')
    g.restore()
    block(0,0,N,N,-.8,.66,'#b7cbe1','#94afce','#6689b2')
    block(0,0,N,N,-.14,.14,'#e7edf4','#f8fbff','#c6d7ed')
    const objects=[]
    const normal=['#e3eaf2','#a5dbb8','#efd6b2','#7acdf1']
    for(let y=0;N>y;y++)for(let x=0;N>x;x++){
      const k=grid[y][x],p=risk[y][x],seed=((x+2)*431+(y+3)*227+x*y*137)%997
      const color=k===-1?'#93a7bf':heat?(p>.5?'#f49982':p>.3?'#fbd486':'#abe5d2'):normal[k]
      patch(x,y,1,1,0,color,.65)
      if(flat||heat)patch(x+.025,y+.025,.95,.95,0,'#ffffff2b')
      if(k===-1)objects.push({x,y,seed,k})
      else if(!heat){
        if(k===1) objects.push({x,y,seed,k})
        if(k===3)for(let i=0;i!==3;i++)patch(x+.12+i%2*.21,y+.21+i*.24,.44,.065,0,'#c1f3ff')
        if(k===2)for(let i=0;i!==3;i++)patch(x+.14+i%2*.36,y+.15+i*.28,.22,.09,0,'#d8b888')
        if(k===0){
          if(grid[y][x+1]===0)patch(x+.72,y+.45,.56,.1,0,'#fff')
          if(grid[y+1]?.[x]===0)patch(x+.45,y+.72,.1,.56,0,'#fff')
        }
      }
    }
    if(!flat)for(const {x,y,k} of objects)if(k===-1)
      face([[x+.1,y+.1],[x+.9,y+.1],[x+1.32,y+.44],[x+1.32,y+1.24],[x+.5,y+1.24],[x+.1,y+.9]],'#28467726')
    objects.sort((a,b)=>(a.x-b.x)*sin+(a.y-b.y)*cos)
    for(const {x,y,seed,k} of objects){
      if(k===-1)building(x,y,seed)
      else {
        tree(x+.38,y+.39,.28)
        if(seed%3===0)tree(x+.71,y+.68,.2)
      }
    }
    // Keep paths visible even on the far side of a tall building.
    routes()
    show()
  }
  // Draw the cargo box, cab and windshield in the direction of travel.
  function vehicle(frames,n,color,enemy=false){
    const i=Math.min(n,frames.length-1)
    const index=enemy?1:0
    const [r,c]=frames[i][index], [pr,pc]=frames[Math.max(i-1,0)][index]||[r,c]
    const vertical=r!==pr, sign=vertical?Math.sign(r-pr):Math.sign(c-pc)||1
    const scale=clamp(17/unit,1,1.5)
    function part(offset,length,breadth,z,h,top,side){
      const a=(sign*offset-length/2)*scale, b=-breadth*scale/2
      block(c+.5+(vertical?b:a),r+.5+(vertical?a:b),
            scale*(vertical?breadth:length),scale*(vertical?length:breadth),
            z*scale,h*scale,top,side,side)
    }
    part(0,1.04,.62,0,.15,'#213553','#12223d')
    if(enemy){
      part(0,1.02,.68,.15,.23,'#ff373b','#ab102d')
      part(-.05,.67,.55,.38,.18,'#17253a','#202c46')
      part(-.05,.39,.54,.56,.06,'#ff2738','#960623')
      part(-.05,.09,.5,.62,.06,'#fff','#fff')
      return
    }
    const cab=()=>{
      part(.34,.34,.52,.15,.27,'#193552',color)
      part(.27,.2,.53,.42,.05,color,'#d6eeff')
    }
    const cargo=()=>{
      part(-.18,.68,.62,.15,.48,'#fff',color)
      part(-.18,.52,.47,.63,.02,color,color)
    }
    if(sign*(vertical?cos:sin)>0){cargo();cab()}else{cab();cargo()}
  }
  const feed=find('.rivalFeed'),jump=feed.querySelector('button')
  const collision=([van,r])=>r&&van[0]===r[0]&&van[1]===r[1]
  const hits=[...new Set(tracks.flatMap(t=>t.frames.flatMap((f,i)=>collision(f)?[i]:[])))].sort((a,b)=>a-b)
  jump.hidden=!hits.length
  jump.onclick=()=>{
    stop()
    range.value=hits.find(i=>i>Number(range.value))??hits[0]
    show()
  }
  function status(n){
    const active=tracks.filter(t=>t.frames[n]?.[1])
    const caught=active.filter(t=>collision(t.frames[n]))
    feed.hidden=!decisions&&!hits.length&&!active.length
    feed.classList.toggle('caught',!!caught.length)
    let text=active.length?'Blocker active':'No Blocker on this move'
    if(caught.length){
      text='Intercepted · '+caught.map(t=>'V'+t.v+' at ('+t.frames[n][0].join(', ')+')').join(' · ')
      if(timer)stop()
    }else if(decisions){
      const move=decisions[n]
      text=move?(move.nodes?'Minimax · '+move.nodes+' nodes':'A*')+' · Van ('+
        tracks[0].frames[n][0].join(', ')+') → planned ('+move.action.join(', ')+')':'Reached stop 4'
    }
    feed.querySelector('span').textContent=text
  }
  function show(){
    if(!width||!height)return
    ctx.drawImage(layer,0,0,width,height)
    const n=+range.value, pins=[]
    status(n)
    find('output').textContent='Move '+n+' / '+range.max
    function pin([r,c],text,color,mobile){
      const [x,y]=project(c+.5,r+.5)
      if(0>x||x>width||0>y||y>height)return
      if(pins.some(p=>p.text===text&&p.x===x&&p.y===y))return
      const radius=clamp(unit*.66,9,14)
      let a=clamp(x,radius+3,width-radius-3),b=y-(mobile?radius+19:radius+4)
      for(let i=0;i!==20;i++){
        if(!pins.some(p=>2*radius+5>Math.hypot(p.a-a,p.b-b)))break
        a=x+(i%2?-1:1)*(radius*2+6)*(1+Math.floor(i/2)%2)
        b=y-radius-7-Math.floor(i/4)*(radius*2+2)
      }
      pins.push({x,y,a,b,text,color,radius,mobile})
    }
    stops.forEach((p,i)=>pin(p,i||'D',i?'#192b46':'#03665d',false))
    for(const {v,frames} of tracks){
      const [van,rival]=frames[Math.min(n,frames.length-1)]
      pin(van,'V'+v,colors[v-1],true)
      if(rival&&frames[n])pin(rival,'R','#d12951',true)
    }
    for(const {x,y,a,b,color,mobile} of pins){
      ctx.strokeStyle=color;ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(x,y);ctx.stroke()
      ctx.beginPath();ctx.arc(x,y,mobile?5:3,0,tau);ctx.fillStyle=color;ctx.fill()
      ctx.strokeStyle='white';ctx.lineWidth=1.4;ctx.stroke()
    }
    const background=g
    g=ctx
    for(const {v,frames} of tracks)vehicle(frames,n,colors[v-1])
    for(const {frames} of tracks){
      if(!frames[n]?.[1])continue
      vehicle(frames,n,'#f32640',true)
      if(collision(frames[n])){
        const [r,c]=frames[n][0]
        ctx.beginPath();ctx.arc(...project(c+.5,r+.5),Math.max(unit*.85,13),0,tau)
        ctx.strokeStyle='#ef1744';ctx.lineWidth=3;ctx.stroke()
      }
    }
    g=background
    for(const {a,b,text,color,radius:r,mobile} of pins){
      ctx.beginPath()
      if(mobile)ctx.roundRect(a-r-2,b-r,r*2+4,r*2,6)
      else ctx.arc(a,b,r,0,tau)
      ctx.shadowColor='#18365e66';ctx.shadowBlur=7;ctx.shadowOffsetY=3
      ctx.fillStyle=color;ctx.fill();ctx.shadowColor='transparent'
      ctx.strokeStyle='white';ctx.lineWidth=1.8;ctx.stroke()
      ctx.fillStyle='white';ctx.font='bold '+Math.max(10,r)+'px Arial'
      ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(text,a,b+.6)
    }
  }
  function stop(){
    clearInterval(timer);timer=null;play.textContent='▶';play.setAttribute('aria-label','Play replay')
  }
  range.oninput=()=>{stop();show()}
  play.onclick=()=>{
    if(timer){stop();return}
    if(range.value===range.max)range.value=0
    show();play.textContent='Ⅱ';play.setAttribute('aria-label','Pause replay')
    timer=setInterval(()=>{
      if(!root.isConnected||range.value===range.max){stop();return}
      range.stepUp();show()
    },decisions?800:240)
  }
  function update(){
    tip.hidden=true
    find('.cityHint').textContent=zoom>1?'Drag to pan':flat?'Top view':'Drag to rotate'
    cancelAnimationFrame(raf);raf=requestAnimationFrame(scene)
  }
  function setZoom(z){
    zoom=clamp(z,1,3)
    dx=clamp(dx,-width*(zoom-1)/2,width*(zoom-1)/2)||0
    dy=clamp(dy,-height*(zoom-1)/2,height*(zoom-1)/2)||0
    update()
  }
  function mode(top){
    flat=top;iso.setAttribute('aria-pressed',!flat);plan.setAttribute('aria-pressed',flat)
    angle=.58;pitch=.68;setZoom(1)
  }
  iso.onclick=()=>mode(false);plan.onclick=()=>mode(true);reset.onclick=()=>mode(flat)
  plus.onclick=()=>setZoom(zoom+.5);minus.onclick=()=>setZoom(zoom-.5)
  full.hidden=!document.fullscreenEnabled
  full.onclick=()=>document.fullscreenElement?document.exitFullscreen():root.requestFullscreen()
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId)
    drag={x:e.clientX,y:e.clientY,angle,pitch,dx,dy}
  }
  canvas.onlostpointercapture=()=>{drag=null}
  canvas.onpointerleave=()=>{tip.hidden=true}
  canvas.onpointermove=e=>{
    if(drag){
      const x=e.clientX-drag.x,y=e.clientY-drag.y
      if(zoom>1){
        dx=clamp(drag.dx+x,-width*(zoom-1)/2,width*(zoom-1)/2)
        dy=clamp(drag.dy+y,-height*(zoom-1)/2,height*(zoom-1)/2)
      }else if(!flat){
        angle=drag.angle+x*.009;pitch=clamp(drag.pitch+y*.003,.38,.94)
      }
      update();return
    }
    const u=(e.offsetX-ox)/unit,v=(e.offsetY-oy)/(unit*tilt)
    const x=Math.floor(N/2+cos*u+sin*v),y=Math.floor(N/2-sin*u+cos*v)
    const k=grid[y]?.[x]
    tip.hidden=k===undefined
    if(!tip.hidden)tip.textContent=(['Road','Grass','Mud','Ford'][k]||'Blocked')+' ('+y+', '+x+')'+
      (k===-1?'':' · '+Math.round(risk[y][x]*100)+'% delay')
  }
  const observer=new ResizeObserver(()=>{
    if(!root.isConnected){observer.disconnect();stop();return}
    update()
  })
  observer.observe(canvas)
  update()
}
