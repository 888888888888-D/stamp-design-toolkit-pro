const fs = require('fs');

const dxf = fs.readFileSync('E:/文件夹/图纸/0.3散粒插片.dxf', 'utf8');
const lines = dxf.split(/\r?\n/);

// 解析DXF为code/value对
const pairs = [];
for (let i = 0; i < lines.length - 1; i += 2) {
  const code = parseInt(lines[i].trim());
  const value = lines[i+1].trim();
  pairs.push({code, value});
}

console.log('Total pairs:', pairs.length);

// 统计段
const sections = {};
let currentSection = '';
for (let i = 0; i < pairs.length; i++) {
  if (pairs[i].code === 0 && pairs[i].value === 'SECTION') {
    currentSection = pairs[i+1].value;
    sections[currentSection] = (sections[currentSection] || 0) + 1;
  }
}
console.log('\n=== 段结构 ===');
Object.entries(sections).forEach(([k,v]) => console.log(`  ${k}: ${v}`));

// 统计实体类型
const entityTypes = {};
let inEntities = false;
for (let i = 0; i < pairs.length; i++) {
  if (pairs[i].code === 0 && pairs[i].value === 'SECTION' && pairs[i+1].value === 'ENTITIES') inEntities = true;
  if (pairs[i].code === 0 && pairs[i].value === 'ENDSEC') inEntities = false;
  if (inEntities && pairs[i].code === 0) {
    entityTypes[pairs[i].value] = (entityTypes[pairs[i].value] || 0) + 1;
  }
}
console.log('\n=== 实体类型统计(ENTITIES段) ===');
Object.entries(entityTypes).sort((a,b)=>b[1]-a[1]).forEach(([k,v]) => console.log(`  ${k}: ${v}`));

// 统计图层
const layers = new Set();
for (let i = 0; i < pairs.length; i++) {
  if (pairs[i].code === 8) layers.add(pairs[i].value);
}
console.log('\n=== 图层列表 ===');
[...layers].sort().forEach(l => console.log(`  ${l}`));

// 提取所有TEXT/MTEXT
console.log('\n=== 文字标注(前50条) ===');
let textCount = 0;
for (let i = 0; i < pairs.length && textCount < 50; i++) {
  if (pairs[i].code === 0 && (pairs[i].value === 'TEXT' || pairs[i].value === 'MTEXT')) {
    let text = '', layer = '', x = '', y = '';
    for (let j = i+1; j < Math.min(i+30, pairs.length); j++) {
      if (pairs[j].code === 0) break;
      if (pairs[j].code === 1) text = pairs[j].value;
      if (pairs[j].code === 8) layer = pairs[j].value;
      if (pairs[j].code === 10) x = pairs[j].value;
      if (pairs[j].code === 20) y = pairs[j].value;
    }
    if (text) {
      console.log(`  [${layer}] (${x},${y}) ${text.substring(0,60)}`);
      textCount++;
    }
  }
}
console.log(`  ... 共找到 ${textCount} 条文字`);

// 提取DIMENSION
console.log('\n=== 尺寸标注 ===');
let dimCount = 0;
for (let i = 0; i < pairs.length; i++) {
  if (pairs[i].code === 0 && pairs[i].value === 'DIMENSION') {
    let text = '', layer = '', type = '';
    for (let j = i+1; j < Math.min(i+30, pairs.length); j++) {
      if (pairs[j].code === 0) break;
      if (pairs[j].code === 1) text = pairs[j].value;
      if (pairs[j].code === 8) layer = pairs[j].value;
      if (pairs[j].code === 70) type = pairs[j].value;
    }
    if (dimCount < 30) console.log(`  [${layer}] type=${type} text="${text}"`);
    dimCount++;
  }
}
console.log(`  共 ${dimCount} 个尺寸标注`);

// 按Y坐标聚类视图
console.log('\n=== 视图聚类(按Y坐标) ===');
const allXY = [];
inEntities = false;
for (let i = 0; i < pairs.length; i++) {
  if (pairs[i].code === 0 && pairs[i].value === 'SECTION' && pairs[i+1].value === 'ENTITIES') inEntities = true;
  if (pairs[i].code === 0 && pairs[i].value === 'ENDSEC') inEntities = false;
  if (inEntities && pairs[i].code === 10) {
    const x = parseFloat(pairs[i].value);
    // find y
    for (let j = i+1; j < Math.min(i+5, pairs.length); j++) {
      if (pairs[j].code === 20) {
        allXY.push({x, y: parseFloat(pairs[j].value)});
        break;
      }
    }
  }
}
// 聚类
const ySorted = allXY.map(p=>p.y).sort((a,b)=>a-b);
const clusters = [];
let currentCluster = [ySorted[0]];
for (let i = 1; i < ySorted.length; i++) {
  if (ySorted[i] - currentCluster[currentCluster.length-1] > 200) {
    clusters.push(currentCluster);
    currentCluster = [ySorted[i]];
  } else {
    currentCluster.push(ySorted[i]);
  }
}
clusters.push(currentCluster);
clusters.forEach((c, i) => {
  const xs = allXY.filter(p => p.y >= c[0] && p.y <= c[c.length-1]).map(p=>p.x);
  const minX = Math.min(...xs), maxX = Math.max(...xs);
  console.log(`  视图${i+1}: Y=[${c[0].toFixed(0)}, ${c[c.length-1].toFixed(0)}] 高=${(c[c.length-1]-c[0]).toFixed(0)}  X=[${minX.toFixed(0)},${maxX.toFixed(0)}] 宽=${(maxX-minX).toFixed(0)}  实体数=${c.length}`);
});
