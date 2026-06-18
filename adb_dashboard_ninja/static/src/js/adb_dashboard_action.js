/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { debounce } from "@web/core/utils/timing";
import { Layout } from "@web/search/layout";
import { Component, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { StDashboardItem } from "./adb_dashboard_item";

class StDashboardAction extends Component {
    static template = "adb_dashboard_ninja.DashboardAction";
    static components = { Layout, StDashboardItem };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.gridRef = useRef("grid");
        this.refreshTimer = null;
        this.grid = null;

        this.state = useState({
            loading: true,
            config: null,
            dateFilter: null,
            customDateFrom: null,
            customDateTo: null,
            editMode: false,
        });

        this.debouncedSaveLayout = debounce(() => this.saveLayout(), 400);

        useEffect(
            () => {
                if (this.state.loading || !this.state.config?.items?.length) {
                    return;
                }
                if (!this.grid) {
                    this.initGridStack();
                } else {
                    this.grid.setStatic(!this.state.editMode);
                }
            },
            () => [
                this.state.loading,
                this.state.editMode,
                this.state.config?.items?.map((item) => item.id).join(","),
            ]
        );

        onWillUnmount(() => {
            this.clearRefreshTimer();
            this.destroyGrid();
        });

        this.loadDashboard();
    }

    get display() {
        return { controlPanel: {} };
    }

    get boardId() {
        return this.props.action?.params?.board_id || this.props.board_id;
    }

    get isCustomFilter() {
        return this.state.dateFilter === "custom";
    }

    clearRefreshTimer() {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
            this.refreshTimer = null;
        }
    }

    setupRefresh(intervalMs) {
        this.clearRefreshTimer();
        if (intervalMs > 0) {
            this.refreshTimer = setInterval(() => this.loadDashboard(false), intervalMs);
        }
    }

    _buildFilterKwargs() {
        const kwargs = { date_filter: this.state.dateFilter };
        if (this.state.dateFilter === "custom") {
            if (this.state.customDateFrom) {
                kwargs.date_from = this.state.customDateFrom;
            }
            if (this.state.customDateTo) {
                kwargs.date_to = this.state.customDateTo;
            }
        }
        return kwargs;
    }

    async loadDashboard(showLoading = true) {
        if (!this.boardId) {
            return;
        }
        if (showLoading) {
            this.state.loading = true;
            this.destroyGrid();
        }
        const config = await this.orm.call(
            "adb.dashboard.board",
            "get_dashboard_config",
            [[this.boardId]],
            this._buildFilterKwargs()
        );
        this.state.config = config;
        this.state.dateFilter = config.date_filter;
        if (config.custom_date_from) {
            this.state.customDateFrom = config.custom_date_from;
        }
        if (config.custom_date_to) {
            this.state.customDateTo = config.custom_date_to;
        }
        this.state.editMode = config.edit_mode;
        this.setupRefresh(config.refresh_interval);
        this.state.loading = false;
    }

    destroyGrid() {
        if (this.grid) {
            this.grid.off("change");
            this.grid.destroy(false);
            this.grid = null;
        }
    }

    initGridStack() {
        const el = this.gridRef.el;
        if (!el || !window.GridStack) {
            return;
        }

        this.grid = window.GridStack.init(
            {
                column: 12,
                cellHeight: 80,
                margin: 8,
                float: true,
                animate: true,
                staticGrid: !this.state.editMode,
                draggable: {
                    handle: ".st-dash-item-drag-handle",
                },
                resizable: {
                    handles: "se, s, e",
                },
            },
            el
        );

        this.grid.on("change", () => {
            if (this.state.editMode) {
                this.debouncedSaveLayout();
            }
        });
    }

    getGridItemAttrs(item) {
        const layout = item.layout || { x: 0, y: 0, w: 4, h: 3 };
        return {
            "gs-id": String(item.id),
            "gs-x": String(layout.x ?? 0),
            "gs-y": String(layout.y ?? 0),
            "gs-w": String(layout.w ?? 4),
            "gs-h": String(layout.h ?? 3),
        };
    }

    async saveLayout() {
        if (!this.grid || !this.boardId || !this.state.editMode) {
            return;
        }
        const gridConfig = {};
        for (const node of this.grid.engine.nodes) {
            gridConfig[String(node.id)] = {
                x: node.x,
                y: node.y,
                w: node.w,
                h: node.h,
            };
        }
        await this.orm.call("adb.dashboard.board", "save_grid_config", [[this.boardId], gridConfig]);
    }

    async onDateFilterChange(ev) {
        this.state.dateFilter = ev.target.value;
        if (this.state.dateFilter !== "custom") {
            await this.loadDashboard();
        }
    }

    async applyCustomDateFilter() {
        if (!this.state.customDateFrom || !this.state.customDateTo) {
            return;
        }
        await this.loadDashboard();
    }

    async onItemFilterChange() {
        await this.loadDashboard(false);
    }

    async toggleEditMode() {
        this.state.editMode = !this.state.editMode;
        await this.orm.write("adb.dashboard.board", [this.boardId], {
            edit_mode: this.state.editMode,
        });
        if (this.grid) {
            this.grid.setStatic(!this.state.editMode);
        }
    }

    async refreshNow() {
        await this.loadDashboard(false);
    }

    openConfiguration() {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "adb.dashboard.board",
            res_id: this.boardId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    exportDashboard() {
        window.open(`/adb_dashboard/export/${this.boardId}`, "_blank");
    }

    get themeClass() {
        const theme = this.state.config?.theme || "light";
        return `st-dash-theme-${theme}`;
    }

    get layoutEditClass() {
        return this.state.editMode ? "st-dash-layout-edit" : "";
    }
}

registry.category("actions").add("adb_dashboard_ninja", StDashboardAction);
