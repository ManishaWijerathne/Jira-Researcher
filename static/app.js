const $ = s => document.querySelector(s);
const esc = v => String(v??'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pill = (label, tone='') => `<span class="pill ${tone}">${esc(label)}</span>`;
let currentResults = [], lastPlan = null;
async function api(path, body){
  const options = body===undefined? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
  const res = await fetch(path,options);
  let data = await res.json();
  if(!res.ok) throw new Error(data.error || 'Request failed');
  return data;
}
function error(target,e){$(target).innerHTML=`<div class="panel" style="color:#ed9a9c">${esc(e.message||e)}</div>`}
function switchTab(tab){
  document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x.id===tab));
  document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x.dataset.tab===tab));
  const info={explore:['Knowledge explorer','Find source-backed engineering knowledge and trace it to reviewed claims.'],patch:['Patch regression planner','Generate traceable candidate tests from confirmed patch membership.'],jira:['Single-Jira planner','Generate a test plan using one reviewed synthetic Jira.'],about:['Architecture & limitations','How the evidence, review and test-intelligence layers connect.']};
  $('#pageTitle').textContent=info[tab][0];$('#pageDesc').textContent=info[tab][1];
}
async function load(){
  const [meta,all] = await Promise.all([api('/api/summary'),api('/api/cases')]);
  $('#reset').style.display=meta.demo_mode?'':'none';
  $('#metrics').innerHTML=[['Historical cases',meta.cases],['Active editions',meta.active_cases],['Reviewed claims',meta.claims],['Test executions',meta.test_executions]].map(([label,value])=>`<div class="metric"><b>${esc(value)}</b><small>${esc(label)}</small></div>`).join('');
  $('#patchSelect').innerHTML=meta.patches.map(p=>`<option value="${esc(p)}">${esc(p)}</option>`).join('');
  $('#jiraSelect').innerHTML=all.map(c=>`<option value="${esc(c.issue_key)}">${esc(c.issue_key)} · ${esc(c.title)}</option>`).join('');
  await doSearch();
}
async function doSearch(){
  try{
    const q=encodeURIComponent($('#query').value),leads=$('#leads').checked;
    currentResults=await api(`/api/search?q=${q}&leads=${leads}`);
    $('#resultCount').textContent=`${currentResults.length} cards`;
    $('#results').innerHTML=currentResults.length? currentResults.map((r,i)=>`<div class="result" data-index="${i}" tabindex="0" role="button"><div class="meta">${pill(r.issue_key)} ${pill(r.knowledge_class,r.knowledge_class.includes('hypothesis')?'lead':'')}</div><h3>${esc(r.body)}</h3><p>${esc(r.topic)} · source: ${esc(r.origin)}</p></div>`).join(''):'<p class="muted">No matching published facts. Try broader keywords or include labeled leads.</p>';
    document.querySelectorAll('.result').forEach(el=>{
      const activate=()=>showCase(currentResults[Number(el.dataset.index)].issue_key);
      el.addEventListener('click',activate);
      el.addEventListener('keydown',event=>{if(event.key==='Enter')activate()});
    });
    if(currentResults.length) await showCase(currentResults[0].issue_key);
    else $('#detail').innerHTML='No matching case selected.';
  }catch(e){error('#results',e)}
}
function formatArticle(s){return esc(s).split('\n').map(line=>line.startsWith('## ')?`<h3>${line.slice(3)}</h3>`:line?`<p>${line}</p>`:'').join('')}
async function showCase(key){
  document.querySelectorAll('.result').forEach(el=>el.classList.toggle('selected',currentResults[Number(el.dataset.index)]?.issue_key===key));
  try{
    const c=await api(`/api/cases/${encodeURIComponent(key)}`);
    $('#detailStatus').innerHTML=c.active?pill('ACTIVE EDITION'):pill('REVOKED','warning');
    const claims=c.claims.map(x=>`<div class="case-claim"><div class="meta">${pill(x.knowledge_class,x.knowledge_class.includes('hypothesis')?'lead':'')} · ${esc(x.claim_id)} · ${esc(x.origin)}</div><p>${esc(x.statement)}</p>${x.caveat?`<p class="caveat">⚑ ${esc(x.caveat)}</p>`:''}<div class="quote">${esc(x.source_label)} (${esc(x.evidence_level)}): “${esc(x.quote)}”</div><button class="reset reviewBtn" data-claim="${esc(x.claim_id)}" style="width:auto">Flag for review</button></div>`).join('');
    $('#detail').innerHTML=`<div class="eyebrow">${esc(c.issue_key)} · EDITION ${esc(c.edition)}</div><h2>${esc(c.title)}</h2><p>${esc(c.overview)}</p><div class="divider"></div><h3>Engineering article</h3>${formatArticle(c.article)}<h3>Reviewed claims & source evidence</h3>${claims}<h3>Test executions</h3>${c.executions.map(t=>`<div class="execution">${pill(t.outcome)} <b>${esc(t.test_id)}</b> · ${esc(t.build)}<br>Source: ${esc(t.provenance)} · Direct log checked: ${t.direct_log_verified?'yes':'no'}</div>`).join('')||'<p>No execution data retrieved.</p>'}<h3>Patch membership</h3>${c.memberships.map(m=>`<div class="execution">${esc(m.patch)} · ${esc(m.change_id)} · ${m.verified?'confirmed manifest':'unverified link'}</div>`).join('')}`;
    document.querySelectorAll('.reviewBtn').forEach(b=>b.onclick=()=>flagReview(b.dataset.claim));
  }catch(e){error('#detail',e)}
}
async function flagReview(claim){
  const note=prompt('Demo-only review note for '+claim+' (deactivates this case until reset):');
  if(!note)return;
  try{
    const response=await api('/api/review',{claim_id:claim,verdict:'needs_evidence',note});
    alert(response.message);await load();
  }catch(e){alert(e.message)}
}
function renderPlan(target,plan){
  lastPlan=plan;
  let html=`<div class="panel"><div class="panel-title">Generated ${plan.mode==='patch'?'patch':'Jira'} plan ${pill('NOT EXECUTED','lead')}</div><div class="plan-meta">${pill(plan.target)}${pill(plan.included_cases.length+' included Jira(s)')}${pill(plan.generated_tests.length+' candidate tests')}</div>`;
  if(plan.unverified_patch_links.length) html+=`<p style="color:#e4bd73">Unverified patch associations (not used for test generation): ${plan.unverified_patch_links.map(x=>esc(x.issue_key)+' / '+esc(x.change_id)).join(', ')}</p>`;
  html+=`<p class="muted">${esc(plan.coverage_note)}</p><button class="primary export" id="downloadPlan">Download plan JSON</button></div>`;
  html+=`<div class="panel"><div class="panel-title">Candidate test scenarios</div>`;
  html+=plan.generated_tests.map(t=>`<div class="plan-item"><div class="meta">${pill(t.test_id)} ${pill('PROPOSED / NOT RUN','lead')}</div><h3>${esc(t.title)}</h3><p><strong>Condition:</strong> ${esc(t.condition)}</p><p><strong>Expected oracle:</strong> ${esc(t.expected_oracle)}</p><p><strong>Why:</strong> ${esc(t.risk)}</p>${t.trace.map(tr=>`<div class="trace">↳ ${esc(tr.issue_key)} · ${esc(tr.claim_id)} · ${esc(tr.evidence_id)} · ${esc(tr.source_origin)} · ${esc(tr.knowledge_class)}${tr.caveat?' · '+esc(tr.caveat):''}</div>`).join('')}</div>`).join('')||'<p class="muted">No matching reviewed test scenarios for these conditions.</p>';
  html+='</div>';
  if(plan.observed_test_executions?.length){html+='<div class="panel"><div class="panel-title">Historical test observations (not generated tests)</div>';
    html+=plan.observed_test_executions.map(t=>`<div class="execution">${pill(t.outcome)} <b>${esc(t.test_id)}</b> · ${esc(t.build)} · ${pill(t.verification_status,t.direct_log_verified?'':'lead')}<br>Source: ${esc(t.provenance)} · ${esc(t.source_origin)} · ${esc(t.evidence_id)}</div>`).join('');html+='</div>';}
  $(target).innerHTML=html;
  $('#downloadPlan').onclick=()=>{
    const blob=new Blob([JSON.stringify(plan,null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`${plan.target}-draft-testplan.json`;a.click();URL.revokeObjectURL(url);
  };
}
async function makePatch(){try{renderPlan('#patchOutput',await api('/api/plan/patch',{patch:$('#patchSelect').value,topic:$('#patchTopic').value,include_leads:$('#patchLeads').checked}))}catch(e){error('#patchOutput',e)}}
async function makeJira(){try{renderPlan('#jiraOutput',await api('/api/plan/jira',{issue_key:$('#jiraSelect').value,include_leads:$('#jiraLeads').checked}))}catch(e){error('#jiraOutput',e)}}
function init(){
  document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>switchTab(b.dataset.tab));
  $('#searchBtn').onclick=doSearch;$('#query').onkeydown=e=>{if(e.key==='Enter')doSearch()};$('#leads').onchange=doSearch;
  $('#patchPlan').onclick=makePatch;$('#jiraPlan').onclick=makeJira;
  $('#reset').onclick=async()=>{if(confirm('Reset all synthetic case review drafts?')){await api('/api/reset',{});await load();$('#patchOutput').innerHTML='';$('#jiraOutput').innerHTML='';}}
  load().catch(e=>alert(e.message));
}
document.addEventListener('DOMContentLoaded',init);
