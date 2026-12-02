import {build} from 'esbuild';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
await mkdir('dist',{recursive:true});
await build({entryPoints:['frontend/main.jsx'],bundle:true,outfile:'dist/app.js',minify:true,sourcemap:true,loader:{'.woff2':'file','.ttf':'file','.png':'file'},assetNames:'assets/[name]-[hash]'});
const version=createHash('sha256').update(await readFile('dist/app.js')).update(await readFile('dist/app.css')).digest('hex').slice(0,12);
const html=(await readFile('frontend/index.html','utf8')).replace('/app.js',`/app.js?v=${version}`).replace('/app.css',`/app.css?v=${version}`);
await writeFile('dist/index.html',html);
console.log('Built WeatherGPT');
