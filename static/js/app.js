(() => {
    const menuToggle = document.querySelector(".menu-toggle");
    const closeTargets = document.querySelectorAll("[data-sidebar-close]");

    if (menuToggle) {
        const setMenuOpen = (isOpen) => {
            document.body.classList.toggle("sidebar-open", isOpen);
            menuToggle.setAttribute("aria-expanded", String(isOpen));
        };

        menuToggle.addEventListener("click", () => {
            setMenuOpen(!document.body.classList.contains("sidebar-open"));
        });

        closeTargets.forEach((target) => {
            target.addEventListener("click", () => setMenuOpen(false));
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") setMenuOpen(false);
        });
    }

    document.querySelectorAll("form.styled-form").forEach((form) => {
        form.addEventListener("submit", () => {
            const submitButton = form.querySelector('button[type="submit"]');
            if (submitButton && !form.checkValidity()) return;
            if (submitButton) {
                submitButton.classList.add("is-loading");
                submitButton.setAttribute("aria-busy", "true");
            }
        });
    });

    const dataElement = document.getElementById("dashboard-chart-data");
    if (dataElement) {
        const data = JSON.parse(dataElement.textContent);
        renderTrendChart(document.querySelector('[data-chart="trend"]'), data.trend);
        renderCategoryChart(document.querySelector('[data-chart="categories"]'), data.categories);
    }

    const notes = document.getElementById("finance-notes");
    const notesStatus = document.querySelector(".notes-status");
    if (notes && notesStatus) {
        const storageKey = `expense-tracker-notes-${notes.dataset.notesKey}`;
        try {
            notes.value = localStorage.getItem(storageKey) || "";
        } catch (error) {
            notesStatus.textContent = "Device storage is unavailable; notes will not persist.";
        }

        let saveTimer;
        notes.addEventListener("input", () => {
            notesStatus.textContent = "Saving…";
            window.clearTimeout(saveTimer);
            saveTimer = window.setTimeout(() => {
                try {
                    localStorage.setItem(storageKey, notes.value);
                    notesStatus.textContent = "Saved on this device";
                } catch (error) {
                    notesStatus.textContent = "Unable to save on this device.";
                }
            }, 250);
        });
    }

    function makeSvgElement(name, attributes = {}) {
        const element = document.createElementNS("http://www.w3.org/2000/svg", name);
        Object.entries(attributes).forEach(([key, value]) => element.setAttribute(key, value));
        return element;
    }

    function renderTrendChart(container, months) {
        if (!container || !months.length) return;
        const width = 620;
        const height = 176;
        const padding = { top: 8, right: 12, bottom: 25, left: 12 };
        const plotHeight = height - padding.top - padding.bottom;
        const maxValue = Math.max(1, ...months.flatMap((month) => [month.income, month.expenses]));
        const chart = makeSvgElement("svg", {
            viewBox: `0 0 ${width} ${height}`,
            class: "trend-svg",
            preserveAspectRatio: "none",
            "aria-hidden": "true",
        });

        [0, 0.5, 1].forEach((ratio) => {
            const y = padding.top + plotHeight * ratio;
            chart.appendChild(makeSvgElement("line", {
                x1: padding.left, y1: y, x2: width - padding.right, y2: y, class: "chart-grid-line",
            }));
        });

        const groupWidth = (width - padding.left - padding.right) / months.length;
        const barWidth = Math.min(20, groupWidth * 0.24);
        months.forEach((month, index) => {
            const center = padding.left + groupWidth * (index + 0.5);
            const values = [
                { amount: month.income, className: "trend-bar trend-income", offset: -barWidth / 2 - 2 },
                { amount: month.expenses, className: "trend-bar trend-expense", offset: barWidth / 2 + 2 },
            ];
            values.forEach(({ amount, className, offset }) => {
                const barHeight = amount ? Math.max(2, (amount / maxValue) * plotHeight) : 0;
                const rect = makeSvgElement("rect", {
                    x: center + offset - barWidth / 2,
                    y: padding.top + plotHeight - barHeight,
                    width: barWidth,
                    height: barHeight,
                    rx: 5,
                    class: className,
                });
                const title = makeSvgElement("title");
                title.textContent = `${month.label}: ${amount.toFixed(2)}`;
                rect.appendChild(title);
                chart.appendChild(rect);
            });
            const label = makeSvgElement("text", {
                x: center,
                y: height - 5,
                class: "chart-label",
                "text-anchor": "middle",
            });
            label.textContent = month.label;
            chart.appendChild(label);
        });
        container.replaceChildren(chart);
    }

    function renderCategoryChart(container, categories) {
        if (!container || !categories.length) {
            if (container) {
                const empty = document.createElement("p");
                empty.className = "muted-copy";
                empty.textContent = "Add expenses to see your spending breakdown.";
                container.appendChild(empty);
            }
            return;
        }
        const size = 160;
        const center = size / 2;
        const radius = 62;
        const circumference = 2 * Math.PI * radius;
        const total = categories.reduce((sum, category) => sum + category.value, 0);
        const chart = makeSvgElement("svg", {
            viewBox: `0 0 ${size} ${size}`,
            class: "donut-svg",
            "aria-hidden": "true",
        });
        chart.appendChild(makeSvgElement("circle", {
            cx: center, cy: center, r: radius, class: "donut-track",
        }));
        let offset = 0;
        categories.forEach((category) => {
            const segmentLength = (category.value / total) * circumference;
            const circle = makeSvgElement("circle", {
                cx: center,
                cy: center,
                r: radius,
                class: "donut-segment",
                stroke: category.color,
                "stroke-dasharray": `${segmentLength} ${circumference - segmentLength}`,
                "stroke-dashoffset": -offset,
            });
            const title = makeSvgElement("title");
            title.textContent = `${category.name}: ${category.value.toFixed(2)}`;
            circle.appendChild(title);
            chart.appendChild(circle);
            offset += segmentLength;
        });
        const centerLabel = makeSvgElement("text", { x: center, y: center - 3, class: "donut-center" });
        centerLabel.textContent = "TOTAL SPENT";
        const totalLabel = makeSvgElement("text", { x: center, y: center + 15, class: "donut-total" });
        totalLabel.textContent = total.toLocaleString(undefined, { maximumFractionDigits: 0 });
        chart.append(centerLabel, totalLabel);
        container.replaceChildren(chart);
    }
})();
