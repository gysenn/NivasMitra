/* EDIT PROFILE MODAL */

const editProfileBtn = document.getElementById("editProfileBtn");
const profileModal = document.getElementById("profileModal");
const closeProfileModal = document.getElementById("closeProfileModal");
const cancelProfileEdit = document.getElementById("cancelProfileEdit");

/* OPEN MODAL */
if (editProfileBtn && profileModal) {
    editProfileBtn.addEventListener("click", function () {
        profileModal.classList.add("show");
    });
}

/* CLOSE MODAL */
function closeProfileModalFunction() {
    if (profileModal) {
        profileModal.classList.remove("show");
    }
}

if (closeProfileModal) {
    closeProfileModal.addEventListener("click", closeProfileModalFunction);
}

if (cancelProfileEdit) {
    cancelProfileEdit.addEventListener("click", closeProfileModalFunction);
}

/* CLOSE WHEN CLICKING OUTSIDE */
if (profileModal) {
    profileModal.addEventListener("click", function (event) {
        if (event.target === profileModal) {
            closeProfileModalFunction();
        }
    });
}

/* PROFILE PICTURE PREVIEW */
const profilePicInput = document.getElementById("profilePicInput");
const profilePicPreview = document.getElementById("profilePicPreview");

if (profilePicInput && profilePicPreview) {
    profilePicInput.addEventListener("change", function () {
        const file = this.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = function (e) {
                profilePicPreview.src = e.target.result;
                profilePicPreview.style.display = "block";
                const fallbackIcon = document.getElementById("profileFallbackIcon");
                if (fallbackIcon) fallbackIcon.style.display = "none";
            };
            reader.readAsDataURL(file);
        }
    });
}

/* SAVE PROFILE - VALIDATE ON SUBMIT */
 function validateName(input) {
        const name = input.value.trim();
        const err = document.getElementById("error_name");

        if (name === "") {
            err.textContent = "Name is required.";
            return false;
        }

        if (!/^[A-Za-z ]+$/.test(name)) {
            err.textContent = "Name can contain only letters and spaces.";
            return false;
        }

        err.textContent = "";
        return true;
    }
     function validateUsername(input) {
        const username = input.value.trim();
        const err = document.getElementById("error_username");

        if (username === "") {
            err.textContent = "Username is required.";
            return false;
        }

        if (!/^[A-Za-z][A-Za-z0-9]*$/.test(username)) {
            err.textContent = "Username must start with a letter and contain only letters and numbers.";
            return false;
        }

        err.textContent = "";
        return true;
    }
    function validateEmail(input) {
        const err = document.getElementById("error_email");
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!input.value.trim() || !re.test(input.value.trim())) {
            err.textContent = "Valid email is required.";
            return false;
        }
        err.textContent = "";
        return true;
    }
    function validatePhone(input) {
        const err = document.getElementById("error_phone");
        const phone = input.value.trim();
        if (phone == "") {
            err.textContent = "Please enter phone number.";
            return false;
        }
        if (phone && !/^(97|98)\d{8}$/.test(phone)) {
            err.textContent = "Please enter a valid 10-digit phone number.";
            return false;
        }

        err.textContent = "";
        return true;
    }

    const profileForm = document.getElementById("profileForm");
    if (profileForm) {
        profileForm.addEventListener("submit", function (e) {
            const fn = validateName(document.getElementById("editFirstName"));
            const ln = validateName(document.getElementById("editLastName"));
            const em = validateEmail(document.getElementById("editProfileEmail"));
            const p = validatePhone(document.getElementById("editPhone"));
            if (!fn || !ln || !em || !p) {
                e.preventDefault();
            }
        });
    }
