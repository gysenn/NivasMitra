
/* EDIT ACCOUNT MODAL */

const editAccountBtn =
    document.getElementById("editAccountBtn");

const accountModal =
    document.getElementById("accountModal");

const closeAccountModal =
    document.getElementById("closeAccountModal");

const cancelAccountEdit =
    document.getElementById("cancelAccountEdit");


/* Open modal */

if (editAccountBtn) {

    editAccountBtn.addEventListener("click", function () {

        accountModal.classList.add("show");

    });

}


/* Close modal */

function closeModal() {

    accountModal.classList.remove("show");

}


if (closeAccountModal) {

    closeAccountModal.addEventListener(
        "click",
        closeModal
    );

}


if (cancelAccountEdit) {

    cancelAccountEdit.addEventListener(
        "click",
        closeModal
    );

}


/* Close when clicking outside */

if (accountModal) {

    accountModal.addEventListener(
        "click",
        function (event) {

            if (event.target === accountModal) {

                closeModal();

            }

        }
    );

}


/* SAVE ACCOUNT INFORMATION */

const accountForm =
    document.getElementById("accountForm");

const usernameValue =
    document.getElementById("usernameValue");

const emailValue =
    document.getElementById("emailValue");


if (accountForm) {

    function validateAccountUsername() {
        const username = document.getElementById("editUsername").value.trim();
        const error = document.getElementById("editUsernameError");

        if (username === "") {
            error.textContent = "Username is required.";
            return false;
        }
        if (username.length < 3) {
            error.textContent = "Username must be at least 3 characters.";
            return false;
        }
        if (username.length > 30) {
            error.textContent = "Username cannot exceed 30 characters.";
            return false;
        }
        if (!/^[A-Za-z].*$/.test(username)) {
            error.textContent = "Username must start with a letter.";
            return false;
        }
        error.textContent = "";
        return true;
    }

    function validateAccountEmail() {
        const email = document.getElementById("editEmail").value.trim();
        const error = document.getElementById("editEmailError");
        const emailPattern = /^[^\s@]+@gmail\.com$/i;

        if (email === "") {
            error.textContent = "Email is required.";
            return false;
        }
        if (!emailPattern.test(email)) {
            error.textContent = "Please enter a valid email address.";
            return false;
        }
        error.textContent = "";
        return true;
    }

    document.getElementById("editUsername").addEventListener("blur", validateAccountUsername);
    document.getElementById("editEmail").addEventListener("blur", validateAccountEmail);

    accountForm.addEventListener("submit", function (event) {
        if (!validateAccountUsername() || !validateAccountEmail()) {
            event.preventDefault();
        }
    });

}


/* PASSWORD SHOW / HIDE */

const passwordToggles =
    document.querySelectorAll(
        ".password-toggle"
    );


passwordToggles.forEach(function (button) {

    button.addEventListener(
        "click",
        function () {


            const targetId =
                button.getAttribute(
                    "data-target"
                );


            const input =
                document.getElementById(
                    targetId
                );


            const icon =
                button.querySelector("i");


            if (input.type === "password") {

                input.type = "text";

                icon.classList.remove(
                    "fa-eye"
                );

                icon.classList.add(
                    "fa-eye-slash"
                );

            } else {

                input.type = "password";

                icon.classList.remove(
                    "fa-eye-slash"
                );

                icon.classList.add(
                    "fa-eye"
                );

            }

        }
    );

});


/* CHANGE PASSWORD */

const passwordForm =
    document.getElementById(
        "passwordForm"
    );


if (passwordForm) {

    function validateCurrentPassword() {
        const value = document.getElementById("currentPassword").value;
        const error = document.getElementById("currentPasswordError");
        error.textContent = value === "" ? "Current password is required." : "";
        return value !== "";
    }

    function validateNewPassword() {
        const value = document.getElementById("newPassword").value;
        const error = document.getElementById("newPasswordError");

        if (value === "") {
            error.textContent = "New password is required.";
            return false;
        }
        if (value.length < 8) {
            error.textContent = "Password must be at least 8 characters.";
            return false;
        }
        if (!/[A-Z]/.test(value)) {
            error.textContent = "Password must contain at least one uppercase letter.";
            return false;
        }
        if (!/[a-z]/.test(value)) {
            error.textContent = "Password must contain at least one lowercase letter.";
            return false;
        }
        if (!/[0-9]/.test(value)) {
            error.textContent = "Password must contain at least one number.";
            return false;
        }
        error.textContent = "";
        return true;
    }

    function validateConfirmPassword() {
        const password = document.getElementById("newPassword").value;
        const confirmation = document.getElementById("confirmPassword").value;
        const error = document.getElementById("confirmPasswordError");

        if (confirmation === "") {
            error.textContent = "Please confirm your new password.";
            return false;
        }
        if (password !== confirmation) {
            error.textContent = "Passwords do not match.";
            return false;
        }
        error.textContent = "";
        return true;
    }

    document.getElementById("currentPassword").addEventListener("blur", validateCurrentPassword);
    document.getElementById("newPassword").addEventListener("blur", validateNewPassword);
    document.getElementById("confirmPassword").addEventListener("blur", validateConfirmPassword);

    passwordForm.addEventListener("submit", function (event) {
        const valid = validateCurrentPassword() && validateNewPassword() && validateConfirmPassword();
        if (!valid) {
            event.preventDefault();
        }
    });

}
