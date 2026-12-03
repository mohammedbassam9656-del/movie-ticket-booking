(function () {
    "use strict";

    function initCountdown() {
        var el = document.getElementById("mtb_countdown");
        if (!el) {
            return;
        }
        var deadline = Date.now() + parseInt(el.getAttribute("data-seconds") || "0", 10) * 1000;

        function tick() {
            var left = Math.max(0, Math.floor((deadline - Date.now()) / 1000));
            var minutes = Math.floor(left / 60);
            var seconds = left % 60;
            el.textContent = (minutes < 10 ? "0" : "") + minutes + ":" + (seconds < 10 ? "0" : "") + seconds;
            if (left === 0) {
                clearInterval(timer);
                window.location.reload();
            }
        }

        var timer = setInterval(tick, 1000);
        tick();
    }

    function initPayment() {
        var form = document.getElementById("mtb_pay_form");
        if (!form) {
            return;
        }
        var button = document.getElementById("mtb_pay_btn");
        var amount = button.getAttribute("data-amount");
        var panels = form.querySelectorAll(".mtb_pay_panel");
        var submitting = false;

        function showPanel() {
            var checked = form.querySelector("input[name=method]:checked");
            var method = checked ? checked.value : "";
            panels.forEach(function (panel) {
                panel.classList.toggle("d-none", panel.getAttribute("data-method") !== method);
            });
            if (!submitting) {
                button.textContent = method === "counter"
                    ? "Confirm booking"
                    : "Pay \u20B9" + amount;
            }
        }

        form.querySelectorAll("input[name=method]").forEach(function (radio) {
            radio.addEventListener("change", showPanel);
        });
        showPanel();

        form.addEventListener("submit", function (ev) {
            if (submitting) {
                return;
            }
            ev.preventDefault();
            submitting = true;
            button.disabled = true;
            button.textContent = "Processing payment...";
            setTimeout(function () {
                form.submit();
            }, 1500);
        });
    }

    function start() {
        initCountdown();
        initPayment();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start);
    } else {
        start();
    }
})();