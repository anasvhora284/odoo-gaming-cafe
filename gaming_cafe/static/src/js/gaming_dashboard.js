/** @odoo-module **/

import { Component, onMounted, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class GamingDashboard extends Component {
    static template = "gaming_cafe.GamingDashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({
            data: {
                stations: [],
                upcoming: [],
                today_revenue: 0,
                today_cash: 0,
                today_upi: 0,
                today_sessions: 0,
            },
            loading: true,
            error: false,
            now: Date.now(),
        });
        this.refresh = this.refresh.bind(this);
        this.timer = null;
        this.refreshTimer = null;

        onMounted(async () => {
            await this.refresh();
            this.timer = window.setInterval(() => {
                this.state.now = Date.now();
            }, 1000);
            this.refreshTimer = window.setInterval(this.refresh, 30000);
        });
        onWillUnmount(() => {
            window.clearInterval(this.timer);
            window.clearInterval(this.refreshTimer);
        });
    }

    async refresh() {
        try {
            this.state.error = false;
            const data = await this.orm.call("gaming.session", "get_dashboard_data", []);
            this.state.data = data;
        } catch {
            this.state.error = true;
        } finally {
            this.state.loading = false;
        }
    }

    formatAmount(amount) {
        return new Intl.NumberFormat("en-IN", {
            maximumFractionDigits: 2,
            minimumFractionDigits: 2,
        }).format(amount || 0);
    }

    formatDateTime(value) {
        if (!value) {
            return "-";
        }
        const date = new Date(`${value.replace(" ", "T")}Z`);
        return new Intl.DateTimeFormat("en-IN", {
            day: "2-digit",
            month: "short",
            hour: "numeric",
            minute: "2-digit",
        }).format(date);
    }

    remainingSeconds(station) {
        if (!station.end_time || !["playing", "overtime"].includes(station.state)) {
            return 0;
        }
        const end = new Date(`${station.end_time.replace(" ", "T")}Z`).getTime();
        return Math.round((end - this.state.now) / 1000);
    }

    timerLabel(station) {
        const seconds = Math.abs(this.remainingSeconds(station));
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const remaining = seconds % 60;
        const value = [hours, minutes, remaining]
            .map((part) => String(part).padStart(2, "0"))
            .join(":");
        return this.remainingSeconds(station) < 0 ? `+${value}` : value;
    }

    timerClass(station) {
        const seconds = this.remainingSeconds(station);
        if (seconds < 0) {
            return "is-overtime";
        }
        if (seconds <= 300) {
            return "is-ending";
        }
        return "is-running";
    }

    stationClass(station) {
        return `is-${station.state || "available"}`;
    }

    openBooking() {
        return this.action.doAction("gaming_cafe.action_quick_booking_wizard");
    }

    openSession(sessionId) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            name: "Gaming Session",
            res_model: "gaming.session",
            res_id: sessionId,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("gaming_dashboard", GamingDashboard);
