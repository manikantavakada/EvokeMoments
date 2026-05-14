/************************************************************
 * QR POSTER GENERATOR MODULE – FINAL PRODUCTION VERSION
 * Complete: Event Banner + Logo TOP-RIGHT + Perfect Preview
 ************************************************************/

let qrPosterData = {};

/* =========================================================
   INIT
========================================================= */
function initQRPosterModal() {
  bindQRPosterUIActions();
  bindQRPosterFormChanges();
  bindLogoPreview();
  setTimeout(() => updatePosterPreview(), 100);
}

/* =========================================================
   OPEN QR POSTER MODAL - FIXED & FINAL
========================================================= */
function openQRPosterModal(eventId) {
  
  // Get event data from cache
  const event = eventsCache.find(e => e.evnt_id === eventId);
  
  if (!event) {
    show_StatusModal("Event not found", "error");
    return;
  }

  // Store event data globally
  qrPosterData = {
    evnt_id: event.evnt_id,
    evnt_name: event.evnt_name,
    evnt_start: event.evnt_start,
    evnt_end: event.evnt_end,
    evnt_banner: event.evnt_banner,
    evnt_desc: event.evnt_desc
  };

  // IMPORTANT: Set event ID BEFORE opening modal
  $("#qr_evnt_id").val(eventId);

  // Reset form fields ONLY (NOT the hidden field)
  resetQRPosterFormFields();

  // Show modal
  $("#qrPosterModal").modal("show");

  // Generate preview
  setTimeout(() => updatePosterPreview(), 200);
}

/* =========================================================
   UI ACTIONS BINDING
========================================================= */
function bindQRPosterUIActions() {
  $("#downloadQRPosterBtn").off("click").on("click", downloadQRPoster);

  $("#qrPosterModal").off("hidden.bs.modal").on("hidden.bs.modal", function() {
    resetQRPosterFormFields();
  });

  $("#closeQRPosterBtn").off("click").on("click", function(e) {
    e.preventDefault();
    $("#qrPosterModal").modal("hide");
  });
}

/* =========================================================
   FORM CHANGES - UPDATE PREVIEW LIVE
========================================================= */
function bindQRPosterFormChanges() {
  // Design option change
  $("input[name='design_option']").off("change").on("change", function() {
    updatePosterPreview();
  });

  // Optional fields
  $("#qr_contact").off("input").on("input", function() {
    updatePosterPreview();
  });

  $("#qr_venue").off("input").on("input", function() {
    updatePosterPreview();
  });

  $("#qr_website").off("input").on("input", function() {
    updatePosterPreview();
  });

  // Banner option change
  $("input[name='banner_option']").off("change").on("change", function() {
    updatePosterPreview();
  });
}

/* =========================================================
   LOGO PREVIEW
========================================================= */
function bindLogoPreview() {
  $("#qr_client_logo").off("change").on("change", function() {
    const file = this.files[0];
    if (!file) return;

    const maxSize = 2 * 1024 * 1024;
    const allowedFormats = ["image/jpeg", "image/png", "image/gif", "image/webp"];

    if (file.size > maxSize) {
      show_StatusModal("File size must be under 2MB", "error");
      this.value = "";
      return;
    }

    if (!allowedFormats.includes(file.type)) {
      show_StatusModal("Only JPG, PNG, GIF, WebP allowed", "error");
      this.value = "";
      return;
    }

    const reader = new FileReader();
    reader.onload = function(e) {
      $("#logoPreviewImg").attr("src", e.target.result);
      $("#logoPreview").removeClass("d-none");
      updatePosterPreview();
    };
    reader.readAsDataURL(file);
  });

  $("#removeLogoBtn").off("click").on("click", function(e) {
    e.preventDefault();
    $("#qr_client_logo").val("");
    $("#logoPreview").addClass("d-none");
    $("#logoPreviewImg").attr("src", "");
    updatePosterPreview();
  });
}

/* =========================================================
   LIVE POSTER PREVIEW - COMPLETE REDESIGN
========================================================= */
function updatePosterPreview() {
  if (!qrPosterData || !qrPosterData.evnt_name) {
    return;
  }

  const designOption = $("input[name='design_option']:checked").val() || "light";
  const bannerOption = $("input[name='banner_option']:checked").val() || "with";
  const contact = $("#qr_contact").val() ? $("#qr_contact").val().trim() : "";
  const venue = $("#qr_venue").val() ? $("#qr_venue").val().trim() : "";
  const website = $("#qr_website").val() ? $("#qr_website").val().trim() : "";
  const hasLogo = $("#logoPreview").hasClass("d-none") === false;
  const logoSrc = $("#logoPreviewImg").attr("src");
  const hasBanner = bannerOption === "with" && qrPosterData.evnt_banner ? true : false;
  const bannerSrc = qrPosterData.evnt_banner;

  // Build preview HTML structure
  let previewHTML = `
    <div class="poster-preview ${designOption === 'light' ? 'light-mode' : 'dark-mode'}">
      
      <!-- ================= BANNER SECTION ================= -->
      <div class="preview-banner-section">
  `;

  if (hasBanner) {
    previewHTML += `
        <div class="preview-banner">
          <img src="${escapeHTML(bannerSrc)}" alt="Event Banner" class="preview-banner-img">
        </div>
    `;
  }

  previewHTML += `
      </div>

      <!-- ================= HEADER SECTION ================= -->
      <div class="preview-header-section">
        <div class="preview-header-bar"></div>
  `;

  // Logo in TOP-RIGHT
  if (hasLogo) {
    previewHTML += `
        <div class="preview-logo-container">
          <img src="${escapeHTML(logoSrc)}" alt="Client Logo" class="preview-logo">
        </div>
    `;
  }

  previewHTML += `
        <div class="preview-title">${escapeHTML(qrPosterData.evnt_name)}</div>
        <div class="preview-date">${formatEventDate(qrPosterData.evnt_start, qrPosterData.evnt_end)}</div>
      </div>

      <!-- ================= QR SECTION ================= -->
      <div class="preview-qr-section">
        <div class="preview-qr-box">
          <div class="preview-qr-placeholder">📱 QR</div>
        </div>
        <div class="preview-qr-text">Scan to view event photos</div>
      </div>

      <!-- ================= DETAILS SECTION ================= -->
  `;

  // Only show details if at least one field is filled
  if (contact || venue || website) {
    previewHTML += `
      <div class="preview-details-section">
        <div class="preview-details-divider"></div>
        <div class="preview-details-container">
          
          <!-- LEFT COLUMN: Contact + Venue -->
          <div class="preview-details-left">
    `;

    if (contact) {
      previewHTML += `
            <div class="preview-detail-item">
              <div class="preview-detail-label">CONTACT</div>
              <div class="preview-detail-value">${escapeHTML(contact)}</div>
            </div>
      `;
    }

    if (venue) {
      previewHTML += `
            <div class="preview-detail-item">
              <div class="preview-detail-label">VENUE</div>
              <div class="preview-detail-value">${escapeHTML(venue.substring(0, 35))}</div>
            </div>
      `;
    }

    previewHTML += `
          </div>

          <!-- RIGHT COLUMN: Website -->
          <div class="preview-details-right">
    `;

    if (website) {
      previewHTML += `
            <div class="preview-detail-item">
              <div class="preview-detail-label">WEBSITE</div>
              <div class="preview-detail-value">${escapeHTML(website)}</div>
            </div>
      `;
    }

    previewHTML += `
          </div>
        </div>
      </div>
    `;
  }

  // Footer bar
  previewHTML += `
      <!-- ================= FOOTER SECTION ================= -->
      <div class="preview-footer-bar"></div>
    </div>
  `;

  $(".poster-preview-container").html(previewHTML);
}

/* =========================================================
   FORMAT EVENT DATE
========================================================= */
function formatEventDate(startDate, endDate) {
  try {
    const start = new Date(startDate).toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric"
    });

    const end = new Date(endDate).toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric"
    });

    return `${start} • ${end}`;
  } catch (e) {
    return "Event Date";
  }
}

/* =========================================================
   ESCAPE HTML - SECURITY
========================================================= */
function escapeHTML(text) {
  if (!text) return "";
  const map = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;"
  };
  return String(text).replace(/[&<>"']/g, m => map[m]);
}

/* =========================================================
   DOWNLOAD QR POSTER - FINAL VERSION
========================================================= */
function downloadQRPoster() {
  // Get values
  const evnt_id = $("#qr_evnt_id").val();
  const designOption = $("input[name='design_option']:checked").val();
  const bannerOption = $("input[name='banner_option']:checked").val();
  const contact = $("#qr_contact").val() ? $("#qr_contact").val().trim() : "";
  const venue = $("#qr_venue").val() ? $("#qr_venue").val().trim() : "";
  const website = $("#qr_website").val() ? $("#qr_website").val().trim() : "";

  // Validate Event ID
  if (!evnt_id || evnt_id === "" || evnt_id === null) {
    show_StatusModal("Event ID is missing. Please close and reopen the modal.", "error");
    return;
  }

  // Validate Design Option
  if (!designOption) {
    show_StatusModal("Please select a design theme (Light or Dark)", "error");
    return;
  }

  // Show loading state
  const $btn = $("#downloadQRPosterBtn");
  const originalText = $btn.html();
  $btn.addClass("loading").prop("disabled", true);

  // Prepare form data
  const formData = new FormData();
  formData.append("evnt_id", evnt_id);
  formData.append("design_option", designOption);
  formData.append("file_format", "pdf");  // Always PDF
  formData.append("banner_option", bannerOption);
  formData.append("contact", contact);
  formData.append("venue", venue);
  formData.append("website", website);

  // Add logo if uploaded
  const logoFile = $("#qr_client_logo")[0].files[0];
  if (logoFile) {
    formData.append("client_logo", logoFile);
  }

  // Make request
  $.ajax({
    url: baseUrlClient + "qrposter/generate_qr_poster/",
    type: "POST",
    headers: {
      "X-CSRFToken": getCsrfToken()
    },
    data: formData,
    processData: false,
    contentType: false,
    xhrFields: {
      responseType: "blob"
    },

    success: function(blob, status, xhr) {
      
      let filename = "QR_Poster.pdf";
      const disposition = xhr.getResponseHeader("Content-Disposition");
      
      if (disposition) {
        const filenameMatch = disposition.match(/filename="?([^"]*)"?/);
        if (filenameMatch && filenameMatch[1]) {
          filename = filenameMatch[1];
        }
      }

      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      show_StatusModal("Poster downloaded successfully!", "success");
      
      setTimeout(() => {
        $("#qrPosterModal").modal("hide");
      }, 500);
    },

    error: function(xhr, status, error) {
      
      let errorMsg = "Failed to generate poster";
      
      try {
        const response = JSON.parse(new TextDecoder().decode(xhr.response));
        errorMsg = response.message || errorMsg;
      } catch (e) {
        errorMsg = `Server Error: ${xhr.status}`;
      }

      show_StatusModal(errorMsg, "error");
    },

    complete: function() {
      $btn.removeClass("loading").prop("disabled", false).html(originalText);
    }
  });
}

/* =========================================================
   RESET FORM FIELDS - NOT the hidden event ID
========================================================= */
function resetQRPosterFormFields() {
  // Reset form but NOT the hidden event ID field
  $("#qr_contact").val("");
  $("#qr_venue").val("");
  $("#qr_website").val("");
  $("#qr_client_logo").val("");
  
  // Reset design to light
  $("#design_light").prop("checked", true);

  // Reset banner option to with
  $("#banner_with").prop("checked", true);
  
  // Reset logo preview
  $("#logoPreview").addClass("d-none");
  $("#logoPreviewImg").attr("src", "");
  
  // Update preview
  setTimeout(() => updatePosterPreview(), 100);
}

/* =========================================================
   GET CSRF TOKEN
========================================================= */
function getCsrfToken() {
  return $('[name=csrfmiddlewaretoken]').val() || 
         document.querySelector('[name="csrf-token"]')?.getAttribute('content') ||
         document.cookie.split('; ').find(row => row.startsWith('csrftoken='))?.split('=')[1] ||
         '';
}
