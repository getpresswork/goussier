// The text of the reader in all six styles.
const field = document.getElementById("text");
const lines = document.querySelectorAll(".styles dd");

field.parentElement.hidden = false;
field.addEventListener("input", () => {
    for (const line of lines) {
        line.textContent = field.value.trim() || field.placeholder;
    }
});
