// Désactive la soumission multiple des formulaires pour éviter les doublons.
document.addEventListener("submit", function (event) {
    const form = event.target;
    const submitButtons = form.querySelectorAll("button[type='submit']");

    submitButtons.forEach(function (button) {
        button.disabled = true;
    });
});

console.log("SantéPartage chargé");
