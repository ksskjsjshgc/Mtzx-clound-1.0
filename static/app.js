
document.addEventListener("DOMContentLoaded", async () => {
    const $ = id => document.getElementById(id);

    let csrfToken = "";
    let resetToken = "";

    const authScreen = $("authScreen");
    const appShell = $("appShell");
    const authMessage = $("authMessage");

    async function refreshCsrf() {
        const response = await fetch("/api/csrf");

        if (!response.ok) {
            throw new Error("Não foi possível iniciar a sessão.");
        }

        const data = await response.json();
        csrfToken = data.csrf_token;
    }

    async function api(url, body = {}) {
        const response = await fetch(url, {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "Content-Type": "application/json",
                "X-CSRF-Token": csrfToken
            },
            body: JSON.stringify(body)
        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(data.detail || "Ocorreu um erro.");
        }

        return data;
    }

    function message(text, success = false) {
        authMessage.textContent = text;
        authMessage.className =
            "auth-message " + (success ? "success" : "error");
    }

    function clearMessage() {
        authMessage.textContent = "";
        authMessage.className = "auth-message";
    }

    function showForm(id) {
        document.querySelectorAll(".auth-form").forEach(form => {
            form.classList.add("hidden");
        });

        $(id).classList.remove("hidden");
        clearMessage();
    }

    $("showRegister").onclick = () => showForm("registerForm");
    $("showLogin").onclick = () => showForm("loginForm");
    $("backLogin").onclick = () => showForm("loginForm");
    $("showForgot").onclick = () => showForm("forgotForm");

    function openDashboard(user) {
        authScreen.classList.add("hidden");
        appShell.classList.remove("hidden");

        $("welcomeName").textContent = user.name;
        $("userAvatar").textContent =
            user.name.charAt(0).toUpperCase();

        $("profileAvatar").textContent =
            user.name.charAt(0).toUpperCase();

        $("profileName").textContent = user.name;
        $("profileEmail").textContent = user.email;

        navigate("dashboard");
    }

    function showLoginScreen() {
        appShell.classList.add("hidden");
        authScreen.classList.remove("hidden");
        showForm("loginForm");
    }

    async function checkLogin() {
        try {
            const response = await fetch("/api/me", {
                credentials: "same-origin"
            });

            if (!response.ok) {
                showLoginScreen();
                return;
            }

            const user = await response.json();
            openDashboard(user);

        } catch (error) {
            showLoginScreen();
        }
    }

    $("registerButton").onclick = async () => {
        try {
            const button = $("registerButton");
            button.disabled = true;

            const data = await api("/api/register", {
                name: $("registerName").value,
                email: $("registerEmail").value,
                password: $("registerPassword").value
            });

            message(data.message, true);
            await refreshCsrf();
            await checkLogin();

        } catch (error) {
            message(error.message);
        } finally {
            $("registerButton").disabled = false;
        }
    };

    $("loginButton").onclick = async () => {
        try {
            $("loginButton").disabled = true;

            await api("/api/login", {
                email: $("loginEmail").value,
                password: $("loginPassword").value
            });

            await refreshCsrf();
            await checkLogin();

        } catch (error) {
            message(error.message);
        } finally {
            $("loginButton").disabled = false;
        }
    };

    $("forgotButton").onclick = async () => {
        try {
            $("forgotButton").disabled = true;

            const data = await api("/api/forgot-password", {
                email: $("forgotEmail").value
            });

            message(data.message, true);

        } catch (error) {
            message(error.message);
        } finally {
            $("forgotButton").disabled = false;
        }
    };

    $("resetButton").onclick = async () => {
        try {
            $("resetButton").disabled = true;

            const data = await api("/api/reset-password", {
                token: resetToken,
                password: $("newPassword").value
            });

            message(data.message, true);
            $("newPassword").value = "";

            setTimeout(() => showLoginScreen(), 1800);

        } catch (error) {
            message(error.message);
        } finally {
            $("resetButton").disabled = false;
        }
    };

    $("logoutButton").onclick = async () => {
        try {
            await api("/api/logout");
            await refreshCsrf();
            showLoginScreen();
        } catch (error) {
            alert(error.message);
        }
    };

    const pages = document.querySelectorAll(".page");
    const navItems = document.querySelectorAll(".nav-item");
    const sidebar = $("sidebar");

    const names = {
        dashboard: "Dashboard",
        hosting: "Minhas hospedagens",
        plans: "Planos disponíveis",
        subscription: "Minha assinatura",
        profile: "Meu perfil",
        support: "Suporte"
    };

    function navigate(page) {
        if (!$(page)) return;

        pages.forEach(item => {
            item.classList.toggle("active", item.id === page);
        });

        navItems.forEach(item => {
            item.classList.toggle(
                "active",
                item.dataset.page === page
            );
        });

        $("pageName").textContent = names[page];
        sidebar.classList.remove("open");

        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    navItems.forEach(item => {
        item.onclick = () => navigate(item.dataset.page);
    });

    document.querySelectorAll("[data-go]").forEach(button => {
        button.onclick = () => navigate(button.dataset.go);
    });

    $("menuToggle").onclick = () => {
        sidebar.classList.toggle("open");
    };

    document.querySelectorAll("[data-plan]").forEach(button => {
        button.onclick = () => {
            alert(
                "Plano " + button.dataset.plan +
                "\n\nA contratação será liberada após a integração de pagamentos."
            );
        };
    });

    await refreshCsrf();

    const params = new URLSearchParams(window.location.search);
    resetToken = params.get("reset_token") || "";

    if (resetToken) {
        showForm("resetForm");
    } else {
        await checkLogin();
    }
});
