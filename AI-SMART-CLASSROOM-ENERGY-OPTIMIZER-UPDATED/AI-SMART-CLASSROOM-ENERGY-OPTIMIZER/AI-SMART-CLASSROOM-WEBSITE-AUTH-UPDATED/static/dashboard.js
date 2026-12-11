let powerChart=null,tempChart=null;
const fmt=(v,d=1)=>v===null||v===undefined?'—':Number(v).toFixed(d);
const safe=(v)=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function switchCell(id,isOn,kind){
 if(!id)return '<span class="switch-label">N/A</span>';
 return `<div class="switch-wrap"><input class="device-switch" type="checkbox" aria-label="Toggle ${kind}" data-appliance="${id}" ${Number(isOn)?'checked':''} onchange="setAppliance(this)"><span class="switch-label">${Number(isOn)?'ON':'OFF'}</span></div>`;
}
async function setAppliance(el){
 const previous=!el.checked;el.disabled=true;
 try{
  const res=await fetch('/api/appliance',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({appliance_id:Number(el.dataset.appliance),is_on:el.checked})});
  const data=await res.json();if(!res.ok)throw new Error(data.error||'Unable to save switch state');
  const label=el.parentElement.querySelector('.switch-label');label.textContent=el.checked?'ON':'OFF';
 }catch(err){el.checked=previous;alert(err.message)}finally{el.disabled=false}
}
function renderCharts(rooms){
 if(!window.Chart)return;
 const labels=rooms.map(r=>r.name),powers=rooms.map(r=>Number(r.power||0)),temps=rooms.map(r=>Number(r.temperature||0));
 const common={responsive:true,maintainAspectRatio:true,plugins:{legend:{display:false}},scales:{x:{ticks:{color:'#91a8c2'},grid:{color:'#ffffff0a'}},y:{ticks:{color:'#91a8c2'},grid:{color:'#ffffff12'}}}};
 if(powerChart)powerChart.destroy();if(tempChart)tempChart.destroy();
 powerChart=new Chart(document.getElementById('powerChart'),{type:'bar',data:{labels,datasets:[{label:'Power (W)',data:powers,backgroundColor:['#39d8ff','#628cff','#8d83ff','#39cba5'],borderRadius:7,borderSkipped:false}]},options:common});
 tempChart=new Chart(document.getElementById('tempChart'),{type:'line',data:{labels,datasets:[{label:'Temperature °C',data:temps,borderColor:'#ffad70',backgroundColor:'rgba(255,173,112,.12)',pointBackgroundColor:'#ffbd87',fill:true,tension:.38}]},options:common});
}
async function refreshDashboard(){
 try{
  const res=await fetch('/api/overview',{headers:{'Accept':'application/json'}});if(!res.ok)throw new Error('Overview API unavailable');
  const data=await res.json(),rooms=data.classrooms||[];
  document.getElementById('roomsCount').textContent=rooms.length;
  document.getElementById('occupied').textContent=rooms.filter(r=>Number(r.pir)===1).length;
  document.getElementById('energyToday').textContent=fmt(data.total_energy,3)+' kWh';
  document.getElementById('activeSensors').textContent=data.active_sensors??0;
  const latest=rooms.filter(r=>r.recorded_at).sort((a,b)=>String(b.recorded_at).localeCompare(String(a.recorded_at)))[0];
  document.getElementById('espStatus').textContent=data.active_sensors>0?'Telemetry received':'Waiting for ESP32 telemetry';
  document.getElementById('motionSummary').textContent=rooms.filter(r=>Number(r.pir)===1).length+' room(s) occupied';
  document.getElementById('environmentSummary').textContent=latest?fmt(latest.temperature)+'°C / '+fmt(latest.humidity)+'%':'No readings';
  document.getElementById('ldrSummary').textContent=latest?fmt(latest.ldr,0)+' sensor units':'No readings';
  document.getElementById('powerSummary').textContent=latest?fmt(latest.voltage)+' V · '+fmt(latest.current,2)+' A · '+fmt(latest.power)+' W':'No readings';
  document.getElementById('relaySummary').textContent=rooms.reduce((n,r)=>n+Number(r.light_is_on||0)+Number(r.fan_is_on||0),0)+' outputs ON';
  const tbody=document.getElementById('sensorRows');
  tbody.innerHTML=rooms.map(r=>`<tr><td class="room-name">${safe(r.name)}</td><td><span class="room-state ${Number(r.pir)?'on':'off'}">${Number(r.pir)?'MOTION':'EMPTY'}</span></td><td>${fmt(r.temperature)} °C</td><td>${fmt(r.humidity)}%</td><td>${r.ldr??'—'}</td><td>${fmt(r.power)} W</td><td>${switchCell(r.light_appliance_id,r.light_is_on,'light')}</td><td>${switchCell(r.fan_appliance_id,r.fan_is_on,'fan')}</td></tr>`).join('')||'<tr><td colspan="8" class="empty-state">No classrooms registered.</td></tr>';
  const alerts=data.alerts||[];document.getElementById('alertsList').innerHTML=alerts.length?alerts.map(a=>`<div class="alert"><b>${safe(a.classroom)}</b> · ${safe(a.message)} <small>${safe(a.created_at)} · ${safe(a.severity)}</small> <span class="status ${a.status==='Resolved'?'good':'bad'}">${safe(a.status)}</span></div>`).join(''):'<div class="empty-state">No energy wastage alerts recorded.</div>';
  renderCharts(rooms);
 }catch(e){console.error(e)}
}
if(document.getElementById('sensorRows')){refreshDashboard();setInterval(refreshDashboard,5000)}
function openRoomForm() {
    document.getElementById("roomForm").style.display = "block";
}

function closeRoomForm() {
    document.getElementById("roomForm").style.display = "none";
}

function previewRoomPhoto(event) {
    const file = event.target.files[0];

    if (file) {
        const preview = document.getElementById("roomPhotoPreview");
        preview.src = URL.createObjectURL(file);
        preview.style.display = "block";
    }
}

async function loadClassrooms() {
    const response = await fetch("/api/classrooms");
    const rooms = await response.json();

    const container = document.getElementById("classroomCards");

    container.innerHTML = "";

    rooms.forEach(room => {
        container.innerHTML += `
            <article class="classroom-card">
                <img src="${room.photo || '/static/images/classroom-placeholder.jpg'}"
                     alt="Classroom photo">

                <div class="classroom-info">
                    <h3>${room.room_name}</h3>
                    <p>Room: ${room.room_number}</p>
                    <p>Building: ${room.building}</p>
                    <p>Capacity: ${room.capacity}</p>
                    <p>Location: ${room.location || 'Not specified'}</p>
                </div>
            </article>
        `;
    });
}

function searchRooms() {
    const search = document.getElementById("roomSearch")
        .value.toLowerCase();

    document.querySelectorAll(".classroom-card").forEach(card => {
        card.style.display = card.innerText.toLowerCase()
            .includes(search) ? "" : "none";
    });
}

document.getElementById("addRoomForm").addEventListener("submit", async function(e) {
    e.preventDefault();

    const formData = new FormData(this);

    const response = await fetch("/api/classrooms", {
        method: "POST",
        body: formData
    });

    const result = await response.json();

    if (response.ok) {
        alert("Classroom added successfully!");
        this.reset();
        document.getElementById("roomPhotoPreview").style.display = "none";
        closeRoomForm();
        loadClassrooms();
    } else {
        alert(result.error || "Unable to add classroom.");
    }
});

loadClassrooms();
// Dashboard navigation: show one workspace at a time instead of a long scrolling page.
(function initDashboardTabs(){
  const buttons = document.querySelectorAll('.dashboard-tab');
  const panels = document.querySelectorAll('[data-dashboard-view]');
  if (!buttons.length || !panels.length) return;

  function showView(view) {
    panels.forEach(panel => {
      panel.hidden = panel.dataset.dashboardView !== view;
    });
    buttons.forEach(button => {
      const active = button.dataset.target === view;
      button.classList.toggle('active', active);
      button.setAttribute('aria-current', active ? 'page' : 'false');
    });
    if (view === 'analytics') {
      requestAnimationFrame(() => {
        if (powerChart) powerChart.resize();
        if (tempChart) tempChart.resize();
      });
    }
    sessionStorage.setItem('smartClassroomDashboardView', view);
  }

  buttons.forEach(button => button.addEventListener('click', () => {
    showView(button.dataset.target);
  }));

  // Start at Overview on every fresh dashboard visit.
  showView('overview');
})();
