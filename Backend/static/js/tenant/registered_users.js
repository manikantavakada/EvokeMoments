var eventRegisteredUsersData = null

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
    
      console.log("id, status", id, status) 
      switch (status) {
        case true:
          updateStatusAction(id, false);
          break;
        case false:
          updateStatusAction(id, true);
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
      "url": baseUrlClient + "registeredeventusers/table-data/",
      "type": "POST",
      "dataFilter": function (reps) {
        eventRegisteredUsersData = JSON.parse(reps);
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
        data: "email",
        "render": $.fn.dataTable.render.text()
      },
      {
        data: "first_name",
        "render": $.fn.dataTable.render.text()
      },

      {
        data: "last_name",
        "render": $.fn.dataTable.render.text()
      },
      {
        data: "phone",
        "render": $.fn.dataTable.render.text()
      },
      {
        "data": "date_joined",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },

      {
        "data": "is_active",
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
      
    ]
  });

}

$('#table_content tbody').on('click', 'tr td:nth-child(n+1):nth-last-child(n+3)', function () {
  recordEditAction(this, forView = true);
});

function recordEditAction(ele, forView = false) {
  var id = $(ele).closest('tr').data('id')

  var arr = $.grep(eventRegisteredUsersData.data, function (obj) {
    return obj.id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#previewRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView) {

  $('.recordModalHeading').text('Tanent Details');
  $('.efname').text(data.first_name ? data.first_name :'-');
  $('.elname').text(data.last_name ? data.last_name :'-');

  $('.email').text(data.email ? data.email :'-');
  $('.ephone').text(data.phone ? data.phone :'-');

  $('.estatus').text(data.is_active ? RegisteredUsersStatusEnum[data.is_active] :'-');
  $('.ecdate').text(data.date_joined ? convertDateFormater(data.date_joined, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime) :'-');
 
}

function clearSearchAction() {

  $('.searchContainer input').val('');
  $('.searchContainer select').val('');
  $('.searchContainer .search_date .datePicker i').removeClass('fa-calendar-times').addClass('fa-calendar-alt');
  $('#table_content').DataTable().search('').columns().search('').draw();

}

function searchAction() {
  var table = $('#table_content').DataTable();
  table.columns(0).search($('.table_search_email').val())
  table.columns(1).search($('.table_search_fname').val())
  table.columns(2).search($('.table_search_lname').val())
  table.columns(3).search($('.table_search_phone').val())

  if(!isInvalidString($('.table_search_startdate').val())){
    var from_date = convertDateFormater($('.table_search_startdate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(4).search(from_date)
  }

  if(!isInvalidString($('.table_search_enddate').val())){
    var to_date = convertDateFormater($('.table_search_enddate').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate)
    table.columns(5).search(to_date)
  }
  table.columns(6).search($('.table_search_status').val())
  table.draw();
}


function updateStatusAction(id, status) {
  var payload = {
    id: id,
    status: status
  }

  $.ajax({
    url: baseUrlClient + 'registeredeventusers/change-registereduser-status/',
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
