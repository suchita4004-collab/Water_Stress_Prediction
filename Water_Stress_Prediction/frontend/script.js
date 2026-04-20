let gaugeChart, trendChart, mapInstance;

const VOICE_KEY = "voice_enabled";
const VOICE_GESTURE_KEY = "voice_user_gesture";

/* ---------- village -> coords mapping (lowercase keys) ---------- */
const villageCoords = {
  "pachora":[20.7060,75.2830],"jamner":[21.1670,75.0920],"raver":[20.7974,75.1626],
  "dharangaon":[20.6231,75.1651],"amalner":[21.1260,74.9726],"chopda":[21.1250,75.1967],
  "parola":[21.1500,75.2320],"bhusawal":[21.0443,75.7334],"erandol":[20.7459,75.2441],
  "yawal":[21.0949,75.4019],"jalgaon":[21.0077,75.5626],"nandurbar":[21.3758,74.2428]
};

/* ---------- helpers ---------- */
function showToast(msg, duration=2200){
  const t = document.getElementById("toast");
  if(!t) return;
  t.innerText = msg; t.classList.add("show");
  clearTimeout(t._timeout); t._timeout = setTimeout(()=>t.classList.remove("show"), duration);
}

// Map raw electricity usage (kWh) to categorical level expected by model
function mapElectricity(val){
  if(val===undefined || val===null || val==='') return '';
  // if already a category like 'Low'/'Medium'/'High', return as-is
  const s = String(val).trim();
  if(/^(low|medium|high)$/i.test(s)) return s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
  const n = Number(s);
  if(Number.isNaN(n)) return s;
  // Thresholds (kWh) -> adjust if you have better domain knowledge
  if(n < 60) return 'Low';
  if(n < 140) return 'Medium';
  return 'High';
}

/* ---------- geocoding + cache ---------- */
async function geocodeVillage(name){
  if(!name) return null;
  const key = name.trim().toLowerCase();
  const cacheKey = "village_coords_cache";
  const cached = JSON.parse(localStorage.getItem(cacheKey) || "{}");
  if(cached[key]) return cached[key];

  const query = encodeURIComponent(`${name}, Maharashtra, India`);
  const url = `https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${query}`;
  try {
    const resp = await fetch(url, { headers: { "Accept-Language": "en" }});
    const arr = await resp.json();
    if(arr && arr.length) {
      const lat = parseFloat(arr[0].lat), lon = parseFloat(arr[0].lon);
      cached[key] = [lat, lon];
      localStorage.setItem(cacheKey, JSON.stringify(cached));
      return cached[key];
    }
  } catch(e) { console.warn("Geocode failed:", e); }
  return null;
}

/* ---------- index handlers ---------- */
function setButtonLoading(on=true){
  const btn = document.getElementById("predictBtn");
  if(!btn) return;
  if(on) btn.classList.add("loading"); else btn.classList.remove("loading");
}
function handlePredict(e){
  e.preventDefault();
  const village = document.getElementById("village").value.trim();
  const crop = document.getElementById("crop").value;
  const rainfall_gap = document.getElementById("rainfall_gap").value;
  const electricity = document.getElementById("electricity")?.value;
  const err = document.getElementById("formError");
  if(!village){ err.innerText="Please enter a village name."; return; }
  if(rainfall_gap===""||Number(rainfall_gap)<0){ err.innerText="Enter a valid rainfall gap."; return; }
  if(electricity!==undefined && electricity!=="" && Number(electricity)<0){ err.innerText="Enter a valid electricity value."; return; }
  err.innerText="";
  setButtonLoading(true);
  setTimeout(()=>{
    localStorage.setItem("village", village);
    localStorage.setItem("crop", crop);
    localStorage.setItem("rainfall_gap", rainfall_gap);
    if(electricity!==undefined && electricity!="") localStorage.setItem("electricity", electricity);
    setButtonLoading(false);
    window.location.href = "dashboard.html";
  }, 500);
}
function openDashboardSample(){ localStorage.setItem("village","Jalgaon"); localStorage.setItem("crop","Sugarcane"); localStorage.setItem("rainfall_gap","28"); window.location.href="dashboard.html"; }

/* ---------- dashboard flow ---------- */
async function loadPrediction(){
  const village = localStorage.getItem("village") || "-";
  const crop = localStorage.getItem("crop") || "-";
  const rainfall_gap = localStorage.getItem("rainfall_gap") || "-";
  const electricity = localStorage.getItem("electricity") || "-";
  document.getElementById("villageName").innerText = village;
  document.getElementById("villageNameCard").innerText = village;
  document.getElementById("cropName").innerText = crop;
  document.getElementById("gap").innerText = rainfall_gap;
  document.getElementById("electricityUsage").innerText = (electricity==="-"?"-": electricity + " kWh");
  document.getElementById("tankerRequests").innerText = "Estimating...";
  document.getElementById("lastUpdated").innerText = new Date().toLocaleString();

  // Build model features matching backend schema
  const features = {
    crop_type: crop,
    electricity_usage_level: mapElectricity(electricity === "-" ? "" : electricity),
    tanker_demand_per_month: 0,  // Will be estimated on backend
    rainfall_gap_days: rainfall_gap==="-" ? 0 : Number(rainfall_gap),
  };

  try{
    const resp = await fetch("http://127.0.0.1:5000/predict", {
      method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({features})
    });
    if(!resp.ok) throw new Error("bad response");
    const data = await resp.json();
    // backend returns 'prediction' or 'predictions' — handle both
    const pred = data.prediction || (Array.isArray(data.predictions)? data.predictions[0] : null) || "Medium";
    const estimatedTanker = data.estimated_tanker || "-";
    showResult(pred, village);
    // Update tanker display with estimated value
    if(estimatedTanker !== "-"){
      document.getElementById("tankerRequests").innerText = estimatedTanker + " /month (est.)";
      localStorage.setItem("tanker", estimatedTanker);
    }
    showToast("Prediction loaded");
  }catch(err){
    console.warn("Fetch failed:", err);
    const fallback = Math.random()>0.6?"High":Math.random()>0.4?"Medium":"Low";
    showResult(fallback, village);
    showToast("Showing demo data (backend not reachable)");
  }
}

/* ---------- UI + map + voice integration ---------- */
const shortMessages = {
  "Low": "Normal irrigation recommended",
  "Medium": "Reduce water usage and monitor rainfall",
  "High": "Urgent water conservation required"
};

function showResult(level, village){
  let percent,text,cls,recs;
  if(level==="Low"){percent=28;text="💧 Low Water Stress";cls="low";recs=["Maintain irrigation schedule"];}
  else if(level==="Medium"){percent=62;text="⚠ Medium Water Stress";cls="medium";recs=["Use water-efficient irrigation","Monitor soil moisture"];}
  else {percent=88;text="🚨 High Water Stress";cls="high";recs=["Implement rationing","Use alternative water sources"];}

  const resultBox = document.getElementById("resultBox");
  resultBox.className = `result-box ${cls}`; resultBox.innerText = text;
  document.getElementById("resultText").innerText = level;

  // badge
  const badge = document.getElementById("predictionBadge");
  if(badge){ badge.className = `badge ${cls}`; badge.innerText = level; }

  // short recommendation
  const recShortEl = document.getElementById("recShort");
  const recMsg = shortMessages[level] || "—";
  if(recShortEl) recShortEl.innerText = recMsg;

  document.getElementById("recommendations").innerHTML = recs.map(r=>`<li>${r}</li>`).join("");

  animateNeedle(percent); updateTrend(level);
  setMapStatus("Locating...");
  loadMap(level, village);

  // Auto-speak only if allowed by user gesture AND voice is enabled
  if (isVoiceEnabled() && isVoiceGestureAllowed()) {
    speakEnglish(level);
  } else {
    // attempt speak; if blocked, user can click Test Voice to enable
    // (we won't auto-force audio if no gesture)
    console.debug("Auto-speak skipped: voice disabled or no user gesture");
  }
}

/* ---------- Voice control ---------- */
function isVoiceEnabled(){ const v = localStorage.getItem(VOICE_KEY); return v === null ? true : v === "true"; }
function isVoiceGestureAllowed(){ return localStorage.getItem(VOICE_GESTURE_KEY) === "true"; }
function setVoiceUserGesture(){ localStorage.setItem(VOICE_GESTURE_KEY, "true"); }

function updateVoiceUI(){
  const btn = document.getElementById("voiceToggleBtn");
  if(!btn) return;
  if(isVoiceEnabled()){ btn.classList.add("on"); btn.classList.remove("off"); btn.innerText="🔊"; btn.title="Voice: On (click to mute)"; }
  else { btn.classList.remove("on"); btn.classList.add("off"); btn.innerText="🔇"; btn.title="Voice: Off (click to enable)"; }
}

function toggleVoice(){
  const enabled = !isVoiceEnabled();
  localStorage.setItem(VOICE_KEY, String(enabled));
  if(enabled) {
    // toggle on is a user gesture - allow auto audio
    setVoiceUserGesture();
  }
  updateVoiceUI();
  showToast(enabled ? "Voice enabled" : "Voice muted");
}

/* Robust speak routine that uses voices and respects mute/gesture */
function speakEnglish(level) {
  if (!isVoiceEnabled()) { console.debug("Voice disabled"); return; }
  if (!isVoiceGestureAllowed()) { showToast("Tap Test Voice or click anywhere to enable audio"); return; }

  const msg = shortMessages[level] || level;
  if (!('speechSynthesis' in window)) { console.warn("Speech not supported"); showToast("Voice not supported"); return; }

  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(msg);
    utter.lang = "en-IN";
    utter.rate = 0.95;

    const applyVoice = (voices) => {
      const v = voices.find(v=>/en-?in|india/i.test(v.lang)) || voices.find(v=>/^en/i.test(v.lang));
      if (v) utter.voice = v;
      window.speechSynthesis.speak(utter);
    };

    const voices = window.speechSynthesis.getVoices();
    if (voices && voices.length) applyVoice(voices);
    else {
      window.speechSynthesis.onvoiceschanged = () => applyVoice(window.speechSynthesis.getVoices());
      // fallback speak attempt
      window.speechSynthesis.speak(utter);
    }
  } catch(e){ console.warn("Speech error:", e); }
}

/* Called by Test Voice button */
function speakTest(){
  // mark gesture and then speak current prediction
  setVoiceUserGesture();
  const level = document.getElementById("resultText")?.innerText || "Medium";
  speakEnglish(level);
  showToast("Playing voice: " + level);
}

/* allow one click anywhere to enable audio for convenience (counts as gesture) */
function enableVoiceOnFirstClick(){
  if(isVoiceGestureAllowed()) return;
  const handler = () => {
    setVoiceUserGesture();
    showToast("Audio allowed (click detected)");
    document.removeEventListener("click", handler);
  };
  document.addEventListener("click", handler);
}

/* ---------- Gauge & trend ---------- */
function animateNeedle(target){ let val=0; const id=setInterval(()=>{ if(val>=target) clearInterval(id); else drawGauge(++val); }, 10); }
function drawGauge(value){ const ctx = document.getElementById("stressGauge").getContext("2d"); document.getElementById("centerText").innerText = value + "%"; if (gaugeChart) gaugeChart.destroy(); gaugeChart = new Chart(ctx, { type:"doughnut", data:{ labels:["Safe","Neutral","Danger"], datasets:[{ data:[value,100-value,0], backgroundColor:["#28a745","#ffc107","#dc3545"] }] }, options:{ rotation:-125, circumference:250, cutout:"70%", plugins:{legend:{display:false}, tooltip:{enabled:false}} } }); }
function updateTrend(level){ const labels=["-5m","-4m","-3m","-2m","-1m","now"]; const baseline = level==="High"?[70,74,76,80,85,88]:level==="Medium"?[40,45,48,55,60,62]:[18,20,22,25,26,28]; const ctx=document.getElementById("trendChart").getContext("2d"); if(trendChart) trendChart.destroy(); trendChart = new Chart(ctx, { type:"line", data:{ labels, datasets:[{ label:"Stress %", data:baseline, borderColor:"#0066ff", backgroundColor:"rgba(0,102,255,0.08)", tension:0.3, fill:true }]}, options:{plugins:{legend:{display:false}}, scales:{y:{beginAtZero:true, max:100}}}}); }

/* ---------- Map: ensure validity & visible ---------- */
function setMapStatus(txt){ const el=document.getElementById("mapStatus"); if(el) el.innerText = txt; }

async function loadMap(level, villageName){
  if(mapInstance) mapInstance.remove();

  const key = String(villageName||"").trim().toLowerCase();
  const coord = villageCoords[key];
  const defaultCenter = [21.0,75.5];
  const initialCenter = coord || defaultCenter;
  const initialZoom = coord ? 12 : 8;

  mapInstance = L.map("map").setView(initialCenter, initialZoom);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png").addTo(mapInstance);

  const color = level==="Low"?"green":level==="Medium"?"orange":"red";

  if(coord){
    L.circle(coord,{color,fillColor:color,fillOpacity:0.6,radius:9000}).addTo(mapInstance).bindPopup(`${villageName} (local)`).openPopup();
    setMapStatus("Located (local)");
  } else {
    setMapStatus("Geocoding...");
    L.circle([21.0077,75.5626],{color,fillColor:color,fillOpacity:0.6,radius:20000}).addTo(mapInstance).bindPopup("Jalgaon");
  }

  // Ensure tile layout reflows and map is visible
  mapInstance.whenReady(()=> setTimeout(()=> { try { mapInstance.invalidateSize(); } catch(e){console.warn(e);} }, 200));

  try {
    const geoc = await geocodeVillage(villageName);
    if(geoc){
      mapInstance.setView(geoc, 13);
      L.circle(geoc,{color,fillColor:color,fillOpacity:0.7,radius:8000}).addTo(mapInstance).bindPopup(`${villageName} (geocoded)`).openPopup();
      setMapStatus("Located (geocoded)");
      setTimeout(()=> { try { mapInstance.invalidateSize(); } catch(e){} }, 200);
    } else if(!coord){ setMapStatus("Location not found, showing region"); }
  } catch(e){ setMapStatus("Geocode failed"); console.warn("Geocode refine failed", e); }

  // expose promise resolution so callers can await readiness
  return Promise.resolve();
}

async function centerMapToSelected(){
  console.debug('centerMapToSelected called');
  const v = localStorage.getItem("village");
  if(!v){ showToast("No village selected"); return; }
  setMapStatus("Centering...");

  const key = v.trim().toLowerCase();
  const c = villageCoords[key];

  // Ensure a map exists
  if(!mapInstance){
    try{
      await loadMap(document.getElementById("resultText").innerText || "Medium", v);
    } catch(e){ console.warn('loadMap failed', e); showToast('Map load failed'); return; }
  }

  // If we have a local coordinate use it, otherwise try geocoding
  if(c){
    try{ mapInstance.setView(c, 12); mapInstance.invalidateSize(); setMapStatus("Located (local)"); showToast("Map centered to " + v); }
    catch(e){ console.warn('center error', e); setMapStatus('Centering failed'); }
    return;
  }

  // fallback: attempt geocode
  setMapStatus('Geocoding...');
  try{
    const g = await geocodeVillage(v);
    if(g){ mapInstance.setView(g, 13); mapInstance.invalidateSize(); setMapStatus('Located (geocoded)'); showToast('Map centered to ' + v); }
    else { setMapStatus('Location not found'); showToast('Location not found'); }
  } catch(e){ console.warn('geocode error', e); setMapStatus('Geocode failed'); showToast('Geocode failed'); }
}

function toggleMapFull(){
  console.debug('toggleMapFull called');
  const m=document.getElementById("map");
  const btn = document.getElementById('mapCloseBtn');
  const hint = document.querySelector('.map-hint');
  if(!m) return;
  const isNow = m.classList.toggle("fullscreen");
  // Toggle body helper class to prevent scroll and adjust stacking
  document.body.classList.toggle('map-fullscreen', isNow);

  // Show or hide hint and close button with animation
  if(btn){
    if(isNow){ btn.style.display = 'inline-block'; setTimeout(()=> btn.classList.add('show'), 30); }
    else { btn.classList.remove('show'); setTimeout(()=> btn.style.display = 'none', 200); }
  }
  if(hint){ if(isNow){ hint.classList.add('show'); setTimeout(()=> hint.classList.remove('show'), 2500); } }

  // Small delay to allow CSS to apply then invalidate size
  setTimeout(()=> { try { if(mapInstance) mapInstance.invalidateSize(); } catch(e){ console.warn('invalidateSize failed', e);} }, 300);
  showToast(isNow ? 'Map expanded to fullscreen' : 'Exited fullscreen');
}

// Exit fullscreen on ESC key
(function(){
  document.addEventListener('keydown', (ev)=>{
    if(ev.key === 'Escape' || ev.key === 'Esc'){
      const m = document.getElementById('map');
      if(m && m.classList.contains('fullscreen')){
        toggleMapFull();
      }
    }
  });
})();

/* Chat widget behavior */
function toggleChat(){
  const panel = document.getElementById('chatPanel');
  const toggle = document.getElementById('chatToggle');
  if(!panel || !toggle) return;
  const open = panel.style.display === 'none' || panel.style.display === '' ? true : false;
  panel.style.display = open ? 'flex' : 'none';
  document.getElementById('chatWidget').setAttribute('aria-hidden', String(!open));
  if(open) document.getElementById('chatInput').focus();
}

function addChatMessage(text, who='bot'){
  const mroot = document.getElementById('chatMessages');
  if(!mroot) return;
  const div = document.createElement('div'); div.className = 'msg ' + (who==='user' ? 'user' : 'bot');
  const b = document.createElement('div'); b.className = 'bubble ' + (who==='user' ? 'user' : 'bot'); b.innerText = text;
  div.appendChild(b); mroot.appendChild(div); mroot.scrollTop = mroot.scrollHeight;
}

function parseFeaturesFromText(text){
  // Supports simple key:value pairs like "crop:Cotton, electricity:120, tanker:5, gap:20, village:Raver"
  const pairs = {};
  const re = /(crop|electricity|tanker|gap|rainfall|village)[:=]\s*([^,;]+)/ig;
  let m;
  while((m = re.exec(text)) !== null){
    const k = m[1].toLowerCase();
    const v = m[2].trim();
    if(k==='rainfall') pairs['gap'] = v;
    else pairs[k] = v;
  }
  // fallback: if message starts with JSON-like object, try parse
  if(Object.keys(pairs).length===0){
    try{
      const maybeJson = text.replace(/\'/g,'"');
      const obj = JSON.parse(maybeJson);
      return obj;
    }catch(e){}
  }
  if(Object.keys(pairs).length===0) return null;
  // map to backend feature names
  const features = {};
  if(pairs.village) features.village = pairs.village;
  if(pairs.crop) features.crop_type = pairs.crop;
  if(pairs.electricity) features.electricity_usage_level = String(pairs.electricity);
  if(pairs.tanker) features.tanker_demand_per_month = Number(pairs.tanker);
  if(pairs.gap) features.rainfall_gap_days = Number(pairs.gap);
  return features;
}

async function sendChat(e){
  e.preventDefault();
  const input = document.getElementById('chatInput');
  if(!input) return;
  const text = input.value.trim(); if(!text) return; input.value = '';
  addChatMessage(text, 'user');

  // Try to parse features from freeform text
  const parsed = parseFeaturesFromText(text);
  if(parsed){
    addChatMessage('🔎 Parsing features and requesting prediction...', 'bot');
    try{
      const payload = { features: {} };
      if(parsed.crop_type !== undefined) payload.features.crop_type = parsed.crop_type;
      else payload.features.crop_type = localStorage.getItem('crop') || '';
      payload.features.electricity_usage_level = parsed.electricity_usage_level !== undefined ? mapElectricity(parsed.electricity_usage_level) : mapElectricity(localStorage.getItem('electricity') || '');
      payload.features.rainfall_gap_days = parsed.rainfall_gap_days !== undefined ? Number(parsed.rainfall_gap_days) : Number(localStorage.getItem('rainfall_gap') || 0);

      const resp = await fetch('http://127.0.0.1:5000/predict', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
      if(!resp.ok) throw new Error('bad response');
      const data = await resp.json();
      const pred = data.prediction || (Array.isArray(data.predictions)? data.predictions[0] : null) || 'Medium';
      let out = `Prediction: ${pred}`;
      if(data.estimated_tanker !== undefined) out += `\nEstimated Tanker Demand: ${data.estimated_tanker} /month`;
      if(data.probabilities){
        const probs = data.probabilities;
        const probsText = Object.entries(probs).map(([k,v])=>`${k}: ${(v*100).toFixed(1)}%`).join(', ');
        out += `\nProbabilities: ${probsText}`;
      }
      addChatMessage(out, 'bot');
    }catch(err){
      console.warn('Chat predict failed', err);
      addChatMessage('Sorry — could not reach prediction service. Try the main Predict form or ensure backend is running.', 'bot');
    }
    return;
  }

  // No features parsed — fall back to rule-based reply
  setTimeout(()=>{
    const reply = botReply(text);
    addChatMessage(reply, 'bot');
  }, 250);
}

function botReply(text){
  const t = text.toLowerCase();
  if(/predict|prediction|water stress/.test(t)) return 'You can ask me to predict by sending structured input like: "crop:Cotton, electricity:120, gap:20" — I\'ll estimate tanker demand automatically. Or open the Predict form.';
  if(/locat|map|center/.test(t)) return 'Click the Locate button on the dashboard to center the map to the selected village. If that fails, try Edit → re-select village and press Locate again.';
  if(/copyright|license/.test(t)) return '© 2026 Water Stress Prediction System. All rights reserved. For licensing, see the repository README.';
  if(/help|how/.test(t)) return 'I can help with predictions and map locating. Example: "crop:Cotton, electricity:120, gap:20" (tanker demand is estimated).';
  if(/villag|where/.test(t)) return 'Provide the village name or use the Predict form; e.g. "village:Raver, crop:Cotton, gap:20"';
  // try to answer with village geocode if text matches village name
  const maybeVillage = t.replace(/\?/, '').trim();
  if(maybeVillage && villageCoords[maybeVillage]){
    return `Found local coordinates for ${maybeVillage}: ${villageCoords[maybeVillage].join(', ')}. Click Locate to center the map.`;
  }
  return "Sorry, I didn't understand that. Try asking for a prediction using structured input like 'crop:Cotton, electricity:120, gap:20' (tanker is estimated automatically).";
}

/* navigation */
function goBack(){ window.location.href = "index.html"; }

/* init */
function initVoiceControls(){
  updateVoiceUI();
  if(!isVoiceGestureAllowed()){
    enableVoiceOnFirstClick(); // one click enables audio for auto-play
  }
  if(!isVoiceEnabled()) showToast("Voice is muted (click to enable)");
}

if(location.pathname.includes("dashboard.html")){
  initVoiceControls();
  loadPrediction();
}