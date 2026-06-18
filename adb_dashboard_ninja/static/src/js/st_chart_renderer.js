/** @odoo-module **/

import { Component, onMounted, onWillUnmount, onWillUpdateProps, useRef } from "@odoo/owl";

/**
 * Renders Chart.js charts inside dashboard items.
 */
export class StChartRenderer extends Component {
    static template = "adb_dashboard_ninja.ChartRenderer";
    static props = {
        item: Object,
    };

    setup() {
        this.canvasRef = useRef("canvas");
        this.chart = null;
        onMounted(() => this.renderChart());
        onWillUpdateProps(() => this.renderChart());
        onWillUnmount(() => this.destroyChart());
    }

    destroyChart() {
        if (this.chart) {
            this.chart.destroy();
            this.chart = null;
        }
    }

    renderChart() {
        this.destroyChart();
        const canvas = this.canvasRef.el;
        if (!canvas || !window.Chart) {
            return;
        }
        const item = this.props.item;
        const data = item.data || { labels: [], datasets: [] };
        const chartType = item.chart_type || "bar";
        const isHorizontal = item.type === "horizontal_bar";
        const isFunnel = item.type === "funnel_chart";

        const config = {
            type: chartType,
            data: {
                labels: data.labels || [],
                datasets: (data.datasets || []).map((ds) => ({
                    ...ds,
                    borderWidth: 2,
                    tension: item.type === "line_chart" || item.type === "area_chart" ? 0.3 : 0,
                })),
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: isHorizontal ? "y" : "x",
                plugins: {
                    legend: { display: item.show_legend !== false },
                    datalabels: { display: item.show_data_labels || false },
                },
                scales: isFunnel || chartType === "pie" || chartType === "doughnut" || chartType === "polarArea" || chartType === "radar"
                    ? {}
                    : {
                          x: { grid: { display: !isHorizontal } },
                          y: { beginAtZero: true, grid: { display: isHorizontal } },
                      },
            },
        };
        if (isFunnel) {
            config.options.indexAxis = "y";
        }
        this.chart = new window.Chart(canvas.getContext("2d"), config);
    }
}
