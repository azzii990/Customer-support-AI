(() => {
  const config = window.SUPPORT_CHAT_CONFIG || {};
  const apiBase = config.apiBase || "http://localhost:8000";
  const sessionId = (window.crypto && window.crypto.randomUUID)
    ? window.crypto.randomUUID()
    : Math.random().toString(36).slice(2);

  const root = document.createElement("div");
  root.id = "support-widget-root";
  root.innerHTML = `
    <button class="support-widget-button" aria-label="Open support chat">?</button>
    <div class="support-widget-panel" role="dialog" aria-live="polite">
      <div class="support-widget-header">
        <h3>Store Support</h3>
        <p>Fast answers, 24/7</p>
      </div>
      <div class="support-widget-messages"></div>
      <div class="support-widget-input">
        <input type="text" placeholder="Ask about shipping, returns, or your order" />
        <button type="button">Send</button>
      </div>
    </div>
  `;

  document.body.appendChild(root);

  const toggleButton = root.querySelector(".support-widget-button");
  const panel = root.querySelector(".support-widget-panel");
  const messages = root.querySelector(".support-widget-messages");
  const input = root.querySelector("input");
  const sendButton = root.querySelector(".support-widget-input button");

  function addMessage(role, text) {
    const message = document.createElement("div");
    message.className = `support-widget-message ${role}`;
    message.textContent = text;
    messages.appendChild(message);
    messages.scrollTop = messages.scrollHeight;
  }

  function setBusy(isBusy) {
    sendButton.disabled = isBusy;
    input.disabled = isBusy;
  }

  async function sendMessage() {
    const text = input.value.trim();
    if (!text) {
      return;
    }
    input.value = "";
    addMessage("user", text);
    setBusy(true);

    let placeholder;
    try {
      placeholder = document.createElement("div");
      placeholder.className = "support-widget-message assistant";
      placeholder.innerHTML = '<div class="typing-indicator"><span></span><span></span><span></span></div>';
      messages.appendChild(placeholder);

      const response = await fetch(`${apiBase}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          conversation_id: sessionId,
        }),
      });

      const data = await response.json();
      placeholder.textContent = data.reply || "Sorry, I could not process that.";
    } catch (error) {
      if (placeholder) {
        placeholder.textContent = "Sorry, I could not reach support. Please try again.";
      }
    } finally {
      setBusy(false);
    }
  }

  toggleButton.addEventListener("click", () => {
    panel.classList.toggle("open");
    if (panel.classList.contains("open") && messages.children.length === 0) {
      addMessage("assistant", "Hi! How can I help with your order or store questions?");
    }
  });

  sendButton.addEventListener("click", sendMessage);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      sendMessage();
    }
  });
})();
