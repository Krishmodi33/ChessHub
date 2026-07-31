document.addEventListener("DOMContentLoaded", function () {
  //====================================================
  // GUARD AGAINST DOUBLE INITIALIZATION
  //====================================================

  const calendarEl = document.getElementById("calendar");

  if (!calendarEl || calendarEl.dataset.fcInitialized) {
    return;
  }

  calendarEl.dataset.fcInitialized = "true";

  //====================================================
  // STATE
  //====================================================

  let calendar;
  let selectedPlan = "basic";
  let selectedTime = null;
  let selectedWeekdays = []; // button index: Monday=0 .. Sunday=6
  let selectedTable = "Table 1";
  let selectedDates = [];
  let holidayDates = [];
  let bookedDates = [];

  //====================================================
  // ELEMENTS
  //====================================================

  const planCards = document.querySelectorAll(".plan-card");
  const timeCards = document.querySelectorAll(".time-card");
  const weekdayButtons = document.querySelectorAll(".weekday-grid button");
  const weekdayContainer = document.getElementById("weekdayContainer");
  const summaryPlan = document.getElementById("summaryPlan");
  const summaryTime = document.getElementById("summaryTime");
  const totalPrice = document.getElementById("totalPrice");
  const slotCount = document.getElementById("slotCount");
  const selectedDatesDiv = document.getElementById("selectedDates");
  const tableSelect = document.getElementById("tableSelect");

  //====================================================
  // DATE HELPERS
  //====================================================

  // FullCalendar date markers are UTC-based, so always read them with
  // UTC getters — local getters can shift the day and flip the month.

  // The visible grid for a month view spills into adjacent months
  // (e.g. July 2026 starts on June 28), so the range midpoint is the
  // only reliable way to recover "which month is this".
  function monthFromRange(start, end) {
    const mid = new Date((start.valueOf() + end.valueOf()) / 2);

    return {
      year: mid.getUTCFullYear(),
      month: mid.getUTCMonth() + 1,
    };
  }

  // Convert a weekday button index (Monday=0..Sunday=6, matches
  // Python's date.weekday()) into JS Date.getDay() convention
  // (Sunday=0..Saturday=6).
  function buttonIndexToJsDay(index) {
    return (index + 1) % 7;
  }

  // Compute every date in the currently visible month whose weekday
  // matches one of the given button indices. Used to preview the
  // monthly-plan selection instantly, before the backend confirms it.
  function computeWeekdayDatesForVisibleMonth(indices) {
    if (!calendar || indices.length === 0) return [];

    const { year, month } = monthFromRange(
      calendar.view.activeStart,
      calendar.view.activeEnd,
    );

    const jsDays = indices.map(buttonIndexToJsDay);

    const daysInMonth = new Date(year, month, 0).getDate();

    const dates = [];

    for (let d = 1; d <= daysInMonth; d++) {
      const dateObj = new Date(year, month - 1, d);

      if (jsDays.includes(dateObj.getDay())) {
        const mm = String(month).padStart(2, "0");
        const dd = String(d).padStart(2, "0");
        dates.push(`${year}-${mm}-${dd}`);
      }
    }

    return dates;
  }

  //====================================================
  // HIGHLIGHT SELECTED DATES ON THE CALENDAR
  //====================================================

  // FullCalendar does NOT re-run dayCellClassNames automatically when
  // selectedDates changes, and calendar.render() doesn't force it
  // either. So instead we directly toggle a class on the live day
  // cells, which FullCalendar tags with data-date="YYYY-MM-DD".
  function highlightSelectedDates() {
    if (!calendarEl) return;

    calendarEl
      .querySelectorAll(".fc-daygrid-day[data-date]")
      .forEach((cell) => {
        const dateStr = cell.getAttribute("data-date");

        cell.classList.toggle("selected-date", selectedDates.includes(dateStr));
      });
  }

  //====================================================
  // CALENDAR
  //====================================================

  function normalizeEvent(event) {
    if (!event || typeof event !== "object") {
      return null;
    }

    return {
      ...event,
      allDay: event.allDay ?? true,
      classNames: Array.isArray(event.classNames)
        ? event.classNames
        : event.className
          ? [event.className]
          : [],
    };
  }

  calendar = new FullCalendar.Calendar(
    calendarEl,

    {
      initialView: "dayGridMonth",

      height: 600,

      selectable: true,

      fixedWeekCount: false,

      headerToolbar: {
        left: "prev,next today",

        center: "title",

        right: "dayGridMonth",
      },

      events: function (fetchInfo, successCallback, failureCallback) {
        const { year, month } = monthFromRange(fetchInfo.start, fetchInfo.end);

        fetch(`/booking/calendar/?year=${year}&month=${month}`)
          .then((res) => res.json())
          .then((data) => {
            holidayDates = [];
            bookedDates = [];

            const events = Array.isArray(data)
              ? data.map(normalizeEvent).filter(Boolean)
              : [];

            events.forEach((event) => {
              if (event.classNames.includes("holiday")) {
                holidayDates.push(event.start);
              }

              if (event.classNames.includes("booked")) {
                bookedDates.push(event.start);
              }
            });

            successCallback(events);
          })
          .catch((err) => {
            console.error("Calendar events failed", err);
            failureCallback(err);
          });
      },

      dateClick(info) {
        const today = new Date();

        today.setHours(0, 0, 0, 0);

        if (info.date < today) {
          alert("Past dates cannot be selected.");

          return;
        }

        if (holidayDates.includes(info.dateStr)) {
          alert("Booking is not allowed on holidays.");
          return;
        }

        if (bookedDates.includes(info.dateStr)) {
          alert("This slot is already booked.");
          return;
        }

        if (selectedPlan === "monthly") {
          return;
        }

        selectDate(info.dateStr);
      },

      datesSet() {
        // Fires after the view has committed (new month rendered, day
        // cells recreated). Reapply highlighting for the new grid.
        if (selectedPlan === "monthly" && selectedWeekdays.length > 0) {
          selectedDates = computeWeekdayDatesForVisibleMonth(selectedWeekdays);
          updateSelectedDates();
        }

        highlightSelectedDates();

        if (selectedPlan === "monthly" && selectedWeekdays.length === 2) {
          loadMonthlyDates();
        }
      },
    },
  );

  window.fcCalendar = calendar;

  calendar.render();

  highlightSelectedDates();

  //====================================================
  // MONTHLY DATES
  //====================================================

  function loadMonthlyDates() {
    const { year, month } = monthFromRange(
      calendar.view.activeStart,
      calendar.view.activeEnd,
    );

    fetch("/booking/monthly/", {
      method: "POST",

      headers: {
        "Content-Type": "application/json",

        "X-CSRFToken": getCookie("csrftoken"),
      },

      body: JSON.stringify({
        year: year,

        month: month,

        weekdays: selectedWeekdays,
      }),
    })
      .then((r) => r.json())

      .then((data) => {
        selectedDates = data.dates;

        updateSelectedDates();

        highlightSelectedDates();

        updatePrice();
      })

      .catch((err) => {
        console.error("Monthly dates failed", err);
      });
  }

  //====================================================
  // PLAN SELECTION
  //====================================================

  planCards.forEach((card) => {
    card.addEventListener("click", function () {
      planCards.forEach((c) => c.classList.remove("active"));

      this.classList.add("active");

      selectedPlan = this.dataset.plan;

      summaryPlan.innerText =
        selectedPlan.charAt(0).toUpperCase() + selectedPlan.slice(1);

      selectedDates = [];

      selectedWeekdays = [];

      weekdayButtons.forEach((b) => b.classList.remove("active"));

      if (selectedPlan === "monthly") {
        weekdayContainer.style.display = "block";
      } else {
        weekdayContainer.style.display = "none";
      }

      updateSelectedDates();

      highlightSelectedDates();

      updatePrice();
    });
  });

  //====================================================
  // WEEKDAY SELECTION
  //====================================================

  weekdayButtons.forEach((button, index) => {
    button.addEventListener("click", function () {
      if (selectedWeekdays.includes(index)) {
        selectedWeekdays = selectedWeekdays.filter((day) => day !== index);

        this.classList.remove("active");
      } else {
        if (selectedWeekdays.length >= 2) {
          alert("Select only two weekdays.");
          return;
        }

        selectedWeekdays.push(index);

        this.classList.add("active");
      }

      // Preview instantly using local computation, no need to wait
      // on the network for the highlight to show up.
      selectedDates = computeWeekdayDatesForVisibleMonth(selectedWeekdays);

      updateSelectedDates();

      highlightSelectedDates();

      if (selectedWeekdays.length === 2) {
        // Confirm with the backend (also drives price/slot count).
        loadMonthlyDates();
      } else {
        updatePrice();
      }
    });
  });

  //====================================================
  // TIME
  //====================================================

  timeCards.forEach((card) => {
    card.addEventListener("click", function () {
      if (this.classList.contains("booked")) return;

      timeCards.forEach((c) => c.classList.remove("active"));

      this.classList.add("active");

      selectedTime = this.innerText;

      summaryTime.innerText = selectedTime;
    });
  });

  //====================================================
  // TABLE
  //====================================================

  tableSelect.addEventListener("change", function () {
    selectedTable = this.value;
  });

  //====================================================
  // DATE SELECT
  //====================================================

  function selectDate(date) {
    if (selectedPlan === "basic") {
      selectedDates = [date];
    } else if (selectedPlan === "custom") {
      if (selectedDates.includes(date)) {
        selectedDates = selectedDates.filter((d) => d !== date);
      } else {
        selectedDates.push(date);
      }
    }

    updateSelectedDates();

    highlightSelectedDates();

    updatePrice();
  }

  //====================================================
  // SHOW SELECTED DATES
  //====================================================

  function updateSelectedDates() {
    selectedDatesDiv.innerHTML = "";

    if (selectedDates.length === 0) {
      selectedDatesDiv.innerHTML = "No Date Selected";
    } else {
      selectedDates.forEach((date) => {
        const chip = document.createElement("span");

        chip.className = "selected-date-item";

        chip.innerText = date;

        selectedDatesDiv.appendChild(chip);
      });
    }

    slotCount.innerText = selectedDates.length;
  }

  //====================================================
  // PRICE
  //====================================================

  function updatePrice() {
    if (selectedDates.length === 0) {
      totalPrice.innerText = "₹0";

      return;
    }

    fetch("/booking/check/", {
      method: "POST",

      headers: {
        "Content-Type": "application/json",

        "X-CSRFToken": getCookie("csrftoken"),
      },

      body: JSON.stringify({
        plan: selectedPlan,

        dates: selectedDates,

        table: selectedTable,

        time: selectedTime,

        weekdays: selectedWeekdays,
      }),
    })
      .then((r) => r.json())

      .then((data) => {
        totalPrice.innerText = "₹" + data.total;

        slotCount.innerText = data.slots;
      })

      .catch((err) => {
        console.error("Price check failed", err);
      });
  }

  //====================================================
  // BOOKING
  //====================================================

  document.getElementById("proceedBtn").addEventListener("click", function () {
    if (selectedDates.length === 0) {
      alert("Please select date.");
      return;
    }

    if (selectedTime === null) {
      alert("Please select time.");
      return;
    }

    // Step 1 : Check booking availability
    fetch("/booking/check/", {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCookie("csrftoken"),
      },

      body: JSON.stringify({
        plan: selectedPlan,
        dates: selectedDates,
        table: selectedTable,
        time: selectedTime,
        weekdays: selectedWeekdays,
      }),
    })
      .then((r) => r.json())

      .then((data) => {
        if (!data.success) {
          alert(data.message);
          return;
        }

        // Step 2 : Create Razorpay Order
        fetch("/payment/create-order/", {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken"),
          },

          body: JSON.stringify({
            amount: data.total,
            booking: {
              plan: selectedPlan,
              dates: selectedDates,
              table: selectedTable,
              time: selectedTime,
              weekdays: selectedWeekdays,
            },
          }),
        })
          .then((r) => r.json())

          .then((order) => {
            if (!order.success) {
              alert(order.message);
              return;
            }

            var options = {
              key: order.key,

              amount: order.amount,

              currency: order.currency,

              order_id: order.order_id,

              name: "ChessHub",

              description: "ChessHub Booking",

              handler: function (response) {
                // Verify the signature server-side and persist the
                // booking only once Razorpay + Django both agree the
                // payment is genuine.
                fetch("/payment/verify-payment/", {
                  method: "POST",

                  headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCookie("csrftoken"),
                  },

                  body: JSON.stringify({
                    razorpay_order_id: response.razorpay_order_id,
                    razorpay_payment_id: response.razorpay_payment_id,
                    razorpay_signature: response.razorpay_signature,

                    booking: {
                      plan: selectedPlan,
                      dates: selectedDates,
                      table: selectedTable,
                      time: selectedTime,
                      weekdays: selectedWeekdays,
                    },
                  }),
                })
                  .then((r) => r.json())

                  .then((result) => {
                    if (!result.success) {
                      alert(result.message);
                      return;
                    }

                    alert("Payment successful! Your booking is confirmed.");

                    window.location.href = "/booking-management/";
                  })

                  .catch((err) => {
                    console.error("Payment verification failed", err);
                    alert(
                      "Payment succeeded but we couldn't confirm your booking. Please contact support.",
                    );
                  });
              },

              modal: {
                ondismiss: function () {
                  console.log("Checkout closed without completing payment.");
                },
              },

              theme: {
                color: "#3399cc",
              },
            };

            var rzp = new Razorpay(options);

            rzp.on("payment.failed", function (response) {
              console.error("Payment failed", response.error);
              alert("Payment failed: " + response.error.description);
            });

            rzp.open();
          });
      })

      .catch((err) => {
        console.error(err);
        alert("Something went wrong.");
      });
  });

  //====================================================
  // CSRF
  //====================================================

  function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");

      for (let cookie of cookies) {
        cookie = cookie.trim();

        if (cookie.startsWith(name + "=")) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));

          break;
        }
      }
    }

    return cookieValue;
  }
});
