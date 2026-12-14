// Link to one still or cue up a chapter without autoplaying on the visitor's device.
(() => {
  const q = document.querySelector('#resolution');
  const issue = document.querySelector('#issue');
  const video = document.querySelector('#movie');
  const params = new URLSearchParams(location.search);
  const requested = Number(params.get('t'));
  const still = Number(params.get('photo'));
  const at = t => Math.min(59.95, Math.max(0, t || 0));
  let pending;
  function select(res, seconds, playing, controls) {
    if (pending) video.removeEventListener('loadedmetadata',pending);
    issue.hidden=true;video.dataset.switching="1";
    video.controls=controls;
    if(controls) start.hidden=true;
    pending=()=>{
      pending=undefined;
      video.currentTime=at(seconds);delete video.dataset.switching;
      if (controls) start.hidden=true;
    };
    video.addEventListener('loadedmetadata',pending,{once:true});
    video.src='media/film-'+res+'.mp4';
    video.load();
    if(playing) video.play().catch(()=>{video.controls=true});
  }
  q.addEventListener('change',()=>{
    const playNow=!video.paused;
    select(q.value,video.currentTime,playNow,playNow||video.controls);
  });
  function cue(){
    if (requested>0 && Number.isFinite(requested)){
      start.hidden=true;video.controls=true;
      video.currentTime=at(requested);
    }
  }
  if (video.readyState>=1)cue();
  else video.addEventListener('loadedmetadata',cue,{once:true});
  if(Number.isInteger(still) && still>0 && still<=photos.length){
    document.querySelectorAll('.gallery button')[still-1].click();
    viewer.addEventListener('close',()=>{
      const url=new URL(location.href);
      url.searchParams.delete('photo');history.replaceState(null,'',url);
    },{once:true});
  }
})();
