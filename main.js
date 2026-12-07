async function api(url,opt={}){const r=await fetch(url,{headers:{'Content-Type':'application/json'},...opt});const d=await r.json();if(!r.ok)throw new Error(d.error||'Request failed');return d}
function pills(items){return items.map(x=>`<span class="pill">${x}</span>`).join('')}
