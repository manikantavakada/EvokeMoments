let activeTab = "your";   // "your" | "common"
let currentPage = 1;  // ===== NEW: Track current page =====

let activeFilters = {
  closeup: false,
  from_date: null,
  to_date: null,
  tags: [],
  categories: []
};

let selectedPhotos = [];
let currentPhotos = [];
let eventTagsMap = new Map();
let allEventTags = [];
let allEventCategories = [];


let isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);

// ===== NEW: Persistent selection across pages =====
function saveSelectedPhotosToStorage() {
  localStorage.setItem("selectedPhotos", JSON.stringify(selectedPhotos));
}

function loadSelectedPhotosFromStorage() {
  const stored = localStorage.getItem("selectedPhotos");
  selectedPhotos = stored ? JSON.parse(stored) : [];
}

function markSelectedPhotos() {
  selectedPhotos.forEach(photoId => {
    $(`.photo-card[data-photo-id="${photoId}"]`).addClass("selected");
  });
}
// =================================================

// Disable global ajax loader
$(document).off("ajaxStart ajaxStop");

$(function () {

  const eventId = window.location.pathname.split("/").filter(Boolean).pop();
  const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));
  const attendeeEventId = localStorage.getItem("attendee_event_id");

  if (!userDetails || !userDetails.email) {
    show_StatusModal("Session expired. Please login again.", "error");
    return;
  }

  // ===== NEW: Load selected photos from storage =====
  loadSelectedPhotosFromStorage();
  // ==================================================

  // Default: Your Photos tab
  activeTab = "your";
  $(".photos-tab").removeClass("active");
  $('.photos-tab[data-tab="your"]').addClass("active");

  // Fetch event details
  fetchEventDetails(eventId, attendeeEventId);
  fetchUserPhotos(eventId, userDetails.email);

  // ===== FILTER DRAWER TOGGLE =====
  $("#openFilterDrawer").on("click", function() {
    $("#filterDrawer").toggleClass("active");
    $("#filterOverlay").toggleClass("active");
  });

  // ===== COLLAPSIBLE FILTER SECTIONS =====
  $(document).on("click", ".filter-section-toggle", function() {
    const content = $(this).siblings(".filter-section-content");
    const arrow = $(this).find(".toggle-arrow");
    content.slideToggle(200);
    arrow.toggleClass("active");
  });

  // ===== TAB SWITCHING =====
  $(".photos-tab").on("click", function() {

    clearSelections();

    $(".photos-tab").removeClass("active");
    $(this).addClass("active");

    activeTab = $(this).data("tab");
    currentPage = 1;
    
    // ===== NEW: Clear page size cache when switching tabs =====
    window.commonPhotosPageSize = null;
    window.searchPhotosPageSize = null;
    // ===========================================================

    $("#photosGrid").empty();
    $("#noPhotos").addClass("d-none");
    $("#faceSearchLoader").removeClass("d-none");

    if (activeTab === "common") {
      $("#openFilterDrawer").hide();
      $("#filterDrawer").removeClass("active");
      $("#filterOverlay").removeClass("active");
      resetFilters();
      fetchCommonPhotos(eventId);
    } else {
      $("#openFilterDrawer").show();
      fetchUserPhotos(eventId, userDetails.email);
    }
  });

});





/* =====================================================
   FETCH EVENT DETAILS
===================================================== */

function fetchEventDetails(eventId, attendeeEventId) {
  
  const params = {
    event_id: eventId
  };

  if (attendeeEventId) {
    params.attendee_event_id = attendeeEventId;
  }

  $.ajax({
    url: baseUrlClient + "events/event_details/",
    type: "GET",
    data: params,

    success: function (res) {
      if (res.success && res.data) {
        const eventName = res.data.event_name || "Event Photos";
        
        // Update header
        $("#eventNameText").text(eventName);
        $("#eventSubText").text("Browse your moments & highlights");
      }
    },

    error: function (xhr, status, err) {
      $("#eventNameText").text("Event Photos");
    }
  });
}



function fetchUserPhotos(eventId, email) {

  const params = {
    event_id: eventId,
    user_email: email,
    page: currentPage
  };

  if (activeFilters.closeup) {
    params.closeup = "YES";
  }

  if (activeFilters.from_date) {
    params.from_date = activeFilters.from_date;
  }

  if (activeFilters.to_date) {
    params.to_date = activeFilters.to_date;
  }

  if (activeFilters.tags.length) {
    params.tag_name = activeFilters.tags.join(",");
  }

  if (activeFilters.categories.length) {
    params.categorie = activeFilters.categories.join(",");
  }

  $.ajax({
    url: baseUrlClient + "searchUserPhotos/" + eventId + "/",
    type: "GET",
    data: params,

    success: function (res) {
      $("#faceSearchLoader").addClass("d-none");

      // ===== SMART: Use backend total_pages if available, calculate only once =====
      let matches = [];
      let totalPages = 0;

      if (res.results) {
        const resultsData = res.results;  // Extract the object
        matches = resultsData.matches || [];  // Get matches from inside
        totalMatches = resultsData.total_matches || 0;  // Get total from inside
      } else if (res.matches) {
        matches = res.matches || [];
      }

      // Priority 1: Use total_pages from backend if it exists
      if (res.total_pages) {
        totalPages = res.total_pages;
      }
      // Priority 2: Calculate from total_matches only on page 1 (or if not stored yet)
      else if (res.total_matches) {
        // Check if we have a cached page size from first page
        let pageSize = window.searchPhotosPageSize || matches.length;
        
        // Only cache on page 1
        if (currentPage === 1) {
          window.searchPhotosPageSize = matches.length;
          pageSize = matches.length;
        }
        
        totalPages = Math.ceil(res.total_matches / pageSize);
      }
      
      if (!matches || matches.length === 0) {
        $("#noPhotos").removeClass("d-none");
        renderPagination(totalPages, eventId, email);
        return;
      }

      renderPhotos(matches);
      collectTagsFromPhotos(matches);
      buildTagsFromSearch(matches);
      buildCategoriesFromPhotos(matches);
      
      renderPagination(totalPages, eventId, email);
      markSelectedPhotos();
      toggleTagActionBar();
    },

    error: function (xhr, status, err) {
      const res = xhr.responseJSON;

      if (res && res.type === "NEBL") {
        window.location.href = "/eventuser/photos_pending/";
        return;
      }

      eventUserErrorCallBack(xhr, status, err);
    }
  });
}



function buildTagsFromSearch(photos) {

  const tagMap = new Map();

  photos.forEach(p => {
    (p.tags || []).forEach(t => {
      tagMap.set(t.tag_id, t.tag_name);
    });
  });

  allEventTags = [...tagMap].map(([id, name]) => ({
    tag_id: id,
    tag_name: name
  }));

  // Render filter checkboxes in drawer
  const container = $("#filterTags");
  container.empty();

  tagMap.forEach((name, id) => {
    const chip = `
      <label class="filter-checkbox">
        <input type="checkbox" class="tag-filter-check" data-tag-id="${id}" data-tag-name="${name}">
        <span></span>
        ${name}
      </label>
    `;
    container.append(chip);
  });
}



function buildCategoriesFromPhotos(photos) {

  const categoryMap = new Map();

  photos.forEach(p => {
    if (p.photo_category_id && p.photo_category) {
      // Store: key=categoryId (UUID), value=categoryName
      categoryMap.set(p.photo_category_id, p.photo_category);
    }
  });

  allEventCategories = [...categoryMap].map(([id, name]) => ({
    category_id: id,
    category_name: name
  }));

  // Render category checkboxes in drawer
  const container = $("#filterCategories");
  container.empty();

  if (allEventCategories.length === 0) {
    container.append(`<p style="font-size:13px; color:#9a8f88;">No categories available</p>`);
    return;
  }

  categoryMap.forEach((name, id) => {
    const checkbox = `
      <label class="filter-checkbox">
        <input type="checkbox" class="category-filter-check" data-category-id="${id}" data-category-name="${name}">
        <span></span>
        ${name}
      </label>
    `;
    container.append(checkbox);
  });
}


$("#addOrCreateTagBtn").on("click", function() {

  const selectedTagId = $("#existingTagSelect").val();
  const newTagName = $("#newTagInput").val().trim();

  if (!selectedPhotos.length) {
    alert("Select photos first");
    return;
  }

  const eventId = window.location.pathname.split("/").filter(Boolean).pop();

  if (selectedTagId !== "") {

    $.ajax({
      url: baseUrlClient + "events/update_tag_photos/",
      type: "PUT",

      data: {
        event_id: eventId,
        tag_id: selectedTagId,
        add_photo_ids: selectedPhotos
      },

      success: function(res) {
        if (res.data.added_photos === 0) {
          alert("Photos already have this tag");
        } else {
          show_StatusModal("Tag added to photos", "success");
        }

        $("#createTagModal").addClass("d-none");
        reloadYourPhotos();
        clearSelections();
      },

      error: function() {
        alert("Failed to add tag");
      }
    });

    return;
  }

  if (newTagName) {

    $.ajax({
      url: baseUrlClient + "events/create_tag_along_with_photos/",
      type: "POST",
      contentType: "application/json",

      data: JSON.stringify({
        event_id: eventId,
        tag_name: newTagName,
        photo_ids: selectedPhotos
      }),

      success: function() {
        show_StatusModal("Tag created and applied", "success");

        $("#createTagModal").addClass("d-none");
        reloadYourPhotos();
        clearSelections();
      },

      error: function(xhr) {
        alert("Failed to create tag");
      }
    });

    return;
  }

  alert("Select a tag or type a new one");
});

$(document).on("click", "#confirmRemoveTag", function() {

  const tagId = $("#removeTagSelect").val();

  if (!tagId) {
    alert("Please select a tag");
    return;
  }

  if (!selectedPhotos.length) {
    alert("Select photos first");
    return;
  }

  const eventId = window.location.pathname.split("/").filter(Boolean).pop();

  $.ajax({
    url: baseUrlClient + "events/update_tag_photos/",
    type: "PUT",
    contentType: "application/json",

    data: JSON.stringify({
      event_id: eventId,
      tag_id: tagId,
      remove_photo_ids: selectedPhotos
    }),

    success: function(res) {
      if (res.data.removed_photos > 0) {
        alert("Tag removed successfully");
      } else {
        alert("Tag was not attached to selected photos");
      }

      $("#removeTagModal").addClass("d-none");
      reloadYourPhotos();
      clearSelections();
    },

    error: function(xhr) {
      alert("Failed to remove tag");
    }
  });
});

$(document).on("click", "#confirmDeleteTag", function() {

  const tagId = $("#deleteTagSelect").val();

  if (!tagId) {
    alert("Please select a tag");
    return;
  }

  const eventId = window.location.pathname.split("/").filter(Boolean).pop();

  $.ajax({
    url: baseUrlClient + "events/delete_tag/",
    type: "DELETE",
    contentType: "application/json",

    data: JSON.stringify({
      event_id: eventId,
      tag_id: tagId
    }),

    success: function(res) {
      alert("Tag deleted successfully");

      $("#deleteTagModal").addClass("d-none");
      reloadYourPhotos();
      clearSelections();
    },

    error: function(xhr) {
      alert("Failed to delete tag");
    }
  });
});

function reloadYourPhotos() {
  const eventId = window.location.pathname.split("/").filter(Boolean).pop();
  const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));

  currentPage = 1;  // ===== NEW: Reset to page 1 =====
  fetchUserPhotos(eventId, userDetails.email);
}

/* =====================================================
   FETCH COMMON PHOTOS
===================================================== */

function fetchCommonPhotos(eventId) {

  const params = {
    page: currentPage
  };

  $.ajax({
    url: baseUrlClient + "commonPhotos/" + eventId + "/",
    type: "GET",
    data: params,

    success: function (res) {
      $("#faceSearchLoader").addClass("d-none");

      // ===== FIX: Handle both DRF paginated wrapper AND cached response =====
      // First request: res = { count, next, results: { status, photos, total, ... } }
      // Cached request: res = { status, photos, total, ... }
      let responseData = res.results || res;
      let photos = responseData.photos || [];
      let totalPages = 0;

      // Priority 1: Use total_pages from backend if it exists
      if (responseData.total_pages) {
        totalPages = responseData.total_pages;
      } 
      // Priority 2: Calculate from total only on page 1 (or if not stored yet)
      else if (responseData.total) {
        // Check if we have a cached page size from first page
        let pageSize = window.commonPhotosPageSize || photos.length;
        
        // Only cache on page 1
        if (currentPage === 1) {
          window.commonPhotosPageSize = photos.length;
          pageSize = photos.length;
        }
        
        totalPages = Math.ceil(responseData.total / pageSize);
      }
      
      if (!photos || photos.length === 0) {
        $("#noPhotos").removeClass("d-none");
        renderPagination(totalPages, eventId);
        return;
      }

      const formatted = photos.map(p => {
        return {
          photo_url: p.presigned_url || p.photo_url,
          photo_s3_key: p.s3_key || p.photo_s3_key,
          phot_id: p.photo_id
        };
      });

      renderPhotos(formatted);
      
      renderPagination(totalPages, eventId);
      markSelectedPhotos();
      toggleTagActionBar();
    },

    error: function (xhr) {
      eventUserErrorCallBack(xhr);
    }
  });
}

function renderPhotos(photos) {

  currentPhotos = photos;

  const grid = $("#photosGrid");
  grid.removeClass("d-none").empty();

  photos.forEach(photo => {

    const viewUrl = photo.photo_url;
    const downloadUrl = photo.photo_url;
    const photoId = photo.phot_id;

    if (!viewUrl) return;

    grid.append(`
      <div class="photo-card" data-photo-id="${photoId}">

        <div class="photo-select-btn">
          <i class="bi bi-check"></i>
        </div>

        <a href="${viewUrl}" 
          data-fancybox="gallery" 
          class="photo-preview">

          <div class="photo-tags">
            ${(photo.tags || []).map(t => `
              <span class="photo-tag-pill">${t.tag_name}</span>
            `).join("")}
          </div>

          <img src="${viewUrl}" loading="lazy"/>

        </a>

        <span class="photo-download" data-download="${downloadUrl}">
          <i class="bi bi-download"></i>
        </span>

      </div>
    `);
  });

  initFancybox();
}

$(document).on("click", ".photo-select-btn", function(e) {

  e.stopPropagation();

  const card = $(this).closest(".photo-card");
  const photoId = card.data("photo-id");

  card.toggleClass("selected");

  if (card.hasClass("selected")) {
    if (!selectedPhotos.includes(photoId)) {
      selectedPhotos.push(photoId);
    }
  } else {
    selectedPhotos = selectedPhotos.filter(id => id !== photoId);
  }

  // ===== NEW: Save to localStorage =====
  saveSelectedPhotosToStorage();
  // ====================================

  collectSelectedPhotoTags();
  toggleTagActionBar();
});

function toggleTagActionBar() {
  const count = selectedPhotos.length;

  if (!count) {
    $("#tagActionBar").addClass("d-none");
    return;
  }

  $("#tagActionBar").removeClass("d-none");
  $("#selectedCount").text(`${count} selected`);

  if (activeTab !== "common") {
    collectTagsFromPhotos(
      currentPhotos.filter(p => selectedPhotos.includes(p.phot_id))
    );
  } else {
    eventTagsMap.clear();
  }

  if (activeTab === "common") {
    $("#openCreateTagModal").hide();
    $("#openRemoveTagModal").hide();
    $("#openDeleteTagModal").hide();

    $("#actionExtras").html(`
      <span id="downloadAction" class="actionbar-extra" title="${count > 1 ? 'Download selected' : 'Download'}">
        <i class="bi bi-download"></i>
      </span>
    `);
  } else {
    $("#openCreateTagModal").show();
    $("#openRemoveTagModal").show();
    $("#openDeleteTagModal").show();
    // NEW: Icons instead of text
    $("#actionExtras").html(`
      <span id="downloadAction" class="actionbar-extra" title="${count > 1 ? 'Download selected' : 'Download'}">
        <i class="bi bi-download"></i>
      </span>
    `);
  }
  $("#downloadAction").off("click").on("click", bulkDownloadPhotos);
}

function clearSelections() {
  selectedPhotos = [];
  $(".photo-card").removeClass("selected");
  $("#tagActionBar").addClass("d-none");
  
  // ===== NEW: Clear from localStorage =====
  localStorage.removeItem("selectedPhotos");
  // ========================================
}

$(document).on("click", ".photo-download", async function (e) {

  e.stopPropagation();
  e.stopImmediatePropagation();

  const url = $(this).data("download");
  const isHttps = location.protocol === "https:";

  if (isHttps) {
    const a = document.createElement("a");
    a.href = url;
    a.download = "";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);

    if (navigator.vibrate) navigator.vibrate(15);
    return;
  }

  try {
    const res = await fetch(url);
    const blob = await res.blob();
    const blobUrl = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = "";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);

    window.URL.revokeObjectURL(blobUrl);

  } catch (err) {
    show_StatusModal("Download failed", "error");
  }

  if (navigator.vibrate) navigator.vibrate(15);
});

// =====================================================
// TAG FILTER CHECKBOX HANDLING
// =====================================================
$(document).on("change", ".tag-filter-check", function() {
  const tagName = $(this).data("tag-name");
  const isChecked = $(this).is(":checked");

  if (isChecked) {
    if (!activeFilters.tags.includes(tagName)) {
      activeFilters.tags.push(tagName);
    }
  } else {
    activeFilters.tags = activeFilters.tags.filter(t => t !== tagName);
  }
});



// =====================================================
// CATEGORY FILTER CHECKBOX HANDLING
// =====================================================
$(document).on("change", ".category-filter-check", function() {
  const categoryId = $(this).data("category-id");
  const isChecked = $(this).is(":checked");

  if (isChecked) {
    if (!activeFilters.categories.includes(categoryId)) {
      activeFilters.categories.push(categoryId);
    }
  } else {
    activeFilters.categories = activeFilters.categories.filter(c => c !== categoryId);
  }
});


$(document).on("click", ".photo-share", function (e) {

  e.stopPropagation();

  const url = $(this).data("share");
  const isHttps = location.protocol === "https:";

  if (isHttps && navigator.clipboard) {
    navigator.clipboard.writeText(url).then(() => {
      show_StatusModal("Link copied!", "success");
    });
    return;
  }

  const temp = document.createElement("textarea");
  temp.value = url;
  document.body.appendChild(temp);
  temp.select();
  document.execCommand("copy");
  document.body.removeChild(temp);

  show_StatusModal("Link copied!", "success");
});

/* =====================================================
   FANCYBOX
===================================================== */

function initFancybox() {
  Fancybox.bind('[data-fancybox="gallery"]', {
    Thumbs: false,
    Toolbar: {
      display: ["slideshow", "zoom", "fullscreen", "close"]
    },
    Carousel: {
      infinite: true
    },
    Images: {
      zoom: true,
      initialSize: "fit"
    }
  });
}

/* =====================================================
   FILTER APPLY
===================================================== */

$("#applyFiltersBtn").on("click", function () {

  activeFilters.closeup = $("#filterCloseup").is(":checked");
  activeFilters.from_date = $("#filterFromDate").val() || null;
  activeFilters.to_date = $("#filterToDate").val() || null;

  $("#filterDrawer").removeClass("active");
  $("#filterOverlay").removeClass("active");

  $("#photosGrid").empty();
  $("#faceSearchLoader").removeClass("d-none");

  currentPage = 1;
  
  // ===== NEW: Clear page size cache when filters applied =====
  window.searchPhotosPageSize = null;
  // ============================================================

  const eventId = window.location.pathname.split("/").filter(Boolean).pop();
  const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));

  if (activeTab !== "your") return;

  fetchUserPhotos(eventId, userDetails.email);
});

function resetFilters() {
  activeFilters = {
    closeup: false,
    from_date: null,
    to_date: null,
    tags: [],
    categories: []
  };

  $(".tag-filter-check").prop("checked", false);
  $(".category-filter-check").prop("checked", false);
  $("#filterCloseup").prop("checked", false);
  $("#filterFromDate").val("");
  $("#filterToDate").val("");
}

$("#clearFiltersBtn").on("click", function() {

  resetFilters();

  $("#photosGrid").empty();
  $("#faceSearchLoader").removeClass("d-none");

  currentPage = 1;
  
  // ===== NEW: Clear page size cache when filters cleared =====
  window.searchPhotosPageSize = null;
  // ============================================================

  const eventId = window.location.pathname.split("/").filter(Boolean).pop();
  const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));

  fetchUserPhotos(eventId, userDetails.email);
});

$("#openFilterDrawer").on("click", function () {

  clearSelections();

  $("#filterCloseup").prop("checked", activeFilters.closeup);
  $("#filterFromDate").val(activeFilters.from_date || "");
  $("#filterToDate").val(activeFilters.to_date || "");

  $(".tag-filter-check").each(function() {
    const tagName = $(this).data("tag-name");
    $(this).prop("checked", activeFilters.tags.includes(tagName));
  });

  $(".category-filter-check").each(function() {
    const categoryId = $(this).data("category-id");
    $(this).prop("checked", activeFilters.categories.includes(categoryId));
  });
});

$("#closeFilterDrawer, #filterOverlay").on("click", function () {
  $("#filterDrawer").removeClass("active");
  $("#filterOverlay").removeClass("active");
});

/* =====================================================
   BULK ACTION MODALS
===================================================== */

$("#openCreateTagModal").on("click", function() {
  populateTagDropdown("#existingTagSelect");
  $("#existingTagSelect").val("");
  $("#newTagInput").val("");
  $("#createTagModal").removeClass("d-none");
});

$("#openRemoveTagModal").on("click", function() {
  if (!populateSelectedTagsDropdown("#removeTagSelect")) {
    alert("No tags on selected photos.");
    return;
  }
  $("#removeTagModal").removeClass("d-none");
});

$("#openDeleteTagModal").on("click", function() {
  if (!populateSelectedTagsDropdown("#deleteTagSelect")) {
    alert("No tags on selected photos.");
    return;
  }
  $("#deleteTagModal").removeClass("d-none");
});

$("#closeCreateTagModal").on("click", function() {
  $("#createTagModal").addClass("d-none");
});

$("#closeRemoveTagModal").on("click", function() {
  $("#removeTagModal").addClass("d-none");
});

$("#closeDeleteTagModal").on("click", function() {
  $("#deleteTagModal").addClass("d-none");
});

/* =====================================================
   HELPERS
===================================================== */

function populateTagDropdown(selectId) {
  const select = $(selectId);
  select.empty();

  select.append(`<option value="">Select existing tag</option>`);

  if (!allEventTags.length) {
    select.append(`<option disabled>No tags available</option>`);
    return;
  }

  allEventTags.forEach(t => {
    select.append(`<option value="${t.tag_id}">${t.tag_name}</option>`);
  });
}

function handleActionBarPosition() {

  const bar = document.getElementById("tagActionBar");
  const footer = document.querySelector(".pf-footer");

  if (!footer) return;

  const footerRect = footer.getBoundingClientRect();
  const windowHeight = window.innerHeight;
  const overlap = windowHeight - footerRect.top;

  if (bar) {
    if (overlap > 0) {
      bar.style.bottom = overlap + 16 + "px";
    } else {
      bar.style.bottom = "16px";
    }
  }
}

window.addEventListener("scroll", handleActionBarPosition);
window.addEventListener("resize", handleActionBarPosition);

$("#closeActionBar").on("click", function() {
  clearSelections();
});

function collectTagsFromPhotos(photos) {

  eventTagsMap.clear();

  photos.forEach(photo => {
    (photo.tags || []).forEach(tag => {
      eventTagsMap.set(tag.tag_id, tag.tag_name);
    });
  });
}

function populateSelectedTagsDropdown(selectId) {
  const select = $(selectId);
  select.empty();

  if (!eventTagsMap.size) {
    select.append(`<option disabled selected>No tags on selected photos</option>`);
    return false;
  }

  eventTagsMap.forEach((name, id) => {
    select.append(`<option value="${id}">${name}</option>`);
  });

  return true;
}

function collectSelectedPhotoTags() {

  eventTagsMap.clear();

  $(".photo-card.selected").each(function() {

    const tags = $(this).find(".photo-tag-pill");

    tags.each(function() {
      const name = $(this).text().trim();
      const tagObj = allEventTags.find(t => t.tag_name === name);

      if (tagObj) {
        eventTagsMap.set(tagObj.tag_id, tagObj.tag_name);
      }
    });
  });
}

function copyToClipboard(text) {

  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text)
      .then(() => {
        return Promise.resolve();
      })
      .catch(err => {
        return Promise.reject();
      });
  } else {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    try {
      const successful = document.execCommand("copy");
      document.body.removeChild(textarea);
      if (successful) {
        return Promise.resolve();
      } else {
        return Promise.reject();
      }
    } catch (err) {
      document.body.removeChild(textarea);
      return Promise.reject();
    }
  }
}

$(function () {
  $("#shareSelectedBtn").off("click").on("click", function () {
    if (selectedPhotos.length === 0) return;

    const $btn = $(this);
    $btn.prop("disabled", true).text("Sharing...");

    const shareUrls = [];

    currentPhotos.forEach(photo => {
      let photId = photo.phot_id;

      if (typeof photId === 'string' && photId.includes('/')) {
        photId = photId.split('/').pop();
      }

      if (selectedPhotos.some(id => {
        let cleanedId = id;
        if (typeof id === 'string' && id.includes('/')) {
          cleanedId = id.split('/').pop();
        }
        return cleanedId === photId;
      })) {
        const cleanUrl = `${baseUrlClient}photoshare/${photId}/`;
        shareUrls.push(cleanUrl);
      }
    });

    if (shareUrls.length === 0) {
      show_StatusModal("No valid photos to share.", "error");
      $btn.prop("disabled", false).text("Share selected");
      return;
    }

    const count = shareUrls.length;
    const isSingle = count === 1;

    const shareTitle = "EvomomentsFrame";
    const shareText = "";

    const clipboardContent = isSingle 
      ? shareUrls[0]
      : shareUrls.join("\n");

    copyToClipboard(clipboardContent)
      .then(() => {
        show_StatusModal(
          isSingle ? "Link copied!" : `${count} links copied!`,
          "success"
        );
        if (navigator.vibrate) navigator.vibrate(50);
      })
      .catch(() => {
        show_StatusModal("Copy failed – try manually", "error");
      })
      .finally(() => {
        $btn.prop("disabled", false).text(count > 1 ? "Share selected" : "Share");
      });

    if (navigator.share && isSingle && window.isSecureContext) {
      navigator.share({
        title: shareTitle,
        text: shareText,
        url: shareUrls[0]
      })
      .then(() => show_StatusModal("Shared!", "success"))
      .catch(() => {});
    }
  });
});


// STREAMING DOWNLOAD - NO NAVIGATION, proper token handling
async function bulkDownloadPhotos() {
  if (selectedPhotos.length === 0) return;

  const photoIds = selectedPhotos;

  show_StatusModal("Preparing download...", "info");

  try {
    await downloadViaStreaming(photoIds);

    show_StatusModal("Download started!", "success");
    if (navigator.vibrate) navigator.vibrate(50);

  } catch (err) {
    show_StatusModal("Download failed", "error");
    console.error(err);
  }
}

// ============================================
// STREAMING DOWNLOAD (stay on page)
// ============================================
async function downloadViaStreaming(photoIds) {
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);

  if (isIOS) {
    // iOS: Sequential with longer delays
    await downloadSequentialStreaming(photoIds, 800);
  } else if (isMobile) {
    // Android: Sequential
    await downloadSequentialStreaming(photoIds, 400);
  } else {
    // Desktop: Fast
    await downloadSequentialStreaming(photoIds, 200);
  }
}

// ============================================
// SEQUENTIAL: Stream one file at a time
// ============================================
async function downloadSequentialStreaming(photoIds, delayMs) {
  for (let i = 0; i < photoIds.length; i++) {
    const photoId = photoIds[i];

    try {
      console.log(`Streaming download: ${photoId}`);

      // FETCH stream from backend (no navigation)
      await fetchAndDownloadStream(photoId);

      // Wait before next download
      if (i < photoIds.length - 1) {
        await new Promise(resolve => setTimeout(resolve, delayMs));
      }
    } catch (err) {
      console.error(`Download failed for ${photoId}:`, err);
    }
  }
}

// ============================================
// FETCH and DOWNLOAD: Get stream as blob
// ============================================
async function fetchAndDownloadStream(photoId) {
  try {
    // Get token from sessiontoken (your project structure)
    const token = localStorage.getItem('sessiontoken');

    if (!token) {
      console.error("Available localStorage keys:", Object.keys(localStorage));
      throw new Error("No sessiontoken found");
    }

    console.log("Using sessiontoken for auth");

    // FETCH stream from backend with auth token
    const response = await fetch(
      baseUrlClient + `stream-download/${photoId}/`,
      {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${token}`,
        }
      }
    );

    if (!response.ok) {
      const errorText = await response.text();
      console.error(`Stream response not OK:`, response.status, errorText);
      throw new Error(`Stream failed: ${response.status}`);
    }

    // Get blob (the streamed file)
    const blob = await response.blob();

    if (blob.size === 0) {
      throw new Error("Downloaded file is empty");
    }

    // Get filename from Content-Disposition header
    const contentDisposition = response.headers.get('content-disposition');
    let filename = `photo_${photoId}.jpg`;
    
    if (contentDisposition) {
      const match = contentDisposition.match(/filename="?([^"]+)"?/);
      if (match) {
        filename = match[1];
      }
    }

    console.log(`Downloaded: ${filename} (${blob.size} bytes)`);

    // TRIGGER download on page (no navigation)
    triggerBlobDownload(blob, filename);

  } catch (err) {
    console.error(`Fetch stream failed for ${photoId}:`, err);
    throw err;
  }
}



// ============================================
// TRIGGER: Download blob WITHOUT navigation
// ============================================
function triggerBlobDownload(blob, filename) {
  // Create blob URL
  const blobUrl = URL.createObjectURL(blob);

  // Create hidden link
  const link = document.createElement('a');
  link.href = blobUrl;
  link.download = filename;
  link.style.display = 'none';

  // Add to DOM
  document.body.appendChild(link);

  // Click (triggers download, does NOT navigate)
  link.click();

  // Remove link immediately
  document.body.removeChild(link);

  // Clean up blob URL
  setTimeout(() => {
    URL.revokeObjectURL(blobUrl);
  }, 100);
}


/* =====================================================
   PAGINATION - NEW
===================================================== */

function renderPagination(totalPages, eventId, email) {
  
  const paginationContainer = $("#paginationContainer");
  if (!paginationContainer.length) return;  // Safety check
  
  paginationContainer.empty();

  if (totalPages <= 1) {
    return; // No pagination if only 1 page
  }

  let html = `<div class="pagination-wrapper">`;

  // Prev button
  html += `
    <button class="pagination-btn pagination-prev ${currentPage === 1 ? 'disabled' : ''}" 
            ${currentPage === 1 ? 'disabled' : ''}>
      <i class="bi bi-chevron-left"></i>
    </button>
  `;

  // Page numbers
  const maxVisible = 5;
  let startPage = Math.max(1, currentPage - 2);
  let endPage = Math.min(totalPages, startPage + maxVisible - 1);

  if (endPage - startPage + 1 < maxVisible) {
    startPage = Math.max(1, endPage - maxVisible + 1);
  }

  if (startPage > 1) {
    html += `<button class="pagination-number" data-page="1">1</button>`;
    if (startPage > 2) {
      html += `<span class="pagination-dots">...</span>`;
    }
  }

  for (let i = startPage; i <= endPage; i++) {
    html += `
      <button class="pagination-number ${i === currentPage ? 'active' : ''}" 
              data-page="${i}">
        ${i}
      </button>
    `;
  }

  if (endPage < totalPages) {
    if (endPage < totalPages - 1) {
      html += `<span class="pagination-dots">...</span>`;
    }
    html += `<button class="pagination-number" data-page="${totalPages}">${totalPages}</button>`;
  }

  // Next button
  html += `
    <button class="pagination-btn pagination-next ${currentPage === totalPages ? 'disabled' : ''}"
            ${currentPage === totalPages ? 'disabled' : ''}>
      <i class="bi bi-chevron-right"></i>
    </button>
  `;

  // Page info
  html += `<span class="pagination-info">Page ${currentPage} of ${totalPages}</span>`;

  html += `</div>`;

  paginationContainer.html(html);

  // Bind click handlers
  $(document).off("click", ".pagination-number, .pagination-prev, .pagination-next");
  
  $(document).on("click", ".pagination-number", function() {
    const page = $(this).data("page");
    if (page !== currentPage) {
      currentPage = page;
      window.scrollTo({ top: 0, behavior: 'smooth' });
      
      if (activeTab === "your") {
        const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));
        fetchUserPhotos(eventId, userDetails.email);
      } else {
        fetchCommonPhotos(eventId);
      }
    }
  });

  $(document).on("click", ".pagination-prev", function() {
    if (currentPage > 1) {
      currentPage--;
      window.scrollTo({ top: 0, behavior: 'smooth' });
      
      if (activeTab === "your") {
        const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));
        fetchUserPhotos(eventId, userDetails.email);
      } else {
        fetchCommonPhotos(eventId);
      }
    }
  });

  $(document).on("click", ".pagination-next", function() {
    if (currentPage < totalPages) {
      currentPage++;
      window.scrollTo({ top: 0, behavior: 'smooth' });
      
      if (activeTab === "your") {
        const userDetails = JSON.parse(localStorage.getItem("eventUserDetails"));
        fetchUserPhotos(eventId, userDetails.email);
      } else {
        fetchCommonPhotos(eventId);
      }
    }
  });
}
