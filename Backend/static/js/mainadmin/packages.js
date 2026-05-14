
var packageData = null

$(function () {
  formSubmit = true;
  $('.search_date .date-field').datepicker({
    format: dateformat_type.DisplayDate_Small,
    autoclose: true
  }).on('changeDate', function (e) {
    $(this).parent().find('.datePicker i').removeClass('fa-calendar-alt').addClass('fa-calendar-times');
  });

  $("#features").multiselect({
        columns: 1,
        placeholder: 'Select Fetaures',
        search: true,
        searchOptions: {
            'default': 'Select Fetaures'
        },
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
      confirmDialog_Actions();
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
      "url": baseUrl + "packages/packages-table-data/",
      "type": "POST",
      "dataFilter": function (reps) {
        packageData = JSON.parse(reps);
        return reps;
      }
    },
    createdRow: function (row, data, dataIndex) {
      $(row).data('id', data.pckg_id);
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
        "data": "pckg_id",
        "render": $.fn.dataTable.render.text()
      },
      {
        data: "pckg_name",
        render: function (data) {
          if (!isInvalidString(data)) {
            return data.length > 20
              ? data.substring(0, 20) + "..."
              : data;
          }
          return "-";
        }
      },
      {
        data: "pckg_price",
        render: function (data) {
          if (!isInvalidString(data)) {
            return data.length > 20
              ? data.substring(0, 20) + "..."
              : data;
          }
          return "-";
        }
      },

      {
        data: "limits",
        render: function (data) {
          if (!isInvalidString(data)) {
            return data[0].pcgl_max_storage_gb + " GB"
          }
          return "-";
        }
      },
      {
        data: "limits",
        render: function (data) {
          if (!isInvalidString(data)) {
            return data[0].pcgl_validity_months
          }
          return "-";
        }
      },
      {
        data: "limits",
        render: function (data) {
          if (!isInvalidString(data)) {
            return data[0].pcgl_max_events
          }
          return "-";
        }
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
        "data": "updated_at",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },
      {
        "data": "pckg_created_by",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return data.email;
          }
          return '-'
        }
      },
      {
        "data": "pckg_last_updated_by",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return data.email;
          }
          return '-'
        }
      },
      {
        "data": "pckg_status",
        render: function (data) {
            var btn_type = (data === 'AC') ? 'btn-success' : 'btn-danger';
            var status = (data === 'AC') ? 'Active' : 'Not Active';
            return $('<div>').append($('<button />')
                .prop('type', 'button')
                .prop('class', 'btn ' + btn_type + ' btn_cstm_status')
                .css('width', '120px')
                .attr('data-value', data)
                .attr('data-toggle', 'confirmation')
                .attr('data-popout', 'true')
                .attr('data-singleton', 'true')
                .attr('data-btn-ok-label', 'Yes')
                .attr('data-btn-cancel-label', 'No')
                .attr('data-title', 'Change status')
                .text(status)).html();

          }
      },
      {
        "class": "text-center",
        "data": null,
        "render": function (data, type, row) {
          return `<a class="tableActionBtn" href="javascript:void(0)" onclick="recordEditAction(this)"><i class="fa fa-edit"></i></a>
                    <a class="tableActionBtn" href="javascript:void(0)" onclick="recordDeleteAction(this)"><i class="fa fa-trash-alt"></i></a>`;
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

  var arr = $.grep(packageData.data, function (obj) {
    return obj.pckg_id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#addRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView) {
  $('.recordModalHeading').text(forView ? 'Package' : 'Edit Package')
  $('.addRecordBtn').text(forView ? 'Edit' : 'Update')
  forView ? $('.editRecordBtn').removeClass('d-none') : $('.editRecordBtn').addClass('d-none')
  $('.addRecordBtn').data('id', data.pckg_id)
 
  var formEle = '#recordForm'
  resetForm(formEle)

  if (Array.isArray(data.features)) {
      let selectedfeatures = [];

      data.features.forEach(features => {
          const option = $(formEle + ' select[name=features] option[value="' + features.feature.fetr_id + '"]');
          option.prop('selected', true);
          selectedfeatures.push(option.text()); 
      });

      $(formEle + ' select[name=features]').multiselect('reload');  
  }
  
  $(formEle + ' input[name=pckg_name]').val(data.pckg_name)
  $(formEle + ' input[name=pckg_price]').val(data.pckg_price)
  $(formEle + ' select[name=pckg_currency]').val(data.pckg_currency)
  $(formEle + ' input[name=pcgl_max_events]').val(data.limits[0].pcgl_max_events)
  
  $(formEle + ' input[name=pcgl_validity_months]').val(data.limits[0].pcgl_validity_months)
  $(formEle + ' input[name=pcgl_max_storage_gb]').val(data.limits[0].pcgl_max_storage_gb)
  $(formEle + ' input[name=pcgl_max_photos]').val(data.limits[0].pcgl_max_photos)
  $(formEle + ' input[name=pcgl_max_users_per_event]').val(data.limits[0].pcgl_max_users_per_event)
  $(formEle + ' input[name=pcgl_max_admin_users]').val(data.limits[0].pcgl_max_admin_users)
  $(formEle + ' textarea[name=pckg_description]').val(data.pckg_description)
   
  checkViewMode(formEle, forView)
}

function invokeAddRecordBtnAction() {
  var formEle = '#recordForm';
  $(formEle).removeClass('viewOnly')
  $('.recordModalHeading').text('Add User')
  $('.editRecordBtn').addClass('d-none')
  $('.addRecordBtn').text('Add')
  $('.addRecordBtn').data('id', null)
  $('.addRecordBtn').data('org_id', null)
  $('.user_created_did').addClass('d-none')
  $('.user_updated_div').addClass('d-none')
  $('.user_last_login_div').addClass('d-none')
  $('.passwordCol input[name=password]').prop('disabled', false).addClass("mandatoryLocal")

  resetForm(formEle)
  $('#operator-console-opts-div').addClass('d-none')
  $('#addRecordModal').modal('show')
}

function clearSearchAction() {
  $('.searchContainer input').val('');
  $('.searchContainer select').val('');
  $('.searchContainer .search_date .datePicker i').removeClass('fa-calendar-times').addClass('fa-calendar-alt');
  $('#table_content').DataTable().search('').columns().search('').draw();
}

function searchAction() {
  var table = $('#table_content').DataTable();
  table.columns(0).search($('.table_search_name').val())
  table.columns(1).search($('.table_search_price').val())
  table.columns(2).search($('.table_search_max_events').val())
  table.columns(3).search($('.table_search_validity_months').val())
  table.columns(4).search($('.table_search_max_storage_gb').val())
  table.columns(5).search($('.table_search_max_photos').val())
  table.columns(6).search($('.table_search_max_users').val())
  if(!isInvalidString($('.table_search_startdate').val())){
    var from_date = convertDateFormater($('.table_search_startdate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(7).search(from_date)
  }
  if(!isInvalidString($('.table_search_enddate').val())){
    var to_date = convertDateFormater($('.table_search_enddate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(8).search(to_date)
  }

  table.columns(9).search($('.table_search_payment_type').val())
  table.columns(10).search($('.table_search_package_status').val())
  table.draw();
}

function addRecordAction() {
  var formEle = '#recordForm'
  if ($('.addRecordBtn').text() == 'Edit') {
    removeViewMode(formEle)
    $('.addRecordBtn').text('Update')
    $('.recordModalHeading').text('Edit User')
    $('.editRecordBtn').addClass('d-none')
  } else if (validateForm(formEle)) {

    var recordForm = document.getElementById("recordForm");
    var formData = new FormData(recordForm);

    var type = 'POST'
    var id = $('.addRecordBtn').data('id')

    var features = [];

    $('#features option:selected').each(function () {
        features.push(parseInt($(this).val(), 10));
    });
    
    formData.set('features', JSON.stringify(features));

    if (!isInvalidString(id)) {
      formData.append('pckg_id', id);
      type = 'PUT'
    } 

    $.ajax({
      url: baseUrl + 'packages/add-package/',
      data: formData,
      cache: false,
      processData: false,
      contentType: false,
      type: type,
      success: function (result) {
        if (apiResStatus(result.status)) {
          $('#table_content').DataTable().draw()
          $('#addRecordModal').modal('hide')
        }
        show_StatusModal(result.message, result.status)
      },
      error: errorCallBack
    });
  }
}

function updateStatusAction(id, status) {
  var payload = {
    pckg_id: id,
    status: status
  }
  $.ajax({
    url: baseUrl + 'packages/change-package-status/',
    type: "PATCH",
    contentType: "application/json",
    dataType: 'json',
    data: JSON.stringify(payload),
    success: function (result) {
      if (apiResStatus(result.status)) {
        $('#table_content').DataTable().draw()
      }
      show_StatusModal(result.message, result.status)
    },
    error: errorCallBack
  });

}

function recordDeleteAction(ele) {

  var id = $(ele).closest('tr').data('id')

  show_conformationModal({ message: "Are you sure to delete this Package?" }, function (conformation) {
    if (!conformation) return;
    var payload = {
      pckg_id: id,
      status :'DL'
    }
    $.ajax({
      url: baseUrl + 'packages/change-package-status/',
      type: "DELETE",
      contentType: "application/json",
      dataType: 'json',
      data: JSON.stringify(payload),
      success: function (result) {
        if (apiResStatus(result.status)) {
          $('#table_content').DataTable().draw()
        }
        show_StatusModal(result.message, result.status)
      },
      error: errorCallBack
    });
  })

}


$('#pckg_description').on('input', function () {
    var maxLength = 500;
    var currentLength = $(this).val().length;

    $('#descCounter').text(currentLength);

    if (currentLength >= maxLength) {
        $('#descCounter').addClass('text-danger');
    } else {
        $('#descCounter').removeClass('text-danger');
    }
});