
document.addEventListener("DOMContentLoaded", () => {
    const pages = document.querySelectorAll(".page");
    const navItems = document.querySelectorAll(".nav-item");
    const pageName = document.getElementById("pageName");
    const sidebar = document.getElementById("sidebar");
    const menuToggle = document.getElementById("menuToggle");

    const names = {
        dashboard: "Dashboard",
        hosting: "Minhas hospedagens",
        plans: "Planos disponíveis",
        subscription: "Minha assinatura",
        profile: "Meu perfil",
        support: "Suporte"
    };

    function navigate(page) {
        if (!document.getElementById(page)) return;

        pages.forEach(item => {
            item.classList.toggle("active", item.id === page);
        });

        navItems.forEach(item => {
            item.classList.toggle(
                "active",
                item.dataset.page === page
            );
        });

        pageName.textContent = names[page] || "Dashboard";

        sidebar.classList.remove("open");
        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    navItems.forEach(item => {
        item.addEventListener("click", () => {
            navigate(item.dataset.page);
        });
    });

    document.querySelectorAll("[data-go]").forEach(button => {
        button.addEventListener("click", () => {
            navigate(button.dataset.go);
        });
    });

    menuToggle.addEventListener("click", () => {
        sidebar.classList.toggle("open");
    });

    document.querySelectorAll("[data-plan]").forEach(button => {
        button.addEventListener("click", () => {
            const plan = button.dataset.plan;

            alert(
                "Plano " + plan +
                "\n\nA contratação será habilitada " +
                "quando o sistema de pagamentos estiver integrado."
            );
        });
    });

    async function loadDashboard() {
        try {
            const response = await fetch("/api/dashboard");

            if (!response.ok) {
                throw new Error("Falha ao consultar dashboard");
            }

            const data = await response.json();

            document.getElementById("totalBots").textContent =
                data.bots_total;

            document.getElementById("onlineBots").textContent =
                data.bots_online;

            document.getElementById("offlineBots").textContent =
                data.bots_offline;

        } catch (error) {
            console.error("Erro no dashboard:", error);
        }
    }

    async function checkSystem() {
        try {
            const response = await fetch("/api/health");

            if (!response.ok) {
                throw new Error("Sistema indisponível");
            }

            const data = await response.json();
            console.log("MTZ CLOUD:", data);

        } catch (error) {
            console.error("Erro ao verificar sistema:", error);
        }
    }

    loadDashboard();
    checkSystem();

    console.log("MTZ CLOUD inicializado.");
});
