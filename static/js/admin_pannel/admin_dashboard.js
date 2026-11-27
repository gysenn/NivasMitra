/* SIDEBAR TOGGLE */

const menuToggle = document.getElementById("menuToggle");
const sidebar = document.getElementById("sidebar");

if (menuToggle) {

    menuToggle.addEventListener("click", function () {

        sidebar.classList.toggle("open");

    });

}


/* CLOSE SIDEBAR WHEN CLICKING OUTSIDE */

document.addEventListener("click", function (event) {

    if (
        window.innerWidth <= 900 &&
        sidebar.classList.contains("open") &&
        !sidebar.contains(event.target) &&
        !menuToggle.contains(event.target)
    ) {

        sidebar.classList.remove("open");

    }

});




/* NUMBER COUNTER ANIMATION */

const counters = document.querySelectorAll(".counter");

const observer = new IntersectionObserver(
    function (entries, observer) {

        entries.forEach(function (entry) {

            if (!entry.isIntersecting) {
                return;
            }

            const counter = entry.target;

            const target = Number(counter.dataset.target);

            let current = 0;

            const increment = Math.ceil(target / 60);

            function updateCounter() {

                current += increment;

                if (current >= target) {

                    counter.textContent =
                        target.toLocaleString();

                    return;
                }

                counter.textContent =
                    current.toLocaleString();

                requestAnimationFrame(updateCounter);
            }

            updateCounter();

            observer.unobserve(counter);

        });

    },
    {
        threshold: 0.5
    }
);

counters.forEach(function (counter) {

    observer.observe(counter);

});

/* KEEP OTHER CHART DATE RANGES WHEN FILTERING A SINGLE PANEL */

document.querySelectorAll(".chart-date-filter").forEach(function (form) {

    form.addEventListener("submit", function () {
        form.querySelectorAll("[data-preserved-filter]").forEach(function (input) {
            input.remove();
        });

        document.querySelectorAll(".chart-date-filter").forEach(function (otherForm) {
            if (otherForm === form) {
                return;
            }

            otherForm.querySelectorAll('input[type="date"]').forEach(function (dateInput) {
                if (!dateInput.value) {
                    return;
                }

                const hiddenInput = document.createElement("input");
                hiddenInput.type = "hidden";
                hiddenInput.name = dateInput.name;
                hiddenInput.value = dateInput.value;
                hiddenInput.dataset.preservedFilter = "true";
                form.appendChild(hiddenInput);
            });
        });
    });

});


/* SEARCH PROPERTIES (HEADER & IN-PAGE) */

const searchInput = document.getElementById("searchInput");

if (searchInput) {
    // 1. If user presses Enter in header search input, navigate to panel properties search
    searchInput.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
            event.preventDefault();
            const query = this.value.trim();
            const currentPath = window.location.pathname;

            let targetUrl = "";
            if (currentPath.startsWith("/agent/")) {
                targetUrl = "/agent/properties/?q=" + encodeURIComponent(query);
            } else if (currentPath.startsWith("/customer/")) {
                targetUrl = "/customer/properties/?q=" + encodeURIComponent(query);
            } else {
                targetUrl = "/admin/properties/?q=" + encodeURIComponent(query);
            }
            window.location.href = targetUrl;
        }
    });

    // 2. Real-time in-page table filtering if on a page with a table
    searchInput.addEventListener("input", function () {
        const searchValue = this.value.toLowerCase().trim();
        const propertyTableBody = document.getElementById("propertyTableBody") || document.querySelector("table tbody");

        if (propertyTableBody) {
            const rows = propertyTableBody.querySelectorAll("tr");
            rows.forEach(function (row) {
                const text = row.textContent.toLowerCase();
                if (text.includes(searchValue)) {
                    row.style.display = "";
                } else {
                    row.style.display = "none";
                }
            });
        }
    });
}


/* PROFILE CLICK */

const adminProfile = document.getElementById("adminProfile");

if (adminProfile) {

    adminProfile.addEventListener("click", function (event) {

        event.stopPropagation();

        adminProfile.classList.toggle("active");

    });


    document.addEventListener("click", function () {

        adminProfile.classList.remove("active");

    });

}


/* RESPONSIVE WINDOW */

window.addEventListener("resize", function () {

    if (window.innerWidth > 900) {

        sidebar.classList.remove("open");

    }

});