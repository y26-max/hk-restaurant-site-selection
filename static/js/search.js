let districts = [];
let currentShops = [];

async function loadDistrictOptions() {
    const res = await fetchAPI('/api/search/districts');
    if (!res.ok) return;
    districts = await res.json();
    const select = document.getElementById('districtSelect');
    select.innerHTML = '<option value="">All 18 Districts</option>' + districts.map(d =>
        `<option value="${d.id}">${d.name_zh}</option>`
    ).join('');

    select.addEventListener('change', (e) => {
        const id = e.target.value;
        if (id) {
            const d = districts.find(x => x.id == id);
            if (d) flyToDistrict(d.latitude, d.longitude, 13);
        }
    });
}

async function performSearch() {
    const districtId = document.getElementById('districtSelect').value;
    const rentMax = document.getElementById('rentMax').value;
    const areaMin = document.getElementById('areaMin').value;
    const areaMax = document.getElementById('areaMax').value;

    const params = new URLSearchParams();
    if (districtId) params.set('district_id', districtId);
    if (rentMax) params.set('rent_max', rentMax);
    if (areaMin) params.set('area_min', areaMin);
    if (areaMax) params.set('area_max', areaMax);
    params.set('limit', 200);

    const [shopsRes, compRes, facRes] = await Promise.all([
        fetchAPI(`/api/search/shops?${params.toString()}`),
        districtId ? fetchAPI(`/api/search/competitors?district_id=${districtId}&limit=200`) : Promise.resolve({ ok: false }),
        fetchMapFacilities(districtId),
    ]);

    if (shopsRes.ok) {
        currentShops = await shopsRes.json();
        addShopMarkers(currentShops);
        renderResultList(currentShops);
        if (currentShops.length) fitBoundsToShops(currentShops);
    }

    if (compRes.ok) {
        const competitors = await compRes.json();
        addCompetitorMarkers(competitors);
    }

    if (facRes.ok) {
        const facilities = await facRes.json();
        addFacilityMarkers(facilities);
    }

    
    if (isLoggedIn()) {
        fetchAPI('/api/users/search-history', {
            method: 'POST',
            body: {
                query: districtId ? districts.find(d => d.id == districtId)?.name_zh : 'Map Search',
                filters: { rent_max: rentMax, area_min: areaMin, area_max: areaMax },
            },
        });
    }
}

function renderResultList(shops) {
    document.getElementById('resultCount').textContent = shops.length;
    const list = document.getElementById('resultList');
    if (!shops.length) {
        list.innerHTML = '<li class="text-gray-500">No premises match your filters.</li>';
        return;
    }
    list.innerHTML = shops.slice(0, 50).map(s => `
        <li class="border rounded p-2 hover:bg-blue-50 cursor-pointer" onclick="focusShop(${s.id})">
            <div class="font-semibold text-sm">${s.name}</div>
            <div class="text-xs text-gray-500">${s.area_sqft} sqft · HK$${Number(s.monthly_rent).toLocaleString('en-HK')}</div>
        </li>
    `).join('');
}

function focusShop(shopId) {
    const shop = currentShops.find(s => s.id === shopId);
    if (!shop) return;
    flyToDistrict(shop.latitude, shop.longitude, 17);
    
    const marker = createShopMarker(shop);
    marker.bindPopup(buildShopPopup(shop)).openPopup();
    layers.shops.addLayer(marker);
}

document.addEventListener('DOMContentLoaded', () => {
    loadDistrictOptions();
    document.getElementById('searchBtn').addEventListener('click', performSearch);
    
    setTimeout(performSearch, 500);
});

async function fetchMapFacilities(districtId) {
    if (!districtId) return { ok: false };

    const district = encodeURIComponent(districtId);

    const urls = [
        
        `/api/search/facilities?district_id=${district}&limit=200`,

        
        `/api/search/facilities?district_id=${district}&facility_type=mtr_station&limit=500`,
        `/api/search/facilities?district_id=${district}&facility_type=bus_stop&limit=500`,
    ];

    const responses = await Promise.all(
        urls.map(url => fetchAPI(url))
    );

    if (responses.some(response => !response.ok)) {
        throw new Error("Could not load map facilities.");
    }

    const groups = await Promise.all(
        responses.map(response => response.json())
    );

    
    const uniqueFacilities = new Map();

    groups.flat().forEach(facility => {
        uniqueFacilities.set(facility.id, facility);
    });

    const facilities = [...uniqueFacilities.values()];

    console.log("Map facility count:", facilities.length);
    console.log(
        "Bus stop count:",
        facilities.filter(
            facility => facility.facility_type === "bus_stop"
        ).length
    );

    return {
        ok: true,
        json: async () => facilities,
    };
}