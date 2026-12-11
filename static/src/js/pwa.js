(function () {
    "use strict";

    if (window.location.pathname.indexOf("/movies") !== 0) {
        return;
    }

    // 1) Service worker
    function registerWorker() {
        if (!("serviceWorker" in navigator)) {
            return;
        }
        navigator.serviceWorker
            .register("/movies/sw.js", { scope: "/movies" })
            .catch(function (error) {
                console.warn("Service worker registration failed:", error);
            });
    }
    if (document.readyState === "complete") {
        registerWorker();
    } else {
        window.addEventListener("load", registerWorker);
    }

    // 2) "Install app" button (only on the movie list page)
    var onListPage = /^\/movies\/?$/.test(window.location.pathname);
    var isStandalone = window.matchMedia("(display-mode: standalone)").matches
        || window.navigator.standalone;
    var isIOS = /iphone|ipad|ipod/i.test(window.navigator.userAgent);
    if (!onListPage || isStandalone) {
        return;
    }

    var deferredPrompt = null;
    var button = null;

    function ready(callback) {
        if (document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", callback);
        } else {
            callback();
        }
    }

    function showButton() {
        ready(function () {
            if (button) {
                return;
            }
            button = document.createElement("button");
            button.type = "button";
            button.className = "mtb_install_btn";
            button.textContent = "Install app";
            button.addEventListener("click", function () {
                if (deferredPrompt) {
                    deferredPrompt.prompt();
                    deferredPrompt.userChoice.then(function () {
                        deferredPrompt = null;
                        hideButton();
                    });
                } else if (isIOS) {
                    alert("To install: tap the Share button in Safari, then choose \"Add to Home Screen\".");
                }
            });
            document.body.appendChild(button);
        });
    }

    function hideButton() {
        if (button && button.parentNode) {
            button.parentNode.removeChild(button);
        }
        button = null;
    }

    window.addEventListener("beforeinstallprompt", function (event) {
        event.preventDefault();
        deferredPrompt = event;
        showButton();
    });
    window.addEventListener("appinstalled", hideButton);

    if (isIOS) {
        showButton();
    }
})();
