/************************************************************
 * MANAGE PHOTOS – FINAL, PRODUCTION-GRADE
 * Responsibilities:
 *  - Event-based photo management
 *  - Client-defined categories (free text + suggestions)
 *  - Folder + multi-file upload (MAX 500 per session)
 *  - Presigned URL upload (browser → S3)
 *  - Confirm upload
 *  - View & hard delete photos
 *  - Bulk delete (MAX 500)
 *  - Bulk download (MAX 150)
 ************************************************************/

/* =========================================================
   CONFIG
========================================================= */
const PHOTO_UPLOAD = {
  MAX_FILES_PER_BATCH: 10,
  MAX_TOTAL_UPLOAD: 500  // ✅ NEW - Max 500 per upload session
};

const MAX_UPLOAD_RETRIES = 2;
const MAX_DELETE_LIMIT = 500;  // ✅ NEW - Max 500 for delete
const MAX_DOWNLOAD_LIMIT = 150; // ✅ NEW - Max 150 for download


/* =========================================================
   STATE
========================================================= */
let selectedEventId = null;
let selectedEventName = null;
let selectedFiles = []; // [{ uid, file }]
let fileUidCounter = 0;
let isCustomCategory = false;
let currentPage = 1;
let photoPage = 1;
let hasMorePhotos = true;
let isLoadingPhotos = false;
let uploadProgressMap = {}; // photo_id -> percentage
let totalUploadBytes = 0;
let uploadedBytes = 0;
let selectedForDelete = new Set(); // photo_id set
let selectAllServerSide = false;
let selectAllActive = false;
let uploadTotal = 0;
let uploadCompleted = 0;
let activePhotoTab = "event"; // 'event' or 'common'
let storageData = null; // ✅ Storage usage data




/* =========================================================
   INIT
========================================================= */
$(document).ready(function () {
  // Check if coming from events page
  const eventIdFromSession = sessionStorage.getItem('selectedEventId');
  
  if (eventIdFromSession) {
    selectedEventId = eventIdFromSession;
    sessionStorage.removeItem('selectedEventId'); // cleanup
  }
  
  bindUIActions();
  loadEvents();
  loadStorageUsage(); // ✅ Load storage on init
});




/* =========================================================
   LOAD STORAGE USAGE
========================================================= */
async function loadStorageUsage() {
  try {
    const res = await $.ajax({
      url: baseUrlClient + "adminevents/get_storage_usage/",
      type: "GET",
      headers: { "X-CSRFToken": getCsrfToken() }
    });

    if (res.status === "success") {
      storageData = res;
      displayStorageIndicator(res);
    }
  } catch (err) {
    console.error("Failed to load storage usage:", err);
  }
}

function displayStorageIndicator(data) {
  const { 
    max_storage_gb, used_storage_gb, remaining_storage_gb, storage_percentage, 
    is_storage_warning, is_storage_full,
    max_photos, used_photos, remaining_photos, photo_percentage,
    is_photo_warning, is_photo_limit_reached
  } = data;

  // ✅ ENSURE ALL VALUES ARE VALID NUMBERS (not null)
  const safeUsedStorage = parseFloat(used_storage_gb) || 0;
  const safeRemainingStorage = parseFloat(remaining_storage_gb) || 0;
  const safeUsedPhotos = parseInt(used_photos) || 0;
  const safeRemainingPhotos = parseInt(remaining_photos) || 0;

  if (!max_storage_gb && !max_photos) {
    // Both unlimited - hide indicator
    $("#storageIndicator").hide();
    return;
  }

  const $indicator = $("#storageIndicator");
  const $storageBar = $("#storageBar");
  const $storageText = $("#storageText");
  const $photosBar = $("#photosBar");
  const $photosText = $("#photosText");
  const $message = $("#storageMessage");

  // Set storage text & bar
  if (max_storage_gb) {
    $storageText.text(`${safeUsedStorage.toFixed(2)}/${max_storage_gb} GB`);
    const storageBarPercentage = Math.min(storage_percentage, 100);
    $storageBar.css("width", storageBarPercentage + "%");
  } else {
    $storageText.text("Unlimited");
    $storageBar.css("width", "0%");
  }

  // Set photos text & bar
  if (max_photos) {
    $photosText.text(`${safeUsedPhotos}/${max_photos}`);
    const photoBarPercentage = Math.min(photo_percentage, 100);
    $photosBar.css("width", photoBarPercentage + "%");
  } else {
    $photosText.text("Unlimited");
    $photosBar.css("width", "0%");
  }

  // Reset classes
  $indicator.removeClass("warning critical");
  $message.removeClass("warning-msg critical-msg").hide();

  // Determine state (check both storage & photos)
  const hasStorageWarning = max_storage_gb && is_storage_warning;
  const hasStorageCritical = max_storage_gb && is_storage_full;
  const hasPhotoWarning = max_photos && is_photo_warning;
  const hasPhotoCritical = max_photos && is_photo_limit_reached;

  // Apply state-based styling
  if (hasStorageCritical || hasPhotoCritical) {
    $indicator.addClass("critical");
    const msgs = [];
    if (hasStorageCritical) msgs.push(`Storage: ${safeUsedStorage.toFixed(2)}GB/${max_storage_gb}GB`);
    if (hasPhotoCritical) msgs.push(`Photos: ${safeUsedPhotos}/${max_photos}`);
    $message
      .addClass("critical-msg")
      .text(`❌ Limit reached: ${msgs.join(", ")}. Upgrade to upload more.`)
      .show();
  } else if (hasStorageWarning || hasPhotoWarning) {
    $indicator.addClass("warning");
    const msgs = [];
    if (hasStorageWarning) msgs.push(`${safeRemainingStorage.toFixed(2)}GB left`);
    if (hasPhotoWarning) msgs.push(`${safeRemainingPhotos} photos left`);
    $message
      .addClass("warning-msg")
      .text(`⚠️ Warning: ${msgs.join(", ")}`)
      .show();
  } else {
    const msgs = [];
    if (max_storage_gb) msgs.push(`${safeRemainingStorage.toFixed(2)}GB available`);
    if (max_photos) msgs.push(`${safeRemainingPhotos} photos available`);
    $message
      .text(`✅ ${msgs.join(", ")}`)
      .show();
  }

  $indicator.show();
}

/* =========================================================
   VALIDATE UPLOAD (Storage + Photo Count + Size for ALL uploads)
========================================================= */
function validateUpload(files) {
  
  // ✅ WAIT FOR STORAGE DATA TO LOAD
  if (!storageData) {
    return true; // Allow if not loaded yet
  }

  // ✅ FILTER ONLY IMAGE FILES
  const imageFiles = files.filter(f => f.type.startsWith("image/"));
  
  if (!imageFiles.length) {
    show_StatusModal(
      "❌ No valid image files selected. Only image formats allowed.",
      "error"
    );
    return false;
  }

  // ❌ Warn if some files were NOT images
  if (imageFiles.length < files.length) {
    show_StatusModal(
      "⚠️ Some files were not images and were skipped. Only image formats allowed.",
      "warning"
    );
  }

  // ✅ CHECK STORAGE SIZE (only if limited)
  if (storageData && storageData.max_storage_gb) {
    const safeUsedStorage = parseFloat(storageData.used_storage_gb) || 0;
    const safeRemainingStorage = parseFloat(storageData.remaining_storage_gb) || 0;
    
    let totalBytes = 0;
    for (let file of imageFiles) {
      totalBytes += file.size;
    }
    const totalGB = totalBytes / (1024 ** 3);

    if (totalGB > safeRemainingStorage) {
      show_StatusModal(
        `❌ Storage error: Selected files (${totalGB.toFixed(2)}GB) exceed remaining storage (${safeRemainingStorage.toFixed(2)}GB)`,
        "error"
      );
      return false;
    }
  }

  // ✅ CHECK PHOTO COUNT (only if limited)
  if (storageData && storageData.max_photos) {
    const safeRemainingPhotos = parseInt(storageData.remaining_photos) || 0;
    
    if (imageFiles.length > safeRemainingPhotos) {
      show_StatusModal(
        `❌ Photo limit error: Selected ${imageFiles.length} photos but you can only upload ${safeRemainingPhotos} more.`,
        "error"
      );
      return false;
    }
  }

  return true;
}


/* =========================================================
   UI BINDINGS
========================================================= */
function bindUIActions() {
  initDatepicker();

  // ✅ ADD THIS SECTION FOR SEARCH
  $("#toggleSearchBtn").on("click", toggleSearchContainer);
  $("#searchBtn").on("click", searchAction);
  $("#clearSearchBtn").on("click", clearSearchAction);
  $("#hideSearchBtn").on("click", toggleSearchContainer);

  $("#eventSelect").on("change", onEventChange);

  // Tab switching for Event Photos / Common Photos
  $(document).on("click", "#photosTabs .nav-link", function (e) {
    e.preventDefault();
    const tab = $(this).data("tab");
    activePhotoTab = tab;
    
    // Update active tab visually
    $("#photosTabs .nav-link").removeClass("active");
    $(this).addClass("active");
    
    // ✅ UPDATE UPLOAD MODAL HEADER IF OPEN
    if (!$("#uploadBox").hasClass("d-none")) {
      updateUploadModalHeader();
    }
    
    // Reset pagination and reload photos for new tab
    resetPhotoListingState();
    loadPhotos(true);
  });

  $("#uploadPhotosBtn").on("click", toggleUploadBox);
  $("#refreshPhotosBtn").on("click", refreshPhotos);

  $("#bulkDeleteBtn").on("click", bulkDeletePhotos);
  $("#downloadPhotosBtn").on("click", bulkDownloadPhotos);

  $("#uploadFilesBtn").on("click", () => {
    $("#photoInputFiles").click();
  });

  $("#uploadFolderBtn").on("click", () => {
    $("#photoInputFolder").click();
  });

  $("#photoInputFiles").on("change", handleFileSelection);
  $("#photoInputFolder").on("change", handleFileSelection);

  $("#startUploadBtn").on("click", startUpload);
  $("#cancelUploadBtn").on("click", resetUploadBox);
  $("#cancelUploadBtnFooter").on("click", resetUploadBox);

  // Back to events list
  $("#backToEventsBtn").on("click", onBackToEvents);

  // ✅ REMOVED SELECT ALL CHECKBOX BINDING - selectAllServerSide stays false always

  // FancyBox custom toolbar with download
  $(document).on('reveal.fb', function(e, instance, slide) {
    if (slide.$content) {
      const $toolbar = instance.$refs.toolbar;
      if ($toolbar && !$toolbar.querySelector('.download-btn')) {
        const downloadBtn = document.createElement('button');
        downloadBtn.className = 'download-btn fancybox__button';
        downloadBtn.title = 'Download';
        downloadBtn.innerHTML = '<i class="fa fa-download"></i>';
        downloadBtn.style.cssText = 'cursor: pointer; padding: 5px 10px; background: none; border: none; color: #999; font-size: 18px;';
        
        downloadBtn.addEventListener('click', () => {
          const url = slide.$src || slide.$image?.src;
          if (url) {
            downloadPhoto(url, 'photo.jpg');
          }
        });
        
        $toolbar.appendChild(downloadBtn);
      }
    }
  }); 
}

/* =========================================================
   DATE PICKER (COPY FROM EVENTS SCREEN)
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


function onBackToEvents() {
  // Reset selection and show events list
  selectedEventId = null;
  selectedEventName = null;
  $("#eventSelect").val("");

  // show events list and hide filter/photo grid
  $("#eventsListContainer").removeClass("d-none");
  $("#filterBar").addClass("d-none");

  // reset photo listing state and clear grid
  resetPhotoListingState();

  // hide back button and breadcrumb
  $("#backToEventsBtn").hide();
  $("#eventBreadcrumb").hide();

  // ✅ HIDE EMPTY STATE & SKELETON
  hideSkeletonLoaders();
  $("#emptyPhotosState").hide();
  $("#photosGrid").hide();
}


/* =========================================================
   CATEGORY (SAFE & REVERSIBLE)
========================================================= */

function getSelectedCategory() {
  return $("#categoryField").val() || "";
}



/* =========================================================
   HELPERS - DATE
========================================================= */
function formatDate(value) {
  if (!value) return "";
  return convertDateFormater(value, "YYYY-MM-DDTHH:mm:ssZ", "DD-MM-YYYY");
}

/* =========================================================
   INIT EVENTS TABLE (SAME AS EVENTS SCREEN)
========================================================= */
let eventsTable = null;
let eventsCache = [];

function initEventsTable() {
  eventsTable = $("#eventsTablePhotos").DataTable({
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
        data: null,
        orderable: false,
        className: "text-centre",
        render: function(data, type, row) {
          return `
            <a href="javascript:void(0)"
               onclick="triggerPhotoView(${row.evnt_id}, '${escapeHtml(row.evnt_name)}')"
               class="btn btn-outline-primary btn-sm view-photos-btn">
              View Photos
            </a>
          `;
        }
      }
    ]
  });

  // ✅ ROW CLICK TO VIEW PHOTOS
  $("#eventsTablePhotos tbody").on("click", "tr", function (e) {
    if ($(e.target).closest(".view-photos-btn").length) {
      return;
    }
    
    const data = eventsTable.row(this).data();
    if (data) {
      triggerPhotoView(data.evnt_id, data.evnt_name);
    }
  });
}

/* =========================================================
   LOAD EVENTS (REPLACED - NO MORE GET CALL)
========================================================= */
async function loadEvents() {
  // Initialize DataTable (it handles loading via AJAX POST)
  initEventsTable();

  // ✅ AUTO-SELECT IF COMING FROM EVENTS PAGE
  if (selectedEventId) {
    setTimeout(() => {
      const $row = $(`#eventsTablePhotos tbody tr`).filter(function() {
        const data = eventsTable.row(this).data();
        return data && data.evnt_id == selectedEventId;
      });
      
      if ($row.length) {
        const data = eventsTable.row($row).data();
        triggerPhotoView(data.evnt_id, data.evnt_name);
      }
    }, 500);
  }
}

/* =========================================================
   SEARCH (EXACT SAME AS EVENTS SCREEN)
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
  var table = $("#eventsTablePhotos").DataTable();

  // ✅ Convert DD-MM-YYYY to backend format if needed
  const eventName = $("#searchEventName").val() || "";
  const startDate = $("#searchStartDate").val() || "";
  const endDate = $("#searchEndDate").val() || "";

  // Search by name
  table.columns(1).search(eventName);
  
  // ✅ For date filtering - send as-is (backend will handle DD-MM-YYYY)
  // Note: Backend should parse DD-MM-YYYY format
  if (startDate) {
    table.column(2).search(startDate);
  }
  if (endDate) {
    table.column(2).search(endDate, true); // regex search
  }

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

  var table = $("#eventsTablePhotos").DataTable();
  table.search("").columns().search("").draw();
}


/* =========================================================
   LOAD CATEGORIES (NEW)
========================================================= */
async function loadCategories() {
  if (!selectedEventId) return;

  try {
    const res = await $.ajax({
      url: baseUrlClient + "adminevents/get_event_categories/",
      type: "GET",
      headers: { "X-CSRFToken": getCsrfToken() },
      data: { evnt_id: selectedEventId }
    });

    const $categoryField = $("#categoryField");
    $categoryField.empty();
    $categoryField.append(`<option value="">Select Category</option>`);

    (res.categories || []).forEach(cat => {
      $categoryField.append(
        `<option value="${cat.pcat_name}">${escapeHtml(cat.pcat_name)}</option>`
      );
    });

  } catch (err) {
    console.error("Failed to load categories:", err);
  }
}

/* =========================================================
   EVENT CHANGE
========================================================= */
function onEventChange() {
  selectedEventId = $("#eventSelect").val();

  // reset category
  $("#categoryField").val("");

  resetUploadBox();

  // 🔥 pagination reset
  currentPage = 1;
  hasMorePhotos = true;
  isLoadingPhotos = false;

  $("#photosGrid").empty();

  if (!selectedEventId) return;

  loadCategories();  // ← Load categories from backend
  loadPhotos(true); // initial load
}



/* =========================================================
   LOAD PHOTOS (REWRITTEN - PROPER SKELETON TIMING)
========================================================= */
async function loadPhotos({ append = false } = {}) {
  if (!selectedEventId || isLoadingPhotos || !hasMorePhotos) return;

  isLoadingPhotos = true;

  try {
    // ✅ FETCH PHOTOS FIRST
    const res = await $.ajax({
      url: baseUrlClient + "adminevents/list_event_photos/",
      type: "GET",
      headers: { "X-CSRFToken": getCsrfToken() },
      data: {
        evnt_id: selectedEventId,
        category: getSelectedCategory(),
        page: photoPage,
        is_common: activePhotoTab === "common" ? 1 : 0
      }
    });

    const photos = res.photos || [];

    // Filter photos by active tab if needed (safety filter)
    const filtered = photos.filter(p => {
      if (activePhotoTab === "common") {
        return p.is_common === true || p.is_common === 1;
      } else {
        return !p.is_common || p.is_common === false || p.is_common === 0;
      }
    });

    // ✅ IF NO PHOTOS - SHOW EMPTY STATE
    if (!filtered.length && !append) {
      hideSkeletonLoaders();
      showEmptyState();
      hasMorePhotos = false;
      hideLoadMore();
      isLoadingPhotos = false;
      return;
    }

    // ✅ SHOW SKELETON LOADERS FOR INCOMING PHOTOS
    if (!append) {
      showSkeletonLoaders(filtered.length);
    }

    // ✅ RENDER PHOTOS (which will fill skeletons)
    renderPhotos(filtered, { append });

    // pagination state
    photoPage += 1;
    hasMorePhotos = res.has_more === true;

    if (hasMorePhotos) {
      showLoadMore();
    } else {
      hideLoadMore();
    }

  } catch (err) {
    errorCallBack(err);
  } finally {
    isLoadingPhotos = false;
  }
}

function groupByCategory(photos) {
  return photos.reduce((acc, photo) => {
    const cat = photo.category || "Uncategorized";
    if (!acc[cat]) acc[cat] = [];
    acc[cat].push(photo);
    return acc;
  }, {});
}

/* =========================================================
   SHOW SKELETON LOADERS (REWRITTEN)
========================================================= */
function showSkeletonLoaders(count = 12) {
  const $skeletonContainer = $("#skeletonContainer");
  $skeletonContainer.empty();
  
  // ✅ CREATE SKELETON BOXES BASED ON ACTUAL PHOTO COUNT
  for (let i = 0; i < count; i++) {
    $skeletonContainer.append(`
      <div class="col-lg-2 col-md-3 col-sm-4 col-6 mb-3">
        <div class="skeleton-box loading" data-skeleton-id="${i}"></div>
      </div>
    `);
  }
  
  // Show skeletons, hide everything else
  $skeletonContainer.show();
  $("#photosGrid").hide();
  $("#emptyPhotosState").hide();
}

/* =========================================================
   HIDE SKELETON LOADERS
========================================================= */
function hideSkeletonLoaders() {
  $("#skeletonContainer").hide().empty();
}

/* =========================================================
   SHOW EMPTY STATE (REWRITTEN)
========================================================= */
function showEmptyState() {
  $("#emptyPhotosState").show();
  $("#skeletonContainer").hide();
  $("#photosGrid").hide();
}

/* =========================================================
   ON PHOTO LOADED - REMOVE CORRESPONDING SKELETON
========================================================= */
function onPhotoLoaded(img) {
  const skeletonIndex = parseInt($(img).data("skeleton-index")) || 0;
  const $skeleton = $(`#skeletonContainer [data-skeleton-id="${skeletonIndex}"]`);
  
  if ($skeleton.length) {
    // Add fade-out animation
    $skeleton.addClass("filling");
    
    // Remove after animation
    setTimeout(() => {
      $skeleton.closest(".col-lg-2, .col-md-3, .col-sm-4, .col-6").remove();
    }, 600);
  }
}

/* =========================================================
   RENDER PHOTOS (REWRITTEN - SKELETON FILL ON IMAGE LOAD)
========================================================= */
function renderPhotos(photos, { append = false } = {}) {
  const $grid = $("#photosGrid");

  if (!append) $grid.empty();

  const grouped = groupByCategory(photos);

  // Track skeleton index for proper filling
  let skeletonIndex = 0;

  Object.keys(grouped).forEach(category => {
    let $categoryBlock = $grid.find(`[data-category="${category}"]`);

    if (!$categoryBlock.length) {
      $grid.append(`
        <div class="col-12 mt-4" data-category="${category}">
          <h6 class="font-weight-bold text-uppercase mb-2">
            ${escapeHtml(category)}
          </h6>
          <div class="row category-row"></div>
        </div>
      `);
      $categoryBlock = $grid.find(`[data-category="${category}"]`);
    }

    const $row = $categoryBlock.find(".category-row");

    grouped[category].forEach(p => {
      const imgUrl = p.grid_url;
      if (!imgUrl) return;

      $row.append(`
        <div class="col-lg-2 col-md-3 col-sm-4 col-6 mb-3">
          <div class="photo-preview-box"
              data-photo-id="${p.photo_id}">

            <a href="${p.view_url}"
              data-fancybox="gallery"
              data-download-src="${p.view_url}"
              class="fancybox-link">
              <img src="${imgUrl}"
                  class="preview-img"
                  loading="lazy"
                  data-retries="2"
                  data-skeleton-index="${skeletonIndex}"
                  onerror="retryBrokenImage(this)"
                  onload="onPhotoLoaded(this)">
            </a>

            <div class="select-overlay">
              <input type="checkbox" class="photo-select-checkbox"
                     onclick="event.stopPropagation(); toggleDeleteSelection('${p.photo_id}', this)"
                     data-photo-id="${p.photo_id}" />
            </div>

          </div>
        </div>
      `);
      
      // ✅ NO SELECT ALL LOGIC - Keep only individual selection
      if (selectedForDelete.has(p.photo_id)) {
        const $box = $row.find(`[data-photo-id="${p.photo_id}"]`);
        $box.addClass("selected-for-delete");
        $box.find('.photo-select-checkbox').prop('checked', true);
      }

      skeletonIndex++;
    });
  });

  // ✅ HIDE SKELETONS AFTER PHOTOS RENDER
  if (!append) {
    // Hide skeleton container completely - photos are already on top
    hideSkeletonLoaders();
  }
  $("#photosGrid").show();
  $("#emptyPhotosState").hide();

  Fancybox.destroy();
  Fancybox.bind("[data-fancybox='gallery']", {
    Toolbar: {
      display: {
        left: ["infobar"],
        middle: [
          "zoomIn",
          "zoomOut",
          "toggle1to1",
          "rotateCCW",
          "rotateCW",
          "flipX",
          "flipY"
        ],
        right: ["slideshow", "thumbs", "download", "close"]
      },
      items: {
        download: {
          tpl: '<button class="f-button" title="Download"><i class="fa fa-download"></i></button>',
          click: () => {
            const instance = Fancybox.getInstance();
            if (instance) {
              const carousel = instance.carousel;
              const slide = carousel.slides[carousel.page];
              const url = slide.downloadSrc || slide.src;
              if (url) {
                downloadPhoto(url, 'photo.jpg');
              }
            }
          }
        }
      }
    }
  });
}

$("#loadMoreBtn").on("click", () => {
  loadPhotos({ append: true });
});

function showLoadMore() {
  $("#loadMoreBtn")
    .prop("disabled", false)
    .text("Load more photos")
    .removeClass("d-none");
}

function hideLoadMore() {
  $("#loadMoreBtn").addClass("d-none");
}

/* =========================================================
   UPLOAD UI
========================================================= */
function toggleUploadBox() {
  if (!selectedEventId) {
    show_StatusModal("Please select an event first", "warning");
    return;
  }
  
  // ✅ UPDATE HEADER BASED ON ACTIVE TAB
  updateUploadModalHeader();
  
  $("#uploadBox").removeClass("d-none");

  // Scroll user to upload panel
  document.getElementById("uploadBox")
    .scrollIntoView({ behavior: "smooth" });
}



/* =========================================================
   UPDATE UPLOAD MODAL HEADER
========================================================= */
function updateUploadModalHeader() {
  const $title = $("#uploadBox .card-header strong");
  
  if (activePhotoTab === "common") {
    $title.text("Upload Common Photos");
  } else {
    $title.text("Upload Event Photos");
  }
}

function handleFileSelection(e) {
  const files = Array.from(e.target.files || []);
  if (!files.length) return;

  // ✅ VALIDATE BOTH FOLDER & NORMAL UPLOADS (Storage + Photo Count)
  if (!validateUpload(files)) {
    e.target.value = "";
    return;
  }

  // Filter only image files
  const imageFiles = files.filter(f => f.type.startsWith("image/"));
  
  // ✅ NEW: CHECK 500 PHOTO UPLOAD LIMIT
  const totalAfterAdd = selectedFiles.length + imageFiles.length;
  if (totalAfterAdd > PHOTO_UPLOAD.MAX_TOTAL_UPLOAD) {
    const excess = totalAfterAdd - PHOTO_UPLOAD.MAX_TOTAL_UPLOAD;
    show_StatusModal(
      `❌ Cannot upload more than ${PHOTO_UPLOAD.MAX_TOTAL_UPLOAD} photos at once. You're trying to add ${excess} too many photos.`,
      "error"
    );
    e.target.value = "";
    return;
  }
  
  imageFiles.forEach(file => {
    selectedFiles.push({
      uid: ++fileUidCounter,
      file: file
    });
  });

  updateFileCount();
  e.target.value = "";
}

/* =========================================================
   UPDATE FILE COUNT (NEW - Production version)
========================================================= */
function updateFileCount() {
  const count = selectedFiles.length;
  
  if (count > 0) {
    $("#fileCountAlert").removeClass("d-none");
    $("#fileCountText").text(count);
    $("#startUploadBtn").prop("disabled", false);
  } else {
    $("#fileCountAlert").addClass("d-none");
    $("#startUploadBtn").prop("disabled", true);
  }
}

/* =========================================================
   FILE TO ARRAY BUFFER (FOR THUMBNAIL GENERATION)
========================================================= */
function fileToArrayBuffer(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsArrayBuffer(file);
  });
}

function arrayBufferToBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  const chunkSize = 32768;
  const chunks = [];
  for (let i = 0; i < bytes.length; i += chunkSize) {
    chunks.push(String.fromCharCode.apply(null, bytes.subarray(i, i + chunkSize)));
  }
  return btoa(chunks.join(''));
}

/* =========================================================
   START UPLOAD (PRESIGNED FLOW)
========================================================= */
async function startUpload() {

  let uploadSuccessful = 0;

  $("#uploadProgressWrapper").removeClass("d-none");
  $("#uploadProgressBar").css("width", "0%").text("0%");

  uploadTotal = selectedFiles.length;
  uploadCompleted = 0;

  uploadProgressMap = {};
  uploadedBytes = 0;
  totalUploadBytes = selectedFiles.reduce((sum, f) => sum + f.file.size, 0);

  if (!selectedFiles.length) {
    show_StatusModal("No photos selected", "warning");
    return;
  }

  const batches = splitIntoChunks(
    selectedFiles,
    PHOTO_UPLOAD.MAX_FILES_PER_BATCH
  );

  try {
    for (const batch of batches) {
      uploadSuccessful += await uploadBatch(batch);
    }
    
    // Reset category selection
    $("#customCategoryInput").val("");
    $("#customCategoryBox").addClass("d-none");
    $("#categoryField").val("").removeClass("d-none");
    
    // ✅ DYNAMIC SUCCESS MESSAGE
    const failedCount = uploadTotal - uploadSuccessful;
    let message = "";
    
    if (failedCount === 0) {
      message = `✅ Upload completed successfully: ${uploadSuccessful}/${uploadTotal}`;
    } else {
      message = `⚠️ Upload completed: ${uploadSuccessful}/${uploadTotal} successful, ${failedCount} failed`;
    }
    
    show_StatusModal(message, failedCount === 0 ? "success" : "warning");
    resetUploadBox();
    resetPhotoListingState();
    loadPhotos();
    loadStorageUsage(); // ✅ Refresh storage after upload

  } catch (err) {
    errorCallBack(err);
  }
}

async function uploadBatch(files) {
  const filesInfo = files.map((item) => {
    return {
      filename: item.file.name,
      content_type: item.file.type,
      size: item.file.size
    };
  });

  const presignRes = await $.ajax({
    url: baseUrlClient + "adminevents/presign_event_photos/",
    type: "POST",
    headers: { "X-CSRFToken": getCsrfToken() },
    contentType: "application/json",
    data: JSON.stringify({
      evnt_id: selectedEventId,
      category_name: getSelectedCategory(),
      is_common: activePhotoTab === "common" ? true : false,
      files: filesInfo
    })
  });

  const uploadResults = await Promise.allSettled(
    presignRes.uploads.map((u, i) => {
      return uploadWithRetry(u.upload_url, files[i].file, u.photo_id);
    })
  );

  const successfulPhotoIds = [];
  uploadResults.forEach((res, idx) => {
    if (res.status === "fulfilled") {
      successfulPhotoIds.push(presignRes.uploads[idx].photo_id);
    }
  });

  if (!successfulPhotoIds.length) {
    throw new Error("All uploads failed");
  }

  await $.ajax({
    url: baseUrlClient + "adminevents/confirm_event_photos/",
    type: "POST",
    headers: { "X-CSRFToken": getCsrfToken() },
    contentType: "application/json",
    data: JSON.stringify({
      evnt_id: selectedEventId,
      photo_ids: successfulPhotoIds
    })
  });

  // ✅ RETURN COUNT OF SUCCESSFUL UPLOADS
  return successfulPhotoIds.length;
}

function uploadWithProgress(uploadUrl, file, photoId) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", uploadUrl, true);
    
    if (file) {
      xhr.setRequestHeader("Content-Type", file.type);
    }

    xhr.upload.onprogress = e => {
      if (!e.lengthComputable) return;

      const delta = e.loaded - (uploadProgressMap[photoId] || 0);
      uploadProgressMap[photoId] = e.loaded;
      uploadedBytes += delta;

      const percent = Math.round((uploadedBytes / totalUploadBytes) * 100);

      $("#uploadProgressWrapper").removeClass("d-none");

      $("#uploadProgressBar")
        .css("width", percent + "%")
        .text(`${percent}% (${uploadCompleted}/${uploadTotal})`);
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        uploadCompleted += 1;
        resolve();
      } else {
        reject(new Error("Upload failed"));
      }
    };

    xhr.onerror = () => reject(new Error("Network error"));

    xhr.send(file);
  });
}

function toggleDeleteSelection(photoId, el) {

  const $box = $(el).closest(".photo-preview-box");

  if (selectedForDelete.has(photoId)) {
    selectedForDelete.delete(photoId);
    $box.removeClass("selected-for-delete");
    $(el).prop('checked', false);
  } else {
    selectedForDelete.add(photoId);
    $box.addClass("selected-for-delete");
    $(el).prop('checked', true);
  }

  updateBulkDeleteUI();
}

function updateBulkDeleteUI() {
  const count = selectedForDelete.size;

  if (count > 0) {
    $("#bulkDeleteBtn")
      .removeClass("d-none")
      .text(`Delete Selected (${count})`);

    $("#downloadPhotosBtn").removeClass("d-none").text(`Download Selected (${count})`);
  } else {
    $("#bulkDeleteBtn").addClass("d-none");
    $("#downloadPhotosBtn").addClass("d-none");
  }
}

function bulkDeletePhotos() {

  if (!selectedForDelete.size) return;

  // ✅ NEW: CHECK 500 DELETE LIMIT
  if (selectedForDelete.size > MAX_DELETE_LIMIT) {
    show_StatusModal(
      `❌ Cannot delete more than ${MAX_DELETE_LIMIT} photos at once. You selected ${selectedForDelete.size} photos.`,
      "error"
    );
    return;
  }

  show_conformationModal(
    {
      message: `Are you sure you want to delete ${selectedForDelete.size} selected photos? (You can delete up to ${MAX_DELETE_LIMIT} photos per action)`
    },
    async function (confirmation) {
      if (!confirmation) return;

      try {

        const payload = {
          evnt_id: selectedEventId,
          delete_all: false,
          category: getSelectedCategory() || null,
          photo_ids: Array.from(selectedForDelete),
          tab_type: activePhotoTab || "event"
        };

        await $.ajax({
          url: baseUrlClient + "adminevents/delete_event_photos/",
          type: "DELETE",
          headers: { "X-CSRFToken": getCsrfToken() },
          contentType: "application/json",
          data: JSON.stringify(payload)
        });

        selectedForDelete.clear();
        updateBulkDeleteUI();
        resetPhotoListingState();
        loadPhotos();
        loadStorageUsage(); // ✅ Refresh storage after delete
        show_StatusModal("Photos deleted successfully", "success");

      } catch (err) {
        errorCallBack(err);
      }
    }
  );
}

async function fetchAllPhotoIds() {
  let page = 1;
  let allIds = [];
  let hasMore = true;

  while (hasMore) {
    try {
      const res = await $.ajax({
        url: baseUrlClient + "adminevents/list_event_photos/",
        type: "GET",
        headers: { "X-CSRFToken": getCsrfToken() },
        data: {
          evnt_id: selectedEventId,
          category: getSelectedCategory(),
          page: page,
          is_common: activePhotoTab === "common" ? 1 : 0
        }
      });

      const photos = res.photos || [];
      allIds.push(...photos.map(p => p.photo_id));
      hasMore = res.has_more === true;
      page++;
    } catch (err) {
      console.error("Failed to fetch photo IDs:", err);
      throw err;
    }
  }

  return allIds;
}

async function downloadFiles(files) {
  const batchSize = 10;
  for (let i = 0; i < files.length; i += batchSize) {
    const batch = files.slice(i, i + batchSize);
    await Promise.all(batch.map(async (file) => {
      try {
        const response = await fetch(file.url);
        if (!response.ok) {
          throw new Error(`Failed to download ${file.filename}`);
        }
        const blob = await response.blob();
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = file.filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(link.href);
      } catch (err) {
        console.error("Download error:", err);
      }
    }));
    await new Promise(resolve => setTimeout(resolve, 500));
  }
}

async function bulkDownloadPhotos() {
  if (!selectedForDelete.size) return;

  // ✅ NEW: CHECK 150 DOWNLOAD LIMIT
  if (selectedForDelete.size > MAX_DOWNLOAD_LIMIT) {
    show_StatusModal(
      `❌ Cannot download more than ${MAX_DOWNLOAD_LIMIT} photos at once. You selected ${selectedForDelete.size} photos. (Limit: ${MAX_DOWNLOAD_LIMIT})`,
      "error"
    );
    return;
  }

  show_conformationModal(
    {
      message: `Download ${selectedForDelete.size} selected photos? (You can download up to ${MAX_DOWNLOAD_LIMIT} photos per action)`
    },
    async function (confirmation) {
      if (!confirmation) return;
      try {
        showDownloadProgressModal(0);
        updateDownloadUI();

        let photoIds = Array.from(selectedForDelete);

        if (!photoIds.length) {
          show_StatusModal("No photos to download", "warning");
          closeDownloadProgressModal();
          return;
        }

        downloadState.totalFiles = photoIds.length;
        $("#downloadCountText").text(`Downloading 0 / ${photoIds.length} photos...`);
        $("#downloadStatusText").html(
          '<i class="fa fa-spinner fa-spin"></i> Generating download links...'
        );

        const res = await $.ajax({
          url: baseUrlClient + "bulk-download/",
          type: "POST",
          headers: { "X-CSRFToken": getCsrfToken() },
          contentType: "application/json",
          data: JSON.stringify({ photo_ids: photoIds })
        });

        if (!res.files || !res.files.length) {
          throw new Error("No download links received");
        }

        $("#downloadStatusText").html(
          '<i class="fa fa-spinner fa-spin"></i> Initializing downloads...'
        );

        await downloadFilesWithProgress(res.files);

        completeDownloadProgress();

        show_StatusModal('All downloads completed successfully', 'success');

      } catch (err) {
        errorCallBack(err);
        closeDownloadProgressModal();
      }
    }
  );
}

/* =========================================================
   DOWNLOAD PROGRESS TRACKING
========================================================= */

let downloadState = {
  isDownloading: false,
  totalFiles: 0,
  completedFiles: 0,
  modalOpen: false
};

function showDownloadProgressModal(totalFiles) {
  downloadState.isDownloading = true;
  downloadState.totalFiles = totalFiles;
  downloadState.completedFiles = 0;
  downloadState.modalOpen = true;

  $("#downloadProgressModal").removeClass("d-none");
  $("#downloadStatusBadge").addClass("d-none");

  updateDownloadUI();
}

function updateDownloadUI() {
  const { totalFiles, completedFiles } = downloadState;
  const percent = totalFiles > 0 ? Math.round((completedFiles / totalFiles) * 100) : 0;

  $("#downloadCountText").text(`Downloading ${completedFiles} / ${totalFiles} photos...`);
  $("#downloadProgressBar")
    .css("width", percent + "%")
    .text(percent + "%");

  const badgeText = `📥 ${completedFiles}/${totalFiles}`;
  $("#badgeText").text(badgeText);

  if (!downloadState.modalOpen) {
    $("#downloadStatusBadge").removeClass("d-none");
  }
}

async function downloadFilesWithProgress(files) {
  const batchSize = 10;

  $("#downloadStatusText").html(
    '<i class="fa fa-cloud-download"></i> Downloading in background...'
  );

  for (let i = 0; i < files.length; i += batchSize) {
    const batch = files.slice(i, i + batchSize);

    await Promise.all(
      batch.map(async (file) => {
        try {
          const response = await fetch(file.url);
          if (!response.ok) {
            throw new Error(`Failed to download ${file.filename}`);
          }
          const blob = await response.blob();
          const link = document.createElement('a');
          link.href = URL.createObjectURL(blob);
          link.download = file.filename;
          document.body.appendChild(link);
          link.click();
          document.body.removeChild(link);
          URL.revokeObjectURL(link.href);
        } catch (err) {
          console.error("Download error:", err);
        } finally {
          downloadState.completedFiles += 1;
          updateDownloadUI();
        }
      })
    );

    await new Promise(resolve => setTimeout(resolve, 500));
  }
}

function completeDownloadProgress() {
  downloadState.isDownloading = false;

  selectedForDelete.clear();
  $(".photo-preview-box").removeClass("selected-for-delete");
  $(".photo-preview-box").find('.photo-select-checkbox').prop('checked', false);
  updateBulkDeleteUI();

  $("#downloadProgressBar")
    .addClass("complete")
    .css("width", "100%")
    .text("100%");

  $("#downloadStatusText").html(
    '<i class="fa fa-check-circle"></i> All downloads completed!'
  );

  setTimeout(() => {
    closeDownloadProgressModal();
  }, 3000);
}

function closeDownloadProgressModal() {
  downloadState.modalOpen = false;
  downloadState.isDownloading = false;

  $("#downloadProgressModal").addClass("d-none");
  $("#downloadStatusBadge").addClass("d-none");

  $("#downloadProgressBar").removeClass("complete").css("width", "0%").text("0%");
  $("#downloadCountText").text("Preparing download...");
  $("#downloadStatusText").html('<i class="fa fa-cloud-download"></i> Downloading in background...');
}

/* =========================================================
   MODAL BUTTON BINDINGS
========================================================= */

$(document).on("click", "#closeDownloadModalBtn, #closeDownloadModalBtnFooter", function () {
  downloadState.modalOpen = false;
  $("#downloadProgressModal").addClass("d-none");
  $("#downloadStatusBadge").removeClass("d-none");
  updateDownloadUI();
});

$(document).on("click", "#downloadStatusBadge", function () {
  downloadState.modalOpen = true;
  $("#downloadProgressModal").removeClass("d-none");
  $("#downloadStatusBadge").addClass("d-none");
});

/* =========================================================
   HELPERS
========================================================= */
function splitIntoChunks(arr, size) {
  const res = [];
  for (let i = 0; i < arr.length; i += size) {
    res.push(arr.slice(i, i + size));
  }
  return res;
}

function resetUploadBox() {
  selectedFiles = [];
  uploadCompleted = 0;
  uploadTotal = 0;
  fileUidCounter = 0;

  $("#fileCountAlert").addClass("d-none");
  $("#uploadBox").addClass("d-none");

  $("#uploadProgressWrapper").addClass("d-none");
  $("#uploadProgressBar")
    .css("width", "0%")
    .text("0%");

  $("#startUploadBtn")
    .prop("disabled", true)
    .text("Start Upload");
}

function refreshPhotos() {
  selectedForDelete.clear();

  updateBulkDeleteUI();
  resetPhotoListingState();
  loadPhotos();
  loadStorageUsage(); // ✅ Refresh storage on manual refresh
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function showLoadMoreSpinner() {
  $("#loadMoreBtn")
    .prop("disabled", true)
    .text("Loading...");
}

function retryBrokenImage(img) {
  const retriesLeft = parseInt(img.dataset.retries || "0", 10);
  if (retriesLeft <= 0) return;

  img.dataset.retries = retriesLeft - 1;

  const cleanSrc = img.src.split("?")[0];

  setTimeout(() => {
    img.src = cleanSrc + "?retry=" + Date.now();
  }, 1200);
}

function resetPhotoListingState() {
  photoPage = 1;
  hasMorePhotos = true;
  isLoadingPhotos = false;

  $("#photosGrid").empty();
  hideLoadMore();
}

function triggerPhotoView(evntId, evntName) {
  selectedEventId = evntId;
  selectedEventName = evntName;
  $("#eventSelect").val(evntId);

  $("#backToEventsBtn").show();
  $("#eventBreadcrumb").show();
  $("#eventNameBreadcrumb").text(evntName);

  $("#eventsListContainer").addClass("d-none");
  $("#filterBar").removeClass("d-none");

  resetUploadBox();
  resetPhotoListingState();
  loadCategories();
  loadPhotos(true);
  
  document.getElementById("photosGrid").scrollIntoView({ behavior: "smooth" });
}

/* =========================================================
   upload retry
========================================================= */

async function uploadWithRetry(uploadUrl, file, photoId, attempt = 1) {
  try {
    await uploadWithProgress(uploadUrl, file, photoId);
  } catch (err) {
    if (attempt <= MAX_UPLOAD_RETRIES) {
      console.warn(`Retrying upload (${attempt})`, file ? file.name : "thumbnail");
      return uploadWithRetry(uploadUrl, file, photoId, attempt + 1);
    }
    throw err;
  }
}

/* =========================================================
   DOWNLOAD PHOTO FUNCTION
========================================================= */
function downloadPhoto(url, filename) {
  fetch(url, {
    mode: 'cors',
    cache: 'default'
  })
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      return response.blob();
    })
    .then(blob => {
      const blobUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = blobUrl;
      link.download = filename || 'photo.jpg';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(blobUrl);
    })
    .catch(err => {
      console.error('Download failed:', err);
      alert('Download failed. Please try right-click on the image and select "Save image as".');
    });
}

/* =========================================================
   infinite scroll
========================================================= */

$(window).on("scroll", function () {
  if (!hasMorePhotos || isLoadingPhotos) return;

  const scrollBottom =
    $(window).scrollTop() + $(window).height() + 200;

  if (scrollBottom >= $(document).height()) {
    loadPhotos();
  }
});

// Close modal on ESC
$(document).on("keydown", function(e) {
  if (e.key === "Escape") {
    if ($("#eventModal").hasClass("show")) {
      $("#eventModal").modal("hide");
    }
    if (!$("#uploadBox").hasClass("d-none")) {
      resetUploadBox();
    }
  }
});