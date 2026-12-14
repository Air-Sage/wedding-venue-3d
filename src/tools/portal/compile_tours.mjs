// The baked tour and the realtime layout share the inscription artwork.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
const here=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(here,'../..');
const req=createRequire(import.meta.url);
const esbuild=req('esbuild');
const target=path.resolve(process.argv[2] || path.join(root,'deploy'));
const read=p=>fs.readFileSync(p,'utf8');
const motif=read(path.join(here,'motif.js'));
const linkCSS=read(path.join(here,'tour.css'));
const title=(isNew)=>'<div class="tour-nav"><a href="./'+(isNew?'../':'')+'">‹ 良辰影片</a><a href="'+(isNew?'../classic.html':'./tour/#bird')+'">'+(isNew?'对照 24 桌初稿':'看 14 桌新版')+' ↗</a></div>';
function wrap(html,newer){
  html=html.replace(/<meta name="claude:[^>]+>\s*/g,'').replace(/<link rel="stylesheet" href="https:\/\/fonts\.googleapis\.com[^>]+>\s*/g,'')
    .replace(/<title>.*?<\/title>/,'<title>良辰 · '+(newer?'14 桌香槟婚礼漫游':'24 桌早期布景')+'</title>')
    .replace('</head>','<link rel="icon" href="'+(newer?'../':'./')+'assets/seal.svg"><style>'+linkCSS+'</style></head>')
    .replace(/<header class="card title">/,'$&'+title(newer));
  if(newer)html=html.replace('香槟婚礼现场<small>WebGL</small>','香槟婚礼现场<small>14 桌</small>')
      .replace('灯光由 Blender 光线追踪预先烘焙，网页里可调明暗与色温。尺寸由现场照片推算，施工前请现场复核。','按照片推算尺寸。此页用于查看桌位和动线，花艺与最终光影请看影片。');
  else html=html.replace('婚礼场地漫游<small>香槟金方案</small>','早期漫游<small>24 桌初稿</small>')
      .replace('尺寸由现场照片推算，桌位与花艺为示意，施工前请现场复核。','保留早期桌位和实时布光，当前摄影版采用 14 桌。');
  if(!html.includes('class="tour-nav"'))throw Error("Navigation injection failed");
  return html;
}
function addMotif(src,cinema){
  const before='scene.add(gltf.scene);';
  if(!src.includes(before))throw Error('Missing scene hook');
  return src.replace(before,'putEmblem(THREE,gltf.scene,layers,'+cinema+'); '+before);
}
const tour=path.join(target,'tour');fs.mkdirSync(tour,{recursive:true});
const srcdir=path.join(root,'webgl/src');
const js=addMotif(read(path.join(srcdir,'main.js')),true)
  .replace("jumpTo(views()[h0] ? h0 : 'bird');","jumpTo(Object.hasOwn(views(),h0) ? h0 : 'aisle');")
  .replaceAll("decodeURIComponent(location.hash.slice(1))","location.hash.slice(1)")
  .replace('if (views()[h]) flyTo(h);','if (Object.hasOwn(views(),h)) flyTo(h);');
esbuild.buildSync({stdin:{contents:motif+'\n'+js,resolveDir:srcdir,sourcefile:'tour.js'},nodePaths:[path.join(root,'tools/node_modules')],
 bundle:true,format:'iife',target:'es2020',legalComments:'inline',minifyWhitespace:true,minifySyntax:true,outfile:path.join(tour,'app.js')});
const page=read(path.join(srcdir,'page.html'));
const head='<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>';
const html=wrap(head+page.replace('<!--MARKUP-->','</head><body>')+'<script src="./app.js"></script></body></html>',true);
fs.writeFileSync(path.join(tour,'index.html'),html);
const classic=read(path.join(root,'web/index.html'));
const split=classic.indexOf('</style>')+8;
const body=classic.slice(split).replace('<script type="module">','<script type="module">\n'+motif+'\n');
fs.writeFileSync(path.join(target,'classic.html'),wrap(head+classic.slice(0,split)+'</head><body>'+addMotif(body,false)+'</body></html>',false));
const appBundle=path.join(tour,'app.js');
fs.writeFileSync(appBundle,read(appBundle).replace(/[ \t]+$/gm,''));
