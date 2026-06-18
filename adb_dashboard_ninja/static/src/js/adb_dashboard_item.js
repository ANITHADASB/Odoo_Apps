/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { StChartRenderer } from "./st_chart_renderer";

export class StDashboardItem extends Component {
    static template = "adb_dashboard_ninja.DashboardItem";
    static components = { StChartRenderer };
    static props = {
        item: Object,
        editMode: Boolean,
        dateFilterOptions: { type: Array, optional: true },
        onFilterChange: { type: Function, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            newTodo: "",
            showItemFilter: false,
            itemCustomFrom: "",
            itemCustomTo: "",
        });
    }

    get isChart() {
        const chartTypes = [
            "line_chart", "bar_chart", "horizontal_bar", "area_chart",
            "pie_chart", "doughnut_chart", "polar_area", "radar_chart",
            "scatter_chart", "funnel_chart",
        ];
        return chartTypes.includes(this.props.item.type);
    }

    get filterOptions() {
        return this.props.dateFilterOptions || [];
    }

    formatValue(value) {
        if (typeof value === "number") {
            if (Number.isInteger(value)) {
                return value.toLocaleString();
            }
            return value.toLocaleString(undefined, { maximumFractionDigits: 2 });
        }
        return value ?? "-";
    }

    async openRecords() {
        const item = this.props.item;
        if (!item.model) {
            return;
        }
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: item.name,
            res_model: item.model,
            views: [[false, "list"], [false, "form"]],
            domain: item.domain || [],
        });
    }

    toggleItemFilterPanel() {
        this.state.showItemFilter = !this.state.showItemFilter;
    }

    async onItemDateFilterChange(ev) {
        const dateFilter = ev.target.value;
        if (dateFilter === "custom") {
            this.state.showItemFilter = true;
            return;
        }
        await this.orm.call("adb.dashboard.item", "set_item_date_filter", [
            this.props.item.id,
            dateFilter,
        ]);
        this.state.showItemFilter = false;
        await this.props.onFilterChange?.();
    }

    async applyItemCustomFilter() {
        if (!this.state.itemCustomFrom || !this.state.itemCustomTo) {
            return;
        }
        await this.orm.call("adb.dashboard.item", "set_item_date_filter", [
            this.props.item.id,
            "custom",
            this.state.itemCustomFrom,
            this.state.itemCustomTo,
        ]);
        this.state.showItemFilter = false;
        await this.props.onFilterChange?.();
    }

    async toggleTodo(todoId) {
        await this.orm.call("adb.dashboard.item", "toggle_todo", [todoId]);
        await this.props.onFilterChange?.();
    }

    async addTodo(ev) {
        ev.preventDefault();
        const name = this.state.newTodo.trim();
        if (!name) {
            return;
        }
        await this.orm.call("adb.dashboard.item", "add_todo", [this.props.item.id, name]);
        this.state.newTodo = "";
        await this.props.onFilterChange?.();
    }

    async removeTodo(todoId) {
        await this.orm.call("adb.dashboard.item", "remove_todo", [todoId]);
        await this.props.onFilterChange?.();
    }
}
