import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook, SpreadsheetFile} from '@oai/artifact-tool';

const input = JSON.parse(await fs.readFile(process.argv[2], 'utf8'));
const output = path.resolve(process.argv[3]);
await fs.mkdir(output, {recursive:true});
const wb=Workbook.create();
for (const spec of input.sheets) wb.worksheets.add(spec.name);
const checks=[];
for (const spec of input.sheets) {
  const sh=wb.worksheets.getItem(spec.name);
  sh.showGridLines=false;
  const count=spec.rows.length+1, cols=spec.headers.length;
  const matrix=[spec.headers,...spec.rows.map(row=>row.map(v=>v&&typeof v==='object'?null:v))];
  const all=sh.getRangeByIndexes(0,0,count,cols);
  all.values=matrix;
  if(spec.name!=='Lesehilfe') {
    let n=cols,last='';
    while(n>0){n--;last=String.fromCharCode(65+n%26)+last;n=Math.floor(n/26);}
    sh.tables.add(`A1:${last}${count}`,true,`Data${spec.name}`);
  }
  all.format.font={name:'Arial',size:10,color:'#202936'};
  all.format.rowHeight=21;
  all.format.wrapText=true;
  all.format.verticalAlignment='center';
  const head=sh.getRangeByIndexes(0,0,1,cols);
  head.format={fill:'#24364B',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},rowHeight:36,wrapText:true};
  head.format.horizontalAlignment='center';
  for (let c=0;c<cols;c++) {
    const range=sh.getRangeByIndexes(0,c,count,1);
    range.format.columnWidth=spec.widths?.[c]??18;
    if(spec.formats?.[c]) {
      const body=sh.getRangeByIndexes(1,c,Math.max(1,count-1),1);
      body.setNumberFormat(spec.formats[c]);body.format.horizontalAlignment='right';
    }
    for(let r=0;r<spec.rows.length;r++) {
      const v=spec.rows[r][c];
      if(v&&typeof v==='object'&&v.formula) {
        sh.getCell(r+1,c).formulas=[[v.formula]];
        if(typeof v.expected==='number') checks.push({sheet:spec.name,row:r+1,col:c,expected:v.expected});
      }
    }
  }
  for(let r=0;r<spec.rows.length;r++) {
    const lines=Math.max(...spec.rows[r].map((v,c)=>typeof v==='string'?Math.ceil(v.length/Math.max(8,(spec.widths?.[c]??18)*1.1)):1));
    sh.getRangeByIndexes(r+1,0,1,cols).format.rowHeight=Math.max(21,lines*14+5);
  }
  sh.freezePanes.freezeRows(1);
  if(cols>8)sh.freezePanes.freezeColumns(2);
  if(spec.name==='Scores')sh.tabColor='#24364B';
}
wb.recalculate();
// Prove recalculation on an input change, then restore the original source value.
const ref=wb.worksheets.getItem('Referenzen');
const random=ref.getRange('B2').values[0][0],human=ref.getRange('C2').values[0][0],dqn=ref.getRange('D2').values[0][0];
ref.getRange('B2').values=[[random+1]];wb.recalculate();
if(Math.abs(ref.getRange('F2').values[0][0]-(dqn-random-1)/(human-random-1))>1e-10)throw new Error('Input change did not recalculate');
ref.getRange('B2').values=[[random]];wb.recalculate();
let failures=[];
for(const c of checks){
  const v=wb.worksheets.getItem(c.sheet).getCell(c.row,c.col).values[0][0];
  if(typeof v!=='number'||Math.abs(v-c.expected)>1e-8*Math.max(1,Math.abs(c.expected))) failures.push({...c,actual:v});
}
if(failures.length)throw new Error(JSON.stringify(failures.slice(0,10)));
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'Formula error check'});
await fs.writeFile(path.join(output,'formula_check.txt'),errors.ndjson);
for(const spec of input.sheets){
  const blob=await wb.render({sheetName:spec.name,range:spec.preview??'A1:J12',scale:1.5,format:'png'});
  await fs.writeFile(path.join(output,`preview_${spec.name}.png`),new Uint8Array(await blob.arrayBuffer()));
}
await (await SpreadsheetFile.exportXlsx(wb)).save(path.join(output,'Atari_Paper_Scores.xlsx'));
await fs.writeFile(path.join(output,'workbook_qa.json'),JSON.stringify({sheets:input.sheets.map(s=>({name:s.name,rows:s.rows.length})),verified_numeric_formulas:checks.length,failures},null,2));
console.log(JSON.stringify({output,sheets:input.sheets.length,checked:checks.length}));
