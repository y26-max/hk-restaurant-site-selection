function createColoredMarker(color) {
    const size = 8;

    return L.divIcon({
        className: 'custom-marker',
        html: `
            <div style="
                box-sizing: border-box;
                background-color: ${color};
                width: ${size}px;
                height: ${size}px;
                border-radius: 50%;
                border: 1px solid white;
            "></div>
        `,
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
        popupAnchor: [0, -size / 2],
    });
}

const MARKER_COLORS = {
    shop: '#2563EB',
    competitor: '#DC2626',
    transport: '#16A34A',
    commercial: '#EA580C',
};

function createShopMarker(shop, onClick) {
    const marker = L.marker([shop.latitude, shop.longitude], {
        icon: createColoredMarker(MARKER_COLORS.shop),
        title: shop.name,
    });
    if (onClick) marker.on('click', () => onClick(shop));
    return marker;
}

function createCompetitorMarker(competitor) {
    return L.marker([competitor.latitude, competitor.longitude], {
        icon: createColoredMarker(MARKER_COLORS.competitor),
        title: competitor.name,
    });
}

function createFacilityMarker(facility) {
    const transport = ['mtr_station', 'bus_stop'].includes(facility.facility_type);
    return L.circleMarker([facility.latitude, facility.longitude], {
        radius: 3.5,
        color: '#FFFFFF', weight: 1, fillOpacity: 0.9,
        fillColor: transport ? MARKER_COLORS.transport : MARKER_COLORS.commercial,
    });
}

function buildShopPopup(shop) {
    const psf = shop.rent_per_sqft ? shop.rent_per_sqft.toFixed(2) : '-';
    return `
        <div class="text-sm min-w-[200px]">
            <h3 class="font-bold text-base mb-1">${shop.name}</h3>
            <p class="text-gray-600 mb-1">${shop.address}</p>
            <p class="text-gray-600 mb-2">${shop.district ? shop.district.name_zh : ''}</p>
            <div class="grid grid-cols-2 gap-x-4 gap-y-1 mb-3">
                <div><span class="text-gray-500">Area</span> <span class="font-semibold">${shop.area_sqft} sqft</span></div>
                <div><span class="text-gray-500">Type</span> <span class="font-semibold">${shop.shop_type}</span></div>
                <div><span class="text-gray-500">Monthly Rent</span> <span class="font-semibold text-red-600">HK$${Number(shop.monthly_rent).toLocaleString('en-HK')}</span></div>
                <div><span class="text-gray-500">Per sq ft</span> <span class="font-semibold">HK$${psf}</span></div>
                <div class="col-span-2"><span class="text-gray-500">Nearby Restaurants</span> <span class="font-semibold">${shop.nearby_competitors || 0} restaurants</span></div>
            </div>
            <div class="flex space-x-2">
                <a href="/projects/create" target="_blank" class="flex-1 text-center bg-blue-600 text-white py-1 rounded text-xs">Create Project</a>
                <button onclick="addToFavorite(${shop.id})" class="flex-1 bg-red-600 text-white py-1 rounded text-xs">Save</button>
            </div>
        </div>
    `;
}