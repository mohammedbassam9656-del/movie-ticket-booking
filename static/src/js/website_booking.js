(function () {
    "use strict";

    function refresh() {
        var map = document.getElementById("mtb_seatmap");
        if (!map) {
            return;
        }
        var input = document.getElementById("mtb_seats");
        var info = document.getElementById("mtb_selected_info");
        var totalEl = document.getElementById("mtb_total");
        var submit = document.getElementById("mtb_submit");

        var labels = [];
        var total = 0;
        map.querySelectorAll(".mtb_seat.mtb_seat_selected").forEach(function (seat) {
            labels.push(seat.getAttribute("data-label"));
            total += parseFloat(seat.getAttribute("data-price")) || 0;
        });
        input.value = labels.join(",");
        info.textContent = labels.length
            ? labels.length + " seat(s): " + labels.join(", ")
            : "Click on a seat to select it";
        totalEl.textContent = labels.length ? "\u20B9" + total : "";
        submit.disabled = !labels.length;
    }

    document.addEventListener("click", function (ev) {
        var target = ev.target;
        var seat = target && target.closest ? target.closest("#mtb_seatmap .mtb_seat") : null;
        if (!seat) {
            return;
        }
        if (seat.classList.contains("mtb_seat_booked") || seat.classList.contains("mtb_mini")) {
            return;
        }
        var map = document.getElementById("mtb_seatmap");
        var maxSeats = parseInt(map.getAttribute("data-max") || "10", 10);
        var selectedCount = map.querySelectorAll(".mtb_seat.mtb_seat_selected").length;
        if (!seat.classList.contains("mtb_seat_selected") && selectedCount >= maxSeats) {
            alert("You can select at most " + maxSeats + " seats.");
            return;
        }
        seat.classList.toggle("mtb_seat_selected");
        refresh();
    });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", refresh);
    } else {
        refresh();
    }
})();