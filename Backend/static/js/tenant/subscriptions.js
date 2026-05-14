
var subscriptionsData = null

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
      "url": baseUrlClient + "subscriptions/tenant-subscription-tabledata/",
      "type": "POST",
      "dataFilter": function (reps) {
        subscriptionsData = JSON.parse(reps);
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
        'targets': [5], 
        'orderable': false, 
      }
    ],
    "columns": [
      {
        "data": "id",
        "render": $.fn.dataTable.render.text()
      },
      {
        "data": "package",
        render: function (data) {
          if(!isInvalidString(data)){ 
              return data.pckg_name;
          }
          return '-'
        }
      },
      {
        "data": "start_date",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },
      {
        "data": "end_date",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return $.fn.dataTable.render.text().display(convertDateFormater(data, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime));
          }
          return '-'
        }
      },


      {
        "data": "payment",
        render: function (data) {
          if(!isInvalidString(data)){ 
            return data.gateway_payment_id;
          }
          return '-'
        }
      },
      {
        "data": "status",
        render: function (data) {
          if(!isInvalidString(data)){ 

            return subscriptionStatusEnum[data];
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

  var arr = $.grep(subscriptionsData.data, function (obj) {
    return obj.id == id;
  });

  if (arr.length > 0) {
    setRecordDetails(arr[0], forView)
    $('#previewRecordModal').modal('show')
  }
}

function setRecordDetails(data, forView) {
  $('.subid').text(data.id || '-');
  $('.subpac').text(data.package?.pckg_name || '-');
  $('.substartat').text(data.start_date ? convertDateFormater(data.start_date, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime) : '-');
  $('.subsendat').text(data.end_date ? convertDateFormater(data.end_date, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime) : '-');
  $('.substatus').text(data.status || '-');

  const snapshot = data.snapshot || {};
  $('.sublimtpackagename').text(snapshot.package_name || '-');
  $('.sublimtpackageparice').text(snapshot.price ? `${snapshot.currency} ${snapshot.price}` : '-');
  $('.sublimitmaxevents').text(snapshot.max_events || '-');
  $('.sublimtstorage').text(snapshot.max_storage_gb || '-');
  $('.sublimtuploadphotos').text(snapshot.max_photos || '-');
  $('.sublimtmaxeventusers').text(snapshot.max_users_per_event || '-');
  $('.sublimtadminusers').text(snapshot.max_admin_users || '-');

  const payment = data.payment || {};
  $('.payntid').text(payment.id || '-');
  $('.payntgateway').text(payment.gateway || '-');
  $('.payntordrid').text(payment.gateway_order_id || '-');
  $('.paynttrnsid').text(payment.gateway_payment_id || '-');
  $('.payntstatus').text(payment.status || '-');
  $('.payntpaiddate').text(payment.updated_at ? convertDateFormater(payment.updated_at, dateformat_type.ServerDateTime, dateformat_type.DisplayDateTime) : '-');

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