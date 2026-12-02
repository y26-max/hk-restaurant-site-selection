async function loadRentAnalysis() {
    const res = await fetchAPI('/api/rent/compare/districts');
    if (!res.ok) return;
    const data = await res.json();

    new Chart(document.getElementById('districtRentChart'), {
        type: 'bar',
        data: {
            labels: data.map(d => d.avg_rent_per_sqft == null ? `${d.name_zh} (No samples)` : d.name_zh),
            datasets: [
                { label: 'Average Rent per sq ft', data: data.map(d => d.avg_rent_per_sqft), backgroundColor: 'rgba(37,99,235,0.7)' },
                { label: 'Minimum Rent per sq ft', data: data.map(d => d.min_rent_per_sqft), backgroundColor: 'rgba(16,185,129,0.5)' },
                { label: 'Maximum Rent per sq ft', data: data.map(d => d.max_rent_per_sqft), backgroundColor: 'rgba(239,68,68,0.5)' },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } },
        },
    });

        const areaRes = await fetchAPI('/api/rent/compare/areas');

    if (areaRes.ok) {
        const areaData = await areaRes.json();

        new Chart(document.getElementById('areaRentChart'), {
            type: 'bar',
            data: {
                labels: areaData.map(row => [
                    row.range,
                    `n = ${row.count}`,
                ]),
                datasets: [
                    {
                        label: 'Average Monthly Asking Rent',
                        data: areaData.map(row => row.avg_monthly_rent),
                        backgroundColor: 'rgba(37, 99, 235, 0.72)',
                        yAxisID: 'monthlyRent',
                    },
                    {
                        label: 'Average Rent per sq ft',
                        data: areaData.map(row => row.avg_rent_per_sqft),
                        backgroundColor: 'rgba(245, 158, 11, 0.75)',
                        yAxisID: 'unitRent',
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    monthlyRent: {
                        position: 'left',
                        beginAtZero: true,
                        title: { display: true, text: 'Average Monthly Asking Rent (HK$/month)' },
                    },
                    unitRent: {
                        position: 'right',
                        beginAtZero: true,
                        title: { display: true, text: 'Average Rent per sq ft (HK$/sq ft/month)' },
                        grid: { drawOnChartArea: false },
                    },
                },
            },
        });
    }
    
    
    const districtRes = await fetchAPI('/api/search/districts');
    if (districtRes.ok) {
        const districts = await districtRes.json();
        document.getElementById('budgetDistrict').innerHTML = districts.map(d =>
            `<option value="${d.id}">${d.name_zh}</option>`
        ).join('');
    }
}

async function runBudgetCompare() {
    const districtId = document.getElementById('budgetDistrict').value;
    const monthlyBudget = parseFloat(document.getElementById('budgetRent').value);
    const area = parseFloat(document.getElementById('budgetArea').value);
    const res = await fetchAPI('/api/rent/budget-compare', {
        method: 'POST',
        body: { district_id: parseInt(districtId), monthly_budget: monthlyBudget, area_sqft: area },
    });
    const resultDiv = document.getElementById('budgetResult');
    if (!res.ok) {
        const error = await res.json().catch(() => ({}));
        resultDiv.textContent = typeof error.detail === 'string' ? error.detail : 'Comparison failed.';
        return;
    }
    const r = await res.json();
    resultDiv.innerHTML = `
        <p>District: ${r.district_name}</p>
        <p>Your Budget per sq ft: HK$${r.budget_per_sqft}</p>
        <p>Market Average per sq ft: HK$${r.market_avg_per_sqft}</p>
        <p>Market Average Monthly Rent: HK$${Number(r.market_avg_monthly_rent).toLocaleString('en-HK')}</p>
        <p class="${r.budget_sufficient ? 'text-green-600' : 'text-red-600'} font-semibold">
            ${r.budget_sufficient ? 'Within Budget' : 'Over Budget'} (Difference HK$${Number(r.difference).toLocaleString('en-HK')})
        </p>
    `;
}