const fs = require('fs');
const vm = require('vm');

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
const lines = dxfText.split(/\r?\n/);
const pairs = [];
for (let i = 0; i < lines.length - 1; i += 2) pairs.push({code: parseInt(lines[i].trim()), value: lines[i+1].trim()});

// 解析为标准格式 + 图层
function parseEntities(text) {
  const result = [];
  let inEntities = false;
  for (let i = 0; i < pairs.length; i++) {
    if (pairs[i].code === 0 && pairs[i].value === 'SECTION' && pairs[i+1].value === 'ENTITIES') inEntities = true;
    if (pairs[i].code === 0 && pairs[i].value === 'ENDSEC') inEntities = false;
    if (inEntities && pairs[i].code === 0 && ['LINE','CIRCLE','ARC','LWPOLYLINE'].includes(pairs[i].value)) {
      const type = pairs[i].value;
      const ent = {type, layer:'0'};
      if (type === 'LWPOLYLINE') ent.vertices = [];
      for (let j = i+1; j < Math.min(i+200, pairs.length); j++) {
        if (pairs[j].code === 0) break;
        const c = pairs[j].code, v = pairs[j].value;
        if (c === 8) ent.layer = v;
        if (type === 'LINE') {
          if (c === 10) ent.x1 = parseFloat(v);
          if (c === 20) ent.y1 = parseFloat(v);
          if (c === 11) ent.x2 = parseFloat(v);
          if (c === 21) ent.y2 = parseFloat(v);
        } else if (type === 'CIRCLE' || type === 'ARC') {
          if (c === 10) ent.x = parseFloat(v);
          if (c === 20) ent.y = parseFloat(v);
          if (c === 40) ent.r = parseFloat(v);
          if (c === 50) ent.startAngle = parseFloat(v) * Math.PI / 180;
          if (c === 51) ent.endAngle = parseFloat(v) * Math.PI / 180;
        } else if (type === 'LWPOLYLINE') {
          if (c === 10) ent.vertices.push({x: parseFloat(v), y: 0});
          if (c === 20 && ent.vertices.length > 0) ent.vertices[ent.vertices.length-1].y = parseFloat(v);
        }
      }
      result.push(ent);
    }
  }
  return result;
}

const allEnts = parseEntities(dxfText);
console.log('Total geometry entities:', allEnts.length);

function getBBox(pts) {
  let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
  pts.forEach(p => {minX=Math.min(minX,p.x);maxX=Math.max(maxX,p.x);minY=Math.min(minY,p.y);maxY=Math.max(maxY,p.y);});
  return {minX,minY,maxX,maxY,w:maxX-minX,h:maxY-minY,cx:(minX+maxX)/2,cy:(minY+maxY)/2};
}

// 按图层分析
['A板图','B板图'].forEach(layerName => {
  console.log(`\n========== ${layerName} ==========`);
  const ents = allEnts.filter(e => e.layer === layerName);
  console.log(`几何实体: ${ents.length}`);
  
  const contours = sb.detectContours(ents, 0.5);
  console.log(`闭合轮廓: ${contours.length}`);
  
  // 按大小分类
  const big = contours.filter(c => c.pts.length >= 4);
  const circles = ents.filter(e => e.type === 'CIRCLE');
  
  console.log(`\n-- 主要轮廓(>=4点) --`);
  big.forEach((c, i) => {
    const bb = getBBox(c.pts);
    const area = Math.abs(sb.calcPolygonArea(c.pts));
    if (bb.w > 5 && bb.h > 5) {
      console.log(`  ${i+1}. ${c.pts.length}点, ${bb.w.toFixed(1)}×${bb.h.toFixed(1)}mm, 中心(${bb.cx.toFixed(0)},${bb.cy.toFixed(0)}), 面积=${area.toFixed(0)}mm²`);
    }
  });
  
  console.log(`\n-- 圆孔统计 --`);
  const circleSizes = {};
  circles.forEach(c => {
    const d = (c.r * 2).toFixed(1);
    if (!circleSizes[d]) circleSizes[d] = {count: 0, xs: [], ys: []};
    circleSizes[d].count++;
    circleSizes[d].xs.push(c.x);
    circleSizes[d].ys.push(c.y);
  });
  Object.entries(circleSizes).sort((a,b)=>parseFloat(a[0])-parseFloat(b[0])).forEach(([d, info]) => {
    const minX = Math.min(...info.xs), maxX = Math.max(...info.xs);
    const minY = Math.min(...info.ys), maxY = Math.max(...info.ys);
    console.log(`  Ø${d}mm: ${info.count}个, X范围[${minX.toFixed(0)},${maxX.toFixed(0)}], Y范围[${minY.toFixed(0)},${maxY.toFixed(0)}]`);
  });
});

// 提取文字标注中的零件规格
console.log('\n========== 零件规格汇总(从文字标注) ==========');
const textPairs = [];
for (let i = 0; i < pairs.length; i++) {
  if (pairs[i].code === 0 && (pairs[i].value === 'TEXT' || pairs[i].value === 'MTEXT')) {
    let text = '', layer = '', x = 0, y = 0;
    for (let j = i+1; j < Math.min(i+30, pairs.length); j++) {
      if (pairs[j].code === 0) break;
      if (pairs[j].code === 1) text = pairs[j].value;
      if (pairs[j].code === 8) layer = pairs[j].value;
      if (pairs[j].code === 10) x = parseFloat(pairs[j].value);
      if (pairs[j].code === 20) y = parseFloat(pairs[j].value);
    }
    if (text && (layer === 'A板图' || layer === 'B板图' || layer === 'TEXT')) {
      const clean = text.replace(/\\fSimSun\|b0\|i0\|c134\|p\d+;/g,'').replace(/\\P/g,' | ').replace(/%%P/g,'±').replace(/%%D/g,'°').replace(/%%C/g,'Ø');
      if (clean.length > 2) textPairs.push({layer, x, y, text: clean});
    }
  }
}
textPairs.sort((a,b) => a.layer.localeCompare(b.layer) || a.y - b.y);
textPairs.forEach(t => {
  console.log(`  [${t.layer}] (${t.x.toFixed(0)},${t.y.toFixed(0)}) ${t.text.substring(0,90)}`);
});
