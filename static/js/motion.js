/* AgroNest — Smooth 3D Motion & Interactive UI Controller */
(function () {
    "use strict";

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const isFinePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    function initNavbar() {
        const nav = document.querySelector(".site-nav");
        const toggle = document.getElementById("navToggle");
        const links = document.getElementById("navLinks");

        if (nav) {
            const onScroll = () => nav.classList.toggle("is-scrolled", window.scrollY > 12);
            onScroll();
            window.addEventListener("scroll", onScroll, { passive: true });
        }

        if (toggle && links) {
            toggle.addEventListener("click", () => {
                const open = links.classList.toggle("is-open");
                toggle.setAttribute("aria-expanded", String(open));
                const icon = toggle.querySelector("i");
                if (icon) {
                    icon.className = open ? "fa-solid fa-xmark" : "fa-solid fa-bars";
                }
            });
        }

        // Highlight active nav item
        const path = window.location.pathname;
        document.querySelectorAll(".nav-links .nav-item").forEach((item) => {
            const href = item.getAttribute("href");
            if (href && href !== "/" && path === href) {
                item.classList.add("active");
            }
        });
    }

    function initToasts() {
        document.querySelectorAll(".flash-toast").forEach((toast) => {
            const dismiss = () => {
                if (toast.classList.contains("is-dismissing")) return;
                toast.classList.add("is-dismissing");
                setTimeout(() => toast.remove(), 320);
            };
            const closeBtn = toast.querySelector(".flash-close");
            if (closeBtn) closeBtn.addEventListener("click", dismiss);
            setTimeout(dismiss, 5200);
        });
    }

    function initReveal() {
        const items = document.querySelectorAll(".reveal");
        if (!items.length) return;

        if (reducedMotion || !("IntersectionObserver" in window)) {
            items.forEach((el) => el.classList.add("is-visible"));
            return;
        }

        const observer = new IntersectionObserver(
            (entries) => {
                entries.forEach((entry) => {
                    if (!entry.isIntersecting) return;
                    const el = entry.target;
                    const delay = Number(el.dataset.delay || 0);
                    setTimeout(() => el.classList.add("is-visible"), delay);
                    observer.unobserve(el);
                });
            },
            { threshold: 0.08, rootMargin: "0px 0px -24px 0px" }
        );

        items.forEach((el, idx) => {
            if (!el.dataset.delay) {
                el.dataset.delay = String(Math.min((idx % 8) * 65, 420));
            }
            observer.observe(el);
        });
    }

    function initTiltCards() {
        if (reducedMotion || !isFinePointer) return;

        document.querySelectorAll(".tilt-card").forEach((card) => {
            const maxTilt = Number(card.dataset.tilt || 8);

            card.addEventListener("mousemove", (e) => {
                const rect = card.getBoundingClientRect();
                const x = e.clientX - rect.left;
                const y = e.clientY - rect.top;
                const px = x / rect.width;
                const py = y / rect.height;

                const rotateY = (px - 0.5) * (maxTilt * 2);
                const rotateX = (0.5 - py) * (maxTilt * 2);

                card.classList.add("is-tilting");
                card.style.setProperty("--glare-x", `${px * 100}%`);
                card.style.setProperty("--glare-y", `${py * 100}%`);
                card.style.transform = `perspective(1000px) rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg) translateZ(6px)`;
            });

            card.addEventListener("mouseleave", () => {
                card.classList.remove("is-tilting");
                card.style.transform = "";
            });
        });
    }

    function initRipples() {
        document.addEventListener("click", (e) => {
            const btn = e.target.closest(".btn-primary, .btn-accent, .btn-login, .btn-add-cart, .btn-info, .btn-danger, .btn-secondary");
            if (!btn || reducedMotion) return;

            const rect = btn.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const ripple = document.createElement("span");
            ripple.className = "ripple";
            ripple.style.width = `${size}px`;
            ripple.style.height = `${size}px`;
            ripple.style.left = `${e.clientX - rect.left - size / 2}px`;
            ripple.style.top = `${e.clientY - rect.top - size / 2}px`;
            btn.appendChild(ripple);
            setTimeout(() => ripple.remove(), 620);
        });
    }

    function initPredictDropzone() {
        const dropzone = document.getElementById("leafDropzone");
        const input = document.getElementById("leafInput");
        const preview = document.getElementById("leafPreview");
        const fileName = document.getElementById("leafFilename");
        const form = document.getElementById("predictForm");

        if (!dropzone || !input) return;

        const showFile = (file) => {
            if (!file) return;
            dropzone.classList.add("has-file");
            if (fileName) fileName.textContent = file.name;
            if (preview && file.type.startsWith("image/")) {
                const reader = new FileReader();
                reader.onload = (ev) => {
                    preview.src = ev.target.result;
                };
                reader.readAsDataURL(file);
            }
        };

        input.addEventListener("change", () => showFile(input.files[0]));

        ["dragenter", "dragover"].forEach((evt) => {
            dropzone.addEventListener(evt, (e) => {
                e.preventDefault();
                dropzone.classList.add("is-dragover");
            });
        });

        ["dragleave", "drop"].forEach((evt) => {
            dropzone.addEventListener(evt, () => dropzone.classList.remove("is-dragover"));
        });

        dropzone.addEventListener("drop", (e) => {
            e.preventDefault();
            if (e.dataTransfer.files && e.dataTransfer.files.length) {
                input.files = e.dataTransfer.files;
                showFile(e.dataTransfer.files[0]);
            }
        });

        if (form) {
            form.addEventListener("submit", () => {
                dropzone.classList.add("is-scanning");
                const btn = form.querySelector("button[type='submit']");
                if (btn) {
                    btn.disabled = true;
                    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Running AI Analysis...';
                }
            });
        }
    }

    function init3DPaymentCard() {
        const cardInner = document.getElementById("card3dInner");
        const holderInput = document.getElementById("cardHolderInput");
        const numInput = document.getElementById("cardNumberInput");
        const expInput = document.getElementById("cardExpiryInput");
        const cvvInput = document.getElementById("cardCvvInput");

        if (!cardInner) return;

        const holderDisplay = document.getElementById("cardHolderDisplay");
        const numDisplay = document.getElementById("cardNumberDisplay");
        const expDisplay = document.getElementById("cardExpiryDisplay");
        const cvvDisplay = document.getElementById("cardCvvDisplay");

        if (holderInput && holderDisplay) {
            holderInput.addEventListener("input", () => {
                holderDisplay.textContent = holderInput.value.trim() || "FULL NAME";
            });
        }

        if (numInput && numDisplay) {
            numInput.addEventListener("input", () => {
                const digits = numInput.value.replace(/\D/g, "").slice(0, 16);
                const formatted = digits.replace(/(\d{4})(?=\d)/g, "$1 ");
                numInput.value = formatted;
                numDisplay.textContent = formatted || "•••• •••• •••• ••••";
            });
        }

        if (expInput && expDisplay) {
            expInput.addEventListener("input", () => {
                let digits = expInput.value.replace(/\D/g, "").slice(0, 4);
                if (digits.length >= 3) {
                    digits = `${digits.slice(0, 2)}/${digits.slice(2)}`;
                }
                expInput.value = digits;
                expDisplay.textContent = digits || "MM/YY";
            });
        }

        if (cvvInput && cvvDisplay) {
            cvvInput.addEventListener("focus", () => cardInner.classList.add("is-flipped"));
            cvvInput.addEventListener("blur", () => cardInner.classList.remove("is-flipped"));
            cvvInput.addEventListener("input", () => {
                const digits = cvvInput.value.replace(/\D/g, "").slice(0, 3);
                cvvInput.value = digits;
                cvvDisplay.textContent = digits.padEnd(3, "•");
            });
        }
    }

    function init() {
        initNavbar();
        initToasts();
        initReveal();
        initTiltCards();
        initRipples();
        initPredictDropzone();
        init3DPaymentCard();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
