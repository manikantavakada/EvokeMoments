/************************************************************
 * EVENTS MODULE – CLEAN, PRODUCTION-GRADE
 * Responsibility:
 *  - List events
 *  - Search / filter
 *  - Add / Edit event
 ************************************************************/

let eventsTable = null;
let eventsCache = [];

function getStatusLabel(status) {
  switch (status) {
    case "UP": return "Upcoming";
    case "OG": return "Ongoing";
    case "CP": return "Completed";
    default: return status || "-";
  }
}

/* =========================================================
   INIT
========================================================= */
$(document).ready(function () {
  initDatepicker();
  initEventsTable();
  bindUIActions();
  bindBannerPreview();
  bindCharacterCounter();
  bindDateValidation();
  loadEventUsage();

  initQRPosterModal();  // ← ADD THIS LINE
});

/* =========================================================
   DATE PICKER
========================================================= */
function initDatepicker() {
  $(".date-field").each(function () {
    try { $(this).datepicker("destroy"); } catch (e) {}
  });

  $(".date-field").datepicker({
    format: "dd-mm-yyyy",
    autoclose: true
  });
}

/* =========================================================
   CHARACTER COUNTER FOR DESCRIPTION
========================================================= */
function bindCharacterCounter() {
  $("#evnt_desc").off("input").on("input", function () {
    const count = $(this).val().length;
    $("#charCount").text(count);
  });
}

/* =========================================================
   DATE VALIDATION (End Date >= Start Date)
========================================================= */
function bindDateValidation() {
  $("#evnt_start, #evnt_end").off("change").on("change", function () {
    validateDateRange();
  });
}

function validateDateRange() {
  const startDateStr = $("#evnt_start").val();
  const endDateStr = $("#evnt_end").val();

  if (!startDateStr || !endDateStr) {
    $("#dateValidationError").addClass("d-none");
    $("#evnt_end").removeClass("is-invalid");
    return true;
  }

  // Parse dates in DD-MM-YYYY format
  const startDate = parseDate(startDateStr);
  const endDate = parseDate(endDateStr);

  if (!startDate || !endDate) {
    $("#dateValidationError").addClass("d-none");
    return true;
  }

  const isValid = endDate >= startDate;

  if (!isValid) {
    $("#dateValidationError").removeClass("d-none");
    $("#evnt_end").addClass("is-invalid");
  } else {
    $("#dateValidationError").addClass("d-none");
    $("#evnt_end").removeClass("is-invalid");
  }

  return isValid;
}

function parseDate(dateStr) {
  // Expected format: DD-MM-YYYY
  const parts = dateStr.split("-");
  if (parts.length !== 3) return null;

  const day = parseInt(parts[0], 10);
  const month = parseInt(parts[1], 10);
  const year = parseInt(parts[2], 10);

  if (isNaN(day) || isNaN(month) || isNaN(year)) return null;

  return new Date(year, month - 1, day);
}


/* =========================================================
   LOAD EVENT USAGE (PREMIUM)
========================================================= */
async function loadEventUsage() {
  try {
    const res = await $.ajax({
      url: baseUrlClient + "adminevents/get_event_usage/",
      type: "GET",
      headers: { "X-CSRFToken": getCsrfToken() }
    });

    if (res.status === "success") {
      displayUsageBadge(res);
    }
  } catch (err) {
  }
}

function displayUsageBadge(data) {
  const { max_events, used_events, percentage, is_limit_near, is_limit_reached } = data;

  if (!max_events) {
    // Unlimited - hide badge
    $("#usageBadge").hide();
    return;
  }

  const $badge = $("#usageBadge");
  const badgeText = `${used_events}/${max_events}`;

  // Reset classes
  $badge.removeClass("warning critical");

  // Set text and tooltip
  $badge.text(badgeText);

  if (is_limit_reached) {
    // ❌ CRITICAL
    $badge.addClass("critical");
    $badge.attr("data-tooltip", "📦 Event limit reached. Upgrade package");
  } else if (is_limit_near) {
    // ⚠️ WARNING
    $badge.addClass("warning");
    $badge.attr("data-tooltip", `⚠️ ${max_events - used_events} slot${max_events - used_events !== 1 ? 's' : ''} left`);
  } else {
    // ✅ NORMAL
    $badge.attr("data-tooltip", `${Math.round(100 - percentage)}% available`);
  }

  $badge.show();
}

function updateModalUsageBadge() {
  const $badge = $("#modalUsageBadge");
  
  // Get from page badge data
  const badgeText = $("#usageBadge").text();
  const isCritical = $("#usageBadge").hasClass("critical");
  
  if (badgeText) {
    $badge.text(badgeText);
    $badge.removeClass("critical");
    if (isCritical) $badge.addClass("critical");
    $badge.show();
  } else {
    $badge.hide();
  }
}


/* =========================================================
   UI ACTIONS
========================================================= */
function bindUIActions() {
  $("#toggleSearchBtn").on("click", toggleSearchContainer);

  $("#searchBtn").on("click", searchAction);
  $("#clearSearchBtn").on("click", clearSearchAction);
  $("#hideSearchBtn").on("click", toggleSearchContainer);

  $("#addEventBtn").on("click", openAddEventModal);
  $("#saveEventBtn").on("click", submitEventForm);

  $("#eventModal").on("hidden.bs.modal", resetEventForm);

  $("#editEventBtn").on("click", function () {
    setFormReadOnly(false);

    $("#eventModalTitle").text("Edit Event");

    $("#editEventBtn").addClass("d-none");
    $("#saveEventBtn").removeClass("d-none");
  });
}

/* =========================================================
   EVENTS TABLE
========================================================= */
function initEventsTable() {
  eventsTable = $("#eventsTable").DataTable({
    fnRowCallback: function (nRow, aData, idx) {
      var oSettings = this.fnSettings();
      $("td:first", nRow).html(oSettings._iDisplayStart + idx + 1);
      return nRow;
    },

    processing: true,
    serverSide: true,
    paging: true,
    ordering: true,
    lengthChange: false,

    ajax: {
      url: baseUrlClient + "adminevents/events_tabledata/?datatable=true",
      type: "POST",
      headers: {
        "X-CSRFToken": getCsrfToken()
      },
      dataSrc: function (json) {
        eventsCache = json.data || [];
        return json.data;
      },
      error: errorCallBack
    },

    columns: [
      { data: "evnt_id" },
      { data: "evnt_name" },
      {
        data: "evnt_start",
        render: d => formatDate(d)
      },
      {
        data: "evnt_end",
        render: d => formatDate(d)
      },
      {
        data: "evnt_status",
        render: renderStatusBadge
      },
{
        data: "photo_count",
        render: function (count, type, row) {
          return `
            <a href="javascript:void(0)"
              onclick="navigateToPhotos(${row.evnt_id})"
              class="text-primary"
              title="Manage Photos">
              <i class="fa fa-images"></i>
              ${count || 0}
            </a>
          `;
        }
      },
      {
        data: "photo_access_enabled",
        orderable: false,
        render: function (val, type, row) {
          const checked = val ? "checked" : "";

          return `
            <label class="switch">
              <input type="checkbox"
                    class="photo-access-toggle"
                    data-id="${row.evnt_id}"
                    ${checked}>
              <span class="slider round"></span>
            </label>
          `;
        }
      },
      {
        data: null,
        orderable: false,
        className: "text-centre",
        render: renderActionButtons
      }
    ]
  });

  $("#eventsTable tbody").on("click", "tr", function (e) {

    // prevent opening modal when clicking action buttons OR toggle switch
    if (
      $(e.target).closest(".event-action-btn").length ||
      $(e.target).closest(".photo-access-toggle").length ||
      $(e.target).closest(".switch").length ||
      $(e.target).closest(".qr-btn").length
    ) {
      return;
    }

    const data = eventsTable.row(this).data();
    if (data) openViewEventModal(data.evnt_id);
  });
}

$("#eventsTable tbody").on("click", ".edit-btn", function (e) {
  e.stopPropagation();
  const data = eventsTable.row($(this).closest("tr")).data();
  if (data) openEditEventModal(data.evnt_id);
});

$("#eventsTable tbody").on("click", ".delete-btn", function (e) {
  e.stopPropagation();
  const data = eventsTable.row($(this).closest("tr")).data();
  if (data) {
    show_conformationModal(
      { message: `Are you sure you want to delete "${data.evnt_name}"? This will delete all related data.` },
      function (confirmation) {
        if (!confirmation) return;

        $.ajax({
          url: baseUrlClient + "adminevents/delete_event/",
          type: "DELETE",
          headers: { "X-CSRFToken": getCsrfToken() },
          contentType: "application/json",
          data: JSON.stringify({ evnt_id: data.evnt_id }),
          success: function (res) {
            if (res.status === "success") {
              eventsTable.ajax.reload(null, false);
              show_StatusModal(res.message || "Event deleted successfully", "success");
            } else {
              show_StatusModal(res.message || "Failed to delete event", "error");
            }
          },
          error: errorCallBack
        });
      }
    );
  }
});


$("#eventsTable tbody").on("click", ".qr-btn", function (e) {
  e.stopPropagation();
  const data = eventsTable.row($(this).closest("tr")).data();
  if (data) openQRPosterModal(data.evnt_id);
});


function openViewEventModal(eventId) {
  const event = eventsCache.find(e => e.evnt_id === eventId);
  if (!event) return;

  $("#photoAccessSection").removeClass("d-none");

  populateEventForm(event);

  setFormReadOnly(true);

  $("#eventModalTitle").text("Event Details");
  $("#saveEventBtn").addClass("d-none");
  $("#editEventBtn").removeClass("d-none");

  $("#eventModal").modal("show");
}


function populateEventForm(event) {
  $("#evnt_id").val(event.evnt_id);
  $("#evnt_name").val(event.evnt_name);
  $("#evnt_status").val(event.evnt_status); // keep raw for backend
  $("#evnt_status_label").text(getStatusLabel(event.evnt_status)); // if shown
  $("#evnt_start").val(formatDate(event.evnt_start));
  $("#evnt_end").val(formatDate(event.evnt_end));
  $("#evnt_desc").val(event.evnt_desc || "");
  
  // Update character counter when populating
  $("#charCount").text((event.evnt_desc || "").length);

  if ($("#photoAccessSection").length) {

    $("#photo_access_enabled").val(
      event.photo_access_enabled ? "1" : "0"
    );

    $("#photo_access_start").val(
      event.photo_access_start ? formatDate(event.photo_access_start) : ""
    );

    $("#photo_access_end").val(
      event.photo_access_end ? formatDate(event.photo_access_end) : ""
    );

  }

  if (event.evnt_banner) {
    $("#bannerPreviewImg").attr("src", event.evnt_banner);
    $("#bannerPreview").removeClass("d-none");
  } else {
    $("#bannerPreview").addClass("d-none");
  }
}


/* =========================================================
   RENDER HELPERS
========================================================= */
function renderStatusBadge(status) {
  const label = getStatusLabel(status);

  if (status === "UP") return `<span class="badge badge-warning">${label}</span>`;
  if (status === "OG") return `<span class="badge badge-info">${label}</span>`;
  if (status === "CP") return `<span class="badge badge-success">${label}</span>`;

  return `<span class="badge badge-secondary">${label}</span>`;
}


function renderActionButtons(data, type, row) {
  return `
    <a href="javascript:void(0)"
       onclick="navigateToPhotos(${row.evnt_id})"
       class="tableActionBtn"
       title="Manage Photos">
      <i class="fa fa-images"></i>
    </a>

    <a href="javascript:void(0)"
       class="tableActionBtn qr-btn"
       data-event-id="${row.evnt_id}"
       title="Generate QR Poster">
      <i class="fa fa-qrcode"></i>
    </a>

    <a href="javascript:void(0)"
       class="tableActionBtn edit-btn"
       title="Edit Event">
      <i class="fa fa-edit"></i>
    </a>

    <a href="javascript:void(0)"
       class="tableActionBtn delete-btn"
       title="Delete Event">
      <i class="fa fa-trash"></i>
    </a>
  `;
}

/* =========================================================
   NAVIGATE TO PHOTOS PAGE
========================================================= */
function navigateToPhotos(eventId) {
  // Store event ID in sessionStorage (temp storage)
  sessionStorage.setItem('selectedEventId', eventId);
  // Navigate to photos page
  window.location.href = "/clientadmin/photos/";
}



function formatDate(value) {
  if (!value) return "";
  return convertDateFormater(value, "YYYY-MM-DDTHH:mm:ssZ", "DD-MM-YYYY");
}


/* =========================================================
   SEARCH (SERVER-SIDE DATATABLE – OLD STYLE, CORRECT)
========================================================= */
function toggleSearchContainer() {
  var $search = $(".searchContainer");

  if ($search.hasClass("d-none")) {
    $search.removeClass("d-none").hide().slideDown(150);
    $search.find("input,select").filter(":visible").first().focus();
  } else {
    $search.slideUp(150, function () {
      $search.addClass("d-none");
    });
  }
}

function searchAction() {
  var table = $("#eventsTable").DataTable();

  table.columns(1).search($("#searchEventName").val() || "");
  table.columns(2).search($("#searchStartDate").val() || "");
  table.columns(3).search($("#searchEndDate").val() || "");
  table.columns(4).search($("#searchStatus").val() || "");

  table.draw();
}

function clearSearchAction() {
  $(".searchContainer input").val("");
  $(".searchContainer select").val("");

  $(".search_date .date-field").each(function () {
    try { $(this).datepicker("clearDates"); } catch (e) {}
    $(this).val("");
  });

  $(".searchContainer .datePicker i")
    .removeClass("fa-calendar-times")
    .addClass("fa-calendar-alt");

  var table = $("#eventsTable").DataTable();
  table.search("").columns().search("").draw();
}




/* =========================================================
   ADD / EDIT EVENT
========================================================= */
function openAddEventModal() {
  // Check if limit reached
  if ($("#usageBadge").hasClass("critical")) {
    show_StatusModal(
      "Event limit reached. Please upgrade your package to add more events.",
      "warning"
    );
    return;
  }

  resetEventForm();
  setFormReadOnly(false);
  $("#photoAccessSection").addClass("d-none");
  updateModalUsageBadge();
  
  $("#eventModalTitle").text("Add Event");
  $("#editEventBtn").addClass("d-none");
  $("#saveEventBtn").removeClass("d-none");
  $("#eventModal").modal("show");
}



function openEditEventModal(eventId) {
  const event = eventsCache.find(e => e.evnt_id === eventId);
  if (!event) return;

  $("#photoAccessSection").removeClass("d-none");

  /* -------------------------------
     Populate form fields
  -------------------------------- */
  $("#eventModalTitle").text("Edit Event");

  populateEventForm(event);

  /* -------------------------------
     Banner preview
  -------------------------------- */
  if (event.evnt_banner) {
    $("#bannerPreviewImg").attr("src", event.evnt_banner);
    $("#bannerPreview").removeClass("d-none");
  } else {
    $("#bannerPreview").addClass("d-none");
    $("#bannerPreviewImg").attr("src", "");
  }

  // IMPORTANT: reset file input so selecting same file again works
  $("#evnt_banner").val("");

  /* -------------------------------
     EDIT MODE (enable form)
  -------------------------------- */
  setFormReadOnly(false);      // 👈 critical
  $("#saveEventBtn").show();   // 👈 ensure visible

  $("#editEventBtn").addClass("d-none");
  $("#saveEventBtn").removeClass("d-none");

  /* -------------------------------
     Show modal
  -------------------------------- */
  $("#eventModal").modal("show");
}


function setFormReadOnly(readOnly) {
  $("#eventForm input, #eventForm textarea, #eventForm select")
    .prop("disabled", readOnly);

  $("#evnt_banner").prop("disabled", readOnly);

  if (readOnly) {
    $("#removeBannerBtn").hide();
  } else {
    $("#removeBannerBtn").show();
  }
}


/* =========================================================
   SUBMIT FORM
========================================================= */
function submitEventForm() {
  const form = document.getElementById("eventForm");
  
  // Validate form basic fields
  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }

  // Validate date range
  if (!validateDateRange()) {
    show_StatusModal("End date must be after or equal to start date", "error");
    return;
  }

  const formData = new FormData(form);
  const isUpdate = !!$("#evnt_id").val();

  // ============================================
  // REMOVE PHOTO ACCESS FIELDS WHEN ADDING EVENT
  // ============================================
  if (!isUpdate) {
    formData.delete("photo_access_enabled");
    formData.delete("photo_access_start");
    formData.delete("photo_access_end");
  }

  const url = isUpdate
    ? baseUrlClient + "adminevents/update_event/"
    : baseUrlClient + "adminevents/add_event/";

  $.ajax({
    url: url,
    type: "POST",
    headers: {
      "X-CSRFToken": getCsrfToken()
    },
    data: formData,
    processData: false,
    contentType: false,
    success: function (res) {
      if (res.status === "success") {
        $("#eventModal").modal("hide");
        
        // Clear banner field after successful creation (only for add)
        if (!isUpdate) {
          $("#evnt_banner").val("");
          $("#bannerPreview").addClass("d-none");
          $("#bannerPreviewImg").attr("src", "");
        }
        
        eventsTable.ajax.reload(null, false);
        show_StatusModal(res.message || "Success", "success");
      } else {
        show_StatusModal(res.message || "Operation failed", "error");
      }
    },
    error: errorCallBack
  });
}


function bindBannerPreview() {
  $("#evnt_banner").off("change").on("change", function () {
    const file = this.files[0];
    if (!file) return;

    // ========================================
    // FILE VALIDATION
    // ========================================
    const maxSize = 5 * 1024 * 1024; // 5MB
    const allowedFormats = ["image/jpeg", "image/png", "image/gif", "image/webp", "image/svg+xml"];

    // Check file size
    if (file.size > maxSize) {
      show_StatusModal("File size must be under 5MB", "error");
      this.value = "";
      return;
    }

    // Check file format
    if (!allowedFormats.includes(file.type)) {
      show_StatusModal("Only JPG, PNG, GIF, WebP, SVG allowed", "error");
      this.value = "";
      return;
    }

    // ========================================
    // SHOW PREVIEW IF VALID
    // ========================================
    const reader = new FileReader();
    reader.onload = function (e) {
      $("#bannerPreviewImg").attr("src", e.target.result);
      $("#bannerPreview").removeClass("d-none");
    };
    reader.readAsDataURL(file);
  });

  $("#removeBannerBtn").off("click").on("click", function () {
    $("#evnt_banner").val("");
    $("#bannerPreviewImg").attr("src", "");
    $("#bannerPreview").addClass("d-none");
  });
}


/* =========================================================
   Download Excel
========================================================= */

$("#downloadExcelBtn").on("click", function () {
  const params = new URLSearchParams();

  const name = $("#searchEventName").val();
  const start = $("#searchStartDate").val();
  const end = $("#searchEndDate").val();
  const status = $("#searchStatus").val();

  if (name) params.append("evnt_name", name);
  if (start) params.append("start_date", start);
  if (end) params.append("end_date", end);
  if (status) params.append("status", status);

  // tenant if applicable
  if (typeof tenant !== "undefined") {
    params.append("tenant", tenant);
  }

  const url =
    baseUrlClient +
    "adminevents/events_excel/?" +
    params.toString();

  // trigger download
  const a = document.createElement("a");
  a.href = url;
  a.setAttribute("download", "");
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
});

/* =========================================================
   PHOTO ACCESS TOGGLE (TABLE SLIDER)
========================================================= */

$("#eventsTable tbody").on("change", ".photo-access-toggle", function (e) {

  e.stopPropagation(); // prevent row click opening modal

  const evnt_id = $(this).data("id");
  const enabled = $(this).is(":checked") ? "1" : "0";

  const formData = new FormData();
  formData.append("evnt_id", evnt_id);
  formData.append("photo_access_enabled", enabled);

  $.ajax({
    url: baseUrlClient + "adminevents/update_event/",
    type: "POST",
    headers: {
      "X-CSRFToken": getCsrfToken()
    },
    data: formData,
    processData: false,
    contentType: false,

    success: function (res) {

      if (res.status === "success") {

        // Update cache so modal shows correct value without reload
        const event = eventsCache.find(e => e.evnt_id === evnt_id);
        if (event) {
          event.photo_access_enabled = enabled === "1";
        }

      } else {
        show_StatusModal("Failed to update photo access", "error");
        eventsTable.ajax.reload(null, false);
      }
    },

    error: function () {
      show_StatusModal("Failed to update photo access", "error");
      eventsTable.ajax.reload(null, false);
    }
  });

});




/* =========================================================
   RESET FORM
========================================================= */
function resetEventForm() {
  $("#eventForm")[0].reset();
  $("#evnt_id").val("");
  
  // Clear character counter
  $("#charCount").text("0");
  
  // Clear date validation error
  $("#dateValidationError").addClass("d-none");
  $("#evnt_end").removeClass("is-invalid");

  // Clear banner preview
  $("#bannerPreview").addClass("d-none");
  $("#bannerPreviewImg").attr("src", "");
  $("#evnt_banner").val("");

  $("#editEventBtn").addClass("d-none");
  $("#saveEventBtn").removeClass("d-none");
}


// Close modal on ESC
$(document).on("keydown", function(e) {
  if (e.key === "Escape") {
    // Close event modal (events page)
    if ($("#eventModal").hasClass("show")) {
      $("#eventModal").modal("hide");
    }
    // Close upload box (photos page)
    if (!$("#uploadBox").hasClass("d-none")) {
      resetUploadBox();
    }
  }
});
