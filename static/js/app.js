const API='/api/v1';
let authToken=localStorage.getItem('token'),currentUser=JSON.parse(localStorage.getItem('user')||'null');

const api={
  h(){return{'Content-Type':'application/json',...(authToken?{Authorization:`Bearer ${authToken}`}:{})}},
  async get(u){try{const r=await fetch(API+u,{headers:this.h()});if(r.status===401){logout();return null}return r.json()}catch(e){return null}},
  async post(u,d){try{const r=await fetch(API+u,{method:'POST',headers:this.h(),body:JSON.stringify(d)});return r.json()}catch(e){return null}},
};

function setAuth(t,u){authToken=t;currentUser=u;localStorage.setItem('token',t);localStorage.setItem('user',JSON.stringify(u))}
function logout(){authToken=null;currentUser=null;localStorage.removeItem('token');localStorage.removeItem('user');navigate('login')}
function isLoggedIn(){return!!authToken&&!!currentUser}

let currentPage='';
function navigate(page){
  currentPage=page;
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  const el=document.getElementById('page-'+page);
  if(el){el.classList.add('active');window.scrollTo({top:0,behavior:'smooth'})}
  document.querySelectorAll('.nav-item').forEach(n=>n.classList.toggle('active',n.dataset.page===page));
  if(typeof window['load_'+page]==='function')window['load_'+page]();
  history.replaceState(null,'','#/'+page);
}

function toast(msg,type='info'){
  const t=document.createElement('div');t.className='toast '+type;t.textContent=msg;
  document.body.appendChild(t);setTimeout(()=>t.remove(),3000);
}

function fmt(a,c='INR'){
  const s={'INR':'₹','USD':'$','EUR':'€','GBP':'£','JPY':'¥'}[c]||c;
  return s+Number(a).toLocaleString('en-IN',{minimumFractionDigits:0,maximumFractionDigits:2});
}

// Init
document.addEventListener('DOMContentLoaded',()=>{
  createParticles();
  if(isLoggedIn())navigate('home');else navigate('login');
  document.querySelectorAll('[data-page]').forEach(el=>el.addEventListener('click',()=>navigate(el.dataset.page)));
  window.addEventListener('online',()=>{document.getElementById('offline-banner')?.classList.remove('show');toast('Back online! Syncing...','success')});
  window.addEventListener('offline',()=>{document.getElementById('offline-banner')?.classList.add('show');toast('You are offline','error')});
  if('serviceWorker' in navigator)navigator.serviceWorker.register('/static/sw.js').catch(()=>{});
});

function createParticles(){
  for(let i=0;i<20;i++){
    const p=document.createElement('div');p.className='particle';
    const size=Math.random()*4+2;
    Object.assign(p.style,{width:size+'px',height:size+'px',left:Math.random()*100+'%',top:Math.random()*100+'%',
      background:`rgba(${Math.random()>0.5?'0,245,255':'180,74,255'},${Math.random()*0.3+0.1})`,
      animation:`float ${Math.random()*8+4}s ease-in-out infinite`,animationDelay:-Math.random()*8+'s'});
    document.body.appendChild(p);
  }
}

function showUI(show){
  const h=document.getElementById('app-header'),n=document.getElementById('bottom-nav');
  if(show){h?.classList.remove('hidden');n?.classList.remove('hidden')}
  else{h?.classList.add('hidden');n?.classList.add('hidden')}
}

// ===== LOGIN =====
window.load_login=()=>showUI(false);
window.handleLogin=async()=>{
  const email=document.getElementById('login-email').value,pw=document.getElementById('login-password').value;
  if(!email||!pw){toast('Fill all fields','error');return}
  const r=await api.post('/auth/login',{email,password:pw});
  if(r?.access_token){setAuth(r.access_token,r.user);toast('Welcome back! 🚀','success');connectWebSocket();navigate('home')}
  else toast(r?.detail||'Login failed','error');
};
window.handleRegister=async()=>{
  const u=document.getElementById('reg-username').value,e=document.getElementById('reg-email').value,
    p=document.getElementById('reg-password').value,ref=document.getElementById('reg-referral').value;
  if(!u||!e||!p){toast('Fill all fields','error');return}
  const r=await api.post('/auth/register',{username:u,email:e,password:p,referral_code:ref||null});
  if(r?.access_token){setAuth(r.access_token,r.user);toast('Account created! 🎉','success');navigate('home')}
  else toast(r?.detail||'Registration failed','error');
};

// ===== HOME =====
window.load_home=async()=>{
  showUI(true);
  const bal=await api.get('/wallet/balance');
  if(bal){
    document.getElementById('home-balance').textContent=fmt(bal.balance);
    document.getElementById('home-coins').textContent=bal.coins+' coins';
  }
  if(currentUser){
    document.getElementById('home-greeting').textContent=`Hello, ${currentUser.username}! 👋`;
    document.getElementById('home-streak').textContent=(currentUser.login_streak||0)+' day streak';
  }
  const tx=await api.get('/payments/history?limit=5');
  if(tx?.transactions){
    const list=document.getElementById('home-tx-list');
    if(tx.transactions.length===0){list.innerHTML='<p style="text-align:center;color:var(--text2);padding:20px">No transactions yet</p>';return}
    list.innerHTML=tx.transactions.map(t=>`
      <div class="tx-item">
        <div class="tx-icon ${t.is_credit?'credit':'debit'}">${t.is_credit?'↓':'↑'}</div>
        <div class="tx-details"><div class="tx-name">${t.description||t.type}</div><div class="tx-date">${new Date(t.created_at).toLocaleDateString()}</div></div>
        <div class="tx-amount ${t.is_credit?'credit':'debit'}">${t.is_credit?'+':'−'}${fmt(t.amount)}</div>
      </div>`).join('');
  }
  const nc=await api.get('/notifications/unread-count');
  const badge=document.getElementById('notif-count');
  if(nc?.count>0){badge.textContent=nc.count;badge.style.display='flex'}else if(badge){badge.style.display='none'}
  api.post('/rewards/daily-login',{});
};

// ===== SEND =====
window.handleSend=async()=>{
  const to=document.getElementById('send-to').value,amt=parseFloat(document.getElementById('send-amount').value),
    desc=document.getElementById('send-desc').value;
  if(!to||!amt){toast('Fill receiver & amount','error');return}
  const r=await api.post('/payments/send',{receiver_username:to,amount:amt,description:desc,category:'transfer'});
  if(r?.status==='success'){toast(`Sent ${fmt(amt)} to ${to} ✅`,'success');navigate('home')}
  else if(r?.status==='flagged')toast('⚠️ Transaction flagged for review','error');
  else toast(r?.detail||'Failed','error');
};

// ===== RECEIVE =====
window.load_receive=async()=>{
  const r=await api.get('/qr/generate');
  if(r?.qr_image)document.getElementById('my-qr-img').src=r.qr_image;
};
window.generateAmountQR=async()=>{
  const amt=parseFloat(document.getElementById('receive-amount').value);
  if(!amt){toast('Enter amount','error');return}
  const r=await api.get('/qr/generate-amount?amount='+amt);
  if(r?.qr_image){document.getElementById('my-qr-img').src=r.qr_image;toast(`QR for ${fmt(amt)} generated`,'success')}
};

// ===== ADVANCED QR SCANNER MODULE =====
let scannerStream=null,scannerRunning=false,scanAnimFrame=null;
let facingMode='environment',flashOn=false,pendingScanData=null;
let selectedQRType='dynamic';

// Load jsQR fallback for browsers without BarcodeDetector
(function(){
  if(!('BarcodeDetector' in window)){
    const s=document.createElement('script');
    s.src='https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.min.js';
    document.head.appendChild(s);
  }
})();

window.load_qr=async()=>{
  switchScannerTab('scan');
  loadMyQR();
};

// ── Tab Switching ──
window.switchScannerTab=(tab)=>{
  document.querySelectorAll('.scanner-tab').forEach(t=>t.classList.toggle('active',t.dataset.tab===tab));
  document.querySelectorAll('.scanner-tab-content').forEach(c=>c.classList.remove('active'));
  const el=document.getElementById('tab-'+tab);
  if(el)el.classList.add('active');
  if(tab==='myqr')loadMyQR();
  if(tab==='scanhistory')loadScanHistory();
  if(tab!=='scan'&&scannerRunning)stopScanner();
};

// ── Camera Scanner ──
window.toggleScanner=()=>{
  if(scannerRunning)stopScanner(); else startScanner();
};

async function startScanner(){
  const video=document.getElementById('scanner-video');
  const viewport=document.getElementById('scanner-viewport');
  const btn=document.getElementById('scanner-toggle-btn');
  try{
    scannerStream=await navigator.mediaDevices.getUserMedia({
      video:{facingMode,width:{ideal:1280},height:{ideal:720}}
    });
    video.srcObject=scannerStream;
    await video.play();
    scannerRunning=true;
    viewport.classList.add('active');
    btn.textContent='⏹ Stop Scanner';
    btn.classList.remove('btn-primary');
    btn.classList.add('btn-danger');
    document.getElementById('scan-instruction').textContent='Scanning... position QR code inside the frame';
    scanLoop();
    toast('Scanner active — point at a QR code','info');
  }catch(e){
    console.error('Camera error:',e);
    toast('Camera access denied or not available','error');
    document.getElementById('scan-instruction').textContent='Camera not available — use manual input below';
  }
}

function stopScanner(){
  scannerRunning=false;
  if(scanAnimFrame)cancelAnimationFrame(scanAnimFrame);
  if(scannerStream){scannerStream.getTracks().forEach(t=>t.stop());scannerStream=null}
  const video=document.getElementById('scanner-video');
  const viewport=document.getElementById('scanner-viewport');
  const btn=document.getElementById('scanner-toggle-btn');
  video.srcObject=null;
  viewport.classList.remove('active');
  btn.textContent='📷 Start Scanner';
  btn.classList.remove('btn-danger');
  btn.classList.add('btn-primary');
  document.getElementById('scan-instruction').textContent='Position QR code inside the frame';
}

async function scanLoop(){
  if(!scannerRunning)return;
  const video=document.getElementById('scanner-video');
  const canvas=document.getElementById('scanner-canvas');
  if(video.readyState===video.HAVE_ENOUGH_DATA){
    canvas.width=video.videoWidth;
    canvas.height=video.videoHeight;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    ctx.drawImage(video,0,0,canvas.width,canvas.height);

    let result=null;
    // Try native BarcodeDetector first
    if('BarcodeDetector' in window){
      try{
        const detector=new BarcodeDetector({formats:['qr_code']});
        const codes=await detector.detect(canvas);
        if(codes.length>0)result=codes[0].rawValue;
      }catch(_){}
    }
    // Fallback to jsQR
    if(!result&&typeof jsQR==='function'){
      const imgData=ctx.getImageData(0,0,canvas.width,canvas.height);
      const code=jsQR(imgData.data,imgData.width,imgData.height,{inversionAttempts:'dontInvert'});
      if(code)result=code.data;
    }

    if(result){
      onQRDetected(result);
      return; // Stop scanning after detection
    }
  }
  scanAnimFrame=requestAnimationFrame(scanLoop);
}

function onQRDetected(data){
  stopScanner();
  // Visual flash feedback
  const viewport=document.getElementById('scanner-viewport');
  const flash=document.createElement('div');
  flash.className='scan-detected-flash';
  viewport.appendChild(flash);
  setTimeout(()=>flash.remove(),400);

  // Sound & vibration
  playSuccessBeep();
  triggerHaptic();

  toast('QR code detected! 📱','success');
  processScanResult(data);
}

// ── Manual QR Input ──
window.processManualQR=()=>{
  const data=document.getElementById('manual-qr-input').value.trim();
  if(!data){toast('Paste QR data first','error');return}
  playSuccessBeep();
  processScanResult(data);
};

// ── Process Scan Result → Show Confirmation ──
async function processScanResult(rawData){
  // Try to verify the QR through the API
  const verifyRes=await api.post('/qr/verify',null);
  // Use direct fetch for query param style
  let parsed=null;
  try{
    // Try base64 decode (our encrypted format)
    const decoded=atob(rawData.replace(/-/g,'+').replace(/_/g,'/'));
    const envelope=JSON.parse(decoded);
    parsed=envelope.payload||envelope;
  }catch(_){
    try{parsed=JSON.parse(rawData)}catch(__){
      toast('Could not parse QR code data','error');return;
    }
  }

  if(!parsed||!parsed.user_id){
    toast('Invalid QR code — no payment data found','error');return;
  }

  // If offline, validate locally
  if(!navigator.onLine){
    showOfflineConfirmation(parsed,rawData);
    return;
  }

  // Show payment confirmation overlay
  pendingScanData={parsed,rawData,amount:parsed.amount||null};
  const overlay=document.getElementById('qr-confirm-overlay');
  document.getElementById('qr-confirm-avatar').textContent=parsed.avatar||'👤';
  document.getElementById('qr-confirm-name').textContent=parsed.username||`User #${parsed.user_id}`;
  document.getElementById('qr-confirm-type').textContent=
    parsed.type==='merchant'?`🏪 ${parsed.business_name||'Merchant Payment'}`:
    parsed.type==='offline'?'📡 Offline QR Payment':'💸 QR Payment';

  if(parsed.amount){
    document.getElementById('qr-confirm-amount').textContent=fmt(parsed.amount);
  }else{
    // Need amount input
    document.getElementById('qr-confirm-amount').innerHTML=
      '<input class="input-field" id="scan-pay-amount" type="number" placeholder="Enter amount" style="text-align:center;font-size:1.5rem;max-width:200px;margin:0 auto">';
  }
  overlay.classList.add('show');
}

function showOfflineConfirmation(parsed,rawData){
  pendingScanData={parsed,rawData,amount:parsed.amount,isOffline:true};
  const overlay=document.getElementById('qr-confirm-overlay');
  document.getElementById('qr-confirm-avatar').textContent='📡';
  document.getElementById('qr-confirm-name').textContent=parsed.username||'Offline Payment';
  document.getElementById('qr-confirm-type').textContent='📡 Offline Mode — Will sync when online';
  if(parsed.amount){
    document.getElementById('qr-confirm-amount').textContent=fmt(parsed.amount);
  }
  overlay.classList.add('show');
}

window.cancelScanPayment=()=>{
  document.getElementById('qr-confirm-overlay').classList.remove('show');
  pendingScanData=null;
};

window.confirmScanPayment=async()=>{
  if(!pendingScanData)return;
  const btn=document.getElementById('qr-pay-btn');
  btn.textContent='Processing...';btn.disabled=true;

  let amount=pendingScanData.amount;
  const amtInput=document.getElementById('scan-pay-amount');
  if(!amount&&amtInput)amount=parseFloat(amtInput.value);
  if(!amount||amount<=0){toast('Enter a valid amount','error');btn.textContent='✓ Pay Now';btn.disabled=false;return}

  // Close confirmation
  document.getElementById('qr-confirm-overlay').classList.remove('show');

  if(pendingScanData.isOffline||!navigator.onLine){
    // Queue for offline sync
    queueOfflinePayment(pendingScanData.rawData,amount);
    showPaymentResult(true,amount,'Offline Queued','OFFLINE-'+Date.now(),pendingScanData.parsed.username);
    btn.textContent='✓ Pay Now';btn.disabled=false;
    pendingScanData=null;
    return;
  }

  // Call scan-pay API
  const res=await api.post('/qr/scan-pay',{
    qr_data:pendingScanData.rawData,
    amount:amount,
    is_offline:false,
  });

  btn.textContent='✓ Pay Now';btn.disabled=false;

  if(res?.status==='success'){
    showPaymentResult(true,res.amount,res.receiver,res.reference_id);
  }else if(res?.status==='fraud_blocked'){
    showPaymentResult(false,amount,'Fraud Detected','BLOCKED','⚠️ AI flagged this transaction');
  }else{
    showPaymentResult(false,amount,'Failed',null,res?.detail||'Payment failed');
  }
  pendingScanData=null;
};

// ── Payment Result Screen ──
function showPaymentResult(success,amount,receiver,refId,extra){
  const overlay=document.getElementById('qr-result-overlay');
  const icon=document.getElementById('qr-result-icon');
  const title=document.getElementById('qr-result-title');
  const amtEl=document.getElementById('qr-result-amount');
  const details=document.getElementById('qr-result-details');
  const ref=document.getElementById('qr-result-ref');

  if(success){
    icon.textContent='✓';icon.className='qr-result-icon';
    title.textContent='Payment Successful! 🎉';
    amtEl.style.background='linear-gradient(135deg, var(--green), var(--cyan))';
    playSuccessBeep();triggerHaptic([100,50,100]);
    spawnConfetti();
  }else{
    icon.textContent='✕';icon.className='qr-result-icon error';
    title.textContent='Payment Failed';
    amtEl.style.background='linear-gradient(135deg, var(--red), var(--pink))';
  }
  // Reapply background-clip for gradient text
  amtEl.style.webkitBackgroundClip='text';
  amtEl.style.webkitTextFillColor='transparent';
  amtEl.style.backgroundClip='text';

  amtEl.textContent=fmt(amount);
  details.textContent=extra?`${receiver} — ${extra}`:`Paid to ${receiver}`;
  ref.textContent=refId?`Ref: ${refId}`:'';
  overlay.classList.add('show');
}

window.closePaymentResult=()=>{
  document.getElementById('qr-result-overlay').classList.remove('show');
  document.getElementById('confetti-container').innerHTML='';
  navigate('home');
};

// ── Confetti ──
function spawnConfetti(){
  const container=document.getElementById('confetti-container');
  container.innerHTML='';
  const colors=['#00f5ff','#b44aff','#ff2d95','#00ff88','#ffd700','#ff8c00'];
  for(let i=0;i<50;i++){
    const piece=document.createElement('div');
    piece.className='confetti-piece';
    piece.style.left=Math.random()*100+'%';
    piece.style.background=colors[Math.floor(Math.random()*colors.length)];
    piece.style.animationDelay=Math.random()*2+'s';
    piece.style.animationDuration=(2+Math.random()*2)+'s';
    piece.style.width=(6+Math.random()*8)+'px';
    piece.style.height=(6+Math.random()*8)+'px';
    piece.style.borderRadius=Math.random()>0.5?'50%':'2px';
    container.appendChild(piece);
  }
}

// ── Sound & Vibration ──
function playSuccessBeep(){
  try{
    const ctx=new(window.AudioContext||window.webkitAudioContext)();
    const osc=ctx.createOscillator();const gain=ctx.createGain();
    osc.connect(gain);gain.connect(ctx.destination);
    osc.frequency.setValueAtTime(880,ctx.currentTime);
    osc.frequency.setValueAtTime(1100,ctx.currentTime+0.1);
    gain.gain.setValueAtTime(0.3,ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01,ctx.currentTime+0.3);
    osc.start();osc.stop(ctx.currentTime+0.3);
  }catch(_){}
}
function triggerHaptic(pattern){
  try{if(navigator.vibrate)navigator.vibrate(pattern||[80])}catch(_){}
}

// ── Camera Controls ──
window.toggleFlashlight=async()=>{
  if(!scannerStream)return;
  const track=scannerStream.getVideoTracks()[0];
  if(!track)return;
  try{
    flashOn=!flashOn;
    await track.applyConstraints({advanced:[{torch:flashOn}]});
    document.getElementById('flash-btn').classList.toggle('active-ctrl',flashOn);
    toast(flashOn?'Flashlight ON 🔦':'Flashlight OFF','info');
  }catch(_){toast('Flashlight not supported','error')}
};

window.switchCamera=()=>{
  facingMode=facingMode==='environment'?'user':'environment';
  if(scannerRunning){stopScanner();setTimeout(startScanner,300)}
};

// ── My QR Tab ──
async function loadMyQR(){
  const r=await api.get('/qr/generate');
  if(r?.qr_image){
    document.getElementById('myqr-image').src=r.qr_image;
    if(currentUser)document.getElementById('myqr-username').textContent=currentUser.username;
  }
}
window.generateMyAmountQR=async()=>{
  const amt=parseFloat(document.getElementById('myqr-amount').value);
  if(!amt){toast('Enter amount','error');return}
  const r=await api.get('/qr/generate-amount?amount='+amt);
  if(r?.qr_image){
    document.getElementById('myqr-image').src=r.qr_image;
    toast(`QR for ${fmt(amt)} generated ✅`,'success');
  }
};

// ── Generate Tab ──
window.selectQRType=(type)=>{
  selectedQRType=type;
  document.querySelectorAll('.qr-type-btn').forEach(b=>b.classList.toggle('active',b.dataset.type===type));
  const labels={dynamic:'⚡ Dynamic QR',merchant:'🏪 Merchant QR',offline:'📡 Offline QR'};
  document.getElementById('gen-qr-btn').textContent=labels[type]||'Generate QR';
};

window.generateAdvancedQR=async()=>{
  const amt=parseFloat(document.getElementById('gen-amount').value);
  const desc=document.getElementById('gen-desc').value;
  if(!amt){toast('Enter amount','error');return}

  let endpoint,label,expiry;
  if(selectedQRType==='merchant'){
    endpoint='/qr/generate-merchant';label='🏪 Merchant QR';expiry='Valid until regenerated';
  }else if(selectedQRType==='offline'){
    endpoint='/qr/generate-offline-qr';label='📡 Offline QR';expiry='Expires in 24 hours';
  }else{
    endpoint='/qr/generate-dynamic';label='⚡ Dynamic QR';expiry='Expires in 15 minutes';
  }

  const r=await api.post(endpoint,{amount:amt,description:desc});
  if(r?.qr_image){
    document.getElementById('gen-qr-result').style.display='block';
    document.getElementById('gen-qr-image').src=r.qr_image;
    document.getElementById('gen-qr-label').textContent=label;
    document.getElementById('gen-qr-amount').textContent=fmt(amt);
    document.getElementById('gen-qr-expiry').textContent=expiry;
    toast('QR generated! ✅','success');
    if(r.new_balance!=null){
      toast(`Balance: ${fmt(r.new_balance)}`,'info');
    }
  }else{
    toast(r?.detail||'Failed to generate QR','error');
  }
};

// ── Scan History Tab ──
async function loadScanHistory(){
  const r=await api.get('/qr/scan-history?limit=30');
  const el=document.getElementById('scan-history-list');if(!el)return;
  if(!r?.scans?.length){
    el.innerHTML='<p style="text-align:center;color:var(--text2);padding:24px">No scan history yet. Start scanning QR codes!</p>';
    return;
  }
  const typeIcons={pay:'📱',merchant:'🏪',offline:'📡',multi:'👥',receive:'📥'};
  el.innerHTML=r.scans.map(s=>`
    <div class="tx-item">
      <div class="scan-type-icon ${s.scan_type}">${typeIcons[s.scan_type]||'📱'}</div>
      <div class="tx-details">
        <div class="tx-name">${s.scan_type.toUpperCase()} — ${fmt(s.amount)}</div>
        <div class="tx-date">${new Date(s.created_at).toLocaleString()} · <span class="scan-status ${s.status}">${s.status}</span></div>
      </div>
      <div class="tx-amount ${s.status==='success'?'debit':''}">
        ${s.status==='success'?'−':''}${fmt(s.amount)}
      </div>
    </div>`).join('');
}

// ── Offline Queue & Sync ──
function queueOfflinePayment(qrData,amount){
  const queue=JSON.parse(localStorage.getItem('offlinePaymentQueue')||'[]');
  queue.push({qr_data:qrData,amount,timestamp:Date.now()});
  localStorage.setItem('offlinePaymentQueue',JSON.stringify(queue));
  toast('Payment queued — will sync when online 📡','info');
}

async function syncOfflinePayments(){
  const queue=JSON.parse(localStorage.getItem('offlinePaymentQueue')||'[]');
  if(queue.length===0)return;
  toast(`Syncing ${queue.length} offline payment(s)...`,'info');
  const remaining=[];
  for(const pmt of queue){
    const r=await api.post('/qr/scan-pay',{qr_data:pmt.qr_data,amount:pmt.amount,is_offline:true});
    if(!r||r.status==='failed')remaining.push(pmt);
  }
  localStorage.setItem('offlinePaymentQueue',JSON.stringify(remaining));
  if(remaining.length===0)toast('All offline payments synced! ✅','success');
  else toast(`${remaining.length} payment(s) failed to sync`,'error');
}

// Auto-sync when coming back online
window.addEventListener('online',()=>{setTimeout(syncOfflinePayments,2000)});


// ===== WALLET =====
window.load_wallet=async()=>{
  const bal=await api.get('/wallet/balance');
  if(bal)document.getElementById('wallet-balance').textContent=fmt(bal.balance);
  const cards=await api.get('/wallet/cards');
  const cl=document.getElementById('wallet-cards');
  if(cards?.length>0)cl.innerHTML=cards.map(c=>`<div class="tx-item"><div class="tx-icon credit">💳</div><div class="tx-details"><div class="tx-name">${c.type.toUpperCase()}</div><div class="tx-date">****${c.last_four} · Exp ${c.expiry}</div></div></div>`).join('');
  else cl.innerHTML='<p style="color:var(--text2);text-align:center;padding:16px">No cards linked yet</p>';
};
window.handleAddMoney=async()=>{
  const amt=parseFloat(document.getElementById('add-amount').value);
  if(!amt||amt<=0){toast('Enter valid amount','error');return}
  const r=await api.post('/wallet/add-money',{amount:amt,source:'bank'});
  if(r?.new_balance!=null){toast(`Added ${fmt(amt)} ✅`,'success');document.getElementById('wallet-balance').textContent=fmt(r.new_balance);document.getElementById('add-amount').value=''}
  else toast(r?.detail||'Failed','error');
};
window.linkNewCard=async()=>{
  const types=['visa','mastercard','rupay'],type=types[Math.floor(Math.random()*3)];
  const last4=String(Math.floor(Math.random()*9000)+1000);
  const r=await api.post('/wallet/link-card',{card_type:type,last_four:last4,expiry:'12/28'});
  if(r?.card_id){toast(`${type.toUpperCase()} card linked ✅`,'success');load_wallet()}
  else toast('Failed to link','error');
};

// ===== BILLS =====
window.load_bills=async()=>{
  const r=await api.get('/bills/providers');
  if(r){
    document.getElementById('bill-providers').innerHTML=r.bills.map(b=>`<div class="provider-btn" onclick="document.getElementById('bill-provider-name').value='${b.name}'"><div class="p-icon">${b.icon}</div><div class="p-name">${b.name}</div></div>`).join('');
    document.getElementById('recharge-providers').innerHTML=r.recharge.map(p=>`<div class="provider-btn" onclick="document.getElementById('recharge-provider-name').value='${p.name}'"><div class="p-icon">${p.icon}</div><div class="p-name">${p.name}</div></div>`).join('');
  }
};
window.handlePayBill=async()=>{
  const p=document.getElementById('bill-provider-name').value,a=document.getElementById('bill-account').value,
    amt=parseFloat(document.getElementById('bill-amount').value);
  if(!p||!a||!amt){toast('Fill all fields','error');return}
  const r=await api.post('/bills/pay',{provider:p,account_number:a,amount:amt});
  if(r?.status==='success'){toast(`Bill paid! ${fmt(amt)} ✅`,'success');navigate('home')}else toast(r?.detail||'Failed','error');
};
window.handleRecharge=async()=>{
  const p=document.getElementById('recharge-provider-name').value,ph=document.getElementById('recharge-phone').value,
    plan=parseFloat(document.getElementById('recharge-plan').value);
  if(!p||!ph||!plan){toast('Fill all fields','error');return}
  const r=await api.post('/bills/recharge',{provider:p,phone:ph,plan});
  if(r?.status==='success'){toast(`Recharged! ${fmt(plan)} ✅`,'success');navigate('home')}else toast(r?.detail||'Failed','error');
};

// ===== REWARDS =====
window.load_rewards=async()=>{
  const c=await api.get('/rewards/coins');
  if(c){document.getElementById('reward-coins').textContent=c.coins;document.getElementById('reward-streak').textContent=c.login_streak+' days';buildStreak(c.login_streak)}
  if(currentUser)document.getElementById('my-referral-code').textContent=currentUser.referral_code||'---';
  drawSpinWheel();loadLeaderboard();loadAchievements();
};

function buildStreak(streak){
  const days=['M','T','W','T','F','S','S'];
  const bar=document.getElementById('streak-bar');if(!bar)return;
  bar.innerHTML=days.map((d,i)=>`<div class="streak-day ${i<(streak%7)?'done':''}">${d}</div>`).join('');
}

function drawSpinWheel(){
  const canvas=document.getElementById('spin-canvas');if(!canvas)return;
  const ctx=canvas.getContext('2d');ctx.clearRect(0,0,canvas.width,canvas.height);
  const prizes=['₹100','₹50','₹25','₹10','50🪙','20🪙','10🪙','🍀'];
  const colors=['#00f5ff','#b44aff','#ff2d95','#00ff88','#ff8c00','#00f5ff','#b44aff','#ff2d95'];
  const n=prizes.length,arc=2*Math.PI/n,cx=canvas.width/2,cy=canvas.height/2,r=cx-10;
  for(let i=0;i<n;i++){
    ctx.beginPath();ctx.moveTo(cx,cy);ctx.arc(cx,cy,r,i*arc,(i+1)*arc);ctx.fillStyle=colors[i]+'33';ctx.fill();
    ctx.strokeStyle=colors[i]+'66';ctx.lineWidth=1.5;ctx.stroke();
    ctx.save();ctx.translate(cx,cy);ctx.rotate(i*arc+arc/2);ctx.fillStyle='#fff';ctx.font='bold 13px Space Grotesk';ctx.fillText(prizes[i],r*0.45,-4);ctx.restore();
  }
}

window.spinWheel=async()=>{
  const r=await api.post('/rewards/spin',{});
  if(r?.prize){
    const canvas=document.getElementById('spin-canvas');
    canvas.style.transition='transform 3s cubic-bezier(0.17,0.67,0.12,0.99)';
    canvas.style.transform=`rotate(${1440+Math.random()*360}deg)`;
    setTimeout(()=>{toast(`🎉 ${r.prize}`,'success');canvas.style.transition='none';canvas.style.transform='';
      document.getElementById('reward-coins').textContent=r.new_coins;setTimeout(drawSpinWheel,100)},3200);
  }
};

window.scratchCard=async()=>{
  const el=document.getElementById('scratch-prize');
  el.style.background='linear-gradient(135deg,rgba(0,245,255,0.2),rgba(180,74,255,0.2))';
  el.textContent='✨ Scratching...';
  const r=await api.post('/rewards/scratch',{});
  if(r?.prize){
    setTimeout(()=>{el.textContent='🎊 '+r.prize;toast(`🎊 ${r.prize}`,'success');
      document.getElementById('reward-coins').textContent=r.new_coins;
      setTimeout(()=>{el.textContent='🎊 Tap to Scratch!';el.style.background=''},3000)},800);
  }
};

window.claimDailyLogin=async()=>{
  const r=await api.post('/rewards/daily-login',{});
  if(r?.already_claimed)toast('Already claimed today!','info');
  else if(r)toast(`🔥 Day ${r.streak}! +${r.coins_earned} coins`,'success');
};

// Mini Games
window.playTreasureHunt=()=>{
  const prizes=[10,20,50,5,0,25,15,0];
  const won=prizes[Math.floor(Math.random()*prizes.length)];
  if(won>0){toast(`🏴‍☠️ Found ₹${won} cashback!`,'success');api.post('/wallet/add-money',{amount:won,source:'game'})}
  else toast('🏴‍☠️ No treasure this time!','info');
};
window.playLuckyDraw=()=>{
  const nums=Array.from({length:3},()=>Math.floor(Math.random()*10));
  const isWin=nums[0]===nums[1]&&nums[1]===nums[2];
  toast(`🎰 ${nums.join(' - ')} ${isWin?'JACKPOT! 🎉':'Try again!'}`,(isWin?'success':'info'));
  if(isWin)api.post('/wallet/add-money',{amount:100,source:'lucky_draw'});
};
window.playCoinFlip=()=>{
  const result=Math.random()>0.5;
  toast(result?'🪙 Heads! +10 coins':'🪙 Tails! Better luck next time',(result?'success':'info'));
};
window.playQuiz=()=>{
  const questions=['What is 7×8?','What is the capital of Japan?','What year was Bitcoin created?'];
  toast(`🧠 ${questions[Math.floor(Math.random()*questions.length)]} — Coming soon!`,'info');
};

window.redeemGift=async()=>{
  const code=document.getElementById('gift-code').value;
  if(!code){toast('Enter a code','error');return}
  const r=await api.post('/rewards/redeem-gift-card',{code});
  if(r?.status==='success'||r?.amount){toast(r.message||`Redeemed! +₹${r.amount}`,'success');document.getElementById('gift-code').value=''}
  else toast(r?.message||'Invalid code','error');
};

async function loadLeaderboard(){
  const lb=await api.get('/rewards/leaderboard');
  const el=document.getElementById('leaderboard-list');if(!el||!lb)return;
  el.innerHTML=lb.map((e,i)=>`<div class="lb-item"><div class="lb-rank ${i===0?'gold':i===1?'silver':i===2?'bronze':''}">#${e.rank}</div><div class="lb-info"><div class="lb-name">${e.username}</div></div><div class="lb-score neon-cyan">${e.score}</div></div>`).join('');
}
async function loadAchievements(){
  const a=await api.get('/rewards/achievements');
  const el=document.getElementById('achievements-grid');if(!el||!a)return;
  el.innerHTML=a.map(x=>`<div class="badge-item ${x.unlocked?'unlocked':'locked'}"><div class="badge-icon">${x.icon}</div><div class="badge-name">${x.name}</div></div>`).join('');
}

// ===== ANALYTICS =====
window.load_analytics=async()=>{
  const s=await api.get('/analytics/spending');
  if(s){
    document.getElementById('analytics-total').textContent=fmt(s.total_spent);
    document.getElementById('analytics-categories').innerHTML=s.categories.map(c=>`<div class="tx-item"><div class="tx-details"><div class="tx-name">${c.name}</div><div class="tx-date">${c.percent}%</div></div><div class="tx-amount debit">${fmt(c.amount)}</div></div>`).join('');
  }
  const m=await api.get('/analytics/monthly');
  if(m?.months){
    const max=Math.max(...m.months.map(x=>Math.max(x.sent,x.received)),1);
    document.getElementById('monthly-chart').innerHTML=m.months.map(x=>`<div class="bar-wrapper"><div class="bar" style="height:${(x.sent/max)*130}px"></div><div class="bar-label">${x.month.split(' ')[0]}</div></div>`).join('');
  }
  const ins=await api.get('/analytics/insights');
  if(ins)document.getElementById('insights-list').innerHTML=ins.insights.map(i=>`<div class="tx-item"><div class="tx-icon credit">${i.icon}</div><div class="tx-details"><div class="tx-name">${i.text}</div></div></div>`).join('');
};

// ===== HISTORY =====
window.load_history=async()=>{
  const tx=await api.get('/payments/history?limit=50');
  if(tx?.transactions)document.getElementById('history-list').innerHTML=tx.transactions.map(t=>`<div class="tx-item"><div class="tx-icon ${t.is_credit?'credit':'debit'}">${t.is_credit?'↓':'↑'}</div><div class="tx-details"><div class="tx-name">${t.description||t.type}</div><div class="tx-date">${new Date(t.created_at).toLocaleDateString()} · <span class="status ${t.status}">${t.status}</span></div></div><div class="tx-amount ${t.is_credit?'credit':'debit'}">${t.is_credit?'+':'−'}${fmt(t.amount)}</div></div>`).join('');
};

// ===== OFFLINE =====
window.load_offline=async()=>{
  const tokens=await api.get('/offline/pending');
  const el=document.getElementById('pending-tokens');if(!el)return;
  if(tokens?.length>0)el.innerHTML=tokens.map(t=>`<div class="tx-item"><div class="tx-icon credit">🔐</div><div class="tx-details"><div class="tx-name">${fmt(t.amount)}</div><div class="tx-date">Expires: ${new Date(t.expires_at).toLocaleString()}</div></div></div>`).join('');
  else el.innerHTML='<p style="text-align:center;color:var(--text2);padding:16px">No pending tokens</p>';
};
window.createOfflineToken=async()=>{
  const amt=parseFloat(document.getElementById('offline-amount').value);
  if(!amt){toast('Enter amount','error');return}
  const r=await api.post('/offline/create-token',{amount:amt});
  if(r?.token_data){
    document.getElementById('offline-result').innerHTML=`<div class="glass" style="margin-top:16px;word-break:break-all"><div class="success-check">✓</div><p class="neon-green" style="text-align:center;margin-bottom:8px">Token Created!</p><p style="font-size:.72rem;color:var(--text2)">${r.token_data}</p><p style="font-size:.68rem;margin-top:8px;color:var(--text2)">Signature: ${r.signature.substring(0,24)}...</p></div>`;
    toast(`Offline token: ${fmt(amt)}`,'success');load_offline();
  }else toast(r?.detail||'Failed','error');
};

// ===== NOTIFICATIONS =====
window.load_notifications=async()=>{
  const n=await api.get('/notifications/');
  const el=document.getElementById('notif-list');if(!el||!n)return;
  el.innerHTML=n.map(x=>`<div class="tx-item" style="${x.read?'opacity:.5':''}"><div class="tx-icon credit">${x.type==='payment'?'💸':x.type==='reward'?'🎁':'🔔'}</div><div class="tx-details"><div class="tx-name">${x.title}</div><div class="tx-date">${x.message}</div></div></div>`).join('');
  if(n.length===0)el.innerHTML='<p style="text-align:center;color:var(--text2);padding:20px">No notifications</p>';
};
window.markAllRead=async()=>{
  await api.post('/notifications/read-all',{});toast('All marked as read','success');load_notifications();
};

// ===== MERCHANT =====
window.load_merchant=async()=>{
  const d=await api.get('/merchant/dashboard');
  if(d){document.getElementById('merchant-name').textContent=d.business_name;document.getElementById('merchant-sales').textContent=fmt(d.total_sales);document.getElementById('merchant-txns').textContent=d.total_transactions}
  const a=await api.get('/merchant/analytics');
  if(a?.daily_sales){
    const max=Math.max(...a.daily_sales.map(x=>x.amount),1);
    document.getElementById('merchant-chart').innerHTML=a.daily_sales.map(x=>`<div class="bar-wrapper"><div class="bar" style="height:${(x.amount/max)*120}px"></div><div class="bar-label">${x.day}</div></div>`).join('');
  }
  const inv=await api.get('/merchant/invoices');
  const il=document.getElementById('invoice-list');
  if(inv?.length>0)il.innerHTML=inv.map(i=>`<div class="tx-item"><div class="tx-icon credit">📄</div><div class="tx-details"><div class="tx-name">${i.customer} — ${fmt(i.amount)}</div><div class="tx-date"><span class="status ${i.status}">${i.status}</span></div></div></div>`).join('');
  else if(il)il.innerHTML='<p style="color:var(--text2);text-align:center;padding:16px">No invoices yet</p>';
};
window.createInvoice=async()=>{
  const c=document.getElementById('inv-customer').value,a=parseFloat(document.getElementById('inv-amount').value),
    items=document.getElementById('inv-items').value;
  if(!c||!a){toast('Fill customer & amount','error');return}
  const r=await api.post('/merchant/invoice',{customer_name:c,amount:a,items:items||'General'});
  if(r?.invoice_id){toast('Invoice created! ✅','success');load_merchant()}else toast(r?.detail||'Failed','error');
};

// ===== ADMIN =====
window.load_admin=async()=>{
  const s=await api.get('/admin/stats');
  if(s){document.getElementById('admin-users').textContent=s.total_users;document.getElementById('admin-txns').textContent=s.total_transactions;document.getElementById('admin-volume').textContent=fmt(s.total_volume);document.getElementById('admin-fraud').textContent=s.flagged_transactions}
  const users=await api.get('/admin/users');
  const ul=document.getElementById('admin-user-list');
  if(users?.length>0)ul.innerHTML=users.map(u=>`<div class="tx-item"><div class="tx-icon ${u.active?'credit':'debit'}">${u.role==='admin'?'👑':u.role==='merchant'?'🏪':'👤'}</div><div class="tx-details"><div class="tx-name">${u.username} <span class="status ${u.active?'success':'failed'}">${u.active?'active':'frozen'}</span></div><div class="tx-date">${u.email} · ${fmt(u.balance)}</div></div></div>`).join('');
  const fraud=await api.get('/admin/fraud-alerts');
  const fl=document.getElementById('admin-fraud-list');
  if(fraud?.length>0)fl.innerHTML=fraud.map(f=>`<div class="tx-item"><div class="tx-icon debit">⚠️</div><div class="tx-details"><div class="tx-name">User #${f.sender} — ${fmt(f.amount)}</div><div class="tx-date">Risk: ${f.risk}% · <span class="status flagged">${f.status}</span></div></div></div>`).join('');
  else if(fl)fl.innerHTML='<p style="color:var(--text2);text-align:center;padding:16px">No fraud alerts 🎉</p>';
};

// ===== SUPPORT =====
window.load_support=async()=>{
  const msgs=await api.get('/support/messages');
  const el=document.getElementById('chat-messages');if(!el)return;
  if(msgs?.length>0)el.innerHTML=msgs.map(m=>`<div class="chat-msg ${m.sender}">${m.message}</div>`).join('');
  el.scrollTop=el.scrollHeight;
};
window.sendChat=async()=>{
  const input=document.getElementById('chat-input'),msg=input.value.trim();if(!msg)return;
  input.value='';
  const el=document.getElementById('chat-messages');
  el.innerHTML+=`<div class="chat-msg user">${msg}</div>`;
  const r=await api.post('/support/message',{message:msg});
  if(r?.bot_reply)el.innerHTML+=`<div class="chat-msg bot">${r.bot_reply}</div>`;
  el.scrollTop=el.scrollHeight;
};

// ===== SETTINGS =====
window.load_settings=()=>{
  if(currentUser){
    document.getElementById('settings-avatar').textContent=currentUser.avatar||'👤';
    document.getElementById('settings-username').textContent=currentUser.username;
    document.getElementById('settings-email').textContent=currentUser.email;
  }
};
window.handleLogout=()=>{logout();toast('Logged out','info')};

// ===== BUDGET =====
window.load_budget=async()=>{
  const s=await api.get('/budget/status');
  const rings=document.getElementById('budget-rings');
  const bars=document.getElementById('budget-bars');
  if(s?.budgets?.length>0){
    const colors={food:'#ff8c00',transport:'#00f5ff',shopping:'#b44aff',bills:'#ff2d95',entertainment:'#00ff88',total:'#ffd700'};
    rings.innerHTML=s.budgets.map(b=>{
      const r=50,c=2*Math.PI*r,off=c-(b.percent/100)*c;
      const col=colors[b.category]||'#00f5ff';
      return `<div class="budget-ring"><svg viewBox="0 0 120 120"><circle class="bg" cx="60" cy="60" r="${r}"/><circle class="progress" cx="60" cy="60" r="${r}" stroke="${col}" stroke-dasharray="${c}" stroke-dashoffset="${off}"/></svg><div class="ring-label"><div class="ring-pct" style="color:${col}">${b.percent}%</div><div class="ring-cat">${b.category}</div></div></div>`;
    }).join('');
    bars.innerHTML=s.budgets.map(b=>{
      const col=b.over_budget?'var(--red)':b.percent>=80?'var(--orange)':'var(--green)';
      return `<div class="budget-item"><div style="width:70px;font-size:.78rem">${b.category}</div><div class="budget-bar-track"><div class="budget-bar-fill" style="width:${Math.min(b.percent,100)}%;background:${col}"></div></div><div style="font-size:.72rem;color:var(--text2);width:90px;text-align:right">${fmt(b.spent)}/${fmt(b.limit)}</div></div>`;
    }).join('');
  } else { rings.innerHTML='<p style="color:var(--text2)">No budgets set yet</p>'; bars.innerHTML=''; }
  const goals=await api.get('/budget/goals');
  const gl=document.getElementById('goals-list');
  if(goals?.length>0){
    gl.innerHTML=goals.map(g=>`<div class="goal-card"><div style="display:flex;justify-content:space-between;align-items:center"><div><span style="font-size:1.3rem;margin-right:6px">${g.icon}</span><strong>${g.name}</strong></div><div style="font-size:.78rem;color:var(--text2)">${g.percent}%</div></div><div class="goal-progress"><div class="goal-fill" style="width:${g.percent}%"></div></div><div style="display:flex;justify-content:space-between;margin-top:8px;font-size:.72rem;color:var(--text2)"><span>${fmt(g.current)}</span><span>${fmt(g.target)}</span></div><button class="btn btn-secondary" onclick="addToGoal(${g.id})" style="margin-top:8px;padding:6px 14px;font-size:.72rem">+ Add ₹500</button></div>`).join('');
  } else { gl.innerHTML='<p style="color:var(--text2);text-align:center;padding:16px">No goals yet</p>'; }
};
window.setBudget=async()=>{
  const cat=document.getElementById('budget-cat').value,lim=parseFloat(document.getElementById('budget-limit').value);
  if(!lim){toast('Enter limit','error');return}
  const r=await api.post('/budget/set',{category:cat,limit_amount:lim,period:'monthly'});
  if(r?.message){toast(r.message,'success');load_budget()}else toast(r?.detail||'Failed','error');
};
window.createGoal=async()=>{
  const n=document.getElementById('goal-name').value,t=parseFloat(document.getElementById('goal-target').value);
  if(!n||!t){toast('Fill name & target','error');return}
  const r=await api.post('/budget/goal',{goal_name:n,target_amount:t});
  if(r?.goal_id){toast('Goal created! 🎯','success');document.getElementById('goal-name').value='';document.getElementById('goal-target').value='';load_budget()}
  else toast(r?.detail||'Failed','error');
};
window.addToGoal=async(id)=>{
  const r=await api.post('/budget/goal/add',{goal_id:id,amount:500});
  if(r?.message){toast(r.message,'success');load_budget()}else toast(r?.detail||'Failed','error');
};

// ===== VOICE PAYMENT =====
let voiceRecognition=null,isListening=false;
window.toggleVoice=()=>{
  if(!('webkitSpeechRecognition' in window)&&!('SpeechRecognition' in window)){toast('Speech not supported in this browser','error');return}
  const btn=document.getElementById('voice-btn'),wave=document.getElementById('voice-wave'),txt=document.getElementById('voice-text');
  if(isListening){voiceRecognition?.stop();return}
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  voiceRecognition=new SR();voiceRecognition.lang='en-IN';voiceRecognition.continuous=false;
  voiceRecognition.onstart=()=>{isListening=true;btn.classList.add('listening');wave.style.display='flex';txt.textContent='Listening...'};
  voiceRecognition.onresult=(e)=>{
    const t=e.results[0][0].transcript.toLowerCase();txt.textContent=`"${t}"`;
    parseVoiceCommand(t);
  };
  voiceRecognition.onend=()=>{isListening=false;btn.classList.remove('listening');wave.style.display='none'};
  voiceRecognition.onerror=(e)=>{txt.textContent='Error: '+e.error;isListening=false;btn.classList.remove('listening');wave.style.display='none'};
  voiceRecognition.start();
};
async function parseVoiceCommand(text){
  const res=document.getElementById('voice-result');
  const sendMatch=text.match(/send\s+(\d+)\s+to\s+(\w+)/i);
  if(sendMatch){
    const amt=parseFloat(sendMatch[1]),to=sendMatch[2];
    res.innerHTML=`<div class="glass" style="margin-top:16px;text-align:center"><p>Sending <strong>${fmt(amt)}</strong> to <strong>${to}</strong></p><button class="btn btn-primary" onclick="executeVoiceSend('${to}',${amt})" style="margin-top:10px">Confirm</button></div>`;
    return;
  }
  const balMatch=text.match(/balance/i);
  if(balMatch){const b=await api.get('/wallet/balance');res.innerHTML=`<div class="glass" style="margin-top:16px;text-align:center"><p>Your balance: <strong class="neon-cyan">${fmt(b?.balance||0)}</strong></p></div>`;return}
  res.innerHTML=`<div class="glass" style="margin-top:16px;text-align:center;color:var(--text2)"><p>Command not recognized. Try "send 500 to priya" or "balance"</p></div>`;
}
window.executeVoiceSend=async(to,amt)=>{
  const r=await api.post('/payments/send',{receiver_username:to,amount:amt,description:'Voice payment',category:'transfer'});
  if(r?.status==='success'){toast(`Sent ${fmt(amt)} to ${to} ✅`,'success');navigate('home')}
  else toast(r?.detail||'Failed','error');
};

// ===== BIOMETRIC =====
window.load_biometric=()=>{buildPinPad()};
window.simulateFaceUnlock=()=>{
  toast('Scanning face...','info');
  setTimeout(()=>toast('Face verified! ✅','success'),2000);
};
let pinBuffer='';
function buildPinPad(){
  const pad=document.getElementById('pin-pad');if(!pad)return;
  const keys=[1,2,3,4,5,6,7,8,9,'',0,'⌫'];
  pad.innerHTML=keys.map(k=>{
    if(k==='')return '<div></div>';
    return `<div class="pin-key" onclick="pinInput('${k}')">${k}</div>`;
  }).join('');
}
window.pinInput=async(k)=>{
  const dots=document.querySelectorAll('#pin-dots .pin-dot');
  if(k==='⌫'){pinBuffer=pinBuffer.slice(0,-1);dots.forEach((d,i)=>d.classList.toggle('filled',i<pinBuffer.length));return}
  if(pinBuffer.length>=4)return;
  pinBuffer+=k;dots.forEach((d,i)=>d.classList.toggle('filled',i<pinBuffer.length));
  if(pinBuffer.length===4){
    const r=await api.post('/auth/verify-pin',{pin:pinBuffer});
    if(r?.verified){toast('PIN verified! ✅','success')}else{toast('Invalid PIN','error')}
    setTimeout(()=>{pinBuffer='';dots.forEach(d=>d.classList.remove('filled'))},1000);
  }
};

// ===== MODE SWITCHER =====
let currentMode=localStorage.getItem('appMode')||'default';
window.setMode=(mode)=>{
  currentMode=mode;localStorage.setItem('appMode',mode);
  document.querySelectorAll('.mode-btn').forEach(b=>b.classList.toggle('active',b.dataset.mode===mode));
  toast(`${mode.charAt(0).toUpperCase()+mode.slice(1)} mode activated`,'success');
};

// ===== LANGUAGE =====
window.setLanguage=(lang)=>{
  localStorage.setItem('appLang',lang);
  toast(`Language set to ${lang==='hi'?'Hindi':lang==='es'?'Spanish':'English'}`,'success');
};

// ===== EMERGENCY OFFLINE =====
window.simulateBluetooth=()=>{
  document.getElementById('emergency-result').innerHTML='<div class="success-check">📡</div><p class="neon-cyan" style="text-align:center;margin-top:8px">Bluetooth Simulation</p><p style="font-size:.78rem;color:var(--text2);text-align:center;margin-top:4px">Scanning for nearby devices... In a real app, Web Bluetooth API would discover nearby peers for token transfer.</p><p style="font-size:.7rem;color:var(--orange);text-align:center;margin-top:8px">⚠️ Requires HTTPS + compatible browser</p>';
  toast('Bluetooth scan simulated','info');
};
window.simulateNFC=()=>{
  document.getElementById('emergency-result').innerHTML='<div class="success-check">📶</div><p class="neon-cyan" style="text-align:center;margin-top:8px">NFC Tap Simulation</p><p style="font-size:.78rem;color:var(--text2);text-align:center;margin-top:4px">Hold devices together... In a real app, Web NFC API would transfer the token via tap.</p><p style="font-size:.7rem;color:var(--orange);text-align:center;margin-top:8px">⚠️ Requires Android Chrome + HTTPS</p>';
  toast('NFC tap simulated','info');
};

// ===== WEBSOCKET =====
let ws=null;
function connectWebSocket(){
  if(!currentUser)return;
  try{
    const proto=location.protocol==='https:'?'wss':'ws';
    ws=new WebSocket(`${proto}://${location.host}/ws/${currentUser.id}`);
    ws.onmessage=(e)=>{
      try{const d=JSON.parse(e.data);if(d.type==='notification'){toast(d.message||'New notification','info')}}catch(_){}
    };
    ws.onclose=()=>{setTimeout(connectWebSocket,5000)};
  }catch(_){}
}
