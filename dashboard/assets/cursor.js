/* =========================================
   INDIA STARTUP INTELLIGENCE
   Animated Neon Bubble Cursor
   Native Dropdown Cursor Fix
========================================= */

(function () {

    function initializeCursor() {

        if (
            !window.matchMedia(
                "(hover: hover) and (pointer: fine)"
            ).matches ||
            window.matchMedia(
                "(prefers-reduced-motion: reduce)"
            ).matches
        ) {
            return;
        }

        if (document.querySelector(".neon-cursor-dot")) {
            return;
        }

        const dot = document.createElement("div");
        const ring = document.createElement("div");

        dot.className = "neon-cursor-dot";
        ring.className = "neon-cursor-ring";

        dot.setAttribute("aria-hidden", "true");
        ring.setAttribute("aria-hidden", "true");

        document.body.appendChild(dot);
        document.body.appendChild(ring);

        let mouseX = 0;
        let mouseY = 0;

        let ringX = 0;
        let ringY = 0;

        let initialized = false;
        let visible = false;
        let animationFrame = null;

        const smoothing = 0.12;
        let lastFrameTime = null;

        const nativeControls =
            "select, option, input, textarea, " +
            "[contenteditable='true']";

        function isNativeControl(target) {

            return target instanceof Element &&
                Boolean(target.closest(nativeControls));
        }

        function hideCursor() {

            visible = false;

            dot.classList.remove("neon-cursor-visible");

            ring.classList.remove(
                "neon-cursor-visible",
                "is-clicking",
                "is-hovering"
            );

            document.body.classList.remove(
                "neon-cursor-enabled"
            );

            document.body.classList.add(
                "neon-cursor-suspended"
            );

            if (animationFrame !== null) {

                cancelAnimationFrame(animationFrame);
                animationFrame = null;

            }

            initialized = false;
            lastFrameTime = null;
        }

        function animateCursor(timestamp) {

            animationFrame = null;

            if (!visible) {

                lastFrameTime = null;
                return;

            }

            const deltaTime = lastFrameTime === null
                ? 16.67
                : Math.min(timestamp - lastFrameTime, 50);

            lastFrameTime = timestamp;

            const ease = 1 - Math.pow(
                1 - smoothing,
                deltaTime / 16.67
            );

            ringX += (mouseX - ringX) * ease;
            ringY += (mouseY - ringY) * ease;

            const distance = Math.hypot(
                mouseX - ringX,
                mouseY - ringY
            );

            ring.style.transform =
                `translate3d(${ringX}px, ${ringY}px, 0)
                 translate(-50%, -50%)`;

            if (distance > 0.05) {

                animationFrame =
                    requestAnimationFrame(animateCursor);

            } else {

                ringX = mouseX;
                ringY = mouseY;

                ring.style.transform =
                    `translate3d(${ringX}px, ${ringY}px, 0)
                     translate(-50%, -50%)`;

                lastFrameTime = null;
            }
        }

        /* Hide immediately when entering native controls */

        document.addEventListener("pointerover", function (event) {

            if (isNativeControl(event.target)) {
                hideCursor();
            }

        }, { passive: true });

        /* Smooth custom cursor movement */

        document.addEventListener("pointermove", function (event) {

            if (event.pointerType !== "mouse") {

                hideCursor();
                return;

            }

            const target = event.target;

            if (!(target instanceof Element)) {
                return;
            }

            /* Use system cursor for native controls */

            if (isNativeControl(target)) {

                hideCursor();
                return;

            }

            mouseX = event.clientX;
            mouseY = event.clientY;

            if (!initialized) {

                ringX = mouseX;
                ringY = mouseY;

                ring.style.transform =
                    `translate3d(${ringX}px, ${ringY}px, 0)
                     translate(-50%, -50%)`;

                initialized = true;
            }

            visible = true;

            document.body.classList.remove(
                "neon-cursor-suspended"
            );

            document.body.classList.add(
                "neon-cursor-enabled"
            );

            dot.classList.add("neon-cursor-visible");
            ring.classList.add("neon-cursor-visible");

            dot.style.transform =
                `translate3d(${mouseX}px, ${mouseY}px, 0)
                 translate(-50%, -50%)`;

            const interactive = target.closest(
                "a, button, label, " +
                "[role='button'], .nav-link, " +
                ".updatemenu-button, .modebar-btn, " +
                ".choroplethlayer path"
            );

            ring.classList.toggle(
                "is-hovering",
                Boolean(interactive)
            );

            if (animationFrame === null) {

                animationFrame =
                    requestAnimationFrame(animateCursor);

            }

        }, { passive: true });

        /* Hide before native dropdown opens */

        document.addEventListener("pointerdown", function (event) {

            if (isNativeControl(event.target)) {

                hideCursor();
                return;

            }

            if (visible) {
                ring.classList.add("is-clicking");
            }

        }, true);

        document.addEventListener("pointerup", function () {

            ring.classList.remove("is-clicking");

        });

        /* Support keyboard-based dropdown interaction */

        document.addEventListener("focusin", function (event) {

            if (isNativeControl(event.target)) {
                hideCursor();
            }

        });

        document.addEventListener("keydown", function (event) {

            if (isNativeControl(event.target)) {
                hideCursor();
            }

        }, true);

        /* Keep cursor hidden after selecting an option */

        document.addEventListener("change", function (event) {

            if (isNativeControl(event.target)) {
                hideCursor();
            }

        });

        document.addEventListener(
            "pointercancel",
            hideCursor
        );

        document.documentElement.addEventListener(
            "pointerleave",
            hideCursor
        );

        window.addEventListener("blur", hideCursor);

        document.addEventListener("visibilitychange", function () {

            if (document.hidden) {
                hideCursor();
            }

        });
    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeCursor
        );

    } else {

        initializeCursor();

    }

})();