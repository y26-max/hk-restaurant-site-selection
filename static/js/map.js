let map;
let layers = {
    shops: L.layerGroup(),
    competitors: L.layerGroup(),
    facilities: L.layerGroup(),
};

function initMap() {
    
    map = L.map('map', {preferCanvas: true}).setView([22.3193, 114.1694], 11);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 19,
    }).addTo(map);

    layers.shops.addTo(map);
    layers.competitors.addTo(map);
    layers.facilities.addTo(map);

    const overlayMaps = {
        "Candidate Premises": layers.shops,
        "OSM Restaurants": layers.competitors,
        "Nearby Amenities": layers.facilities,
    };
    L.control.layers(null, overlayMaps, { collapsed: false }).addTo(map);
}

function clearLayers() {
    layers.shops.clearLayers();
    layers.competitors.clearLayers();
    layers.facilities.clearLayers();
}

function addShopMarkers(shops) {
    layers.shops.clearLayers();
    shops.forEach(shop => {
        const marker = createShopMarker(shop, (s) => {
            marker.bindPopup(buildShopPopup(s)).openPopup();
        });
        layers.shops.addLayer(marker);
    });
}

function addCompetitorMarkers(competitors) {
    layers.competitors.clearLayers();
    competitors.forEach(c => {
        const marker = createCompetitorMarker(c);
        const popup = document.createElement('div');
        const name = document.createElement('strong');
        name.textContent = c.name;
        const cuisine = document.createElement('div');
        cuisine.textContent = c.cuisine_type.split(';').join(' / ');
        const source = document.createElement('a');
        source.href = 'https://www.openstreetmap.org/copyright';
        source.textContent = '© OpenStreetMap contributors';
        popup.append(name, cuisine, source);
        marker.bindPopup(popup);
        layers.competitors.addLayer(marker);
    });
}

function addFacilityMarkers(facilities) {
    layers.facilities.clearLayers();
    facilities.forEach(f => {
        const marker = createFacilityMarker(f);
        const popup = document.createElement('div');
        const name = document.createElement('b');
        name.textContent = f.name;
        const type = document.createElement('div');
        type.textContent = ({bus_stop: 'Bus Stop', mtr_station: 'MTR Station', school: 'Education', office_building: 'Office Building', shopping_mall: 'Shopping Mall', residential: 'Residential Building'})[f.facility_type] || f.facility_type;
        popup.append(name, type);
        marker.bindPopup(popup);
        layers.facilities.addLayer(marker);
    });
}

function flyToDistrict(lat, lng, zoom = 13) {
    if (map) map.flyTo([lat, lng], zoom);
}

function fitBoundsToShops(shops) {
    if (!shops.length) return;
    const group = new L.featureGroup();
    shops.forEach(s => group.addLayer(L.marker([s.latitude, s.longitude])));
    map.fitBounds(group.getBounds().pad(0.1));
}

async function addToFavorite(shopId) {
    if (!isLoggedIn()) {
        showToast('Please sign in first.', 'error');
        return;
    }
    const res = await fetchAPI('/api/users/favorites', {
        method: 'POST',
        body: { shop_id: shopId },
    });
    if (res.ok) {
        showToast('Property saved.', 'success');
    } else {
        const err = await res.json();
        showToast(err.detail || 'Could not save this property.', 'error');
    }
}

document.addEventListener('DOMContentLoaded', initMap);