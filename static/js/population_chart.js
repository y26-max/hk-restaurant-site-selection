async function loadPopulationAnalysis() {
    const res = await fetchAPI('/api/population/compare/districts');
    if (!res.ok) return;
    const data = await res.json();

    const labels = data.map(d => d.name_zh);
    const populations = data.map(d => d.total_population);
    const densities = data.map(d => d.population_density);

    new Chart(document.getElementById('populationChart'), {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                label: 'Total Population',
                data: populations,
                backgroundColor: 'rgba(37, 99, 235, 0.7)',
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } },
        },
    });

    new Chart(document.getElementById('densityChart'), {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                label: 'Population Density',
                data: densities,
                backgroundColor: 'rgba(22, 163, 74, 0.7)',
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: { y: { beginAtZero: true } },
        },
    });

    
    const ageRes = await fetchAPI('/api/population/compare/age-distribution');
    if (ageRes.ok) {
        const ageData = await ageRes.json();
        const ageGroups = ['Ages 0–14', 'Ages 15–24', 'Ages 25–44', 'Ages 45–64', 'Ages 65+'];
        new Chart(document.getElementById('ageChart'), {
            type: 'bar',
            data: {
                labels: ageData.map(d => d.name_zh),
                datasets: [
                    { label: ageGroups[0], data: ageData.map(d => d.age_0_14), backgroundColor: 'rgba(59,130,246,0.7)' },
                    { label: ageGroups[1], data: ageData.map(d => d.age_15_24), backgroundColor: 'rgba(16,185,129,0.7)' },
                    { label: ageGroups[2], data: ageData.map(d => d.age_25_44), backgroundColor: 'rgba(245,158,11,0.7)' },
                    { label: ageGroups[3], data: ageData.map(d => d.age_45_64), backgroundColor: 'rgba(239,68,68,0.7)' },
                    { label: ageGroups[4], data: ageData.map(d => d.age_65_plus), backgroundColor: 'rgba(139,92,246,0.7)' },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: { y: { beginAtZero: true, stacked: true }, x: { stacked: true } },
            },
        });
    }

    
    const incomeData = data.map(d => ({
        name: d.name_zh,
        income: d.median_household_income,
    })).sort((a, b) => b.income - a.income);  

    const incomeColors = [
        '#1e3a8a', '#1e40af', '#2563eb', '#3b82f6', '#60a5fa',
        '#0e7490', '#0891b2', '#06b6d4', '#22d3ee', '#67e8f9',
        '#065f46', '#059669', '#10b981', '#34d399', '#6ee7b7',
        '#92400e', '#b45309', '#d97706',
    ];

    new Chart(document.getElementById('incomePieChart'), {
        type: 'pie',
        data: {
            labels: incomeData.map(d => d.name),
            datasets: [{
                data: incomeData.map(d => d.income),
                backgroundColor: incomeColors,
                borderColor: '#fff',
                borderWidth: 1.5,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },  
                tooltip: {
                    callbacks: {
                        label: function(ctx) {
                            const val = ctx.parsed;
                            const total = ctx.dataset.data.reduce((a, b) => a + b, 0);
                            const pct = ((val / total) * 100).toFixed(1);
                            return `${ctx.label}: HK$ ${val.toLocaleString('en-HK')}/month (${pct}%)`;
                        },
                    },
                },
            },
        },
    });

    
    const totalIncome = incomeData.reduce((sum, d) => sum + d.income, 0);
    const legendBox = document.getElementById('incomeLegend');
    legendBox.innerHTML = incomeData.map((d, i) => {
        const pct = ((d.income / totalIncome) * 100).toFixed(1);
        return `
            <div class="flex items-center justify-between px-2 py-1 rounded hover:bg-gray-50">
                <span class="flex items-center gap-2">
                    <span class="inline-block w-3 h-3 rounded-sm" style="background:${incomeColors[i]}"></span>
                    <span class="font-medium">${d.name}</span>
                </span>
                <span class="text-gray-600">HK$ ${d.income.toLocaleString('en-HK')} <span class="text-gray-400">(${pct}%)</span></span>
            </div>`;
    }).join('');
}