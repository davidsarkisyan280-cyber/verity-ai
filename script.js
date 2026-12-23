const mode = document.getElementById("mode");
const imageArea = document.getElementById("imageArea");
const imageInput = document.getElementById("image");
const promptInput = document.getElementById("prompt");
const generateButton = document.getElementById("generate");
const statusText = document.getElementById("status");
const settingsButton = document.getElementById("settings");
const watermark = document.getElementById("watermark");

const USERNAME_KEY = "verity_ai_username";

function getUsername() {
    return localStorage.getItem(USERNAME_KEY);
}

function setUsername(username) {
    username = username.trim().replace(/^@/, "");

    if (!/^[a-zA-Z0-9_.]{2,30}$/.test(username)) {
        alert("Введите корректный username (2–30 символов).");
        return false;
    }

    localStorage.setItem(USERNAME_KEY, username);
    updateWatermark();

    return true;
}

function updateWatermark() {
    const username = getUsername();
    watermark.textContent = username
        ? "@" + username
        : "@username";
}

function initialSetup() {
    if (getUsername()) {
        updateWatermark();
        return;
    }

    const username = prompt(
        "Добро пожаловать в Verity AI!\nПридумайте свой username:"
    );

    if (username && setUsername(username)) {
        return;
    }

    alert("Username можно установить позже через настройки.");
    updateWatermark();
}

mode.addEventListener("change", () => {
    const isImageMode = mode.value === "image";

    imageArea.hidden = !isImageMode;

    if (!isImageMode) {
        imageInput.value = "";
    }
});

settingsButton.addEventListener("click", () => {
    const current = getUsername() || "";

    const username = prompt(
        "Настройки Verity AI\nВведите новый username:",
        current
    );

    if (username !== null) {
        if (setUsername(username)) {
            alert("Username успешно изменён!");
        }
    }
});

generateButton.addEventListener("click", () => {
    const promptText = promptInput.value.trim();

    if (!promptText) {
        statusText.textContent = "Сначала опишите своё видео.";
        return;
    }

    if (mode.value === "image" && !imageInput.files.length) {
        statusText.textContent = "Загрузите исходное изображение.";
        return;
    }

    statusText.textContent =
        "Интерфейс готов. API генерации ещё не подключён.";

    console.log({
        mode: mode.value,
        model: "seedance-2.0-fast",
        prompt: promptText
    });
});

initialSetup();