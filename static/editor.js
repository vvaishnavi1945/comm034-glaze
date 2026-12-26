const el=id=>document.getElementById(id)
const note=msg=>el('notice').textContent=msg
const fmt=n=>Number(n.toFixed(2)).toLocaleString('en-GB')
const safe=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
function table(head,rows){
  return '<table><thead><tr>'+head.map(x=>'<th scope="col">'+x+'</th>').join('')+
    '</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
}
function bars(pairs){
  if(!pairs.length)return '<p>No entries yet.</p>'
  const high=Math.max(...pairs.map(v=>v[1]))
  return '<div class="bars">'+pairs.map(([k,v])=>'<div class="bar"><span>'+safe(k)+'</span><meter aria-label="'+safe(k)+'" min="0" max="'+high+'" value="'+v+'"></meter><b>'+v+'</b></div>').join('')+'</div>'
}
async function json(path,opts){
  const r=await fetch(path,opts), body=await r.json()
  if(!r.ok&&!body.rows)throw Error(body.error||'Please try again.')
  return body
}
function editor(){
  let selection=[],rows=[]
  function choose(files){
    selection=files
    el('tray').textContent=files.map(f=>f.name).join('  /  ')||'Choose one to six labels.'
    el('review').hidden=true
    note('')
  }
  el('files').onchange=e=>choose(Array.from(e.target.files))
  el('load').onclick=async()=>{
    try{const labels=await json('/sample')
      choose(Object.entries(labels).map(([n,t])=>new File([t],n,{type:'text/plain'})))
    }catch(e){note(e.message)}
  }
  el('editor').onsubmit=async e=>{
    e.preventDefault()
    if(!selection.length||selection.length>6)return note('Choose between one and six labels.')
    const form=new FormData(el('editor'))
    if(!form.has('show'))return note('Select at least one measure.')
    selection.forEach(f=>form.append('labels',f))
    el('go').disabled=true
    el('review').hidden=true
    note('Comparing the selected labels…')
    try{
      const result=await json('/review',{method:'POST',body:form})
      rows=result.rows
      const valid=rows.filter(x=>!x.error)
      if(!valid.length)return note(rows[0].error)
      const choice=valid[0].measures
      const columns=[['Label',(x,i)=>'<button data-row="'+i+'">'+safe(x.name)+'</button>'],
        ['Result',x=>x.source],['Words',x=>x.total],['Sentences',x=>x.sentences]]
      if(choice.words)columns.push(['Top word',x=>safe(x.measures.words[0]?.[0]||'—')])
      if(choice.openings)columns.push(['Top opening',x=>safe(x.measures.openings[0][0])+' × '+x.measures.openings[0][1]])
      if(choice.lengths)columns.push(['Longest',x=>x.measures.lengths.peak])
      columns.push(['Time',x=>fmt(x.ms)+' ms'])
      el('matrix').innerHTML=table(columns.map(c=>c[0]),rows.map((x,i)=>x.error?
        [safe(x.name),safe(x.error),...Array(columns.length-2).fill('')]:columns.map(c=>c[1](x,i))))
      el('explanation').textContent='Batch time in the service was '+fmt(result.elapsed)+' ms. Select a label to inspect its results.'
      el('matrix').querySelectorAll('button').forEach(b=>b.onclick=()=>detail(+b.dataset.row))
      el('review').hidden=false
      detail(rows.indexOf(valid[0]))
      note('')
      el('review').focus()
      el('review').scrollIntoView()
    }catch(e){note(e.message)}
    finally{el('go').disabled=false}
  }
  function detail(i){
    const row=rows[i],m=row.measures,counts=m.lengths
    el('matrix').querySelectorAll('tbody tr').forEach((r,j)=>r.classList.toggle('on',j===i))
    let html='<div class="heading"><h2>'+safe(row.name)+'</h2><small>SHA-256 &nbsp; '+row.digest.slice(0,16)+'…</small></div><div class="measures">'
    if(m.words)html+='<section><h3>Word use</h3>Up to 50 terms after exclusions'+bars(m.words)+'</section>'
    if(m.openings)html+='<section><h3>Sentence openings</h3>Up to 30, including common words'+bars(m.openings)+'</section>'
    if(counts)html+='<section><h3>Sentence lengths</h3>'+table(['Measure','Words'],[['Mean',fmt(counts.mean)],['Median',fmt(counts.median)],['Population SD',fmt(counts.deviation)]])+bars(counts.bins.map(([n,c])=>[n+(n===1?' word':' words'),c]))+'</section>'
    el('inspect').innerHTML=html+'</div>'
  }
}
async function collection(send){
  el('publish').disabled=el('reload').disabled=true
  note(send?'Publishing…':'Reading the current edition…')
  try{
    let message='Current edition'
    if(send){
      const result=await json('/edition',{method:'POST',headers:{'X-Gallery':'editor'}})
      message='Added '+result.added+(result.added===1?' label':' labels')
    }
    const data=await json('/summary'),s=data.summary
    el('totals').innerHTML=[['Distinct labels',s.labels],['Total words',s.words],['Sentences',s.sentences],['Words per sentence',s.mean],['Labels with a question',s.questioning]].map(([k,v])=>'<div><strong>'+fmt(v)+'</strong>'+k+'</div>').join('')
    el('log').innerHTML=table(['Published (UTC)','Trigger','Added','Total'],data.events.slice(0,5).map(x=>[x.published.slice(0,19).replace('T',' '),safe(x.mode),x.added,x.total]))
    el('bins').innerHTML=bars(data.lengths.map(x=>[x.length+(x.length===1?' word':' words'),x.hits]))
    function ranked(list){return table(['Term','Uses','Coverage'],list.map(x=>[safe(x.term),x.uses,x.coverage]))}
    el('leads').innerHTML=ranked(data.openings)
    el('terms').innerHTML=ranked(data.words)
    note(message)
  }catch(e){note(e.message)}
  finally{el('publish').disabled=el('reload').disabled=false}
}
if(el('editor'))editor()
else{el('publish').onclick=()=>collection(true);el('reload').onclick=()=>collection(false);collection(false)}
