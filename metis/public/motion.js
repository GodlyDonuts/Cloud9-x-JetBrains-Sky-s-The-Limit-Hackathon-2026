import {sweep,orderRoom,orderLibrary,orderList,readOrder} from './order-view.js'
import {at,matches,outcome,packet} from './motion-model.js'
import {motionRoom,redraw,browserList,library,method,limits,rehearsal,comparison,drillText,results} from './motion-view.js'

export function motionDesk({show,close,render,save,active,context,focus}){
  const s={order:null,data:null,id:0,second:0,focus:null,paths:true,riot:false,play:null,radius:3000,
    answer:null,error:false,loading:false,quiz:null,saved:null,filters:{}}
  let seed=91725
  const exposed=new Set()
  const record=()=>s.data?.replay.records[s.id]
  const refresh=()=>redraw(context(),record(),s)
  function pause(){
    if(s.play)clearInterval(s.play)
    s.play=null
  }
  window.addEventListener('hashchange',pause)
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden&&s.play){pause();refresh()}
  })
  async function load(){
    if(s.loading)return
    s.loading=true
    s.error=false
    try{
      const res=await fetch('movement.json')
      if(!res.ok)throw Error('Local replay unavailable.')
      const data=await res.json()
      if(!data.replay.records.length)throw Error('No replay moments available.')
      s.id=data.replay.first??data.replay.intro??0
      exposed.add(s.id)
      exposed.add(data.replay.intro)
      s.data=data
    }catch{
      s.error=true
    }finally{
      s.loading=false
      if(active())render()
    }
  }
  function room(ctx){
    if(!s.data&&!s.error)load()
    if(s.order!==null&&s.answer&&!s.quiz)return orderRoom(ctx,record(),s)
    return motionRoom(ctx,s)
  }
  function loadMoment(id,answer=null,order=null){
    pause()
    if(!s.data.replay.records[id])throw Error('Choose a recorded setup.')
    Object.assign(s,{id,order,second:answer?60:0,answer,focus:null})
    if(answer)exposed.add(id)
    close()
    render()
    focus()
  }
  function play(){
    if(s.play){
      pause()
      refresh()
      return
    }
    if(s.second===60)s.second=0
    s.play=setInterval(()=>{
      if(!active()||document.hidden||document.querySelector('dialog').open){
        pause()
      }else{
        s.second+=s.data.replay.step
        if(s.second===60)pause()
      }
      if(active())refresh()
    },225)
    refresh()
  }
  function start(ctx){
    const ids=packet(s.data.replay.records,exposed,seed)
    if(!ids.length)return show('No unseen setups','<p>All scorable setups are already exposed in this session. Reopen the local app for another practice run.</p>')
    show('A blind set',`<div class="eyebrow">Observer drill　 /　${ids.length} calls</div>
      <h3>Make the call in one frame.</h3>
      <p>Each setup shows both teams one minute before the readout. Predict who has at least four positions within 3,000 units at the next minute. Then rewind to see how it happened.</p>
      <p>A seeded draw excludes unresolved answers, both teaching examples and setups already revealed here. No team or outcome balancing. The exercise lasts only in this tab.</p>
      <div class="row">${ctx.button('mtBegin','Start '+ids.length+' calls '+ctx.icon('arrow',16),'primary')}${ctx.button('close','Back')}</div>`)
  }
  function exposeFiltered(){
    if(!['split','flip'].includes(s.filters.group))return
    s.data.replay.records.forEach((r,i)=>{if(matches(r,s.filters))exposed.add(i)})
  }
  function action(key,value){
    if(key==='mtRetry')return load()
    if(!s.data)return
    const ctx=context(),r=record(),records=s.data.replay.records
    if(key==='mtPlay'&&s.answer)return play()
    if(s.play){pause();refresh()}
    const seeSet=()=>show('Review calls',results(ctx,{...s,quiz:s.quiz||s.saved}),true)
    switch(key){
      case 'mtOrder':
        if(s.answer&&!s.quiz&&readOrder(r)){s.order=s.radius;render();window.scrollTo(0,0);focus()}
        return
      case 'mtBack':s.order=null;render();window.scrollTo(0,0);return focus()
      case 'mtSweep':return sweep(r,s,+value)
      case 'mtOrders':
        if(s.quiz)return
        s.later=s.split=false
        return show('Five ranks reversed',orderLibrary(ctx,s,exposed),true)
      case 'mtOrderOpen':
        s.radius=3000
        return loadMoment(+value,{label:'pass',radius:3000},3000)
      case 'mtTie':s.radius=3000;return loadMoment(s.data.replay.intro)
      case 'mtLead':s.radius=3000;return loadMoment(s.data.replay.first)
      case 'mtRole':
        s.focus=s.focus===+value?null:+value
        return refresh()
      case 'mtClear':s.focus=null;refresh();return document.querySelector('.mtBar')?.focus({preventScroll:true})
      case 'mtMap':s.riot=!+value;return render()
      case 'mtTrail':s.paths=!s.paths;return render()
      case 'mtSources':return show('Map and sources',limits(ctx,s),true)
      case 'mtStudy':return show('The fourth player',method(ctx,s),true)
      case 'mtPractice':return show('Build a rehearsal',rehearsal(ctx,r,s),true)
      case 'mtSave':return save('metis-fourth-player-'+r.key+'.txt',drillText(r,s))
      case 'mtBrowse':
        s.filters={group:value||''}
        exposeFiltered()
        return show('Worlds archive',library(ctx,s),true)
      case 'mtCompare':return show('Counterexample',comparison(ctx,r,s,exposed),true)
      case 'mtInspect':return loadMoment(+value,{label:'pass',radius:s.radius})
      case 'mtPick':s.radius=3000;return loadMoment(+value)
      case 'mtScrub':
        if(s.answer){s.second=+value;refresh()}
        return
      case 'mtRadius':if(!s.quiz){s.radius=+value;render()}return
      case 'mtCall':{
        if(s.answer)return
        s.answer={label:value,radius:s.radius}
        exposed.add(s.id)
        if(s.quiz){
          const end=outcome(at(r,r.after,s.radius))
          s.quiz.results.push({id:s.id,call:value,end,correct:end===value})
        }
        s.second=60
        render()
        const verdict=document.getElementById('mtVerdict')
        verdict.focus({preventScroll:true})
        if(innerWidth<760)document.querySelector('.motionBoard').scrollIntoView({block:'start'})
        return
      }
      case 'mtNext':{
        const id=s.quiz?s.quiz.ids[s.quiz.results.length]:(s.id+1)%records.length
        return loadMoment(id)
      }
      case 'mtStart':return start(ctx)
      case 'mtBegin':{
        const ids=packet(records,exposed,seed++)
        if(!ids.length)return start(ctx)
        s.quiz={ids,results:[]}
        s.radius=3000
        return loadMoment(ids[0])
      }
      case 'mtStop':
        if(!s.quiz.results.length){s.quiz=null;return render()}
        return seeSet()
      case 'mtReview':{
        if(s.quiz)s.saved=s.quiz
        s.quiz=null
        const call=s.saved.results.find(x=>x.id===+value)
        s.radius=3000
        return loadMoment(+value,{label:call.call,radius:3000})
      }
      case 'mtResults':return seeSet()
      case 'mtLeave':
        s.quiz=null;s.saved=null
        close()
        return render()
      default:throw Error('Unknown replay action.')
    }
  }
  function filter(t){
    if(t.id==='mtLater'||t.id==='mtSplit'){
      s[t.id==='mtLater'?'later':'split']=t.checked
      document.getElementById('mtOrderRows').innerHTML=orderList(context(),s,exposed)
      return true
    }
    if(!s.data||!t.id.startsWith('mtFilter-'))return false
    s.filters[t.id.substring(9)]=t.value
    exposeFiltered()
    document.getElementById('mtList').innerHTML=browserList(context(),s)
    return true
  }
  return {room,action,filter}
}
