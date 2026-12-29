/**
 * heatmap.js — Confusion Heatmap chart using Chart.js
 * Reads chart data injected as a JSON variable by the template.
 */

document.addEventListener('DOMContentLoaded', () => {
  const canvas = document.getElementById('heatmap-chart');
  if (!canvas) return;

  // chartData is injected by the dashboard template as a global variable
  const data = window.CHART_DATA;
  if (!data || !data.labels || data.labels.length === 0) return;

  const ctx = canvas.getContext('2d');

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{
        label: 'Accuracy (%)',
        data: data.values,
        backgroundColor: data.colors,
        borderColor: data.colors.map(c => c + 'cc'),
        borderWidth: 1,
        borderRadius: 6,
        borderSkipped: false,
      }]
    },
    options: {
      indexAxis: 'y',   // Horizontal bar chart
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#1a1a35',
          borderColor: 'rgba(99,102,241,0.4)',
          borderWidth: 1,
          titleColor: '#f1f5f9',
          bodyColor: '#94a3b8',
          padding: 12,
          cornerRadius: 8,
          callbacks: {
            title: (items) => {
              const idx = items[0].dataIndex;
              return `${data.labels[idx]} · ${data.topics[idx]}`;
            },
            label: (item) => {
              const pct = item.raw;
              const status = pct >= 75 ? '🟢 Strong' : pct >= 50 ? '🟡 Average' : '🔴 Weak';
              return ` ${pct}%  ${status}`;
            }
          }
        }
      },
      scales: {
        x: {
          min: 0, max: 100,
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: {
            color: '#475569',
            callback: v => `${v}%`,
            font: { family: 'Outfit', size: 12 }
          },
          border: { color: 'rgba(255,255,255,0.07)' }
        },
        y: {
          grid: { display: false },
          ticks: {
            color: '#94a3b8',
            font: { family: 'Outfit', size: 13, weight: '500' },
          },
          border: { color: 'rgba(255,255,255,0.07)' }
        }
      },
      animation: {
        duration: 900,
        easing: 'easeOutQuart',
      }
    }
  });
});
