
var usersData = null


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
      "url": baseUrlClient + "users/users-table-data/",
      "type": "POST",
      "dataFilter": function (reps) {
        usersData = JSON.parse(reps);
        return reps;
      }
    },
    createdRow: function (row, data, dataIndex) {
      $(row).data('id', data.id);
      $(row).data('user_id', data.user.id);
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
        "data": "user",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return data.email;
          }
          return '-'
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
        "data": "modified_at",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },
      {
        "data": "user",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(data.last_login ? convertDateFormater(data.last_login, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime) : '-');
          }
          return '-'
        }
      },
      {
        "data": "user.is_active",
        render: function (data) {
            var btn_type = (data === true) ? 'btn-success' : 'btn-danger';
            var status = (data === true) ? 'Active' : 'Not Active';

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
                    <a class="tableActionBtn" href="javascript:void(0)" onclick="recordDeleteAction(this)"><i class="fa fa-trash-alt"></i></a>
                    <a class="tableActionBtn" href="javascript:void(0)" onclick="invokeResetPasswordBtnAction(this)"><i class="fa fa-key"></i></a>`;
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

  var arr = $.grep(usersData.data, function (obj) {
    return obj.id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#addRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView) {

  $('.recordModalHeading').text(forView ? 'User' : 'Edit User')
  $('.addRecordBtn').text(forView ? 'Edit' : 'Update')
  forView ? $('.editRecordBtn').removeClass('d-none') : $('.editRecordBtn').addClass('d-none')
  $('.addRecordBtn').data('id', data.id)
  $('.addRecordBtn').data('user_id', data.user.id)

  var formEle = '#recordForm'
  $('.user_created_did').removeClass('d-none')
  $('.user_updated_div').removeClass('d-none')
  $('.user_last_login_div').removeClass('d-none')


  resetForm(formEle)
  $('.preferenceCheckBox').prop("checked", false)

  $.each(data.options, function (index, id) {
    $('.preferenceCheckBox[data-id="' + id + '"]').prop("checked", true)
  })

  $(formEle + ' input[name=username]').val(data.user.email)
  $(formEle + ' input[name=user_created]').val(convertDateFormater(data.created_at, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime))
  $(formEle + ' input[name=user_updated]').val(convertDateFormater(data.modified_at, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime))
  $(formEle + ' input[name=user_last_login]').val(data.user.last_login ? convertDateFormater(data.user.last_login, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime) : '-')
  $('.passwordCol input[name=password]').prop('disabled', true).prop('required', false).val("********").removeClass("mandatoryLocal")
  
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
  
  // $(formEle + ' select[name=organization]').prop('disabled', false)
  // $(formEle + ' input[name=password]').prop('required', true)

  $('.passwordCol input[name=password]').prop('disabled', false).addClass("mandatoryLocal")

  resetForm(formEle)
  $('#operator-console-opts-div').addClass('d-none')
  $('#addRecordModal').modal('show')
}

function invokeResetPasswordBtnAction(ele) {
  var id = $(ele).closest('tr').data('id')

  var arr = $.grep(usersData.data, function (obj) {
    return obj.id == id;
  });

  if (arr[0].ausr_status == 'DL') {
    show_StatusModal('Cannot Perform Change Password Action On Deleted User', "error")
    return
  }
  $('.resetPwdBtn').data('id', $(ele).closest('tr').data('id'))
  $('.resetPwdBtn').data('user_id', $(ele).closest('tr').data('user_id'))
  resetForm('#resetPwdForm')
  $('#resetPwdModal').modal('show')

}

function resetPasswordAction() {

  var formEle = '#resetPwdForm'

  if (validateForm(formEle)) {

    var recordForm = document.getElementById("resetPwdForm");
    var formData = new FormData(recordForm);

    formData.set('password', rsa_encrypt.encrypt(formData.get('password')));

    formData.append('id', $('.resetPwdBtn').data('user_id'));


    $.ajax({
      url: baseUrlClient + 'users/reset_password/',
      data: formData,
      cache: false,
      processData: false,
      contentType: false,
      type: 'PATCH',
      success: function (result) {
        if (apiResStatus(result.status)) {
          $('#table_content').DataTable().draw()
          $('#resetPwdModal').modal('hide')
        }
        show_StatusModal(result.message, result.status)
      },
      error: errorCallBack
    });

  }

}

function clearSearchAction() {

  $('.searchContainer input').val('');
  $('.searchContainer select').val('');
  $('.searchContainer .search_date .datePicker i').removeClass('fa-calendar-times').addClass('fa-calendar-alt');

  $('#table_content').DataTable().search('').columns().search('').draw();
}

function fetchbuttoncolor(val) {
  if (val == 'AC') {
    return 'btn-success'
  }
  if (val == 'NA') {
    return 'btn-warning'
  }
  if (val == 'DL') {
    return 'btn-danger'
  }
}

function fetchbuttonEnum(val) {
  if (val == 'AC') {
    return 'Active'
  }
  if (val == 'NA') {
    return 'Not Active'
  }
  if (val == 'DL') {
    return 'Deleted'
  }
}

function searchAction() {
  var table = $('#table_content').DataTable();
  
  table.columns(0).search($('.table_search_username').val())

  if(!isInvalidString($('.table_search_startdate').val())){
    var from_date = convertDateFormater($('.table_search_startdate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(1).search(from_date)
  }

  if(!isInvalidString($('.table_search_enddate').val())){
    var to_date = convertDateFormater($('.table_search_enddate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(2).search(to_date)
  }

  table.draw();
}

function addRecordAction() {
  var formEle = '#recordForm'
  if ($('.addRecordBtn').text() == 'Edit') {

    removeViewMode(formEle)
    $('.addRecordBtn').text('Update')
    $('.recordModalHeading').text('Edit User')
    $('.editRecordBtn').addClass('d-none')

    $('.user_created_did').addClass('d-none')
    $('.user_updated_div').addClass('d-none')
    $('.user_last_login_div').addClass('d-none')

  } else if (validateForm(formEle)) {

    var recordForm = document.getElementById("recordForm");
    var formData = new FormData(recordForm);
    var optionsList = []

    $('.preferenceCheckBox:checked').each(function (index, obj) {
      optionsList.push($(this).data('id'))
    })

    formData.append('optionsList', JSON.stringify(optionsList));
    // formData.set('password2', rsa_encrypt.encrypt(formData.get('password')));

    var type = 'POST'
    var id = $('.addRecordBtn').data('user_id')

    if (!isInvalidString(id)) {
      formData.append('id', id);
      type = 'PUT'
    } else {
      formData.set('password', rsa_encrypt.encrypt(formData.get('password')));
    }

    $.ajax({
      url: baseUrlClient + 'users/add_tanent_user/',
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
    id: id,
    status: status
  }
  $.ajax({
    url: baseUrl + 'change_status/',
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

  var id = $(ele).closest('tr').data('user_id')

  show_conformationModal({ message: "Are you sure to delete this User?" }, function (conformation) {
    if (!conformation) return;
    var payload = {
      id: id
    }
    $.ajax({
      url: baseUrlClient + 'users/delete_tanent_user/',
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



function typeChanged(ele) {
}
