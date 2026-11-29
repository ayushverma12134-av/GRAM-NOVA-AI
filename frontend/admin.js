
const ADMIN_API = "http://127.0.0.1:5000";
const adminToken = sessionStorage.getItem("gramNovaAdminToken");

let allComplaints = [];

if (!adminToken) {
    window.location.replace("admin-login.html");
}

async function adminRequest(url, options = {}) {
    const response = await fetch(ADMIN_API + url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + adminToken,
            ...(options.headers || {})
        }
    });

    const result = await response.json();

    if (response.status === 401) {
        sessionStorage.removeItem("gramNovaAdminToken");
        window.location.replace("admin-login.html");
        throw new Error("Admin session expired. Please login again.");
    }

    if (!response.ok || !result.success) {
        throw new Error(result.message || "Request failed.");
    }

    return result;
}

function showMessage(message, isError = false) {
    const element = document.getElementById("adminMessage");
    element.textContent = message;
    element.style.color = isError ? "#b42318" : "#087b48";
}

function updateStats(stats) {
    document.getElementById("totalCount").textContent = stats.total || 0;
    document.getElementById("pendingCount").textContent = stats.pending || 0;
    document.getElementById("progressCount").textContent = stats.in_progress || 0;
    document.getElementById("resolvedCount").textContent = stats.resolved || 0;
    document.getElementById("rejectedCount").textContent = stats.rejected || 0;
}

function createCell(value) {
    const cell = document.createElement("td");
    cell.textContent = value || "-";
    return cell;
}

function renderComplaints() {
    const tbody = document.getElementById("complaintTableBody");

    const search = document.getElementById("searchComplaint")
        .value.trim().toLowerCase();

    const statusFilter = document.getElementById("statusFilter").value;

    const filtered = allComplaints.filter(item => {
        const searchable = [
            item.complaint_id,
            item.name,
            item.village,
            item.category
        ].join(" ").toLowerCase();

        return searchable.includes(search) &&
            (!statusFilter || item.status === statusFilter);
    });

    tbody.replaceChildren();

    if (filtered.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 8;
        cell.className = "empty-message";
        cell.textContent = "No complaints found.";

        row.appendChild(cell);
        tbody.appendChild(row);
        return;
    }

    filtered.forEach(item => {
        const row = document.createElement("tr");

        row.appendChild(createCell(item.complaint_id));
        row.appendChild(createCell(item.name));
        row.appendChild(createCell(item.village));
        row.appendChild(createCell(item.category));
        row.appendChild(createCell(item.description));
        row.appendChild(createCell(item.created_at));

        const controlCell = document.createElement("td");

        const statusSelect = document.createElement("select");
        statusSelect.className = "status-select";

        ["Pending", "In Progress", "Resolved", "Rejected"].forEach(status => {
            const option = document.createElement("option");
            option.value = status;
            option.textContent = status;
            option.selected = item.status === status;
            statusSelect.appendChild(option);
        });

        const remarkInput = document.createElement("input");
        remarkInput.className = "remark-input";
        remarkInput.type = "text";
        remarkInput.maxLength = 1000;
        remarkInput.placeholder = "Admin remark";
        remarkInput.value = item.admin_remark || "";

        controlCell.appendChild(statusSelect);
        controlCell.appendChild(document.createElement("br"));
        controlCell.appendChild(remarkInput);

        row.appendChild(controlCell);

        const actionCell = document.createElement("td");

        const saveButton = document.createElement("button");
        saveButton.className = "save-btn";
        saveButton.textContent = "Save Update";

        saveButton.addEventListener("click", async () => {
            saveButton.disabled = true;
            saveButton.textContent = "Saving...";

            try {
                await adminRequest(
                    "/api/admin/complaints/" +
                    encodeURIComponent(item.complaint_id),
                    {
                        method: "PUT",
                        body: JSON.stringify({
                            status: statusSelect.value,
                            admin_remark: remarkInput.value.trim()
                        })
                    }
                );

                showMessage("Complaint " + item.complaint_id + " updated successfully.");
                await loadComplaints();

            } catch (error) {
                showMessage(error.message, true);
            } finally {
                saveButton.disabled = false;
                saveButton.textContent = "Save Update";
            }
        });

        actionCell.appendChild(saveButton);
        row.appendChild(actionCell);

        tbody.appendChild(row);
    });
}

async function loadComplaints() {
    showMessage("Loading complaints...");

    try {
        const result = await adminRequest("/api/admin/complaints");

        allComplaints = result.complaints || [];
        updateStats(result.stats || {});
        renderComplaints();

        showMessage("Complaint records loaded successfully.");

    } catch (error) {
        showMessage(error.message, true);
    }
}

document.getElementById("searchComplaint").addEventListener(
    "input",
    renderComplaints
);

document.getElementById("statusFilter").addEventListener(
    "change",
    renderComplaints
);

document.getElementById("refreshButton").addEventListener(
    "click",
    loadComplaints
);

document.getElementById("logoutButton").addEventListener(
    "click",
    () => {
        sessionStorage.removeItem("gramNovaAdminToken");
        window.location.replace("admin-login.html");
    }
);

if (adminToken) {
    loadComplaints();
}
