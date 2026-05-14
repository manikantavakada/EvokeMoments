var AccountsData =[]
var subscriptions = []
$(function () {

  formSubmit = true;
  $('.search_date .date-field').datepicker({
    format: dateformat_type.DisplayDate_Small,
    autoclose: true
  }).on('changeDate', function (e) {
    $(this).parent().find('.datePicker i').removeClass('fa-calendar-alt').addClass('fa-calendar-times');
  });

  fill_dataTable();
})

function fill_dataTable() {
  var csrf_token = $("input[name='csrfmiddlewaretoken']").val();

  if ($.fn.DataTable.isDataTable('#table_content')) {
    $('#table_content').DataTable().destroy();
  }

  var table = $('#table_content').DataTable({

    "drawCallback": function (settings) {
      // confirmDialog_Actions();
    },

    "fnRowCallback": function (nRow, aData, iDisplayIndex) {
      var oSettings = this.fnSettings();
      $("td:first", nRow).html(oSettings._iDisplayStart + iDisplayIndex + 1);
      return nRow;
    },

    "bLengthChange": false,
    "processing": true,
    "serverSide": true,
    "ajax": {
      "url": baseUrl + "tanents/accounts_tabledata/",
      "type": "POST",
      "headers": {
        'X-CSRFToken': getCsrfToken(),  // This fixes it
      },
      "dataFilter": function (reps) {
        AccountsData = JSON.parse(reps);
        return reps;
      },

    },
    createdRow: function (row, data, dataIndex) {
        $(row).data('id', data.id);
    },

    "columns": [
      { 
        "data": "id",
        "render": $.fn.dataTable.render.text() 
      },
      { 
        "data": "id",
        "render": $.fn.dataTable.render.text() 
      },
      { 
        "data": "domain",
        "render": $.fn.dataTable.render.text() 
      },
      { 
        "data": "tenant.schema_name",
        "render": $.fn.dataTable.render.text() 
      },
      { 
        "data": "created_at",
        "render": function(data, type, row) {
          return $.fn.dataTable.render.text().display(data ? convertDateFormater(data, dateformat_type.ServerDate, dateformat_type.DisplayDate) :'-')
        }
      },
      { 
        "data": "updated_at",
        "render": function(data, type, row) {
          return $.fn.dataTable.render.text().display(data ? convertDateFormater(data, dateformat_type.ServerDate, dateformat_type.DisplayDate) :'-')
        }
      },
    ]
  });
}

$('#table_content tbody').on('click', 'tr td:nth-child(n+1):nth-last-child(n+3)', function () {
  recordEditAction(this, forView = true);
});

function recordEditAction(ele, forView = false) {
  var id = $(ele).closest('tr').data('id')

  var arr = $.grep(AccountsData.data, function (obj) {
    return obj.id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#previewRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView) {
  $('.recordModalHeading').text('Tanent Details');
  $('.tname').text(data.tenant.name ? data.tenant.name :'-');
  $('.shmname').text(data.tenant.schema_name ? data.tenant.schema_name :'-');
  $('.cdate').text(data.tenant.created_at ? convertDateFormater(data.tenant.created_at, dateformat_type.ServerDate, dateformat_type.DisplayDate) :'-');
  // tanent suscribed details
  fill_dataTable_tenant_subscriptions(data.tenant.id);

  get_tenant_signup_details(data.tenant.id)
}

function fill_dataTable_tenant_subscriptions(tenant_id) {
  var csrf_token = $("input[name='csrfmiddlewaretoken']").val();

  if ($.fn.DataTable.isDataTable('#table_content_tenant_subscriptions')) {
    $('#table_content_tenant_subscriptions').DataTable().destroy();
  }
  
  var table = $('#table_content_tenant_subscriptions').DataTable({
    "drawCallback": function (settings) { },
    "fnRowCallback": function (nRow, aData, iDisplayIndex) {
      var oSettings = this.fnSettings();
      $("td:first", nRow).html(oSettings._iDisplayStart + iDisplayIndex + 1);
      return nRow;
    },
    "bLengthChange": false,
    "processing": true,
    "serverSide": true,
    "ajax": {
      "url": baseUrl + "tanents/tenant-subscriptions/?tenant=" + tenant_id,
      "type": "POST",
      "headers": {
        "devicetype": "WEB",
        "X-CSRFToken": csrf_token
      },
      "dataFilter": function (reps) {
        subscriptions = JSON.parse(reps);
        return reps;
      }
    },
    "createdRow": function (row, data, dataIndex) {
      $(row).data('id', data.id);
    },
    "columns": [
      { 
        "data": "id"
      },
      { 
        "data": "package.pckg_name",
        "render": $.fn.dataTable.render.text()
      },
      { 
        "data": "package.pckg_price",
        "render": $.fn.dataTable.render.text()
      },
      { 
        "data": "package.created_at",
        "render": function(data, type, row) {
          return $.fn.dataTable.render.text().display(data ? convertDateFormater(data, dateformat_type.ServerDate, dateformat_type.DisplayDate) :'-')
        }
      },
      { 
        "data": "snapshot.max_events",
        "render": $.fn.dataTable.render.text()
      },
      { 
        "data": "snapshot.max_photos",
        "render": $.fn.dataTable.render.text()
      },
      { 
        "data": "snapshot.max_users_per_event",
        "render": $.fn.dataTable.render.text()
      },
      { 
        "data": "snapshot.max_storage_gb",
        "render": $.fn.dataTable.render.text()
      },
      { 
        "data": "status",
        "render": $.fn.dataTable.render.text()
      }
    ]
  });
}

function get_tenant_signup_details(id){
  $.ajax({
      url: baseUrl + "tanents/get_tenant_signup_details/?id=" + id,
      type: 'GET',
      contentType: "application/json",
      dataType: 'json',
      success: function(result) {
          if (result.status == 'success') {

            $(".signupemail").text(result.data.email)
            $(".signupphone").text(result.data.phone)
            $(".signupcomname").text(result.data.company_name)
            $(".signupsubdomain").text(result.data.subdomain)

          } else {
            $(".signupemail").text('-')
            $(".signupphone").text('-')
            $(".signupcomname").text('-')
            $(".signupsubdomain").text('-')
            // show_StatusModal(result.message, result.status)
          }
      },
      error: errorCallBack
  });
}

function clearSearchAction() {

  $('.searchContainer input').val('');
  $('.searchContainer select').val('');
  $('.searchContainer .search_date .datePicker i').removeClass('fa-calendar-times').addClass('fa-calendar-alt');
  $('#table_content').DataTable().search('').columns().search('').draw();

}

function searchAction() {
  var table = $('#table_content').DataTable();
  
  table.columns(0).search($('.table_search_domain_id').val())
  table.columns(1).search($('.table_search_domain_name').val())

  if(!isInvalidString($('.table_search_startdate').val())){
    var from_date = convertDateFormater($('.table_search_startdate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(2).search(from_date)
  }

  if(!isInvalidString($('.table_search_enddate').val())){
    var to_date = convertDateFormater($('.table_search_enddate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(3).search(to_date)
  }

  table.draw();
}