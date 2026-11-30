
document.addEventListener("DOMContentLoaded", function () {
    const containers = document.querySelectorAll(
        ".student-checkbox-search"
    );

    containers.forEach(function (container) {
        const checkboxList = container.querySelector("div[id]");

        if (!checkboxList) {
            return;
        }

        const searchBox = document.createElement("input");

        searchBox.type = "search";
        searchBox.placeholder = "Search students by name...";
        searchBox.className = "vTextField";
        searchBox.style.width = "100%";
        searchBox.style.maxWidth = "400px";
        searchBox.style.marginBottom = "12px";

        container.insertBefore(searchBox, checkboxList);

        const labels = checkboxList.querySelectorAll("label");

        const noResults = document.createElement("p");
        noResults.textContent = "No student found.";
        noResults.style.display = "none";
        noResults.style.marginTop = "8px";

        container.appendChild(noResults);

        searchBox.addEventListener("input", function () {
            const searchText = searchBox.value
                .trim()
                .toLowerCase();

            let visibleCount = 0;

            labels.forEach(function (label) {
                const studentName = label.textContent
                    .trim()
                    .toLowerCase();

                const item = label.parentElement;
                const matches = studentName.includes(searchText);

                item.style.display = matches ? "" : "none";

                if (matches) {
                    visibleCount++;
                }
            });

            noResults.style.display =
                visibleCount === 0 ? "block" : "none";
        });
    });
});
