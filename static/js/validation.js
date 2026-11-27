/* USERNAME VALIDATION */

function validateUsername() {

    const username = document.getElementById("uname").value.trim();
    const error = document.getElementById("username_error");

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

    // Username must start with a letter
    if (!/^[A-Za-z].*$/.test(username)) {
        error.textContent = "Username must start with a letter.";
        return false;
    }

    error.textContent = "";
    return true;
}


/* EMAIL VALIDATION */

function validateEmail() {

    const email = document.getElementById("ugmail").value.trim();
    const error = document.getElementById("email_error");

    if (email === "") {
        error.textContent = "Gmail is required.";
        return false;
    }

    // Gmail only
    const emailPattern = /^[^\s@]+@gmail\.com$/i;

    if (!emailPattern.test(email)) {
        error.textContent = "Please enter a valid Gmail address.";
        return false;
    }

    error.textContent = "";
    return true;
}


/* ACCOUNT TYPE VALIDATION */

function validateAccountType() {

    const accountType = document.getElementById("account_type").value;
    const error = document.getElementById("account_type_error");

    if (accountType === "") {
        error.textContent = "Please select an account type.";
        return false;
    }

    error.textContent = "";
    return true;
}


/* PASSWORD VALIDATION */

function validatePassword() {

    const password = document.getElementById("upassword").value;
    const error = document.getElementById("password_error");

    if (password === "") {
        error.textContent = "Password is required.";
        return false;
    }

    if (password.length < 8) {
        error.textContent = "Password must be at least 8 characters.";
        return false;
    }

    if (!/[A-Z]/.test(password)) {
        error.textContent =
            "Password must contain at least one uppercase letter.";
        return false;
    }

    if (!/[a-z]/.test(password)) {
        error.textContent =
            "Password must contain at least one lowercase letter.";
        return false;
    }

    if (!/[0-9]/.test(password)) {
        error.textContent =
            "Password must contain at least one number.";
        return false;
    }

    error.textContent = "";
    return true;
}


/* CONFIRM PASSWORD VALIDATION */

function validateConfirmPassword() {

    const password = document.getElementById("upassword").value;
    const confirmPassword =
        document.getElementById("uconfrimpassword").value;

    const error =
        document.getElementById("confirm_password_error");

    if (confirmPassword === "") {
        error.textContent = "Please confirm your password.";
        return false;
    }

    if (password !== confirmPassword) {
        error.textContent = "Passwords do not match.";
        return false;
    }

    error.textContent = "";
    return true;
}


/* FORM VALIDATION */

const signupForm = document.getElementById("signupForm");

if (signupForm) {

    signupForm.addEventListener("submit", function (event) {

        const usernameValid = validateUsername();
        const emailValid = validateEmail();
        const accountTypeValid = validateAccountType();
        const passwordValid = validatePassword();
        const confirmPasswordValid = validateConfirmPassword();

        if (
            !usernameValid ||
            !emailValid ||
            !accountTypeValid ||
            !passwordValid ||
            !confirmPasswordValid
        ) {
            event.preventDefault();
        }
    });
}
const loginForm = document.getElementById("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", function (event) {

        const emailValid = validateEmail();
        const passwordValid = validatePassword();

        if (
            !emailValid ||
            !passwordValid 
        ) {
            event.preventDefault();
        }
    });
}

/* SHOW / HIDE PASSWORD */

function togglePassword(inputId, icon) {

    const passwordInput = document.getElementById(inputId);

    if (passwordInput.type === "password") {

        passwordInput.type = "text";

        icon.classList.remove("fa-eye");
        icon.classList.add("fa-eye-slash");

    } else {

        passwordInput.type = "password";

        icon.classList.remove("fa-eye-slash");
        icon.classList.add("fa-eye");
    }
}
