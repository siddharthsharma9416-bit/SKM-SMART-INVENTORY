
let products = [];
let damages = [];

const API_URL = "/api/products/";

function getToken() {
    return localStorage.getItem("skmToken");
}

function apiHeaders() {
    return {
        "Content-Type": "application/json",
        "Authorization": "Token " + getToken()
    };
}

// LOGIN
async function login(event) {
    event.preventDefault();

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;
    const message = document.getElementById("loginMessage");

    try {
        const response = await fetch("/api/login/", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({username, password})
        });

        const data = await response.json();

        if (!response.ok || !data.token) {
            throw new Error("Invalid username or password.");
        }

        localStorage.setItem("skmToken", data.token);

        document.getElementById("loginView").classList.add("d-none");
        document.getElementById("dashboardView").classList.remove("d-none");

        await loadProducts();

    } catch (error) {
        message.innerText = error.message;
    }
}

// LOAD PRODUCTS FROM DJANGO
async function loadProducts() {
    try {
        const response = await fetch(API_URL, {
            headers: apiHeaders()
        });

        if (!response.ok) {
            throw new Error("Unable to load products.");
        }

        products = await response.json();
        renderProducts();

    } catch (error) {
        console.error(error);
        alert(error.message);
    }
}

// SHELF LIFE
function getShelfLife(product) {
    const info = product.shelf_life_info || {};
    const status = info.status || "Unknown";

    let className = "badge-critical";

    if (status === "Good") className = "badge-good";
    if (status === "Near Expiry") className = "badge-near";
    if (status === "Expired") className = "badge-expired";

    return {
        percent: info.percent ?? 0,
        status,
        className
    };
}

// ADD PRODUCT TO DJANGO
async function addProduct(event) {
    event.preventDefault();

    const product = {
        brand: document.getElementById("brand").value.trim(),
        name: document.getElementById("productName").value.trim(),
        category: document.getElementById("category").value,
        quantity: Number(document.getElementById("quantity").value),
        mfg_date: document.getElementById("mfgDate").value,
        expiry_date: document.getElementById("expiryDate").value,
        rack: document.getElementById("rack").value.trim()
    };

    if (product.expiry_date <= product.mfg_date) {
        alert("Expiry date must be after manufacturing date.");
        return;
    }

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: apiHeaders(),
            body: JSON.stringify(product)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(JSON.stringify(data));
        }

        document.getElementById("productForm").reset();

        await loadProducts();

        alert("Product saved successfully!");

    } catch (error) {
        alert("Save failed: " + error.message);
    }
}

// DISPLAY PRODUCTS
function renderProducts() {
    const table = document.getElementById("productTable");
    if (!table) return;

    const search = (
        document.getElementById("searchBox")?.value || ""
    ).toLowerCase();

    table.innerHTML = "";

    products.forEach(product => {
        const life = getShelfLife(product);

        const searchable = (
            product.brand + " " +
            product.name + " " +
            product.category
        ).toLowerCase();

        if (!searchable.includes(search)) return;

        table.innerHTML += `
            <tr>
                <td>
                    <strong>${escapeHTML(product.brand)}</strong><br>
                    ${escapeHTML(product.name)}
                </td>
                <td>${escapeHTML(product.category)}</td>
                <td>${product.quantity}</td>
                <td>${escapeHTML(product.expiry_date)}</td>
                <td>
                    <span class="badge ${life.className}">
                        ${escapeHTML(life.status)} (${life.percent}%)
                    </span>
                </td>
                <td>
                    <button class="btn btn-sm btn-danger"
                        onclick="deleteProduct(${product.id})">
                        Delete
                    </button>
                </td>
            </tr>
        `;
    });

    const empty = document.getElementById("emptyProducts");
    if (empty) {
        empty.classList.toggle("hidden", table.children.length > 0);
    }

    document.getElementById("totalProducts").innerText = products.length;

    document.getElementById("nearExpiry").innerText =
        products.filter(p => getShelfLife(p).status === "Near Expiry").length;

    document.getElementById("critical").innerText =
        products.filter(p =>
            ["Critical", "Expired"].includes(getShelfLife(p).status)
        ).length;
}

// DELETE PRODUCT
async function deleteProduct(id) {
    if (!confirm("Delete this product?")) return;

    try {
        const response = await fetch(API_URL + id + "/", {
            method: "DELETE",
            headers: apiHeaders()
        });

        if (!response.ok) {
            throw new Error("Delete failed.");
        }

        await loadProducts();
        alert("Product deleted.");

    } catch (error) {
        alert(error.message);
    }
}

// LOGOUT
function logout() {
    localStorage.removeItem("skmToken");

    document.getElementById("dashboardView").classList.add("d-none");
    document.getElementById("loginView").classList.remove("d-none");
}

// ESCAPE HTML
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

// AUTO LOAD AFTER REFRESH
document.addEventListener("DOMContentLoaded", function () {
    if (getToken()) {
        document.getElementById("loginView").classList.add("d-none");
        document.getElementById("dashboardView").classList.remove("d-none");
        loadProducts();
    }
});

