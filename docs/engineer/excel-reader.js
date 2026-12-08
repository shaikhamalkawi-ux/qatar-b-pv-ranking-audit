'use strict';
// Bounded, local-only values reader for .xlsx. No formula evaluation, external fetch or conversion of exact fractions to Number.
async function readAuditXlsx(buffer){
 const bytes=new Uint8Array(buffer),v=new DataView(buffer),dec=new TextDecoder('utf-8',{fatal:true});
 const fail=m=>{throw Error('Excel: '+m)};const check=(ok,m)=>{if(!ok)fail(m)};
 const u16=i=>v.getUint16(i,true),u32=i=>v.getUint32(i,true),sig=(i,s)=>i>=0&&i+4<=bytes.length&&u32(i)===s;
 check(bytes.length>=22&&bytes.length<=5000000,'use an unencrypted .xlsx file of at most 5 MB.');
 let e=-1;for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--)if(sig(i,0x06054b50)&&i+22+u16(i+20)===bytes.length){e=i;break}
 check(e>=0,'invalid ZIP directory.');check(u16(e+4)===0&&u16(e+6)===0&&u16(e+8)===u16(e+10),'multi-disk ZIP not supported.');
 const n=u16(e+10),start=u32(e+16),size=u32(e+12);check(n>0&&n<=1000&&start+size===e,'unsupported ZIP64 or directory structure.');
 const files=new Map();let p=start,total=0;
 for(let k=0;k<n;k++){
  check(p+46<=e&&sig(p,0x02014b50),'invalid central directory.');let flags=u16(p+8),method=u16(p+10),crc=u32(p+16),packed=u32(p+20),raw=u32(p+24),nl=u16(p+28),xl=u16(p+30),cl=u16(p+32),disk=u16(p+34),off=u32(p+42),next=p+46+nl+xl+cl;
  check(next<=e&&!disk&&!(flags&1)&&[0,8].includes(method)&&raw<=20000000&&packed<=bytes.length,'encrypted, oversized or unsupported ZIP entry.');
  const name=dec.decode(bytes.subarray(p+46,p+46+nl));check(name&&!name.startsWith('/')&&!name.includes('\\')&&!name.split('/').includes('..')&&!files.has(name),'unsafe or duplicate part name.');
  check(!/vbaProject|externalLinks|activeX|\.bin$/i.test(name),'macro/external-link/embedded binary content is not supported.');
  check(off+30<=start&&sig(off,0x04034b50),'invalid local entry.');let ln=u16(off+26),lx=u16(off+28),data=off+30+ln+lx;check(data+packed<=start&&u16(off+8)===method&&dec.decode(bytes.subarray(off+30,off+30+ln))===name,'local part mismatch.');
  total+=raw;check(total<=40000000,'expanded workbook exceeds 40 MB.');files.set(name,{method,crc,packed,raw,data});p=next;
 }check(p===e,'directory length mismatch.');
 const table=Uint32Array.from({length:256},(_,i)=>{let c=i;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0);return c>>>0});
 const crc32=a=>{let c=0xffffffff;for(const b of a)c=(c>>>8)^table[(c^b)&255];return (c^0xffffffff)>>>0};
 async function xml(name){const f=files.get(name);check(f,'missing workbook part '+name);const a=bytes.subarray(f.data,f.data+f.packed);let output;
  if(f.method===0)output=a;else{check(typeof DecompressionStream!=='undefined','browser cannot decompress XLSX; use CSV or a current browser.');let stream;try{stream=new Blob([a]).stream().pipeThrough(new DecompressionStream('deflate-raw'))}catch(e){fail('browser cannot decompress XLSX; use CSV.')}
   const reader=stream.getReader();let chunks=[],length=0;while(true){let {done,value}=await reader.read();if(done)break;length+=value.length;if(length>f.raw||length>20000000){await reader.cancel();fail('expanded part exceeds declared size.')}chunks.push(value)}output=new Uint8Array(length);let at=0;for(const c of chunks){output.set(c,at);at+=c.length}}
  check(output.length===f.raw&&crc32(output)===f.crc,'corrupted workbook part.');let s=dec.decode(output);check(!/<!DOCTYPE|<!ENTITY/i.test(s),'DTD and entities are not supported.');let doc=new DOMParser().parseFromString(s,'application/xml');check(!doc.getElementsByTagName('parsererror').length,'invalid XML.');return doc;
 }
 const NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main',REL='http://schemas.openxmlformats.org/officeDocument/2006/relationships',PR='http://schemas.openxmlformats.org/package/2006/relationships';
 const tags=(el,t)=>Array.from(el.getElementsByTagNameNS(NS,t));const child=(el,t)=>Array.from(el.children).find(x=>x.namespaceURI===NS&&x.localName===t);
 const wb=await xml('xl/workbook.xml'),rels=await xml('xl/_rels/workbook.xml.rels');let sheets=tags(wb,'sheet').filter(x=>x.getAttribute('name')==='Data');check(sheets.length===1,'one sheet named Data is required.');
 let allrels=Array.from(rels.getElementsByTagNameNS(PR,'Relationship'));check(!allrels.some(x=>x.getAttribute('TargetMode')==='External'),'external workbook relationships are not supported.');
 const pathFor=r=>{let t=r.getAttribute('Target');check(t&&!/[:?#\\]/.test(t)&&!t.split('/').includes('..'),'unsupported relationship target.');return t.startsWith('/')?t.slice(1):'xl/'+t};
 const sheetRel=allrels.filter(r=>r.getAttribute('Id')===sheets[0].getAttributeNS(REL,'id')&&r.getAttribute('Type')===REL+'/worksheet');check(sheetRel.length===1,'Data worksheet relationship missing.');
 const sharedRel=allrels.filter(r=>r.getAttribute('Type')===REL+'/sharedStrings');check(sharedRel.length<=1,'duplicate shared-string part.');
 const rich=el=>Array.from(el.children).filter(x=>x.namespaceURI===NS&&['t','r'].includes(x.localName)).map(x=>x.localName==='t'?x.textContent:child(x,'t')?.textContent||'').join('');
 const ss=sharedRel.length?tags(await xml(pathFor(sharedRel[0])),'si').map(rich):[];check(ss.length<=160000,'too many shared strings.');
 const props=tags(wb,'workbookPr')[0],is1904=['1','true'].includes(props?.getAttribute('date1904'));
 const sheet=await xml(pathFor(sheetRel[0]));check(tags(sheet,'sheetData').length===1&&!tags(sheet,'mergeCell').length,'Data sheet must be a plain unmerged table.');
 const sourceRows=tags(sheet,'row');check(sourceRows.length<=12001,'Data contains more than 12,000 data rows.');
 const excelDate=s=>{check(/^\d+(?:\.0+)?$/.test(s),'date cells must be YYYY-MM-DD or whole Excel dates.');const a=Number(s);check(Number.isSafeInteger(a)&&a>=(is1904?0:1)&&a<2958466&&!(a===60&&!is1904),'invalid Excel date serial.');let d=new Date(Date.UTC(is1904?1904:1899,is1904?0:11,is1904?1:31)+(a-(!is1904&&a>60?1:0))*86400000);let t=d.toISOString();check(/^\d{4}-\d{2}-\d{2}T/.test(t),'date out of supported range.');return t.slice(0,10)};
 let rows=[],headerWidth=0,prev=0;for(const row of sourceRows){const rn=Number(row.getAttribute('r'));check(Number.isInteger(rn)&&rn>prev&&rn<=12001,'invalid, unordered or excessive row index.');prev=rn;let values=[],seen=new Set();
  for(const c of Array.from(row.children).filter(x=>x.namespaceURI===NS&&x.localName==='c')){
   const a=c.getAttribute('r')?.match(/^([A-Z]{1,3})([1-9]\d*)$/);check(a&&Number(a[2])===rn,'invalid cell reference.');let col=0;for(const letter of a[1])col=26*col+letter.charCodeAt(0)-64;col--;check(!seen.has(col),'duplicate cell.');seen.add(col);check(!child(c,'f'),'formulas in Data are not supported; paste values only.');
   const type=c.getAttribute('t')||'n',val=child(c,'v')?.textContent??'';let s=val;
   if(type==='s'){check(/^\d+$/.test(val)&&Number(val)<ss.length,'invalid shared string.');s=ss[Number(val)]}
   else if(type==='inlineStr'){s=rich(child(c,'is')||c)}
   else check(['n','str','d'].includes(type),'unsupported Boolean/error cell type.');
   if(!s.trim())continue;check(col<13&&s.length<=100,'too many columns or long cell value.');
   if(rn>1&&col===0&&type==='n')s=excelDate(s);else if(rn>1&&col===0&&type==='d'&&/^\d{4}-\d{2}-\d{2}T00:00:00(?:\.0+)?Z?$/.test(s))s=s.slice(0,10);
   values[col]=s;
  }
  if(!values.some(x=>x!==undefined))continue;
  if(!rows.length){check(rn===1,'put the column headers in row 1.');headerWidth=values.length;check(headerWidth>=5&&headerWidth<=13,'invalid number of model columns.');}
  check(values.length<=headerWidth,'values outside the declared header.');rows.push(Array.from({length:headerWidth},(_,i)=>values[i]??''));
 }
 check(rows.length>1,'Data is empty; fill in the template before running.');
 const quote=s=>'"'+String(s).replace(/"/g,'""')+'"';const out=rows.map(r=>r.map(quote).join(',')).join('\n')+'\n';check(out.length<=2000000,'converted CSV exceeds 2 MB.');parse(out);return out;
}
