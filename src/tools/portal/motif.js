// Shared bronze double-ring seal for both public tours. The public geometry
// contains no reference initials, names or dates. All layout is in world metres.
function putEmblem(THREE,root,layers,cinema) {
  function surface(w,h) {
    const c=document.createElement('canvas');c.width=w;c.height=h;
    return c.getContext('2d');
  }
  function lettering(ctx,ink,x,y,size) {
    ctx.save();ctx.translate(x,y);ctx.scale(size,size);
    ctx.strokeStyle=ink;ctx.lineWidth=.015;
    for(const offset of [-.185,.185]){
      ctx.beginPath();ctx.arc(offset,0,.64,0,2*Math.PI);ctx.stroke();
    }
    ctx.strokeStyle=ink;ctx.lineWidth=.034;ctx.lineJoin='miter';
    function segment(x1,y1,x2,y2){ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()}
    for(const x of [-.17,.17]){
      segment(x-.15,-.285,x+.15,-.285);segment(x,-.34,x,-.188);
      segment(x-.128,-.19,x+.128,-.19);
      ctx.strokeRect(x-.105,-.11,.21,.108);
      for(const dx of [-.062,.062])segment(x+dx,.001,x+dx,.096);
      ctx.strokeRect(x-.105,.184,.21,.132);
    }
    segment(-.334,.096,.334,.096);ctx.restore();
  }
  function texture(ctx){
    const tex=new THREE.CanvasTexture(ctx.canvas);tex.colorSpace=THREE.SRGBColorSpace;
    tex.anisotropy=4;return tex;
  }
  function place(ctx,name,x,y,z,w,h,rotation){
    const mat=new THREE.MeshBasicMaterial({map:texture(ctx),transparent:true,depthWrite:false,side:THREE.FrontSide});
    const plane=new THREE.Mesh(new THREE.PlaneGeometry(w,h),mat);
    plane.name=name;plane.rotation.y=rotation;plane.position.set(x,y,z);root.add(plane);
    (layers['婚礼布置_占位']??=[]).push(plane);
  }
  const plaque=surface(992,2048);
  plaque.textAlign='center';plaque.textBaseline='middle';plaque.fillStyle='#6d4234';
  plaque.font='40px Baskerville,Georgia,serif';
  plaque.fillText('WELCOME  TO  OUR  WEDDING',496,238,770);
  plaque.font='italic 196px "Snell Roundhand","Baskerville",Georgia,serif';
  plaque.fillText('Forever',496,614,765);
  plaque.font='38px Baskerville,Georgia,serif';plaque.fillText('W I T H    L O V E',496,1172);
  lettering(plaque,'#815136',496,1538,216);
  place(plaque,'迎宾 · Forever',8.308,1.13,20.6,1.01,2.08,Math.PI/2);
  const seal=surface(1140,940);
  lettering(seal,'#764629',570,470,625);
  place(seal,'相逢 · 双环',14.486,1.58,14.11,.69,.57,-Math.PI/2);
  if(!cinema)return;
  const wall=surface(2400,870);
  const background=wall.createRadialGradient(1190,365,70,1200,500,1340);
  background.addColorStop(0,'#fae7da');background.addColorStop(.52,'#f4d7c9');background.addColorStop(1,'#c39c88');
  wall.fillStyle=background;wall.fillRect(0,0,2400,870);
  for(const side of [-1,1]){
    wall.save();if(side===1){wall.translate(2400,0);wall.scale(-1,1)}
    for(let j=0;j<4;j++){
      const g=wall.createLinearGradient(240,0,890,810);
      g.addColorStop(0,'#90624b');g.addColorStop(.48,'#fff3d3');g.addColorStop(1,'#9b674a');
      wall.beginPath();wall.moveTo(80+j*38,-90);wall.bezierCurveTo(405+j*43,60,240+j*62,766,935+j*62,917);
      wall.strokeStyle=g;wall.lineWidth=j===2?9:2;wall.stroke();
    }
    wall.restore();
  }
  lettering(wall,'#8a5536',1200,381,434);
  wall.fillStyle='#75442b';wall.font='38px Georgia,serif';wall.textAlign='center';
  wall.fillText('T H E    W E D D I N G',1200,756);
  const screen=root.getObjectByName('LED画面');
  if(screen?.material?.map){
    const src=screen.material.map, tex=texture(wall);
    tex.flipY=src.flipY;tex.offset.copy(src.offset);tex.repeat.copy(src.repeat);
    tex.rotation=src.rotation;tex.center.copy(src.center);
    screen.material.map=tex;screen.material.needsUpdate=true;
  }
}
