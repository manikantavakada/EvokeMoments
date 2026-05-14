const toggleForm = () => {
  const container = document.querySelector('.container');
  container.classList.toggle('active');
};

function eventUserRegistration() {
    var formEle = '#eventUserRegistration'
    if (validateForm(formEle)) {

      var loginForm = document.getElementById("eventUserRegistration");
      var formData = new FormData(loginForm);

      $.ajax({
          url: baseUrlClient + 'event/event-user-registration/',
          data: formData,
          cache: false,
          processData: false,
          contentType: false,
          type: 'POST',
          success: function (result) {
            if (apiResStatus(result.status)) {
              addEventUserSession(result);
              show_StatusModal(result.message, result.status)
              toggleForm();
              window.location.href = result.redirect_url;
            } else {
              show_StatusModal(result.message, result.status)
            }
          },
          error: eventUserErrorCallBack
      });

    }
}

function eventUserLogin() {
    var formEle = '#eventUserLogin'

    if (validateForm(formEle)) {

      var loginForm = document.getElementById("eventUserLogin");
      var formData = new FormData(loginForm);

      $.ajax({
          url: baseUrlClient + 'event/event-user-login/',
          data: formData,
          cache: false,
          processData: false,
          contentType: false,
          type: 'POST',
          success: function (result) {
            if (apiResStatus(result.status)) {
              addEventUserSession(result);
              show_StatusModal(result.message, result.status)
              toggleForm();
              
              window.location.href = result.redirect_url;
            } else {
              show_StatusModal(result.message, result.status)
            }
          },
          error: eventUserErrorCallBack
      });

    }
    
}
