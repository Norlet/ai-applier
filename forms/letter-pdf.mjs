// Letter .txt -> PDF: node data/forms/letter-pdf.mjs in.txt out.pdf
import {chromium} from 'playwright';import {readFileSync} from 'fs';const [,,i,o]=process.argv;
const b=await chromium.launch({chromiumSandbox:true});const p=await b.newPage();await p.setContent('<pre style="font:11.5pt/1.5 Helvetica,Arial;white-space:pre-wrap;margin:0"></pre>');
await p.evaluate(t=>document.querySelector('pre').textContent=t,readFileSync(i,'utf8').trim());await p.pdf({path:o,format:'A4',margin:{top:'25mm',bottom:'20mm',left:'25mm',right:'25mm'}});await b.close();
