const VOICE = {en:'en-IN', kn:'kn-IN', hi:'hi-IN', te:'te-IN', ta:'ta-IN'};
const chat = document.getElementById('chat'), input = document.getElementById('input'),
      langSel = document.getElementById('lang'), quickBox = document.getElementById('quick'),
      speakBtn = document.getElementById('speakBtn'), micBtn = document.getElementById('micBtn');
let speakOn = false;

function fmt(t){            // safe mini-markdown: **bold**, _italic_, *italic*, new lines
  const e = t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  return e.replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>')
          .replace(/(^|\s)[_*]([^_*\n]+)[_*](?=\s|$|[.,])/g,'$1<em>$2</em>').replace(/\n/g,'<br>');
}
function addMsg(text, who, o={}){
  const row = document.createElement('div'); row.className = 'row ' + who;
  const b = document.createElement('div'); b.className = 'bubble' + (o.emergency ? ' emergency' : '');
  if (who === 'bot') b.innerHTML = fmt(text); else b.textContent = text;
  row.appendChild(b);
  if (who === 'bot' && o.chat_id){
    const fb = document.createElement('div'); fb.className = 'fb';
    [['👍',1],['👎',-1]].forEach(([ic,r]) => {
      const x = document.createElement('button'); x.textContent = ic;
      x.onclick = () => { fetch('/feedback',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({chat_id:o.chat_id,rating:r})}); fb.querySelectorAll('button').forEach(k=>k.classList.remove('on')); x.classList.add('on'); };
      fb.appendChild(x);
    });
    row.appendChild(fb);
  }
  chat.appendChild(row); chat.scrollTop = chat.scrollHeight; return row;
}
function typing(){
  const r = document.createElement('div'); r.className = 'row bot';
  r.innerHTML = '<div class="bubble typing"><span></span><span></span><span></span></div>';
  chat.appendChild(r); chat.scrollTop = chat.scrollHeight; return r;
}
function speak(text){
  if (!speakOn || !window.speechSynthesis) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text.replace(/[*_•📞🚨🧠🗓️❌✅💙]/g,''));
  u.lang = VOICE[langSel.value]; speechSynthesis.speak(u);
}
async function send(text, raw=false, show=true){
  text = text.trim(); if (!text) return;
  if (show) addMsg(text, 'user'); input.value = ''; quickBox.innerHTML = '';
  const t = typing();
  try{
    const r = await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({message:text, lang:langSel.value, raw})});
    const d = await r.json(); t.remove();
    addMsg(d.reply, 'bot', d); speak(d.reply);
    (d.quick_replies||[]).forEach(q => { const c = document.createElement('button');
      c.className='chip'; c.textContent=q.label; c.onclick=()=>{ addMsg(q.label,'user'); send(q.value,true,false); }; quickBox.appendChild(c); });
  }catch(e){ t.remove(); addMsg('Sorry, something went wrong. Please try again.','bot'); }
}
document.getElementById('sendBtn').onclick = () => send(input.value);
input.addEventListener('keydown', e => { if (e.key === 'Enter') send(input.value); });
document.getElementById('clearBtn').onclick = () => { chat.innerHTML=''; quickBox.innerHTML=''; fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'start over',lang:'en',raw:true})}); greet(); };
speakBtn.onclick = () => { speakOn = !speakOn; speakBtn.textContent = speakOn ? '🔊' : '🔇'; if(!speakOn) speechSynthesis.cancel(); };

// Voice input (Web Speech API, works in Chrome/Edge)
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if (!SR) { micBtn.style.display = 'none'; } else {
  const rec = new SR(); rec.interimResults = false;
  rec.onresult = e => { input.value = e.results[0][0].transcript; send(input.value); };
  rec.onend = () => micBtn.classList.remove('rec');
  micBtn.onclick = () => { rec.lang = VOICE[langSel.value]; micBtn.classList.add('rec'); rec.start(); };
}

function greet(){ send('hello', true, false); }
fetch('/season').then(r=>r.json()).then(s=>{ const b=document.getElementById('season');
  b.hidden=false; b.innerHTML='🗓️ <b>'+s.season.charAt(0).toUpperCase()+s.season.slice(1)+' season alert:</b> watch out for '+s.diseases.join(', ')+'.'; });
greet();
