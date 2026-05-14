/************************************************************
 * PHOTO CATEGORIES MASTER MODULE – PRODUCTION GRADE
 * Responsibility:
 *  - List categories (datatable)
 *  - Search / filter
 *  - Add category
 *  - Edit category
 *  - Delete category
 ************************************************************/

let categoryTable = null;
let categoryCache = [];

/* =========================================================
   INIT
========================================================= */
$(document).ready(function () {

  initCategoryTable();
  bindUIActions();

});


/* =========================================================
   UI ACTIONS
========================================================= */

function bindUIActions() {

  $("#toggleSearchBtn").on("click", toggleSearchContainer);
  $("#hideSearchBtn").on("click", toggleSearchContainer);

  $("#searchBtn").on("click", searchAction);
  $("#clearSearchBtn").on("click", clearSearchAction);

  $("#addCategoryBtn").on("click", openAddCategoryModal);

  $("#saveCategoryBtn").on("click", submitCategoryForm);

  $("#categoryModal").on("hidden.bs.modal", resetCategoryForm);

  $("#editCategoryBtn").on("click", function () {

    setFormReadOnly(false);

    $("#categoryModalTitle").text("Edit Category");

    $("#editCategoryBtn").addClass("d-none");
    $("#saveCategoryBtn").removeClass("d-none");

  });

}


/* =========================================================
   CATEGORY TABLE
========================================================= */

function initCategoryTable() {

  categoryTable = $("#photoCategoryTable").DataTable({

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
      url: baseUrlClient + "adminevents/photo_categories_tabledata/?datatable=true",
      type: "POST",

      headers: {
        "X-CSRFToken": getCsrfToken()
      },

      dataSrc: function (json) {
        categoryCache = json.data || [];
        return json.data;
      },

      error: errorCallBack
    },

    columns: [

      { data: "pcat_id" },

      { data: "pcat_name" },

      {
        data: "pcat_created_at",
        render: function (val) {
          return formatDate(val);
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


  /* ================= ROW CLICK VIEW ================= */

  $("#photoCategoryTable tbody").on("click", "tr", function (e) {

    if ($(e.target).closest(".category-action-btn").length) return;

    const data = categoryTable.row(this).data();
    if (data) openViewCategoryModal(data.pcat_id);

  });


  /* ================= EDIT BUTTON ================= */

  $("#photoCategoryTable tbody").on("click", ".edit-btn", function (e) {

    e.stopPropagation();

    const data = categoryTable.row($(this).closest("tr")).data();

    if (data) openEditCategoryModal(data.pcat_id);

  });


  /* ================= DELETE BUTTON ================= */

  $("#photoCategoryTable tbody").on("click", ".delete-btn", function (e) {

    e.stopPropagation();

    const data = categoryTable.row($(this).closest("tr")).data();

    if (data) deleteCategory(data.pcat_id);

  });

}


/* =========================================================
   RENDER HELPERS
========================================================= */

function renderActionButtons(data, type, row) {

  return `
    <a href="javascript:void(0)"
       class="tableActionBtn edit-btn category-action-btn"
       title="Edit Category">
      <i class="fa fa-edit"></i>
    </a>

    <a href="javascript:void(0)"
       class="tableActionBtn delete-btn category-action-btn text-danger"
       title="Delete Category">
      <i class="fa fa-trash"></i>
    </a>
  `;

}


function formatDate(value) {

  if (!value) return "";

  return convertDateFormater(
    value,
    "YYYY-MM-DDTHH:mm:ssZ",
    "DD-MM-YYYY"
  );

}


/* =========================================================
   SEARCH (SERVER SIDE DATATABLE)
========================================================= */

function toggleSearchContainer() {

  var $search = $(".searchContainer");

  if ($search.hasClass("d-none")) {

    $search.removeClass("d-none").hide().slideDown(150);

    $search.find("input").filter(":visible").first().focus();

  } else {

    $search.slideUp(150, function () {
      $search.addClass("d-none");
    });

  }
}


function searchAction() {

  var table = $("#photoCategoryTable").DataTable();

  table.columns(1).search($("#searchCategoryName").val() || "");

  table.draw();

}


function clearSearchAction() {

  $(".searchContainer input").val("");

  var table = $("#photoCategoryTable").DataTable();

  table.search("").columns().search("").draw();

}


/* =========================================================
   ADD / VIEW / EDIT MODAL FLOW
========================================================= */

function openAddCategoryModal() {

  resetCategoryForm();

  setFormReadOnly(false);

  $("#categoryModalTitle").text("Add Category");

  $("#editCategoryBtn").addClass("d-none");
  $("#saveCategoryBtn").removeClass("d-none");

  $("#categoryModal").modal("show");

}


function openViewCategoryModal(pcat_id) {

  const category = categoryCache.find(c => c.pcat_id === pcat_id);

  if (!category) return;

  populateCategoryForm(category);

  setFormReadOnly(true);

  $("#categoryModalTitle").text("Category Details");

  $("#saveCategoryBtn").addClass("d-none");
  $("#editCategoryBtn").removeClass("d-none");

  $("#categoryModal").modal("show");

}


function openEditCategoryModal(pcat_id) {

  const category = categoryCache.find(c => c.pcat_id === pcat_id);

  if (!category) return;

  populateCategoryForm(category);

  setFormReadOnly(false);

  $("#categoryModalTitle").text("Edit Category");

  $("#editCategoryBtn").addClass("d-none");
  $("#saveCategoryBtn").removeClass("d-none");

  $("#categoryModal").modal("show");

}


function populateCategoryForm(category) {

  $("#pcat_id").val(category.pcat_id);
  $("#pcat_name").val(category.pcat_name);

}


/* =========================================================
   FORM READONLY HANDLER
========================================================= */

function setFormReadOnly(readOnly) {

  $("#categoryForm input")
    .prop("disabled", readOnly);

}


/* =========================================================
   SUBMIT FORM (ADD / UPDATE)
========================================================= */

function submitCategoryForm() {

  const form = document.getElementById("categoryForm");

  if (!form.checkValidity()) {
    form.reportValidity();
    return;
  }

  const formData = new FormData(form);

  const isUpdate = !!$("#pcat_id").val();

  const url = isUpdate
    ? baseUrlClient + "adminevents/update_photo_category/"
    : baseUrlClient + "adminevents/add_photo_category/";

  $.ajax({

    url: url,
    type: isUpdate ? "PUT" : "POST",   // ✅ ONLY CHANGE

    headers: {
      "X-CSRFToken": getCsrfToken()
    },

    data: formData,
    processData: false,
    contentType: false,

    success: function (res) {

      if (res.status === "success") {

        $("#categoryModal").modal("hide");

        categoryTable.ajax.reload(null, false);

        show_StatusModal(res.message || "Success", "success");

      } else {

        show_StatusModal(res.message || "Operation failed", "error");

      }

    },

    error: errorCallBack

  });

}



/* =========================================================
   DELETE CATEGORY
========================================================= */

function deleteCategory(pcat_id) {

  show_conformationModal(
    { message: "Are you sure to delete this Category?" },
    function (conformation) {

      if (!conformation) return;

      var payload = {
        pcat_id: pcat_id
      };

      $.ajax({
        url: baseUrlClient + "adminevents/delete_photo_category/",
        type: "DELETE",
        contentType: "application/json",
        dataType: "json",
        data: JSON.stringify(payload),

        success: function (result) {

          if (apiResStatus(result.status)) {

            categoryTable.ajax.reload(null, false);

          }

          show_StatusModal(result.message, result.status);

        },

        error: errorCallBack
      });

    }
  );

}



/* =========================================================
   RESET FORM
========================================================= */

function resetCategoryForm() {

  $("#categoryForm")[0].reset();

  $("#pcat_id").val("");

  $("#editCategoryBtn").addClass("d-none");
  $("#saveCategoryBtn").removeClass("d-none");

}
