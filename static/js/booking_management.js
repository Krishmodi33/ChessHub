document.addEventListener("DOMContentLoaded", function () {
  // ============================
  // Elements
  // ============================

  const viewModal = document.getElementById("viewModal");
  const rescheduleModal = document.getElementById("rescheduleModal");
  const deleteModal = document.getElementById("deleteModal");

  const viewButtons = document.querySelectorAll(".view-btn");

  const closeViewModal = document.getElementById("closeViewModal");
  const closeRescheduleModal = document.getElementById("closeRescheduleModal");
  const cancelReschedule = document.getElementById("cancelReschedule");
  const cancelDelete = document.getElementById("cancelDelete");

  const openRescheduleModal = document.getElementById("openRescheduleModal");
  const openDeleteModal = document.getElementById("openDeleteModal");

  const rescheduleForm = document.getElementById("rescheduleForm");
  const deleteForm = document.getElementById("deleteForm");

  let bookingId = null;

  // ============================
  // Open View Modal
  // ============================
console.log("booking_management.js loaded");
  viewButtons.forEach((button) => {
    button.addEventListener("click", function () {
      bookingId = this.dataset.id;

      document.getElementById("modalUser").textContent = this.dataset.user;

      document.getElementById("modalDate").textContent = this.dataset.date;

      document.getElementById("modalTime").textContent = this.dataset.time;

      document.getElementById("modalTable").textContent = this.dataset.table;

      document.getElementById("modalPlan").textContent = this.dataset.plan;

      document.getElementById("modalPrice").textContent =
        "₹" + this.dataset.price;

      const status = document.getElementById("modalStatus");

      status.textContent = this.dataset.status;

      status.className = "status";

      status.classList.add(this.dataset.status.toLowerCase());

      viewModal.classList.add("active");
    });
  });

  // ============================
  // Close View Modal
  // ============================

  closeViewModal.addEventListener("click", function () {
    viewModal.classList.remove("active");
  });

  // ============================
  // Open Reschedule
  // ============================

  openRescheduleModal.addEventListener("click", function () {
    viewModal.classList.remove("active");

    rescheduleForm.action = `/booking-management/reschedule/${bookingId}/`;

    rescheduleModal.classList.add("active");
  });

  // ============================
  // Close Reschedule
  // ============================

  closeRescheduleModal.addEventListener("click", function () {
    rescheduleModal.classList.remove("active");
  });

  cancelReschedule.addEventListener("click", function () {
    rescheduleModal.classList.remove("active");
  });

  // ============================
  // Open Delete
  // ============================

  openDeleteModal.addEventListener("click", function () {
    viewModal.classList.remove("active");

    deleteForm.action = `/booking-management/delete/${bookingId}/`;

    deleteModal.classList.add("active");
  });

  // ============================
  // Close Delete
  // ============================

  cancelDelete.addEventListener("click", function () {
    deleteModal.classList.remove("active");
  });

  // ============================
  // Click Outside
  // ============================

  window.addEventListener("click", function (event) {
    if (event.target === viewModal) {
      viewModal.classList.remove("active");
    }

    if (event.target === rescheduleModal) {
      rescheduleModal.classList.remove("active");
    }

    if (event.target === deleteModal) {
      deleteModal.classList.remove("active");
    }
  });

  // ============================
  // ESC Key
  // ============================

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      viewModal.classList.remove("active");

      rescheduleModal.classList.remove("active");

      deleteModal.classList.remove("active");
    }
  });
});
