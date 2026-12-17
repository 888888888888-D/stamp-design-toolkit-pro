const fs = require('fs');
const vm = require('vm');

// 复用index.html中的解析器
const html0 = fs.readFileSync('E:/xmpy/模具冲压设计辅助工具/die-3d-viewer/index.html','utf8');
const s0 = html0.lastIndexOf('<script>') + 8;
const e0 = html0.lastIndexOf('</script>');
const code0 = html0.substring(s0, e0);
const fnNames = ['parseDXFFull','entitiesToPolylines','chainPolylines','calcPolygonArea','pointInPolygon','detectContours'];
const sb = { console, Math, Date, performance:{now:()=>0}, setTimeout:()=>{} };
sb.global = sb;
fnNames.forEach(function(name){
  const re = new RegExp('function ' + name + '[\\s\\S]*?\\n}', '');
  const m = code0.match(re);
  if(m) vm.runInNewContext(m[0], sb);
});

const dxfText = fs.readFileSync('E:/文件夹/图纸/0.3散粒插片.dxf','utf8');

// 按图层解析实体
function parseByLayer(text) {
  const lines = text.split(/\r?\n/);
  const pairs = [];
  for (let i = 0; i < lines.length - 1; i += 2) {
    pairs.push({code: parseInt(lines[i].trim()), value: lines[i+1].trim()});
  }
  const layers = {};
  let inEntities = false;
  let currentEntity = null;
  for (let i = 0; i < pairs.length; i++) {
    if (pairs[i].code === 0 && pairs[i].value === 'SECTION' && pairs[i+1].value === 'ENTITIES') inEntities = true;
    if (pairs[i].code === 0 && pairs[i].value === 'ENDSEC') inEntities = false;
    if (inEntities && pairs[i].code === 0 && ['LINE','CIRCLE','ARC','LWPOLYLINE','TEXT','MTEXT'].includes(pairs[i].value)) {
      currentEntity = {type: pairs[i].value, layer: '0', x:0, y:0, x1:0,y1:0,x2:0,y2:0,r:0, text:'', pts:[]};
      let layerFound = false;
      for (let j = i+1; j < Math.min(i+50, pairs.length); j++) {
        if (pairs[j].code === 0) break;
        if (pairs[j].code === 8) { currentEntity.layer = pairs[j].value; layerFound = true; }
        if (pairs[j].code === 10) currentEntity.x = parseFloat(pairs[j].value);
        if (pairs[j].code === 20) currentEntity.y = parseFloat(pairs[j].value);
        if (pairs[j].code === 11) currentEntity.x1 = parseFloat(pairs[j].value);
        if (pairs[j].code === 21) currentEntity.y1 = parseFloat(pairs[j].value);
        if (pairs[j].code === 12) currentEntity.x2 = parseFloat(pairs[j].value);
        if (pairs[j].code === 22) currentEntity.y2 = parseFloat(pairs[j].value);
        if (pairs[j].code === 40) currentEntity.r = parseFloat(pairs[j].value);
        if (pairs[j].code === 1) currentEntity.text = pairs[j].value;
      }
      if (!layers[currentEntity.layer]) layers[currentEntity.layer] = [];
      layers[currentEntity.layer].push(currentEntity);
    }
  }
  return layers;
}

const layers = parseByLayer(dxfText);
console.log('=== 按图层实体统计 ===');
Object.entries(layers).forEach(([name, ents]) => {
  const types = {};
  ents.forEach(e => types[e.type] = (types[e.type]||0)+1);
  console.log(`  ${name}: ${ents.length}个 — ${JSON.stringify(types)}`);
});

// 分析A板图
console.log('\n=== A板图 详细分析 ===');
const aEnts = layers['A板图'] || [];
const aTexts = aEnts.filter(e => e.type === 'TEXT' || e.type === 'MTEXT');
console.log(`文字标注 ${aTexts.length} 条:`);
aTexts.forEach(t => {
  const clean = t.text.replace(/\\fSimSun\|b0\|i0\|c134\|p54;/g,'').replace(/\\P/g,' | ').replace(/%%P/g,'±').replace(/%%D/g,'°');
  console.log(`  (${t.x.toFixed(0)},${t.y.toFixed(0)}) ${clean.substring(0,80)}`);
});

// A板图中的轮廓
const aGeom = aEnts.filter(e => ['LINE','CIRCLE','ARC','LWPOLYLINE'].includes(e.type));
console.log(`\n几何实体 ${aGeom.length} 个`);
const aContours = sb.detectContours(aGeom, 0.5);
console.log(`闭合轮廓 ${aContours.length} 个:`);
function getBBox(pts) {
  let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
  pts.forEach(p => {minX=Math.min(minX,p.x);maxX=Math.max(maxX,p.x);minY=Math.min(minY,p.y);maxY=Math.max(maxY,p.y);});
  return {minX,minY,maxX,maxY,w:maxX-minX,h:maxY-minY,cx:(minX+maxX)/2,cy:(minY+maxY)/2};
}
const aBigContours = aContours.filter(c => c.pts.length > 4);
aBigContours.forEach((c, i) => {
  const bb = getBBox(c.pts);
  const area = Math.abs(sb.calcPolygonArea(c.pts));
  console.log(`  轮廓${i+1}: ${c.pts.length}点, ${bb.w.toFixed(1)}×${bb.h.toFixed(1)}mm, 中心(${bb.cx.toFixed(0)},${bb.cy.toFixed(0)}), 面积=${area.toFixed(0)}mm²`);
});

// 分析B板图
console.log('\n=== B板图 详细分析 ===');
const bEnts = layers['B板图'] || [];
const bTexts = bEnts.filter(e => e.type === 'TEXT' || e.type === 'MTEXT');
console.log(`文字标注 ${bTexts.length} 条:`);
bTexts.forEach(t => {
  const clean = t.text.replace(/\\fSimSun\|b0\|i0\|c134\|p54;/g,'').replace(/\\P/g,' | ');
  console.log(`  (${t.x.toFixed(0)},${t.y.toFixed(0)}) ${clean.substring(0,60)}`);
});
const bCircles = bEnts.filter(e => e.type === 'CIRCLE');
console.log(`\n圆孔 ${bCircles.length} 个:`);
const bCircleSizes = {};
bCircles.forEach(c => {
  const key = c.r.toFixed(1);
  bCircleSizes[key] = (bCircleSizes[key]||0)+1;
});
Object.entries(bCircleSizes).sort((a,b)=>parseFloat(a[0])-parseFloat(b[0])).forEach(([r,cnt]) => {
  console.log(`  Ø${(parseFloat(r)*2).toFixed(1)}mm (R=${r}): ${cnt}个`);
});

// 0层（主视图/总装图）
console.log('\n=== 0层(主视图) 分析 ===');
const zEnts = layers['0'] || [];
const zGeom = zEnts.filter(e => ['LINE','CIRCLE','ARC','LWPOLYLINE'].includes(e.type));
console.log(`几何实体 ${zGeom.length} 个`);
const zContours = sb.detectContours(zGeom, 0.5);
const zBig = zContours.filter(c => c.pts.length > 4);
console.log(`闭合轮廓 ${zBig.length} 个(大于4点):`);
zBig.forEach((c, i) => {
  const bb = getBBox(c.pts);
  const area = Math.abs(sb.calcPolygonArea(c.pts));
  if (area > 100) console.log(`  轮廓${i+1}: ${c.pts.length}点, ${bb.w.toFixed(1)}×${bb.h.toFixed(1)}mm, 面积=${area.toFixed(0)}mm²`);
});

// TEXT层
console.log('\n=== TEXT层 ===');
const tEnts = layers['TEXT'] || [];
tEnts.forEach(t => {
  const clean = t.text.replace(/\\fSimSun\|b0\|i0\|c134\|p54;/g,'').replace(/\\P/g,' | ');
  if (clean) console.log(`  (${t.x.toFixed(0)},${t.y.toFixed(0)}) ${clean.substring(0,80)}`);
});
