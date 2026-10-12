/* The browser captures live media; packet values are always supplied by the server. */
const $ = id => document.getElementById(id);
const currencies = {US:'USD', GB:'GBP', CA:'CAD', IN:'INR'};
let ws, sid, stream, ctx, inputNode, processor, muteGain, frameTimer, pollTimer, timer;
let latestFrame, calFrame, calZone, calImage, points = [], lastPacket;
let ready = false, ended = false, starting = false, stopped = false, phase = 'prepare';
let scanStarted = 0, elapsed = 0, playAt = 0;
const sources = new Set();
const emptyRow = $('inventory').firstElementChild.cloneNode(true);

function applyHealth(h) {
  document.body.dataset.locked = h.access_required ? 'true' : 'false';
  $('access-panel').hidden = !h.access_required;
  $('start').disabled = Boolean(h.access_required);
  $('health').textContent = h.access_required ? 'Private access' : h.has_api_key ? 'API key configured' : 'API key needed';
  $('health').classList.toggle('ready',h.has_api_key && !h.access_required);
  $('storage-note').hidden = !h.ephemeral_storage;
  if (h.access_required) status('Enter the private access code to open the app.');
  else status(h.has_api_key ? 'Ready when you are. Choose your country, then start.' : 'Save your free Google API key on the server, then restart the app.',!h.has_api_key);
}

function send(message) {
  if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(message));
}

function status(text, error = false) {
  $('status').textContent = text;
  $('status').classList.toggle('error', error);
}

function setPhase(value) {
  phase = value;
  document.body.dataset.phase = value;
  const current = value === 'prepare' ? 0 : ['connecting','scanning'].includes(value) ? 1 : 2;
  ['prepare','scan','review'].forEach((name, i) => {
    const step = $('step-' + name);
    step.classList.toggle('active', i === current);
    step.classList.toggle('done', i < current);
    if (i === current) step.setAttribute('aria-current', 'step');
    else step.removeAttribute('aria-current');
  });
  $('scan-eyebrow').textContent = value === 'processing' ? 'Preparing your packet' : value === 'review' ? 'Your recorded room' : 'Your live scan';
  $('scan-title').textContent = value === 'processing' ? 'Your evidence is being assembled.' : value === 'review' ? 'Check the details. Keep the evidence.' : 'One room. One continuous sweep.';
  $('recording-label').textContent = value === 'scanning' ? 'Camera on' : 'Camera off';
  $('action-title').textContent = value === 'processing' ? 'Your scan is saved' : 'Take your time with each shelf';
  $('action-note').textContent = value === 'processing' ? 'You can stay here for the spoken summary and download.' : 'Finish after you have shown all shelves, contents, walls and floor.';
  $('inventory-note').textContent = value === 'review' ? 'Saved items from this scan' : 'Updates as your room is scanned';
  if (value === 'review') {
    $('status').after($('results'));
    $('guidance').textContent = 'Check unclear entries and open saved frames to review the evidence.';
  }
}

function captureControls(enabled) {
  ['finish','send','setzone','inspect','shelf-select','row-select','next-row','brief-mode'].forEach(id => $(id).disabled = !enabled);
  $('save-book').disabled = !enabled || !latestFrame;
  $('row-select').disabled = !enabled || $('shelf-select').value === 'room';
  $('next-row').disabled = !enabled || $('shelf-select').value === 'room';
}

function syncZone(zone) {
  if (document.activeElement !== $('zone')) $('zone').value = zone;
  const match = /^unit(\d+)-row(\d+)$/.exec(zone);
  if (match) {
    $('view-label').textContent = `Shelf ${match[1]} · Row ${match[2]}`;
    // Voice may introduce a shelf or row beyond the initial selector choices.
    for (const [id, value, label] of [['shelf-select',match[1],'Shelf '],['row-select',match[2],'Row ']]) {
      if (![...$(id).options].some(o => o.value === value)) $(id).add(new Option(label + value, value));
      $(id).value = value;
    }
  } else {
    $('view-label').textContent = zone === 'room' ? 'Room contents' : zone;
    if (zone === 'room') $('shelf-select').value = 'room';
  }
  $('row-control').hidden = zone === 'room';
  $('row-select').disabled = !ready || ended || zone === 'room';
  $('next-row').disabled = !ready || ended || zone === 'room';
}

function chooseLocation() {
  const shelf = $('shelf-select').value;
  const zone = shelf === 'room' ? 'room' : `unit${shelf}-row${$('row-select').value}`;
  syncZone(zone);
  send({type:'zone', zone});
  $('guidance').textContent = shelf === 'room' ? 'Show the other contents, walls and floor. Add the matching scale references as you go.' : 'Show this whole row first. Hold steady, then move closer to unreadable spines.';
}

function transcript(speaker, text) {
  const p = document.createElement('p'), b = document.createElement('strong');
  b.textContent = speaker + ': ';
  p.append(b, document.createTextNode(text));
  $('transcript').append(p);
  $('transcript').scrollTop = $('transcript').scrollHeight;
}

function encode(bytes) {
  let text = '';
  for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return btoa(text);
}

function pcm16(input, rate) {
  const ratio = rate / 16000, n = Math.floor(input.length / ratio);
  const bytes = new Uint8Array(n * 2), view = new DataView(bytes.buffer);
  for (let i = 0; i < n; i++) {
    const lo = Math.floor(i * ratio), hi = Math.min(input.length, Math.floor((i + 1) * ratio));
    let value = 0;
    for (let j = lo; j < hi; j++) value += input[j];
    value = Math.max(-1, Math.min(1, value / Math.max(1, hi - lo)));
    view.setInt16(i * 2, value < 0 ? value * 32768 : value * 32767, true);
  }
  return bytes;
}

function stopPlayback() {
  for (const source of sources) { try { source.stop(); } catch {} }
  sources.clear(); playAt = ctx?.currentTime || 0;
}

function playAudio(data) {
  if (!ctx || ctx.state === 'closed') return;
  const raw = atob(data), bytes = Uint8Array.from(raw, c => c.charCodeAt(0)), view = new DataView(bytes.buffer);
  const buffer = ctx.createBuffer(1, bytes.length / 2, 24000), out = buffer.getChannelData(0);
  for (let i = 0; i < out.length; i++) out[i] = view.getInt16(i * 2, true) / 32768;
  const source = ctx.createBufferSource(); source.buffer = buffer; source.connect(ctx.destination);
  playAt = Math.max(playAt, ctx.currentTime + .03); source.start(playAt); playAt += buffer.duration;
  sources.add(source); source.onended = () => sources.delete(source);
}

function roomValue(label, value, unit, secondary = '') {
  const div = document.createElement('div'); div.className = 'room-value';
  const name = document.createElement('span'), amount = document.createElement('strong');
  name.textContent = label;
  amount.textContent = value == null ? 'Unknown' : `${Number(value).toFixed(2)} ${unit}`;
  div.append(name, amount);
  if (secondary) { const small = document.createElement('small'); small.textContent = secondary; div.append(small); }
  return div;
}

function render(packet) {
  if (!packet) return;
  lastPacket = packet;
  const t = packet.totals, lines = [...packet.books.filter(book => !book.superseded_by_frame), ...packet.items];
  const reviewGroups = new Map();
  for (const q of packet.review_queue) {
    const ref = q.ref_id.startsWith('frames/') ? 'Capture quality' : q.ref_id;
    if (!reviewGroups.has(ref)) reviewGroups.set(ref,new Set());
    reviewGroups.get(ref).add(q.reason);
  }
  const stats = [[t.book_count || 0,'Books'],[packet.items.length,'Other items'],[reviewGroups.size,'Need review']];
  $('stats').replaceChildren(...stats.map(([count, label]) => {
    const div = document.createElement('div'), number = document.createElement('strong'), name = document.createElement('span');
    number.textContent = count; name.textContent = label; div.append(number, name); return div;
  }));
  $('inventory').replaceChildren();
  if (!lines.length) $('inventory').append(emptyRow.cloneNode(true));
  for (const line of lines) {
    const tr = document.createElement('tr'), cell = document.createElement('td');
    const name = document.createElement('span'), meta = document.createElement('span');
    name.className = 'item-name'; meta.className = 'item-meta';
    name.textContent = line.title || line.description || 'Unidentified book';
    meta.textContent = line.id + (line.author ? ' · ' + line.author : '') + (line.shelf ? ' · ' + line.shelf.replace(/^unit(\d+)-row(\d+)$/, 'Shelf $1 · Row $2') : '');
    cell.append(name, meta);
    if (line.id.startsWith('b') && !line.excluded && !ended) {
      const choose = document.createElement('button');
      choose.type = 'button'; choose.className = 'name-this'; choose.textContent = 'Name this';
      choose.setAttribute('aria-label', 'Name book ' + line.id);
      choose.onclick = () => {
        $('title-correction').open = true;
        $('book-target').value = line.id;
        $('book-title').focus();
      };
      cell.append(choose);
    }
    tr.append(cell);
    const stateCell = document.createElement('td'), badge = document.createElement('span');
    const state = line.excluded ? 'excluded' : line.status;
    badge.className = 'item-status ' + state;
    badge.textContent = ({identified:line.identity_source === 'local_ocr' ? 'Camera text verified' : 'Identified',claimant_supplied:'You supplied this',unidentified:'Unidentified',needs_appraisal:'Appraisal',priced:'Priced',excluded:'Excluded',range:line.replacement_cost?.low == null ? 'Needs price' : 'Price range'})[state] || 'Review';
    stateCell.append(badge); tr.append(stateCell);
    const evidence = document.createElement('td'), a = document.createElement('a');
    a.className = 'evidence-link'; a.textContent = 'View'; a.title = 'Open saved frame for ' + name.textContent;
    a.setAttribute('aria-label', a.title); a.href = `/api/sweeps/${sid}/files/${line.frame_ref}`; a.target = '_blank'; a.rel = 'noopener';
    evidence.append(a); tr.append(evidence); $('inventory').append(tr);
  }
  const selected = $('book-target').value;
  $('book-target').replaceChildren(new Option('Only book in the current row','current'), ...packet.books.filter(b => !b.excluded).map(b => new Option(b.id + ' · ' + (b.title || 'Unidentified book'),b.id)));
  if ([...$('book-target').options].some(option => option.value === selected)) $('book-target').value = selected;
  $('brief-mode').checked = packet.interaction?.guidance_mode !== 'guided';
  $('review-count').textContent = reviewGroups.size;
  $('reviews').replaceChildren(...[...reviewGroups].map(([ref,reasons]) => { const li = document.createElement('li'); li.textContent = ref + ': ' + [...reasons].join('; '); return li; }));
  if (!packet.review_queue.length) { const li = document.createElement('li'); li.textContent = 'No unresolved entries have been logged yet.'; $('reviews').append(li); }
  const r = packet.room;
  $('room').replaceChildren(roomValue('Floor area', r.floor_area_m2, 'm²', r.floor_area_sqft == null ? '' : `${Number(r.floor_area_sqft).toFixed(2)} ft²`),roomValue('Gross wall area', r.wall_area_m2, 'm²', r.wall_area_sqft == null ? '' : `${Number(r.wall_area_sqft).toFixed(2)} ft²`),roomValue('Shelving coverage', r.shelved_wall_area_m2, 'm²'),roomValue('Occupied shelf run', t.shelf_run_m, 'm'));
  $('compare').disabled = packet.status !== 'ready_for_review' || t.books_identified < 10;
  if (packet.status === 'ready_for_review') {
    const enteringReview = phase !== 'review';
    setPhase('review'); stopCapture(); showDownloads();
    $('results-title').textContent = 'Review your claim packet';
    $('results-note').textContent = `${reviewGroups.size} ${reviewGroups.size === 1 ? 'entry needs' : 'entries need'} review. Check missing values and source evidence before using the totals.`;
    $('camera-placeholder-title').textContent = 'Your scan is saved';
    $('camera-placeholder-detail').textContent = 'Open the saved frame beside any inventory item to check its evidence.';
    if (enteringReview) $('review-details').open = packet.review_queue.length > 0;
    $('stop-result').disabled = !ctx || ctx.state === 'closed';
  }
}

function showDownloads() {
  if (!sid) return;
  $('results').hidden = false; $('downloads').hidden = false;
  $('download').href = `/api/sweeps/${sid}/download`;
  $('report').href = `/api/sweeps/${sid}/files/report.html`;
}

async function api(url, body) {
  const r = await fetch(url, body === undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  if (!r.ok) {
    let message; try { message = (await r.json()).detail; } catch { message = r.statusText; }
    throw Error(message);
  }
  return r.json();
}

async function refresh() {
  if (!sid) return;
  try {
    const s = await api(`/api/sweeps/${sid}`);
    render(s.packet); latestFrame = s.latest_frame; syncZone(s.zone);
    $('freeze').disabled = !latestFrame || phase !== 'scanning';
  } catch (e) { status(e.message, true); }
}

function updateTimer() {
  elapsed = Math.floor((performance.now() - scanStarted) / 1000);
  $('scan-timer').textContent = `${String(Math.floor(elapsed / 60)).padStart(2,'0')}:${String(elapsed % 60).padStart(2,'0')}`;
  if (elapsed >= 180 && phase === 'scanning') $('recording-label').textContent = 'Over 3 min target';
}

function stopCapture() {
  clearInterval(frameTimer); frameTimer = null; clearInterval(timer); timer = null;
  if (processor) { processor.onaudioprocess = null; processor.disconnect(); processor = null; }
  inputNode?.disconnect(); inputNode = null; muteGain?.disconnect(); muteGain = null;
  stream?.getTracks().forEach(t => t.stop()); stream = null; $('camera').srcObject = null;
  $('camera-placeholder').hidden = false;
  captureControls(false); $('freeze').disabled = true; $('calibrate').disabled = true;
}

async function closeMedia() {
  ready = false; stopCapture(); stopPlayback(); clearInterval(pollTimer); pollTimer = null;
  const socket = ws; ws = null;
  if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify({type:'close'}));
  socket?.close();
  await ctx?.close(); ctx = null;
  $('stop').disabled = true; $('stop-result').disabled = true;
}

async function stopAll() {
  stopped = true; await closeMedia();
  if (sid) {
    setPhase('review'); showDownloads();
    if (lastPacket?.status !== 'ready_for_review') {
      $('results-title').textContent = 'Your partial capture is saved';
      $('results-note').textContent = 'The scan or final processing was stopped. This packet may be incomplete; keep that limitation in your results.';
    }
    $('camera-placeholder-title').textContent = 'Camera and microphone are off';
    $('camera-placeholder-detail').textContent = 'Your saved evidence is still available to review and download.';
  }
  $('start').disabled = false;
  status('Camera and microphone stopped. Your saved evidence is available to download.');
}

function mediaError(e) {
  if (e.name === 'NotAllowedError') return 'Camera or microphone access was blocked. Allow both in your browser permissions, then start again.';
  if (e.name === 'NotFoundError') return 'No camera or microphone was found. Connect them, then start again.';
  if (e.name === 'NotReadableError') return 'The camera or microphone is busy. Close other apps using it, then start again.';
  return e.message || 'The scan could not start. Check your camera, microphone and connection.';
}

async function start() {
  if (starting) return;
  starting = true; $('start').disabled = true; stopped = false;
  try {
    // Resume output directly within the tap gesture, before awaiting network work.
    // This is essential on iPhone browsers with stricter audio autoplay rules.
    const Audio = window.AudioContext || window.webkitAudioContext;
    const bootAudio = new Audio();
    const bootResume = bootAudio.resume();
    await closeMedia();
    ctx = bootAudio; await bootResume;
    const health = await api('/api/health');
    if (health.access_required) { applyHealth(health); throw Error('Your private access expired. Enter the access code and start again.'); }
    if (!health.has_api_key) throw Error('Save your free Google API key in .env, then restart the app.');
    setPhase('connecting'); status('Allow camera and microphone access. Your agent will connect next.');
    const result = await api('/api/sweeps', {country:$('country').value,currency:currencies[$('country').value],device:navigator.userAgent});
    sid = result.id; ended = false; latestFrame = null; points = []; calImage = null;
    render(result.packet); $('results').hidden = true; $('downloads').hidden = true;
    $('transcript').replaceChildren(); $('calibration').hidden = true; $('review-details').open = false;
    $('save-receipt').hidden = true; $('book-title').value = ''; $('book-author').value = '';
    $('camera-placeholder-title').textContent = 'Connecting your camera';
    $('camera-placeholder-detail').textContent = 'Keep this page open and allow camera and microphone access.';
    stream = await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080}},audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
    $('camera').srcObject = stream; await $('camera').play(); $('camera-placeholder').hidden = true;
    const socket = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/${sid}`); ws = socket;
    socket.onmessage = event => {
      if (ws !== socket) return;
      const m = JSON.parse(event.data);
      if (m.type === 'ready') {
        ready = true; setPhase('scanning'); captureControls(true); $('stop').disabled = false;
        scanStarted = performance.now(); elapsed = 0; updateTimer(); timer = setInterval(updateTimer,1000);
        syncZone('unit1-row1'); $('guidance').textContent = 'Show the whole first shelf row, then hold the camera steady.';
        status('Scan running. Talk to your agent and follow the next step.'); startMedia();
      } else if (m.type === 'audio') playAudio(m.data);
      else if (m.type === 'interrupted') stopPlayback();
      else if (m.type === 'transcript') transcript(m.speaker, m.text);
      else if (m.type === 'guidance') $('guidance').textContent = m.text;
      else if (m.type === 'finish_confirmation') {
        $('guidance').textContent = m.text;
        transcript('App',m.text);
        status('Still scanning. Confirm only if you want to finish the entire sweep.');
      }
      else if (m.type === 'action_result') {
        const text = m.saved ? m.message : m.reason || 'That action could not be saved.';
        $('save-receipt').textContent = text; $('save-receipt').hidden = false;
        $('save-receipt').classList.toggle('error',!m.ok);
        $('save-book').disabled = !ready || ended || !latestFrame;
        transcript('App',text); status(text,!m.ok);
      }
      else if (m.type === 'capture_stopped') beginFinish(false);
      else if (m.type === 'state') { render(m.packet); latestFrame = m.latest_frame; if (m.zone) syncZone(m.zone); }
      else if (m.type === 'frame_saved') { latestFrame = m.frame_ref; $('freeze').disabled = phase !== 'scanning'; $('save-book').disabled = phase !== 'scanning'; }
      else if (m.type === 'complete') { render(m.packet); status(m.summary); showDownloads(); }
      else if (m.type === 'error') { status(m.text, true); transcript('App',m.text); }
    };
    socket.onclose = () => {
      if (ws !== socket) return;
      ready = false; stopCapture(); clearInterval(pollTimer); pollTimer = null;
      $('start').disabled = false;
      if (phase !== 'review') {
        setPhase('review'); showDownloads();
        $('results-title').textContent = 'Your connection ended';
        $('results-note').textContent = 'The saved capture may be incomplete. Review it or start a new room.';
        $('camera-placeholder-title').textContent = 'Camera and microphone are off';
        $('camera-placeholder-detail').textContent = 'The connection ended. Saved evidence remains available.';
        status('The live connection ended. Your captured evidence has been saved.', true);
      }
      refresh();
    };
    socket.onerror = () => status('The live connection is unavailable. Check model access and your free-tier quota.', true);
    pollTimer = setInterval(refresh,5000); status('Camera ready. Connecting to your live agent…');
  } catch (e) {
    await closeMedia(); setPhase('prepare'); status(mediaError(e), true); $('start').disabled = false;
  } finally { starting = false; }
}

function startMedia() {
  inputNode = ctx.createMediaStreamSource(stream); processor = ctx.createScriptProcessor(4096,1,1);
  muteGain = ctx.createGain(); muteGain.gain.value = 0;
  processor.onaudioprocess = event => { if (ready && !ended) send({type:'audio',data:encode(pcm16(event.inputBuffer.getChannelData(0),ctx.sampleRate))}); };
  inputNode.connect(processor); processor.connect(muteGain); muteGain.connect(ctx.destination);
  const canvas = document.createElement('canvas'), c = canvas.getContext('2d');
  frameTimer = setInterval(() => {
    if (!ready || ended || !ws || ws.bufferedAmount > 2_000_000) return;
    const video = $('camera'); if (!video.videoWidth) return;
    const scale = Math.min(1,1920 / video.videoWidth);
    canvas.width = Math.round(video.videoWidth * scale); canvas.height = Math.round(video.videoHeight * scale);
    c.drawImage(video,0,0,canvas.width,canvas.height);
    send({type:'frame',data:canvas.toDataURL('image/jpeg',.92).split(',')[1]});
  },1000);
}

function drawCalibration() {
  const c = $('calibration').getContext('2d'); c.drawImage(calImage,0,0);
  c.fillStyle = '#f04438'; c.strokeStyle = '#f04438'; c.lineWidth = 3;
  points.forEach((p,i) => { c.beginPath(); c.arc(p[0],p[1],8,0,Math.PI * 2); c.fill(); c.font = '24px sans-serif'; c.fillText(String(i + 1),p[0] + 10,p[1]); });
  if (points.length > 1) { c.beginPath(); c.moveTo(...points[0]); points.slice(1).forEach(p => c.lineTo(...p)); if (points.length === 4) c.closePath(); c.stroke(); }
  const next = ['top left','top right','bottom right','bottom left'][points.length];
  $('corners').textContent = points.length === 4 ? 'Four corners selected. Save this scale reference.' : `${points.length} of 4 corners selected. Click the ${next} corner next.`;
  $('calibrate').disabled = points.length !== 4 || phase !== 'scanning';
}

for (let i = 1; i <= 12; i++) $('row-select').add(new Option('Row ' + i,String(i)));
$('shelf-select').onchange = chooseLocation; $('row-select').onchange = chooseLocation;
$('next-row').onclick = () => {
  const next = Number($('row-select').value) + 1;
  if (![...$('row-select').options].some(o => o.value === String(next))) $('row-select').add(new Option('Row ' + next,String(next)));
  $('row-select').value = String(next); chooseLocation();
};
$('start').onclick = start; $('stop').onclick = stopAll; $('stop-result').onclick = stopAll;
$('new-scan').onclick = async () => { await closeMedia(); setPhase('prepare'); $('start').disabled = false; status('Choose your country, then start a new room. Previous evidence remains saved.'); $('start').focus(); };
function beginFinish(notify = true) {
  if (ended) return;
  ended = true; updateTimer(); stopCapture(); setPhase('processing'); if (notify) send({type:'finish'});
  $('camera-placeholder-title').textContent = 'Your scan is saved';
  $('camera-placeholder-detail').textContent = 'Identification and source checks are finishing. The voice summary will follow.';
  status('Sweep ended. Preparing your packet. Camera and microphone are now off.');
}
$('finish').onclick = () => beginFinish(true);
$('brief-mode').onchange = () => { stopPlayback(); send({type:'guidance_mode',mode:$('brief-mode').checked ? 'brief' : 'guided'}); };
$('book-form').onsubmit = event => {
  event.preventDefault();
  const title = $('book-title').value.trim();
  if (!title || !ready || ended || !latestFrame) { status('Start the camera and hold the book in view before saving a title.',true); return; }
  send({type:'register_book',title,author:$('book-author').value.trim(),ref_id:$('book-target').value});
  $('save-book').disabled = true; $('save-receipt').textContent = 'Saving your title…'; $('save-receipt').hidden = false;
};
$('inspect').onclick = () => { send({type:'inspect'}); $('guidance').textContent = 'Checking the latest saved view. Keep this shelf steady.'; };
$('setzone').onclick = () => { const zone = $('zone').value.trim(); if (!/^[a-zA-Z0-9_-]{1,60}$/.test(zone)) { status('Use a short shelf label with letters, numbers, dashes or underscores.',true); return; } syncZone(zone); send({type:'zone',zone}); };
$('send').onclick = () => { const text = $('text').value.trim(); if (text) { send({type:'text',text}); transcript('You',text); $('text').value = ''; } };
$('text').onkeydown = e => { if (e.key === 'Enter') $('send').click(); };
$('plane').onchange = () => { $('item-control').hidden = $('plane').value !== 'item'; };
$('freeze').onclick = () => {
  if (!latestFrame) return;
  calFrame = latestFrame; calZone = $('zone').value.trim(); points = []; calImage = new Image();
  calImage.onload = () => { $('calibration').width = calImage.naturalWidth; $('calibration').height = calImage.naturalHeight; $('calibration').hidden = false; drawCalibration(); };
  calImage.src = `/api/sweeps/${sid}/files/${calFrame}`;
};
$('calibration').onclick = e => {
  if (!calImage || phase !== 'scanning') return;
  if (points.length === 4) points = [];
  const rect = e.currentTarget.getBoundingClientRect();
  points.push([(e.clientX - rect.left) * e.currentTarget.width / rect.width,(e.clientY - rect.top) * e.currentTarget.height / rect.height]); drawCalibration();
};
$('calibrate').onclick = async () => {
  try {
    const plane = $('plane').value;
    const result = await api(`/api/sweeps/${sid}/calibrate`, {plane,zone:plane === 'item' ? $('itemid').value.trim() : calZone,frame_ref:calFrame,corners:points,width_cm:Number($('refw').value),height_cm:Number($('refh').value),reference_description:$('refdesc').value});
    render(result.packet); $('corners').textContent = 'Scale saved. Its dimensions and frame are retained as evidence.';
  } catch (e) { $('corners').textContent = e.message; }
};
$('compare').onclick = async () => {
  $('compare').disabled = true; $('comparison').textContent = 'Checking the same ten books in the second market…';
  try {
    const country = $('second').value;
    const r = await api(`/api/sweeps/${sid}/second-country`, {country,currency:currencies[country]});
    $('comparison').textContent = r.complete ? 'Both values are verified for ten books. Download the packet again to include this comparison.' : 'Ten books checked. Some prices are unknown. Download the packet again to include the incomplete comparison and notes.';
  } catch (e) { $('comparison').textContent = e.message; }
  finally { $('compare').disabled = lastPacket?.status !== 'ready_for_review' || lastPacket?.totals.books_identified < 10; }
};

$('access-form').onsubmit = async event => {
  event.preventDefault(); $('unlock').disabled = true;
  try {
    await api('/api/unlock',{access_code:$('access-code').value});
    $('access-code').value = '';
    applyHealth(await api('/api/health'));
  } catch (e) { $('access-message').textContent = e.message; }
  finally { $('unlock').disabled = false; }
};

api('/api/health').then(applyHealth).catch(() => { $('health').textContent = 'Server unavailable'; $('health').classList.add('error'); status('The app server is unavailable. Wait a moment, then reload this page.',true); });
