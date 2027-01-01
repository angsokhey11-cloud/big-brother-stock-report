"""Browser regression against actual Live Stock render, filter buttons and CSS (no backend calls)."""
from pathlib import Path
import re, subprocess, tempfile, shutil, json
source=Path("index.html").read_text(encoding="utf-8")
assert "let activeFilter = 'warehouse';" in source
buttons=re.search(r'<div class="chips">.*?</div>',source,re.S).group()
styles="\n".join(re.findall(r"<style[^>]*>.*?</style>",source,re.S))
render=source[source.index("let legacyLiveSummary=null"):source.index("function restoreLegacyLive")]
events=source[source.index("/* ============================================================\n   FILTERS"):source.index("/* ============================================================\n   REFRESH",source.index("/* ============================================================\n   FILTERS"))]
default=re.search(r"let activeFilter = '[^']+';",source).group()
assert "bbBeginningStockDialog" in source
js=r"""
const $=id=>document.getElementById(id);const esc=x=>String(x??'');const money=x=>'$'+Number(x||0).toFixed(2);
const report={inventoryCostVersion:2,totals:{warehouseQty:40,batchQty:506,goodQty:546,warehouseValue:150,batchValue:1800,goodValue:1950,damagedQty:0,damageValue:0},
products:[
{productCode:'MIX',productName:'Kirisu mixed',warehouseQty:30,batchQty:486,goodQty:516,damagedQty:0,averageCost:3.7,goodValue:1909.2,damageValue:0,expiryLots:[{scope:'W',expiryDate:'2027-01-15',qty:30},{scope:'B',expiryDate:'2027-01-16',qty:486}]},
{productCode:'WH',productName:'Warehouse stock',warehouseQty:10,batchQty:0,goodQty:10,damagedQty:0,averageCost:2,goodValue:20,damageValue:0},
{productCode:'B',productName:'Batch stock',warehouseQty:0,batchQty:20,goodQty:20,damagedQty:0,averageCost:2,goodValue:40,damageValue:0},
{productCode:'EMPTY',productName:'Empty stock',warehouseQty:0,batchQty:0,goodQty:0,damagedQty:0,averageCost:null,goodValue:0,damageValue:0}
]};
function render(){v2Render()}
function check(ok,msg){if(!ok)throw Error(msg)}
function codes(){return [...document.querySelectorAll('.v2-stock-item')].map(x=>x.dataset.code).sort().join(',')}
function click(key){document.querySelector('[data-filter="'+key+'"]').click()}
function batchColumn(){return !!document.querySelector('.v2-stock-item summary [data-label="Batch"]')}
try{
check(document.querySelector('.chip.active').dataset.filter==='warehouse','Default selected chip');
render();check(codes()==='MIX,WH','Warehouse includes mixed products only');
check(!batchColumn()&&document.querySelector('.v2-stock-columns').children.length===5,'Batch column absent');
const row=document.querySelector('[data-code="MIX"]');check(row.querySelector('summary').children.length===5,'five cells');
check(row.querySelector('[data-label="Warehouse"]').textContent==='30','warehouse quantity intact');
check(row.querySelector('[data-label="Inventory value"]').textContent==='$1909.20','company total value preserved');
const grid=getComputedStyle(row.querySelector('summary')).gridTemplateColumns.split(' ').length;
check(grid===(innerWidth<=700?2:5),'responsive warehouse column count: '+grid);
check(row.querySelectorAll('tbody tr').length===1&&row.querySelector('tbody').textContent.includes('Warehouse')&&!row.querySelector('tbody').textContent.includes('Open batch'),'Warehouse expiry rows exclude batch');
row.open=true;render();check(document.querySelector('[data-code="MIX"]').open,'auto-refresh keeps expanded row');
click('all');check(codes()==='B,EMPTY,MIX,WH'&&batchColumn(),'All restores batch column');
click('batch');check(codes()==='B,MIX'&&batchColumn(),'With Batch unchanged');
click('empty');check(codes()==='EMPTY','Zero Stock unchanged');
click('warehouse');$('searchInput').value='Kirisu';render();check(codes()==='MIX'&&!batchColumn(),'Search in warehouse view');
$('searchInput').value='';render();check(codes()==='MIX,WH','warehouse filter persists on refresh');
document.body.dataset.result='PASS';
}catch(e){document.body.dataset.result='FAIL';document.body.dataset.message=e.message}
"""
html='<!doctype html><meta charset=utf-8>'+styles+'<body>'+buttons+'<div class="summary-grid"></div><div class="legend"></div><div class="stock-head"></div><div id="lastUpdate"></div><input id="searchInput"><div id="rows"></div><script>'+default+'\n'+render+'\n'+events+'\n'+js+'</script></body>'
chrome=shutil.which("google-chrome") or shutil.which("chromium")
assert chrome,"Chrome is required"
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/"test.html";p.write_text(html,encoding="utf-8")
    for size in ("1400,900","600,900"):
        out=subprocess.run([chrome,"--headless","--no-sandbox","--disable-gpu","--disable-background-networking","--dump-dom","--virtual-time-budget=3000","--window-size="+size,p.as_uri()],capture_output=True,text=True,check=True).stdout
        assert 'data-result="PASS"' in out,re.search(r'<body[^>]*>',out).group() if '<body' in out else out[-300:]
        print("PASS",size,"actual renderer and responsive filter")
