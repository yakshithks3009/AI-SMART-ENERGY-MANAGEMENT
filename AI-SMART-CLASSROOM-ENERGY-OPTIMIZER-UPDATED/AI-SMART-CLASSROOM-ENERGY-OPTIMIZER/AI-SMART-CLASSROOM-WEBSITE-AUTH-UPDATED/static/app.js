let powerChart,tempChart;
function fmt(v,d=1){return v===null||v===undefined?'—':Number(v).toFixed(d)}
async function refresh(){
 try{
 const res=await fetch('/api/overview');if(!res.ok)return;const data=await res.json();const rooms=data.classrooms;
 document.getElementById('roomsCount').textContent=rooms.length;
 document.getElementById('occupied').textContent=rooms.filter(r=>Number(r.pir)===1).length;
 document.getElementById('energyToday').textContent=fmt(data.total_energy,3)+' kWh';
 document.getElementById('activeSensors').textContent=data.active_sensors;
 document.getElementById('sensorRows').innerHTML=rooms.map(r=>`<tr><td><b>${r.name}</b></td><td><span class="status ${r.pir?'good':'bad'}">${r.pir?'Occupied':'No motion'}</span></td><td>${fmt(r.temperature)} °C</td><td>${fmt(r.humidity)}%</td><td>${r.ldr??'—'}</td><td>${fmt(r.voltage)} V</td><td>${fmt(r.current,3)} A</td><td>${fmt(r.power)} W</td><td>${r.light_relay?'ON':'OFF'}</td><td>${r.fan_relay?'ON':'OFF'}</td><td>${r.recorded_at||'No data'}</td></tr>`).join('');
 const labels=rooms.map(r=>r.name), powers=rooms.map(r=>Number(r.power||0)),temps=rooms.map(r=>Number(r.temperature||0));
 if(window.Chart){if(powerChart)powerChart.destroy();if(tempChart)tempChart.destroy();powerChart=new Chart(document.getElementById('powerChart'),{type:'bar',data:{labels,datasets:[{label:'Power (W)',data:powers,borderRadius:7,backgroundColor:'#4e7bea'}]},options:{plugins:{legend:{display:false}},scales:{y:{beginAtZero:true}}}});tempChart=new Chart(document.getElementById('tempChart'),{type:'line',data:{labels,datasets:[{label:'Temperature °C',data:temps,borderColor:'#13a47a',backgroundColor:'#13a47a22',fill:true,tension:.35}]},options:{plugins:{legend:{display:false}},scales:{y:{beginAtZero:false}}}});}
 document.getElementById('alertsList').innerHTML=data.alerts.length?data.alerts.map(a=>`<div class="alert"><span><b>${a.classroom}</b> · ${a.message}<br><small>${a.created_at} · ${a.severity}</small></span><span class="status ${a.status==='Resolved'?'good':'bad'}">${a.status}</span></div>`).join(''):'No recorded wastage alerts.';
 }catch(e){console.error(e)}
}
if(document.getElementById('sensorRows')){refresh();setInterval(refresh,5000)}
