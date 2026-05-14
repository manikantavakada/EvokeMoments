var signupLeadsData = null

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

function confirmDialog_Actions() {
  $('[data-toggle=confirmation]').confirmation({
    rootSelector: '[data-toggle=confirmation]',
    onConfirm: function () {

      var id = $(this).parents('tr').data('id');
      var status = $(this).data('value');

      switch (status) {
        case 'AC':
          updateStatusAction(id, 'NA');
          break;
        case 'NA':
          updateStatusAction(id, 'AC');
          break;
      }
    },
    onCancel: function () {
    }
  });
}

function fill_dataTable() {
  var table = $('#table_content').DataTable({
    "drawCallback": function (settings) {
    //   confirmDialog_Actions();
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
      "url": baseUrl + "packages/tanent-signup-leads-table-data/",
      "type": "POST",
      "dataFilter": function (reps) {
        signupLeadsData = JSON.parse(reps);
        return reps;
      }
    },
    createdRow: function (row, data, dataIndex) {
      $(row).data('id', data.id);
    },
    "columnDefs": [
      {
        "targets": '_all',
        "render": $.fn.dataTable.render.text()
      },
      {
        'targets': [6], /* column index */
        'orderable': false, /* true or false */
      }
    ],
    "columns": [
      {
        "data": "id",
        "render": $.fn.dataTable.render.text()
      },
      {
        data: "company_name",
        "render": $.fn.dataTable.render.text()
      },
      {
        data: "subdomain",
        "render": $.fn.dataTable.render.text()
      },

      {
        data: "phone",
        "render": $.fn.dataTable.render.text()
      },
      {
        data: "email",
        "render": $.fn.dataTable.render.text()
      },
      {
        "data": "created_at",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },
      {
        "data": "package",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(data.pckg_name);
          }
          return '-'
        }
      },
      {
        "data": "status",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return SIGNUP_STATUS[data];
          }
          return '-'
        }
      }
    ]
  });

}

$('#table_content tbody').on('click', 'tr td:nth-child(n+1):nth-last-child(n+3)', function () {
  recordEditAction(this, forView = true);
});

function recordEditAction(ele, forView = false) {
  var id = $(ele).closest('tr').data('id')

  var arr = $.grep(signupLeadsData.data, function (obj) {
    return obj.id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#previewRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView) {

  $('.recordModalHeading').text('Tanent Details');
  $('.cname').text(data.company_name ? data.company_name :'-');
  $('.subdomain').text(data.subdomain ? data.subdomain :'-');
  $('.phone').text(data.phone ? data.phone :'-');
  $('.email').text(data.email ? data.email :'-');

  //   PACKAGE DETAILS
  $('.pname').text(data.package ? data.package.pckg_name :'-');
  $('.pprice').text(data.package ? data.package.pckg_price :'-');
  $('.pdesc').text(data.package ? data.package.pckg_description :'-');
  $('.pelimit').text(data.package.limits ? data.package.limits[0].pcgl_max_events :'-');

  $('.pphotos').text(data.package.limits ? data.package.limits[0].pcgl_max_photos :'-');
  $('.pnoofusers').text(data.package.limits ? data.package.limits[0].pcgl_max_users_per_event :'-');
  $('.noofmonths').text(data.package.limits ? data.package.limits[0].pcgl_validity_months :'-');

  $('.storage').text(data.package.limits ? data.package.limits[0].pcgl_max_storage_gb :'-');

}

function clearSearchAction() {

  $('.searchContainer input').val('');
  $('.searchContainer select').val('');
  $('.searchContainer .search_date .datePicker i').removeClass('fa-calendar-times').addClass('fa-calendar-alt');
  $('#table_content').DataTable().search('').columns().search('').draw();

}

function searchAction() {
  var table = $('#table_content').DataTable();
  table.columns(0).search($('.table_search_companyname').val())
  table.columns(1).search($('.table_search_subdomain').val())
  table.columns(2).search($('.table_search_phone').val())
  table.columns(3).search($('.table_search_email').val())
  table.columns(4).search($('.table_search_package').val())
 
  if(!isInvalidString($('.table_search_startdate').val())){
    var from_date = convertDateFormater($('.table_search_startdate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(5).search(from_date)
  }

  if(!isInvalidString($('.table_search_enddate').val())){
    var to_date = convertDateFormater($('.table_search_enddate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(6).search(to_date)
  }
  table.columns(7).search($('.table_search_signupstatus').val())
  table.draw();
}
