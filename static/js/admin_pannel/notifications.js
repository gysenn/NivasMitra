const markAllRead = document.getElementById("markAllRead");
const unreadCount = document.getElementById("unreadCount");
const filter = document.getElementById("notificationFilter");


// Mark all notifications as read

if (markAllRead) {
    markAllRead.addEventListener("click", function () {

    const notifications =
        document.querySelectorAll(".notification");

    notifications.forEach(function (notification) {

        notification.classList.remove("unread");
        notification.classList.add("read");

    });

        if (unreadCount) {
            unreadCount.textContent = "0";
        }

    });
}


// Filter notifications

if (filter) {
    filter.addEventListener("change", function () {

    const notifications =
        document.querySelectorAll(".notification");

    notifications.forEach(function (notification) {

        if (filter.value === "all") {

            notification.style.display = "flex";

        }

        else if (
            filter.value === "unread" &&
            notification.classList.contains("unread")
        ) {

            notification.style.display = "flex";

        }

        else if (
            filter.value === "read" &&
            notification.classList.contains("read")
        ) {

            notification.style.display = "flex";

        }

        else {

            notification.style.display = "none";

        }

    });

    });
}
