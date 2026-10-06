const viewer=document.querySelector('#satellite');
const status=document.querySelector('#status');
const rotate=document.querySelector('#rotate');
const explode=document.querySelector('#explode');
const slider=document.querySelector('#explosion');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
let ready=false,rotation=false,animationRequest=0;
const mobile=matchMedia('(max-width: 640px)');
const views={
  overview:{orbit:()=>mobile.matches?'23deg 66deg 20m':'23deg 66deg 13m',target:'0m 1.3m 1m'},
  radar:{orbit:()=>mobile.matches?'27deg 55deg 10m':'27deg 55deg 7m',target:'1.2m 0.6m 2.7m'},
  bus:{orbit:()=>mobile.matches?'33deg 68deg 8m':'33deg 68deg 6m',target:'0m 1.6m 0m'}
};
function overview(expanded=false){
  viewer.cameraOrbit=expanded?(mobile.matches?'22deg 67deg 26m':'22deg 67deg 24m'):views.overview.orbit();
  viewer.cameraTarget=views.overview.target;
  document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.view==='overview')));
  if(reduced.matches)viewer.jumpCameraToGoal();
}
async function animation(name,time=0,play=false){
  const request=++animationRequest;
  viewer.pause();viewer.animationName=name;
  await viewer.updateComplete;
  if(request!==animationRequest)return;
  viewer.pause();
  viewer.currentTime=time;
  if(play)viewer.play();
}
function assembled(){
  animation('Exploded_Assembly',0);
  rotation=false;rotate.setAttribute('aria-pressed','false');explode.setAttribute('aria-pressed','false');
  slider.value='0';document.querySelector('#explode-value').value='0%';
}
viewer.addEventListener('progress',e=>document.querySelector('#load-line').style.width=`${Math.round(e.detail.totalProgress*100)}%`);
viewer.addEventListener('load',()=>{
  ready=true;status.classList.add('ready');
  rotate.disabled=explode.disabled=slider.disabled=false;
  assembled();overview();
});
viewer.addEventListener('error',()=>{
  status.textContent='模型未能载入，请刷新页面重试。也可直接下载 GLB 文件。';
  status.classList.add('error');
});
document.querySelectorAll('[data-view]').forEach(button=>button.addEventListener('click',()=>{
  if(!ready)return;assembled();
  const view=views[button.dataset.view];viewer.cameraOrbit=view.orbit();viewer.cameraTarget=view.target;
  document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  if(reduced.matches)viewer.jumpCameraToGoal();
}));
rotate.addEventListener('click',()=>{
  if(!ready)return;
  if(rotation){viewer.pause();rotation=false;rotate.setAttribute('aria-pressed','false');return;}
  assembled();overview();rotation=true;rotate.setAttribute('aria-pressed','true');animation('Orbit_360',0,true);
});
explode.addEventListener('click',()=>{
  if(!ready)return;assembled();overview(true);explode.setAttribute('aria-pressed','true');
  if(reduced.matches){animation('Exploded_Assembly',3.5);slider.value='100';document.querySelector('#explode-value').value='100%';}
  else animation('Exploded_Assembly',0,true);
});
slider.addEventListener('input',()=>{
  if(!ready)return;rotation=false;rotate.setAttribute('aria-pressed','false');explode.setAttribute('aria-pressed','true');overview(true);
  const degree=Number(slider.value)/100;
  animation('Exploded_Assembly',degree===0?0:1+2.5*degree);
  document.querySelector('#explode-value').value=`${slider.value}%`;
});
viewer.addEventListener('loop',()=>{if(viewer.animationName==='Exploded_Assembly'){slider.value='0';document.querySelector('#explode-value').value='0%';}});
// Update the slider while the stored assembly clip is playing, at a modest rate.
const timer=setInterval(()=>{
  if(!ready||viewer.paused||viewer.animationName!=='Exploded_Assembly')return;
  const t=viewer.currentTime;
  let fraction=t<1?0:t<=3.5?(t-1)/2.5:t<=5?1:t<=7.5?1-(t-5)/2.5:0;
  const value=Math.round(Math.max(0,Math.min(1,fraction))*100);
  slider.value=String(value);document.querySelector('#explode-value').value=`${value}%`;
},160);
addEventListener('pagehide',()=>clearInterval(timer),{once:true});
reduced.addEventListener('change',()=>{if(reduced.matches){viewer.pause();rotation=false;rotate.setAttribute('aria-pressed','false');}});
mobile.addEventListener('change',()=>{
  if(!ready)return;
  if(explode.getAttribute('aria-pressed')==='true'){overview(true);return;}
  const selected=document.querySelector('[data-view][aria-pressed="true"]').dataset.view;
  viewer.cameraOrbit=views[selected].orbit();
});
document.querySelector('#theme').addEventListener('click',()=>{
  const mode=document.documentElement.dataset.theme;
  const isDark=mode?mode==='dark':matchMedia('(prefers-color-scheme: dark)').matches;
  document.documentElement.dataset.theme=isDark?'light':'dark';
});
