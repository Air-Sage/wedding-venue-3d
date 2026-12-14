// Package the PUBLIC tour for disconnected viewing. No site photos or access keys.
const fs = require('node:fs'), path = require('node:path');
const root = path.resolve(process.argv[2] || '.');
const output = path.resolve(process.argv[3] || 'liangchen-tour.html');
const dir=path.join(root,'tour');
const get=name=>fs.readFileSync(path.join(dir,name));
const scene=JSON.parse(get('model/scene.json'));
const inline=txt=>txt.replace(/<\/script/gi,'<\\/script');
const files={};
for (const [name,bytes] of Object.entries(scene.bake.sizes)) {
  if (!/^model\/(?:lm\/[\w]+\.webp|env\/\w+\.png|venue\.json)$/.test(name)) throw Error('Unexpected path: '+name);
  const buf=get(name);
  if(buf.byteLength!==bytes)throw Error('Size changed: '+name);
  files[name]=buf.toString('base64');
}
if (scene.summary.wedding.tables.count!==14 || Object.keys(files).length!==31) throw Error('Expected 14 tables and 31 assets');
const icon='data:image/svg+xml;base64,'+fs.readFileSync(path.join(root,'assets/seal.svg')).toString('base64');
const payload=inline(JSON.stringify({scene,files}));
const html=get('index.html').toString()
  .replace('<title>良辰 · 14 桌香槟婚礼漫游</title>','<title>良辰 · 14 桌婚礼漫游 · 离线版</title>')
  .replace('../assets/seal.svg',icon)
  .replace(/<div class="tour-nav">.*?<\/div>/,'<div class="tour-nav"><span>良辰　·　离线漫游</span><a target="_blank" rel="noopener" href="https://air-sage.github.io/wedding-venue-3d/">在线影片 ↗</a></div>')
  .replace('<script src="./app.js"></script>',()=>'<script>window.WEBGL_EMBED='+payload+'</script>\n<script>'+inline(get('app.js').toString())+'</script>');
if (/<script [^>]*src=|<link [^>]*stylesheet|\bwindow\.WEBGL_EMBED=undefined/.test(html)||!html.includes('window.WEBGL_EMBED='))throw Error('Missed offline injection');
fs.mkdirSync(path.dirname(output),{recursive:true});
fs.writeFileSync(output,html);
console.log(Object.keys(files).length,'embedded resources,',fs.statSync(output).size,'bytes');
