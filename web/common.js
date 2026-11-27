'use strict';
window.GridGIS={
 colors:{High:'#c45140',Medium:'#c6942c',Low:'#258777',Unverified:'#7b8793',normal:'#258777',alert:'#c6942c',warning:'#e58431',danger:'#c45140',unknown:'#7b8793'},
 severity:{normal:0,alert:35,warning:70,danger:100},
 escape(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));},
 format(value,digits=0){return value==null||!Number.isFinite(Number(value))?'—':Number(value).toLocaleString('en-MY',{maximumFractionDigits:digits});},
 date(value){return value?new Date(value).toLocaleString('en-MY',{timeZone:'Asia/Kuala_Lumpur',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})+' MYT':'Unavailable';},
 async get(name){const r=await fetch('data/'+name,{cache:'no-cache'});if(!r.ok)throw new Error(name+': HTTP '+r.status);return r.json();},
 fresh(s,config){const age=(Date.now()-Date.parse(s.observed_at))/60000;return !!s.online&&Object.hasOwn(this.severity,s.observed_status)&&age>=-5&&age<=config.max_observation_age_minutes;},
 classify(v){return v==null?'Unverified':v>=65?'High':v>=35?'Medium':'Low';},
 reconcile(assets,stations,config){
  const byId=new Map();stations.features.forEach(f=>{const p=f.properties;p.fresh=this.fresh(p,config);p.status=p.fresh?p.observed_status:'unknown';byId.set(String(p.internal_id),p);});
  assets.features.forEach(f=>{const p=f.properties;const nearby=String(p.nearby_station_ids??p.station_ids??'').split(';').map(id=>byId.get(id)).filter(Boolean);const fresh=nearby.filter(s=>s.fresh);const worst=fresh.sort((a,b)=>this.severity[b.status]-this.severity[a.status])[0];p.fresh_station_count=fresh.length;p.live_status=worst?.status??'unknown';p.worst_station=worst?.name??null;p.exposure_score=worst&&p.static_score!=null?Math.round((config.exposure_static_weight*p.static_score+config.exposure_live_weight*this.severity[worst.status])*100)/100:null;p.exposure_class=this.classify(p.exposure_score);p.coverage=worst?'live + terrain':'terrain only; no fresh nearby station';});
 },
 basemaps(map){
  const credit='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
  const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:credit,maxZoom:19});
  const topo=L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{attribution:credit+' | map: <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA); elevation: SRTM',maxZoom:17});
  const blank=L.layerGroup();osm.addTo(map);return {'Streets / OSM':osm,'Terrain / OpenTopoMap':topo,'Minimal canvas / no tiles':blank};
 },
 lineStyle(f){const v=f.properties.voltage_kv;return {color:v==null?'#8d9aa6':v>=132?'#294c70':v>=33?'#678eae':'#92a7b8',weight:v>=132?2.2:1.3,opacity:.8};},
 pill(label){return `<span class="pill ${this.escape(label)}">${this.escape(label)}</span>`;},
 footer(){const el=document.getElementById('footer');if(!el)return;el.innerHTML=`<div class="footer-head"><strong>Selangor Grid Flood Exposure Monitor</strong><span>Python · QGIS · Leaflet · Public data</span></div><p>OSM grid assets are a proxy, not an official TNB inventory. Public JPS readings are not an endorsement. This project is not an official warning system.</p><p>Assets & waterways: © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>, ODbL 1.0, via <a href="https://download.geofabrik.de/asia/malaysia-singapore-brunei.html">Geofabrik</a>. River readings: <a href="https://infobanjirjps.selangor.gov.my/">JPS Selangor</a> (public access; open licence unverified). Districts: <a href="https://www.geoboundaries.org/">geoBoundaries / citypopulation.de</a>, CC BY 3.0; state boundary: OSM/Wambacher, ODbL. Population: <a href="https://www.worldpop.org/">WorldPop, University of Southampton</a>, CC BY 4.0. Weather: <a href="https://developer.data.gov.my/realtime-api/weather">MET Malaysia via data.gov.my</a>, CC BY 4.0. Historical records: JPS / <a href="https://archive.data.gov.my/data/dataset/rekod-kejadian-banjir-di-malaysia-dari-tahun-2000-hingga-2010">data.gov.my archive</a>, CC Attribution.</p><details><summary>Terrain attribution and technical notices</summary><p>Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.</p><p>Basemaps: © OpenStreetMap contributors / CARTO. Leaflet 1.9.4 (BSD-2-Clause), Leaflet.markercluster 1.5.3 (MIT), Chart.js 4.4.8 (MIT). Data accessed 27 November 2026; current snapshot times are shown above. See Methods & data for limitations.</p></details>`;},
 fail(error){console.error(error);const el=document.getElementById('loadingError');if(el){el.hidden=false;el.textContent='Could not load the GIS snapshot. '+error.message+'. Serve this folder over HTTP and check the data files; no substitute data is shown.';}}
};
GridGIS.footer();
'use strict';
window.GridGIS={
 colors:{High:'#c45140',Medium:'#c6942c',Low:'#258777',Unverified:'#7b8793',normal:'#258777',alert:'#c6942c',warning:'#e58431',danger:'#c45140',unknown:'#7b8793'},
 severity:{normal:0,alert:35,warning:70,danger:100},
 escape(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));},
 format(value,digits=0){return value==null||!Number.isFinite(Number(value))?'—':Number(value).toLocaleString('en-MY',{maximumFractionDigits:digits});},
 date(value){return value?new Date(value).toLocaleString('en-MY',{timeZone:'Asia/Kuala_Lumpur',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})+' MYT':'Unavailable';},
 async get(name){const r=await fetch('data/'+name,{cache:'no-cache'});if(!r.ok)throw new Error(name+': HTTP '+r.status);return r.json();},
 fresh(s,config){const age=(Date.now()-Date.parse(s.observed_at))/60000;return !!s.online&&Object.hasOwn(this.severity,s.observed_status)&&age>=-5&&age<=config.max_observation_age_minutes;},
 classify(v){return v==null?'Unverified':v>=65?'High':v>=35?'Medium':'Low';},
 reconcile(assets,stations,config){
  const byId=new Map();stations.features.forEach(f=>{const p=f.properties;p.fresh=this.fresh(p,config);p.status=p.fresh?p.observed_status:'unknown';byId.set(String(p.internal_id),p);});
  assets.features.forEach(f=>{const p=f.properties;const nearby=String(p.nearby_station_ids??p.station_ids??'').split(';').map(id=>byId.get(id)).filter(Boolean);const fresh=nearby.filter(s=>s.fresh);const worst=fresh.sort((a,b)=>this.severity[b.status]-this.severity[a.status])[0];p.fresh_station_count=fresh.length;p.live_status=worst?.status??'unknown';p.worst_station=worst?.name??null;p.exposure_score=worst&&p.static_score!=null?Math.round((config.exposure_static_weight*p.static_score+config.exposure_live_weight*this.severity[worst.status])*100)/100:null;p.exposure_class=this.classify(p.exposure_score);p.coverage=worst?'live + terrain':'terrain only; no fresh nearby station';});
 },
 basemaps(map){
  const credit='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
  const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:credit,maxZoom:19});
  const topo=L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{attribution:credit+' | map: <a href="https://opentopomap.org">OpenTopoMap</a> (CC-BY-SA); elevation: SRTM',maxZoom:17});
  const blank=L.layerGroup();osm.addTo(map);return {'Streets / OSM':osm,'Terrain / OpenTopoMap':topo,'Minimal canvas / no tiles':blank};
 },
 lineStyle(f){const v=f.properties.voltage_kv;return {color:v==null?'#8d9aa6':v>=132?'#294c70':v>=33?'#678eae':'#92a7b8',weight:v>=132?2.2:1.3,opacity:.8};},
 pill(label){return `<span class="pill ${this.escape(label)}">${this.escape(label)}</span>`;},
 footer(){const el=document.getElementById('footer');if(!el)return;el.innerHTML=`<div class="footer-head"><strong>Selangor Grid Flood Exposure Monitor</strong><span>Python · QGIS · Leaflet · Public data</span></div><p>OSM grid assets are a proxy, not an official TNB inventory. Public JPS readings are not an endorsement. This project is not an official warning system.</p><p>Assets & waterways: © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>, ODbL 1.0, via <a href="https://download.geofabrik.de/asia/malaysia-singapore-brunei.html">Geofabrik</a>. River readings: <a href="https://infobanjirjps.selangor.gov.my/">JPS Selangor</a> (public access; open licence unverified). Districts: <a href="https://www.geoboundaries.org/">geoBoundaries / citypopulation.de</a>, CC BY 3.0; state boundary: OSM/Wambacher, ODbL. Population: <a href="https://www.worldpop.org/">WorldPop, University of Southampton</a>, CC BY 4.0. Weather: <a href="https://developer.data.gov.my/realtime-api/weather">MET Malaysia via data.gov.my</a>, CC BY 4.0. Historical records: JPS / <a href="https://archive.data.gov.my/data/dataset/2852abee-4440-4c98-ba14-105d5388065f">data.gov.my archive</a>, CC Attribution.</p><details><summary>Terrain attribution and technical notices</summary><p>Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.</p><p>Basemaps: © OpenStreetMap contributors; OpenTopoMap (CC-BY-SA), elevation SRTM. Leaflet 1.9.4 (BSD-2-Clause), Leaflet.markercluster 1.5.3 (MIT), Chart.js 4.4.8 (MIT). Data accessed 27 November 2026; current snapshot times are shown above. See Methods & data for limitations.</p></details>`;},
 fail(error){console.error(error);const el=document.getElementById('loadingError');if(el){el.hidden=false;el.textContent='Could not load the GIS snapshot. '+error.message+'. Serve this folder over HTTP and check the data files; no substitute data is shown.';}}
};
GridGIS.footer();
