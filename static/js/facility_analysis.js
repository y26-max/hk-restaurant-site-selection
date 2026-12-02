(() => {
    const map = L.map('facilityMap', {preferCanvas: true}).setView([22.32,114.17],11);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom:19, attribution:'&copy; OpenStreetMap contributors'
    }).addTo(map);
    const colors = {mtr_station:'#16a34a',bus_stop:'#0284c7',school:'#9333ea',office_building:'#d97706',shopping_mall:'#e11d48',residential:'#64748b'};
    const layers = new Map();
    let types = [], districts = [], requestNumber = 0;
    const status = document.getElementById('facilityStatus');
    const select = document.getElementById('facilityDistrict');
    const valid = f => f.latitude != null && f.longitude != null &&
        Number.isFinite(Number(f.latitude)) && Number.isFinite(Number(f.longitude)) &&
        Math.abs(Number(f.latitude))<=90 && Math.abs(Number(f.longitude))<=180;
    function textElement(tag,text) { const e=document.createElement(tag);e.textContent=text;return e; }
    function render(items) {
        const summary=document.getElementById('facilitySummary');summary.replaceChildren();
        const bounds=[];let missing=0;
        types.forEach(type => {
            const entries=items.filter(f=>f.facility_type===type.facility_type);
            const card=document.createElement('div');card.className='bg-gray-50 rounded-lg p-4 text-center';
            const count=textElement('div',String(entries.length));count.className='text-2xl font-bold';count.style.color=colors[type.facility_type];
            card.append(count,textElement('div',type.label));summary.append(card);
            const layer=layers.get(type.facility_type);layer.clearLayers();
            entries.forEach(f => {
                if(!valid(f)){missing++;return;}
                const pos=[Number(f.latitude),Number(f.longitude)];bounds.push(pos);
                const popup=document.createElement('div');
                const title=textElement('strong',f.name || 'Unnamed Facility');popup.append(title);
                [type.label,f.address || 'Address unavailable',`${pos[0].toFixed(6)}, ${pos[1].toFixed(6)}`].forEach(t=>popup.append(textElement('div',t)));
                L.circleMarker(pos,{radius:type.facility_type==='mtr_station'?5:3.5,color:'#fff',weight:1,fillColor:colors[type.facility_type],fillOpacity:.9}).bindPopup(popup).addTo(layer);
            });
        });
        if(bounds.length)map.fitBounds(bounds,{padding:[24,24],maxZoom:15});
        else { const d=districts.find(d=>String(d.id)===select.value);if(d&&valid(d))map.setView([d.latitude,d.longitude],13); }
        status.textContent=`Loaded ${bounds.length} valid points`+(missing?`; ${missing} records have invalid coordinates`:'');
    }
    async function load() {
        const token=++requestNumber;
        if(!select.value)return;
        status.textContent='Loading facilities…';
        try {
            const response=await fetchAPI(`/api/facilities/district/${encodeURIComponent(select.value)}`);
            if(!response.ok)throw new Error('Could not load facilities. Please try again.');
            const items=await response.json();if(token!==requestNumber)return;
            render(items);
        } catch(error){if(token===requestNumber)status.textContent=error.message;}
    }
    async function init() {
        try {
            const [dr,tr]=await Promise.all([fetchAPI('/api/search/districts'),fetchAPI('/api/facilities/types')]);
            if(!dr.ok||!tr.ok)throw new Error('Could not load districts or facility types. Please refresh.');
            districts=await dr.json();types=(await tr.json()).filter(t=>Object.hasOwn(colors,t.facility_type));
            districts.forEach(d=>{const o=textElement('option',d.name_zh);o.value=d.id;select.append(o);});
            const filters=document.getElementById('facilityFilters');
            types.forEach(t=>{
                const layer=L.layerGroup().addTo(map);layers.set(t.facility_type,layer);
                const label=document.createElement('label');label.className='inline-flex items-center gap-2 text-sm cursor-pointer';
                const input=document.createElement('input');input.type='checkbox';input.checked=true;
                input.addEventListener('change',()=>input.checked?map.addLayer(layer):map.removeLayer(layer));
                const dot=document.createElement('span');dot.style.cssText=`width:9px;height:9px;border-radius:50%;background:${colors[t.facility_type]}`;
                label.append(input,dot,document.createTextNode(t.label));filters.append(label);
            });
            if(districts.length){select.value=String(districts[0].id);await load();}
        }catch(error){status.textContent=error.message;}
    }
    document.getElementById('facilityLoad').addEventListener('click',load);
    select.addEventListener('change',load);
    init();
})();