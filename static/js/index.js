const toTop = document.querySelector(".to_top");

const listingCarousel = document.getElementById("toplisting-carousel");
const previousListing = document.querySelector(".carousel_arrow_left");
const nextListing = document.querySelector(".carousel_arrow_right");

if (listingCarousel && previousListing && nextListing) {
    const scrollAmount = () => Math.max(listingCarousel.clientWidth * 0.8, 280);
    previousListing.addEventListener("click", () => {
        listingCarousel.scrollBy({ left: -scrollAmount(), behavior: "smooth" });
    });
    nextListing.addEventListener("click", () => {
        listingCarousel.scrollBy({ left: scrollAmount(), behavior: "smooth" });
    });
}

let lastScroll = window.scrollY;

window.addEventListener("scroll", () => {
    let currentScroll = window.scrollY;

    if (currentScroll > lastScroll && currentScroll > 300) {
        // Scrolling down
        toTop.classList.add("show");
    } else {
        // Scrolling up
        toTop.classList.remove("show");
    }

    lastScroll = currentScroll;
});