import {exchange} from './exchange.js'
import {faultPanel} from './fault-view.js'
import {auditPanel} from './book-audit.js'
import {bookRoom,optionsSheet,proofSheet,lineupSheet,scopeSheet,repairSheet,bookDrill,bookText,gapLine} from './book.js'

// Draft edits in the playbook are local rehearsals until a coach chooses
// an explicit legal line to carry back to the series.
export function playbook({api,active,context,render,show,close,commit,save,focus}){
  const desk=exchange({context,show,save})
  let book={}, generation=0,revision=0
  function reset(challenge=null){book={budget:60,challenge};generation++}
  reset()
  function modified(){
    const config=structuredClone(context().C)
    if(book.veto){
      const {role,champion}=book.veto
      config.edits??={};config.edits.F??={};config.edits.F[role]??={}
      config.edits.F[role][champion]=false
    }
    return config
  }
  async function run(params={},stage='manual',first=false){
    const token=++generation
    book.loading=true
    if(!first){close();if(!book.data)render();else document.querySelector('#playbook')?.setAttribute('aria-busy','true')}
    const config=modified()
    if(!params.wide&&stage!=='review')book.challenge=null
    const approvals=book.challenge?.approvals
    if(params.wide&&approvals?.length)params.approvals=approvals
    try{
      const data=await api('book',{config,target:book.target||3,contract:book.front?'front':'jobs',...params})
      if(token!==generation)return
      book.data=data
      book.stage=stage
      book.error=''
      book.ban=params.ban
    }catch(e){
      if(token!==generation)return
      book.error=e.message
      book.data=null
    }finally{
      if(token===generation){
        book.loading=false
        if(active()){
          render()
          if(!first)focus()
        }
      }
    }
  }
  function room(ctx){
    if(!book.loading&&!book.data&&!book.error){
      const seed=book.challenge
      if(seed)run({bans:seed.bans,fourth:seed.fourth,wide:!!seed.approvals.length},'review',true)
      else run({demo:'sample'},'sample',true)
    }
    return `<div id="playbook" aria-busy="${!!book.loading}">${bookRoom(ctx,book)}</div>`
  }
  async function action(key,value){
    if(book.loading)return
    const ctx=context(),d=book.data
    const current={wide:d?.expanded,swap:d?.swap}
    const drill=()=>show('Rehearsal budget',bookDrill(ctx,book.data,book.budget),true)
    const id=++revision,turn=generation,drawer=document.querySelector('#drawer')
    const fresh=()=>active()&&turn===generation&&id===revision
    switch(key){
      case 'bkFault':{
        const [code,subset]=value.split('|')
        const y=drawer.scrollTop,opened=drawer.open
        const toggle=document.activeElement.id.startsWith('fault-')
          && !document.activeElement.id.startsWith('fault-game-')&&document.activeElement.id!=='fault-yorick'
        const content=await faultPanel(ctx,code,subset)
        if(!fresh()||drawer.open!==opened)return
        show('Break the book',content,true)
        if(toggle)drawer.scrollTop=y
        return
      }
      case 'bkFaultLine':{
        const seed=JSON.parse(decodeURIComponent(value))
        return commit({id:seed.id},'book',false,seed)
      }
      case 'bkDuties':{
        const [index,last]=value.split('|')
        show('River exchange','<p role="status">Replaying all bans under four commitment rules…</p>',true)
        try{
          const payload={config:modified(),target:d.target,contract:d.contract,...current,bans:d.bans,fourth:d.fourth,index:+index,last:last||undefined,approvals:d.review}
          const data=await api('duties',payload)
          if(fresh()&&drawer.open&&drawer.querySelector('p[role=status]'))desk.open(data)
        }catch(error){
          if(fresh()&&drawer.open)show('River exchange','<p role="alert">'+ctx.esc(error.message)+'</p>')
        }
        return
      }
      case 'bkBase':reset();return run({demo:'sample'},'sample')
      case 'bkProof':return show('Why this playbook?',proofSheet(ctx,book),true)
      case 'bkLoad':return commit({id:Number(value)},'book')
      case 'bkAudit':{
        const id=generation,drawer=document.querySelector('#drawer'),y=drawer.scrollTop
        const content=await auditPanel(ctx,value===''?null:+value)
        if(!active()||id!==generation||!drawer.open)return
        show('Playbook audit',content,true)
        if(value!=='')drawer.scrollTop=y
        return
      }
      case 'bkScope':return show('Scouting assumptions',scopeSheet(ctx,book),true)
      case 'bkMore':return show(d.choices?'Choose a ban':'Change the fourth pick',optionsSheet(ctx,d),true)
      case 'bkAttack':return run({demo:'attack',wide:value==='wide'},'attack')
      case 'bkWide':return run({wide:true,demo:'sample'},'sample')
      case 'bkSwap':return run({wide:d.expanded,swap:+value,demo:'swap'},'swap')
      case 'bkFix':return run({wide:d.expanded,ban:value,demo:'ban'},'ban')
      case 'bkRepairs':return show('One substitution',repairSheet(ctx,d),true)
      case 'bkCard':return show('Check the finish',lineupSheet(ctx,d,+value),true)
      case 'bkLast':{
        const [idx,last]=value.split('|')
        const drawer=document.querySelector('#drawer'),y=drawer.scrollTop
        show('Check the finish',lineupSheet(ctx,d,+idx,last),true)
        drawer.scrollTop=y;return
      }
      case 'bkReset':return run(current)
      case 'bkBack':return run({...current,bans:d.bans.slice(0,+value)})
      case 'bkOther':value=document.querySelector('#bkNeutral').value
        // fall through
      case 'bkMove':return run({...current,bans:[...d.bans,value]})
      case 'bkPick':return run({...current,bans:d.bans,fourth:value},book.stage==='sample'?'sample':'manual')
      case 'bkVeto':book.veto=book.veto?null:d.base.weak[0];return run({demo:'sample'},'sample')
      case 'bkFront':book.front=!book.front;return run({demo:'sample'},'sample')
      case 'bkTarget':book.target=book.target===4?3:4;return run({demo:'sample'},'sample')
      case 'bkDrill':
        if(book.stage==='gap'&&book.source){
          Object.assign(book,book.source);book.source=null;render()
        }
        return drill()
      case 'bkBudget':book.budget=+value;return drill()
      case 'bkSave':return save('metis-second-bans.txt',bookText(ctx,d,book.budget))
      case 'bkGap':{
        const {bans,fourth}=gapLine(d,book.budget)
        const selected=d.practice.rows.find(r=>r.slots===Math.floor(book.budget/15))||d.practice.rows.at(-1)
        book.source={stage:book.stage,data:d,ban:book.ban}
        book.short=selected.ids
        return run({...current,bans,fourth},'gap')
      }
      case 'bkApply':{
        const [i,last]=value.split('|')
        const config=modified()
        if(d.review){
          config.edits??={};config.edits.S??={}
          for(const {role,champion} of d.review){
            config.edits.S[role]??={}
            config.edits.S[role][champion]=true
          }
        }else if(d.expanded)config.opponentMinimum=1
        const actions=d.prefix.concat(d.bans,d.fourth,d.menu[+i].pair,last)
        config.games=ctx.D.games.slice(0,-1).concat([actions])
        return commit(config,'series')
      }
      default:throw Error('Unknown playbook action')
    }
  }
  function rehearsal(minutes){
    if(book.loading)return null
    if(book.stage==='gap'&&book.source){
      Object.assign(book,book.source)
      book.source=null
    }
    const data=book.data
    if(!data?.practice?.rows?.length)return null
    if(minutes)book.budget=minutes
    const budget=Math.min(book.budget,data.practice.rows.at(-1).slots*15)
    return {data,budget}
  }
  return {room,action,reset,rehearsal,exchange:desk.action}
}
