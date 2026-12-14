// The baked diffuse atlas also stores contact shadows. When rebuilding a clean
// sign, replace the old cast shadows with the smooth two-light irradiance
// reconstructed from the four blank edges in this object's UV chart.
const sharp=require('sharp'),path=require('node:path');
const root=process.argv[2];
async function patch(name,small){
  const file=path.join(root,'model/lm/decor1_'+name+(small?'_1k':'')+'.webp');
  const {data,info:{width:w,height:h,channels:c}}=await sharp(file).removeAlpha().raw().toBuffer({resolveWithObject:true});
  if(w!==(small?1024:2048)||w!==h||c!==3)throw Error('Unexpected atlas dimensions');
  const s=w/2048;
  const [x0,x1,y0,y1]=[963,1032,572,672].map(v=>Math.round(v*s));
  const at=(x,y,k)=>data[(y*w+x)*c+k];
  for(let x=x0+1;x<x1;x++)for(let y=y0+1;y<y1;y++)for(let k=0;k<c;k++){
    const u=(x-x0)/(x1-x0), v=(y-y0)/(y1-y0);
    const horizontal=(1-u)*at(x0,y,k)+u*at(x1,y,k);
    const bottom=at(x,y0,k)-(1-u)*at(x0,y0,k)-u*at(x1,y0,k);
    const top=at(x,y1,k)-(1-u)*at(x0,y1,k)-u*at(x1,y1,k);
    data[(y*w+x)*c+k]=Math.min(255,Math.max(0,Math.round(horizontal+(1-v)*bottom+v*top)));
  }
  await sharp(data,{raw:{width:w,height:h,channels:c}}).webp({quality:94,effort:4}).toFile(file);
}
(async()=>{for(const group of ['room','decor'])for(const small of [false,true])await patch(group,small)})().catch(err=>{console.error(err);process.exitCode=1});
