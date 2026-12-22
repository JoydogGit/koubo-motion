import React from 'react';
import {registerRoot,Composition,AbsoluteFill,Img,staticFile,useCurrentFrame,Sequence,interpolate,Easing,spring,delayRender,continueRender,cancelRender} from 'remotion';
import {Captions} from 'remotion-captions-kit';
import {StatCounter} from './kit/Graphics';
import {RunningList} from './kit/RunningList';
import track from './timeline.json';
import './style.css';
const fontGate=delayRender('Salon local font');
const face=new FontFace('Salon','url("'+staticFile('noto.ttf')+'")',{weight:'100 900'});
face.load().then(f=>{document.fonts.add(f);continueRender(fontGate)}).catch(cancelRender);
const u=(f:number,a:number,b:number)=>Math.max(0,Math.min(1,(f-a)/(b-a)));
const ease=(f:number,a:number,b:number)=>1-Math.pow(1-u(f,a,b),3);
const sp=(f:number)=>spring({fps:24,frame:f,config:{stiffness:285,damping:22,mass:.81}});
const shine=(f:number)=>'linear-gradient(112deg,#efb665 0%,#ffe3a6 '+(f-15)+'%, #fff8dc '+f+'%,#ffdf9b '+(f+14)+'%,#ecaf58 100%)';
const [topline,white,goldword]=track.title;
function Header({f}:{f:number}){
 const arrive=sp(f+3);
 const gold=ease(f,3,16);
 return <><div style={{position:'absolute',inset:'0 0 auto',height:460,background:'linear-gradient(#110d0af5 0%, #170e08d4 32%,#160e078c 65%,transparent 100%)'}}/>
 <div className="title" style={{transform:'translateY('+(1-arrive)*-36+'px)'}}>
  <div className="top"><i className="fleck"/>{topline}<i className="fleck" style={{transform:'scaleX(-1)'}}/></div>
  <div className="sub">{white}<span className="gold" style={{backgroundImage:shine(f<32?f*7-27:60)}}>{goldword}</span></div>
  <svg width="445" height="45" viewBox="0 0 445 45" style={{position:'absolute',left:540+white.length*47-goldword.length*47,top:195,width:goldword.length*94,overflow:'visible'}}>
   <path d="M9 32 Q133 2 423 14 Q262 9 112 30" pathLength={1} fill="none" stroke="#f3c679" strokeWidth="5" strokeLinecap="round" strokeDasharray={1} strokeDashoffset={1-gold}/>
  </svg>
 </div></>
}
function Footage({f}:{f:number}){
 const [,z,cx,y]=track.motion[f], ratio=2*z;
 const id=String(f).padStart(4,'0');
 const pos:React.CSSProperties={position:'absolute',width:544*ratio,height:960*ratio,left:540-cx*ratio,top:-y*1920*(z-1)};
 const path=staticFile('f'+id+'.png');
 const hero=track.effects.find(x=>x.kind==='hero'&&x.start<=f&&f<x.end);
 const k=f-(hero?.start??0), end=hero?u(f,hero.end-5,hero.end):0;
 return <>
  <Img src={path} style={pos}/>
  {hero?<><div style={{position:'absolute',inset:'0 0 auto',height:790,background:'linear-gradient(#160e07e8,#2b180ec9 52%,transparent)'}}/>
   <div className="hero" style={{fontSize:Math.min(385,961/String(hero.label).length),letterSpacing:1,top:150+76*(1-sp(k+1)),opacity:1-end,transform:'scale('+(.86+.14*sp(k+1))+')'}}>
     <span className="gold" style={{backgroundImage:shine(k*11-60)}}>{hero.label}</span>
   </div>
   <Img src={staticFile('matte'+id+'.png')} style={{opacity:0,width:1,height:1}}/>
   <Img src={path} style={{...pos,maskImage:'url("'+staticFile('matte'+id+'.png')+'")',maskMode:'luminance',maskSize:'100% 100%'}}/>
   </>:<Header f={f}/>}
 </>
}
function People({e,n}:any){
 const f=useCurrentFrame();
 const a=ease(f,0,7)*(1-u(f,n-7,n));
 const loss=interpolate(f,[e.at[1]-e.start,Math.min(n,e.at[1]-e.start+15)],[0,1],{easing:Easing.inOut(Easing.cubic),extrapolateLeft:'clamp',extrapolateRight:'clamp'});
 const amount=e.label-Math.round((e.label-e.left)*loss);
 return <>
 <div style={{position:'absolute',left:0,right:0,top:943,height:867,background:'linear-gradient(transparent,rgba(6,5,4,.78) 33%,rgba(8,6,4,.88) 68%,transparent)',opacity:a}}/>
 <div style={{position:'absolute',top:1110,left:103,opacity:a,filter:'drop-shadow(0 2px 5px #0009)',transform:'translateY('+((1-a)*35)+'px)'}}>
 <svg width="430" height="418" viewBox="0 0 430 418" overflow="visible">
 <defs><g id="person"><circle cx="14" cy="7" r="6.6"/><path d="M1 30V26C1 10 27 10 27 26V30Q27 32 25 32H3Q1 32 1 30Z"/></g></defs>
 {Array.from({length:e.label},(_,i)=>{
 const x=i%10*42+8,y=Math.floor(i/10)*41+3;
 const pop=ease(f,Math.floor(i/10)*.93+(i%10)*.27,Math.floor(i/10)*.93+(i%10)*.27+5);
 const gone=i>=e.left?u(e.label-amount,e.label-1-i,e.label-i):0;
 return <g key={i} transform={'translate('+x+','+y+')'}>
 <use href="#person" fill="#d6c9b9" opacity={pop*.24}/>
 <use href="#person" fill={i>=e.left&&gone>0?'#ffbd7e':'#ffde9f'} opacity={pop*(1-gone)} transform={'translate(14,'+(16+19*(1-pop)-gone*35)+') scale('+pop+') translate(-14,-16)'}/></g>})}
 </svg></div>
 <div style={{position:'absolute',width:440,height:370,top:1176,left:542,opacity:a}}>
 <StatCounter value={e.label} displayValue={amount} durationInFrames={n} top={0} label={f<e.at[1]-e.start?'原有人数':'剩余人数'}/>
 </div>
 </>;
}
function Sales({e,n}:any){
 const f=useCurrentFrame();
 const s=sp(f+2);
 const draw=ease(f,1,13);
 return <div style={{position:'absolute',inset:0,opacity:1-u(f,n-4,n)}}>
 <div className="punch gold" style={{fontSize:Math.min(138,586/e.label.length),top:1220,transform:'scale('+(.75+.25*s)+') rotate(-3deg)'}}>{e.label}</div>
 <svg width="780" height="308" viewBox="0 0 780 308" style={{position:'absolute',left:150,top:1142,filter:'drop-shadow(0 5px 6px #0007)'}}>
 <path d="M595 42C380 13 41 99 37 189C31 318 743 248 741 113C741 55 565 31 384 67" pathLength="1" stroke="#fd794d" strokeLinecap="round" strokeWidth="10" fill="none" strokeDasharray={1} strokeDashoffset={1-draw}/>
 <path d="M173 275Q304 221 555 229" fill="none" stroke="#fd794d" strokeWidth="5" pathLength="1" strokeDasharray={1} strokeDashoffset={1-ease(f,8,17)}/>
 </svg></div>
}
function Story({e,n}:any){
 const items=e.at.map((at,i)=>({atSec:at/24,label:e.label[i]}));
 return <div className={e.kind} style={{position:'absolute',inset:0,transform:'translateX('+(e.kind==='steps'?32:163)+'px)'}}>
 <RunningList fromSec={e.start/24} durationInFrames={n} top={1100} items={items}/>
 </div>
}
const cues=track.cues;
function Subtitle({q}:{q:typeof cues[0]}){
 const f=useCurrentFrame();
 const [before,word,after]=q.text.split('*'), n=q.end-q.start;
 const chart=q.fx==='people',chat=['chat','steps'].includes(q.fx),circle=q.fx==='circle';
 const end=q.end===track.motion.length&&!q.fx;
 const editor=!!word&&!q.fx;
 const active=(q.accent??q.start)-q.start;
 const span=(txt:string,i:number,j:number)=>({word:txt,start:i/24,end:j/24});
 const words=word?[...(before?[span(before,0,active)]:[]),span(word,active,after&&after!=='？'?Math.min(n-3,active+Math.max(7,Math.round(word.length*4.1))):n),...(after&&after!=='？'?[span(after,Math.min(n-3,active+Math.max(7,Math.round(word.length*4.1))),n)]:[])]:[span(before,0,n)];
 if(after==='？')words[words.length-1].word+='？';
 const emphasis=word?[{words:[word],color:(chart||end||!!word)?'#ffdb91':'#fff8e7',style:{fontWeight:770}}]:[];
 return <AbsoluteFill className={'caps '+(editor?'line':'')} style={{transform:'translateY('+(chart?304:chat?262:circle?190:end?30:0)+'px)'}}>
 <Captions preset={editor?'EditorialEmphasis':'WeightShift'} words={words} pagination={{maxDurationMs:4200,maxLines:1,minWordsPerPage:1}} emphasis={emphasis}
 theme={{position:'bottom',fontFamily:'Salon',fontSize:Math.min(end?84:editor?72:63,Math.floor(905/q.text.replaceAll("*","").length)),fontWeight:word?430:480,strokeWidth:0,maxWidth:.94,activeColor:'#ffc277',textColor:'#fffdf8',edgeOffset:.274}}/>
 </AbsoluteFill>
}
const Film=()=>{
 const f=useCurrentFrame();
 return <AbsoluteFill className="stage">
  <Footage f={f}/>
  {track.effects.filter(e=>e.kind!=='hero').map(e=>{
    const n=e.end-e.start;
    const Item=e.kind==='people'?People:e.kind==='circle'?Sales:Story;
    return <Sequence key={e.start} from={e.start} durationInFrames={n}><Item e={e} n={n}/></Sequence>
  })}
  {cues.map(q=><Sequence name={q.text} key={q.start} from={q.start} durationInFrames={q.end-q.start}><Subtitle q={q}/></Sequence>)}
 </AbsoluteFill>
};
const Root=()=> <Composition id="Salon" component={Film} width={1080} height={1920} fps={24} durationInFrames={track.motion.length}/>;
registerRoot(Root);
