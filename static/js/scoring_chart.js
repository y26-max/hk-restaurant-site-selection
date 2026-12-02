function renderRadarChart(canvasId, scores) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    new Chart(ctx, {
        type: 'radar',
        data: {
            labels: ['Population & Potential Customers', 'Transport Accessibility', 'Competition', 'Rent & Costs', 'Nearby Amenities'],
            datasets: [{
                label: 'Score',
                data: [
                    scores.population_score,
                    scores.traffic_score,
                    scores.competition_score,
                    scores.rent_score,
                    scores.facility_score,
                ],
                backgroundColor: 'rgba(37, 99, 235, 0.2)',
                borderColor: 'rgba(37, 99, 235, 1)',
                pointBackgroundColor: 'rgba(37, 99, 235, 1)',
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    beginAtZero: true,
                    max: 25,
                },
            },
        },
    });
}