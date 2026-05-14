
$(function () {
    formSubmit = true;
})

const forgotBtn = document.getElementById('forgotBtn');
const backToLogin = document.getElementById('backToLogin');
const forgotTrigger = document.getElementById('forgot-trigger');
const container = document.getElementById('container');

// Show forgot password form
forgotBtn.addEventListener('click', () => {
    container.classList.add('right-panel-active');
});

// Forgot link inside login form
forgotTrigger.addEventListener('click', (e) => {
    e.preventDefault();
    container.classList.add('right-panel-active');
});

// Return to login form
backToLogin.addEventListener('click', () => {
    container.classList.remove('right-panel-active');
});

$('#usrName, #usrPwd').keypress(function (event) {

    var keycode = (event.keyCode ? event.keyCode : event.which);
    if (keycode == '13') {
      loginBtnAction()
    }
    
});
  
function loginBtnAction(e) {

 $('#loginForm').addClass('was-validated');

 $('#loginForm').off('submit').submit(function (e) {
      e.preventDefault();
      var formEle = '#loginForm'

      if (validateForm(formEle)) {
        var loginForm = document.getElementById("loginForm");
        var formData = new FormData(loginForm);

        formData.set('password', rsa_encrypt.encrypt(formData.get('password')));
        
        $.ajax({
          url: baseUrlClient + 'backendadmin/login/',
          data: formData,
          cache: false,
          processData: false,
          contentType: false,
          type: 'POST',
          success: function (result) {
            if (apiResStatus(result.status)) {
              console.log(result);
              // addAdminDetailsSession(result.user)
              // window.location.href = "dashboard";
              window.location.href = result.redirect_url;
            } else {
              show_StatusModal(result.message, result.status)
            }
          },
          error: errorCallBack
        });
      }
 })
}
  
function resetBtnAction(e) {
  $('#resetForm').addClass('was-validated');
  $('#resetForm').off('submit').submit(function (e) {
    e.preventDefault();
  })
  
}
  
function openForgotPwdSection() {
  $('#option3').trigger('click')
}
function openLoginSection() {
  $('#option1').trigger('click')
}
  