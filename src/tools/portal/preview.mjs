// Local-only preview with media byte ranges. Serves just the static publish tree.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(process.argv[2]||new URL('../../deploy/',import.meta.url).pathname);
const port=Number(process.argv[3]||8186);
const mime={html:'text/html; charset=utf-8',js:'text/javascript',mjs:'text/javascript',json:'application/json',jpg:'image/jpeg',svg:'image/svg+xml',mp4:'video/mp4',webp:'image/webp',wasm:'application/wasm',png:'image/png',txt:'text/plain'};
http.createServer((req,res)=>{
  try{
    let rel=decodeURIComponent(new URL(req.url,'http://127.0.0.1').pathname).slice(1);
    if (!rel||rel.endsWith('/'))rel+='index.html';
    if(rel.split('/').some(v=>v.startsWith('.')))throw new Error();
    const file=fs.realpathSync(path.join(root,rel));
    if(!file.startsWith(root+path.sep)||!fs.statSync(file).isFile())throw new Error();
    const size=fs.statSync(file).size;
    const match=/^bytes=(\d+)-(\d*)$/.exec(req.headers.range||'');
    const start=Number(match?.[1]||0),end=Math.min(size-1,Number(match?.[2]||size-1));
    if(end<start){res.writeHead(416,{'Content-Range':'bytes */'+size});return res.end()}
    res.writeHead(match?206:200,{'Content-Type':mime[path.extname(file).slice(1)]||'application/octet-stream','Cache-Control':'no-cache','Accept-Ranges':'bytes','Content-Length':end-start+1,...(match?{'Content-Range':'bytes '+start+'-'+end+'/'+size}:{})});
    if(req.method==='HEAD')return res.end();
    const stream=fs.createReadStream(file,{start,end});
    res.on('close',()=>stream.destroy());stream.on('error',()=>res.destroy());stream.pipe(res);
  }catch{res.writeHead(404);res.end('Not found')}
}).listen(port,'127.0.0.1',()=>console.log('Preview http://127.0.0.1:'+port+'/'));
