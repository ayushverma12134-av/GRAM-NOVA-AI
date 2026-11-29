
const API_URL = "http://127.0.0.1:5000";

document.addEventListener("DOMContentLoaded", function () {

    // LOGIN
    const loginForm = document.getElementById("loginForm");

    if (loginForm) {
        loginForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            const email = document.getElementById("email").value.trim();
            const password = document.getElementById("password").value;
            const message = document.getElementById("message");

            message.textContent = "Please wait...";
            message.style.color = "#2457c5";

            try {
                const response = await fetch(`${API_URL}/api/login`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ email, password })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Login failed.");
                }

                sessionStorage.setItem("gramNovaUser", JSON.stringify(data.user));

                message.textContent = "Login successful!";
                message.style.color = "green";

                setTimeout(() => {
                    window.location.href = "../index.html";
                }, 1200);

            } catch (error) {
                message.textContent = error.message;
                message.style.color = "red";
            }
        });
    }

    // REGISTER
    const registerForm = document.getElementById("registerForm");

    if (registerForm) {
        registerForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            const name = document.getElementById("name").value.trim();
            const email = document.getElementById("email").value.trim();
            const password = document.getElementById("password").value;
            const message = document.getElementById("message");

            message.textContent = "Creating your account...";
            message.style.color = "#2457c5";

            try {
                const response = await fetch(`${API_URL}/api/register`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ name, email, password })
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Registration failed.");
                }

                message.textContent = "Account created successfully! Please login.";
                message.style.color = "green";

                registerForm.reset();

                setTimeout(() => {
                    window.location.href = "login.html";
                }, 1500);

            } catch (error) {
                message.textContent = error.message || "Server connection failed.";
                message.style.color = "red";
            }
        });
    }

});
