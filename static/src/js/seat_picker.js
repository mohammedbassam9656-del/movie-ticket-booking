/** @odoo-module **/

import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useService } from "@web/core/utils/hooks";
import {
    Component,
    onMounted,
    onWillStart,
    onWillUnmount,
    onWillUpdateProps,
    useState,
} from "@odoo/owl";

const TIER_ORDER = ["normal", "gold", "platinum"];

export class SeatPicker extends Component {
    static template = "movie_ticket_booking.SeatPicker";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            rows: [],
            prices: {},
            booked: [],
            message: "Select a show to see the seat map.",
        });
        this.showId = undefined;
        this.timer = null;
        onWillStart(() => this.loadLayout());
        onWillUpdateProps(() => this.loadLayout());
        onMounted(() => {
            // The form does not always notify this widget when another field
            // (the show) changes on an unsaved record, so check regularly.
            this.timer = setInterval(() => this.loadLayout(), 400);
        });
        onWillUnmount(() => clearInterval(this.timer));
    }

    getShowId() {
        const record = this.props.record;
        if (record.resModel === "movie.show") {
            return record.resId || false;
        }
        const show = record.data.show_id;
        if (!show) {
            return false;
        }
        if (Array.isArray(show)) {
            return show[0];
        }
        return show.id || show.resId || false;
    }

    async loadLayout() {
        const showId = this.getShowId();
        if (showId === this.showId) {
            return;
        }
        this.showId = showId;
        if (!showId) {
            this.state.rows = [];
            this.state.prices = {};
            this.state.booked = [];
            this.state.message = "Select a show to see the seat map.";
            return;
        }
        this.state.message = "Loading seat map...";
        try {
            const data = await this.orm.call("movie.show", "get_seat_layout", [[showId]]);
            if (this.showId !== showId) {
                return; // another show was selected meanwhile
            }
            this.state.rows = data.rows;
            this.state.prices = data.prices;
            this.state.booked = data.booked;
            if (!data.rows.length) {
                this.state.message = "This theater has no seat rows configured.";
            }
        } catch (error) {
            console.error("SeatPicker error:", error);
            this.state.rows = [];
            this.state.message =
                "Could not load seat map: " +
                ((error.data && error.data.message) || error.message || error);
        }
    }

    get selected() {
        const value = this.props.record.data[this.props.name];
        return value ? value.split(",").filter(Boolean) : [];
    }

    get allLabels() {
        return this.state.rows.flatMap((row) => row.seats.map((seat) => seat.label));
    }

    tierOf(label) {
        const row = this.state.rows.find((r) => r.letter === label[0]);
        return row ? row.tier : null;
    }

    get total() {
        return this.selected.reduce(
            (sum, label) => sum + (this.state.prices[this.tierOf(label)] || 0),
            0
        );
    }

    get breakdown() {
        const result = {};
        for (const label of this.selected) {
            const tier = this.tierOf(label);
            if (!tier) {
                continue;
            }
            if (!result[tier]) {
                result[tier] = { tier: tier, count: 0, amount: 0 };
            }
            result[tier].count += 1;
            result[tier].amount += this.state.prices[tier] || 0;
        }
        return TIER_ORDER.filter((tier) => result[tier]).map((tier) => result[tier]);
    }

    isSelected(label) {
        return this.selected.includes(label);
    }

    isBooked(label) {
        return this.state.booked.includes(label) && !this.isSelected(label);
    }

    toggle(label) {
        if (this.props.readonly || this.isBooked(label)) {
            return;
        }
        const chosen = new Set(this.selected);
        if (chosen.has(label)) {
            chosen.delete(label);
        } else {
            chosen.add(label);
        }
        const ordered = this.allLabels.filter((l) => chosen.has(l));
        this.props.record.update({ [this.props.name]: ordered.join(",") });
    }
}

registry.category("fields").add("seat_picker", {
    component: SeatPicker,
    supportedTypes: ["char"],
});