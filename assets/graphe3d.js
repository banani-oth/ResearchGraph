export default function ({parentElement, data}) {
  const root = parentElement.querySelector('.scene');
  const get = name => root.querySelector(name);
  const canvas = get('canvas'), ctx = canvas.getContext('2d');
  const frames = data.frames, slider = get('input'), play = get('.play');
  const colors = ['#dcff42','#70dcff','#ffad86'];
  const labels = ['Chercheur sélectionné','Chercheur','Publication'];
  const nodes = data.nodes.map(([id,name,x,y,z,kind])=>({id,name,x,y,z,kind}));
  const index = new Map(nodes.map(n=>[n.id,n]));
  let W,H, yaw=.25,pitch=-.18,zoom=1, drag=null, focus=null, hover=null, timer=null, points=[],edges=[];
  let visible, neighbors, stats;
  get('.time').hidden = !frames;
  get('.legend').hidden = !!frames;
  function refresh(){
    const f = frames?.[+slider.value];
    const active = f && new Set(f.active);
    visible = active ? nodes.filter(n=>active.has(n.id)) : nodes;
    edges = (f ? f.edges : data.edges).map(([a,b,r])=>[index.get(a),index.get(b),r]);
    stats = f ? f.year+'  ·  '+f.count+' articles  ·  '+visible.length+' chercheurs  ·  '+edges.length+' binômes'
              : visible.length+' nœuds  ·  '+edges.length+' relations';
    if(f) get('output').textContent=f.year;
    if(!visible.includes(focus)) focus=null;
    neighbors = new Map(visible.map(n=>[n,new Set()]));
    for (const [a,b] of edges) { neighbors.get(a).add(b);neighbors.get(b).add(a); }
    hover=null;draw();
  }
  function draw(){
    if(!W || !H) return;
    ctx.clearRect(0,0,W,H);
    const sy=Math.sin(yaw), cy=Math.cos(yaw), sp=Math.sin(pitch), cp=Math.cos(pitch);
    const selected=hover||focus;
    for(const n of visible){
      const x=cy*n.x-sy*n.z,z=sy*n.x+cy*n.z;
      n.depth=sp*n.y+cp*z;
      const k=zoom*3/(3-n.depth);
      const scale=.47*Math.min(W,H)*k;
      n.X=W/2+x*scale;n.Y=H/2+(cp*n.y-sp*z)*scale;
      n.r=(frames ? 3.5 : [11,6,5][n.kind])*Math.sqrt(k)*(n===selected?1.45:1);
    }
    for(const [a,b,r] of edges){
      const hot=selected===a||selected===b;
      ctx.globalAlpha=hot ? 0.94:selected ? 0.05:frames ? 0.14:.44;
      ctx.strokeStyle=hot?'#deff59':r==='Cite'?'#ffad86':'#92d9fb';
      ctx.lineWidth=hot?2:frames?Math.min(3,Math.sqrt(r)):.9;
      ctx.beginPath();ctx.moveTo(a.X,a.Y);ctx.lineTo(b.X,b.Y);ctx.stroke();
      if(!frames){
        const theta=Math.atan2(b.Y-a.Y,b.X-a.X);
        const x=b.X-Math.cos(theta)*(b.r+2), y=b.Y-Math.sin(theta)*(b.r+2);
        ctx.beginPath();ctx.moveTo(x-6*Math.cos(theta-.45),y-6*Math.sin(theta-.45));ctx.lineTo(x,y);
        ctx.lineTo(x-6*Math.cos(theta+.45),y-6*Math.sin(theta+.45));ctx.stroke();
      }
    }
    points=visible.slice().sort((a,b)=>a.depth-b.depth);
    for (const n of points){
      const near=selected===n||neighbors.get(selected)?.has(n);
      ctx.globalAlpha=selected&&!near ? 0.14:Math.min(1,.84+.22*n.depth);
      const color=selected===n?'#deff59':colors[n.kind];
      ctx.fillStyle=color;ctx.beginPath();ctx.arc(n.X,n.Y,n.r,0,2*Math.PI);ctx.fill();
      ctx.fillStyle='#ffffffa0';ctx.beginPath();ctx.arc(n.X-.27*n.r,n.Y-.3*n.r,.3*n.r,0,2*Math.PI);ctx.fill();
      if(n===selected||(!selected&&n.kind===0)||(near&&!frames&&neighbors.get(selected).size<10)){
        ctx.font='600 12px system-ui';ctx.fillStyle='#f5fbff';ctx.fillText(n===selected||!n.kind?n.name:n.id,n.X+n.r+5,n.Y+4,Math.max(65,W-n.X-n.r-9));
      }
    }
    ctx.globalAlpha=1;
    get('.info').textContent=selected ? labels[selected.kind]+' · '+selected.id+' · '+selected.name+' · '+neighbors.get(selected).size+' liens' : stats;
  }
  function resize(){
    W=canvas.clientWidth; H=canvas.clientHeight;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    canvas.width=W*dpr; canvas.height=H*dpr; ctx.setTransform(dpr,0,0,dpr,0,0);draw();
  }
  function pick(e){
    const box=canvas.getBoundingClientRect();
    return points.slice().reverse().find(n=>Math.hypot(n.X-e.clientX+box.left,n.Y-e.clientY+box.top)<n.r+5);
  }
  canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY,yaw,pitch];hover=null;canvas.setPointerCapture(e.pointerId)};
  canvas.onpointermove=e=>{
    if(drag){yaw=drag[2]+(e.clientX-drag[0])*.009;pitch=drag[3]+(e.clientY-drag[1])*.009}
    else hover=pick(e);
    draw();
  };
  canvas.onpointerup=e=>{
    if(drag&&Math.hypot(e.clientX-drag[0],e.clientY-drag[1])<5){const p=pick(e);focus=focus===p?null:p}
    drag=null;hover=null;draw();
  };
  canvas.onpointercancel=()=>{drag=null};
  canvas.onpointerleave=()=>{hover=null;draw()};
  function magnify(k){zoom=Math.min(5,Math.max(.45,zoom*k));draw()}
  canvas.onwheel=e=>{e.preventDefault();magnify(e.deltaY<0?1.12:1/1.12)};
  get('.in').onclick=()=>magnify(1.25);get('.out').onclick=()=>magnify(.8);
  get('.reset').onclick=()=>{yaw=.25;pitch=-.18;zoom=1;focus=hover=null;draw()};
  canvas.onkeydown=e=>{
    if(!e.key.startsWith('Arrow'))return;
    e.preventDefault();
    yaw+=({'ArrowLeft':-.15,'ArrowRight':.15}[e.key]||0);
    pitch+=({'ArrowUp':-.15,'ArrowDown':.15}[e.key]||0);draw();
  };
  function pause(){clearInterval(timer);timer=null;play.textContent='▶ Lire'}
  slider.oninput=()=>{pause();refresh()};
  play.onclick=()=>{
    if(timer){pause();return}
    if(+slider.value>=frames.length-1)slider.value=0;
    refresh();play.textContent='Ⅱ Pause';
    timer=setInterval(()=>{slider.value=Number(slider.value)+1;refresh();if(+slider.value>=frames.length-1)pause()},1050);
  };
  refresh();resize();
  const observer=new ResizeObserver(resize);observer.observe(canvas);
  return ()=>{pause();observer.disconnect()};
}
