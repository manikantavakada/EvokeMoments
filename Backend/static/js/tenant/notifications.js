
var notificationsData = null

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
      "url": baseUrlClient + "notifications/admin-notitications-tabledata/",
      "type": "POST",
      "dataFilter": function (reps) {
        notificationsData = JSON.parse(reps);
        return reps;
      }
    },
    createdRow: function (row, data, dataIndex) {
      $(row).data('id', data.notif_id);
    },
    "columnDefs": [
      {
        "targets": '_all',
        "render": $.fn.dataTable.render.text()
      },
      {
        'targets': [7], 
        'orderable': false, 
      }
    ],
    "columns": [
      {
        "data": "notif_id",
        "render": $.fn.dataTable.render.text()
      },
      {
        "data": "notif_created_at",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },
      {
        "data": "notif_type",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return notificationTypeEnum[data];;
          }
          return '-'
        }
      },

      {
        "data": "notif_title",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return data;
          }
          return '-'
        }
      },

      {
        "data": "notif_message",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return data;
          }
          return '-'
        }
      },

      {
        "data": "notif_priority",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return notificationPriorityEnum[data];
          }
          return '-'
        }
      },

      {
        "data": "notif_status",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return notificationStatusEnum[data];
          }
          return '-'
        }
      },
      {
        "data": "notif_status",
        render: function (data, type, rowdata) {
          return toGetAction(rowdata);
        }
      }

    ]
  });

}

function toGetAction(row) {

  // if notification is READ → allow mark as UNREAD
  console.log(row)
  if (row.notif_status === "read") {
  return "<div>"
    + "<div class='btn-group pull-right'>"
    + "<button class='btn btn-outline-secondary btn-xs dropdown-toggle' data-toggle='dropdown'>Action <span class='caret'></span></button>"
    + "<ul style='width:177px' class='dropdown-menu'>"
    + "<li class='text-center'>"
    + "<div class='btn hover-blue' onclick='changeNotificationStatus(" + row.notif_id + ", \"pending\")'>Mark as unread</div>"
    + "</li>"
    + "</ul>"
    + "</div>"
    + "</div>";
}

  // otherwise → no action
  return "<div>"
    + "<div class='btn-group pull-right'>"
    + "<button class='btn btn-outline-secondary btn-xs' title='No Action Required' style='cursor: no-drop;'>Action</button>"
    + "</div>"
    + "</div>";
}




$('#table_content tbody').on('click', 'tr td:nth-child(n+1):nth-last-child(n+3)', function () {
  recordEditAction(this, forView = true);
});

function recordEditAction(ele, forView = false) {

  var id = $(ele).closest('tr').data('id')

  var arr = $.grep(notificationsData.data, function (obj) {
    return obj.notif_id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#previewRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView = false) {
  $(".notfid").text(data.notif_id || "-");
  $(".notif_created_at").text(
    data.notif_created_at
      ? convertDateFormater(
          data.notif_created_at,
          dateformat_type.ServerDateTime,
          dateformat_type.DisplayDateTime
        )
      : "-"
  );
  $(".notif_read_at").text(
    data.notif_read_at
      ? convertDateFormater(
          data.notif_read_at,
          dateformat_type.ServerDateTime,
          dateformat_type.DisplayDateTime
        )
      : "Unread"
  );
  $(".notif_type").text(
    data.notif_type
      ? notificationTypeEnum[data.notif_type] || data.notif_type
      : "-"
  );
  $(".notif_status").text(
    data.notif_status
      ? notificationStatusEnum[data.notif_status] || data.notif_status
      : "-"
  );

  $(".notif_priority").text(
    data.notif_priority
      ? notificationPriorityEnum[data.notif_priority] || data.notif_priority
      : "-"
  );
  $(".notif_title").text(data.notif_title || "-");
  $(".notif_message").text(data.notif_message || "-");
  $(".notif_recipient").text(data.recipient || "-");
  
  if(data.notif_status != "read"){
    changeNotificationStatus(data.notif_id, 'read');
  }
}

function changeNotificationStatus(notif_id, status) {
  var payload = {
    id: notif_id,
    status: status
  }
  $.ajax({
    url: baseUrlClient + 'notifications/change_nofication_status/',
    type: "PUT",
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

function searchAction() {
  var table = $('#table_content').DataTable();
  table.columns(0).search($('.table_search_package_name').val());
  table.columns(1).search($('.table_search_price').val());
  table.columns(2).search($('.table_search_max_events').val());
  table.columns(3).search($('.table_search_storage').val());
  table.columns(4).search($('.table_search_max_photos').val());
  table.columns(5).search($('.table_search_max_users').val());

  if (!isInvalidString($('.table_search_from_date').val())) {
    table.columns(6).search(convertDateFormater($('.table_search_from_date').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate));
  }

  if (!isInvalidString($('.table_search_to_date').val())) {
    table.columns(7).search(convertDateFormater($('.table_search_to_date').val(), dateformat_type.DisplayDate, dateformat_type.ServerDate));
  }

  if (!isInvalidString($('.table_search_payment_gateway').val())) {
    table.columns(8).search($('.table_search_payment_gateway').val());
  }

  if (!isInvalidString($('.table_search_status').val())) {
    table.columns(9).search($('.table_search_status').val());
  }

  table.draw();
}