
const API_URL = "http://127.0.0.1:5000";

document.addEventListener("DOMContentLoaded", function () {

    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const chatMessages = document.getElementById("chatMessages");
    const sendButton = document.getElementById("sendButton");

    if (!chatForm || !chatInput || !chatMessages) return;

    function addMessage(message, sender) {
        const div = document.createElement("div");

        div.style.padding = "12px 15px";
        div.style.margin = "10px 0";
        div.style.maxWidth = "80%";
        div.style.borderRadius = "12px";
        div.style.whiteSpace = "pre-wrap";
        div.style.overflowWrap = "anywhere";

        if (sender === "user") {
            div.style.background = "#087b48";
            div.style.color = "white";
            div.style.marginLeft = "auto";
        } else {
            div.style.background = "#e9f5ed";
            div.style.color = "#24372c";
        }

        div.textContent = message;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return div;
    }

    chatForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const message = chatInput.value.trim();
        if (!message) return;

        addMessage(message, "user");
        chatInput.value = "";

        if (sendButton) sendButton.disabled = true;

        const loading = addMessage(
            "gram nova ai jawab taiyar kar raha hai...",
            "ai"
        );

        try {
            const response = await fetch(API_URL + "/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ message: message })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.reply || "Server error");
            }

            loading.textContent = data.reply || "Jawab nahi mila.";

        } catch (error) {
            loading.textContent =
                "Gemini AI connection nahi ho paya. Backend Terminal check karein.";

            console.error(error);

        } finally {
            if (sendButton) sendButton.disabled = false;
        }
    });
});
