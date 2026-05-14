var currAdminDetails = null;
var currAdminConsoleType ='MAIN_ADMIN';
var currentCityId = null
var currentCityName = localStorage.getItem('currentCityName') ? localStorage.getItem('currentCityName') : 'select city';

$(function () {

  formSubmit = true;
  currAdminDetails = JSON.parse(localStorage.getItem("admin"))
  
})

function openSubMenu(el) {
  if ($(el).parent().hasClass('menu-opt-li-open')) {
    $(el).parent().removeClass('menu-opt-li-open');
  } else {
    $('.menu-opt-li').removeClass('menu-opt-li-open');
    $(el).parent().addClass('menu-opt-li-open');
  }
  $('.submenu-opt-li').removeClass('submenu-opt-li-open');
}

function openInnerMenu(el) {
  // alert('inner')
  if ($(el).parent().hasClass('submenu-opt-li-open')) {
    $(el).parent().removeClass('submenu-opt-li-open');
  } else {
    $('.submenu-opt-li').removeClass('submenu-opt-li-open');
    $(el).parent().addClass('submenu-opt-li-open');
  }
}

function showToggleSearchBtn() {
}

function toggleSearchContainer() {
  $('.pageHeaderContainer').toggleClass('d-none')
  $('.searchContainer').toggleClass('d-none')
}

function myProfileBtnAction() {
  loadAdminProfile()
  $('#myProfileModal').modal("show")
}

function loadAdminProfile() {
  var host = window.location.hostname;
  var parts = host.split('.');
  var url = "";

  // client admin → has subdomain
  if (parts.length > 2) {
    url = baseUrlClient + "clientadmin/get-profile-details/";
  } 
  // main admin → root domain
  else {
    url = baseUrl + "backendadmin/get-profile-details/";
  }
  $.ajax({
    url: url,
    type: "GET",
    success: function (user) {
      setMyProfileData(user);
      console.log("user profile details: ", user);
    },
    error: errorCallBack
  });
}

function setMyProfileData(currAdminDetails) {
  var ele = '#myProfileModal '
  $(ele+'.firstName').text(getValidData_toDisplay(currAdminDetails.user_firstname))
  $(ele+'.lastName').text(getValidData_toDisplay(currAdminDetails.user_lastname))
  $(ele+'.email').text(getValidData_toDisplay(currAdminDetails.email))
  $(ele+'.mobileno').text(getValidData_toDisplay(currAdminDetails.user_mobile))
  $(ele+'.desg').text(getValidData_toDisplay(currAdminDetails.user_desc))
  $(ele+'.role').text(getValidData_toDisplay(currAdminDetails.user_type))
  $(ele+'.lastlogin').text(currAdminDetails.last_login ? convertDateFormater(currAdminDetails.last_login, dateformat_type.ServerDateTime, dateformat_type.DisplayDate): '-')
}

function changePwdBtnAction() {
  resetForm('#changePwdForm')
  $('#adminChangePwdModal').modal("show")
}

function adminChangePwdAction() {

  var formEle = '#changePwdForm'
  if (validateForm(formEle)) {

    var changePwdForm = document.getElementById("changePwdForm");
    var formData = new FormData(changePwdForm);

    formData.set('oldPwd', rsa_encrypt.encrypt(formData.get('oldPwd')));
    formData.set('newPwd', rsa_encrypt.encrypt(formData.get('newPwd')));
    formData.set('confirmPwd', rsa_encrypt.encrypt(formData.get('confirmPwd')));

    $.ajax({
      url: baseUrl + 'backendadmin/changePassword/',
      data: formData,
      cache: false,
      processData: false,
      contentType: false,
      type: 'PATCH',
      success: function (result) {
        if (apiResStatus(result.status)) {
          $('#adminChangePwdModal').modal("hide")
          // addMainUserSession(result.user)
        }
        show_StatusModal(result.message, result.status)
      },
      error: errorCallBack
    });
  }
}

/**
 * Reliable way to get CSRF token (from cookie or meta tag)
 */
function getCSRFToken() {
    // First try meta tag
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta) return meta.getAttribute('content');

    // Fallback: read from cookie (Django always sets csrftoken cookie)
    const name = 'csrftoken';
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        cookie = cookie.trim();
        if (cookie.startsWith(name + '=')) {
            return cookie.substring(name.length + 1);
        }
    }
    return null;
}

/**
 * LOGOUT FUNCTION WITH FCM TOKEN UNREGISTRATION
 */
async function logoutBtnAction() {
    show_conformationModal(
        { message: "Are you sure you want to logout?" },
        async function (confirmation) {
            if (!confirmation) return;

            // Step 1: Attempt to unregister FCM token (non-blocking)
            // await unregisterFCMToken();

            // Step 2: Proceed with logout regardless of FCM result
            proceedWithLogout();
        }
    );
}

/**
 * Unregister FCM token from backend and Firebase
 * This is non-blocking - logout will proceed even if this fails
 */
async function unregisterFCMToken() {
    try {
        console.log('[Logout] Unregistering FCM token...');
        console.log(navigator)
        if (!("serviceWorker" in navigator)) {
            console.log('[Logout] No Service Worker support');
            return;
        }

        // Get the service worker registration
        const registration = await navigator.serviceWorker.ready;
        console.log('[Logout] Service Worker ready');

        // Get Firebase Messaging instance
        const messagingInstance = await getMessagingInstance();
        if (!messagingInstance) {
            console.warn('[Logout] Could not get messaging instance');
            return;
        }

        // Get current token
        let token = null;
        try {
            token = await messagingInstance.getToken({
                vapidKey: VAPID_KEY,
                serviceWorkerRegistration: registration
            });
        } catch (err) {
            console.warn('[Logout] Could not get token:', err.message);
            return;
        }

        if (!token) {
            console.log('[Logout] No token to unregister');
            return;
        }

        console.log('[Logout] Token found, unregistering with backend...');

        // Unregister token with backend
        const response = await fetch(baseUrl + 'firebase/unregister-token/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCSRFToken()
            },
            body: JSON.stringify({ token })
        });

        if (response.ok) {
            console.log('[Logout] ✓ Token unregistered from backend');
        } else {
            console.warn('[Logout] Backend returned:', response.status);
        }

        // Delete token from Firebase locally
        try {
            await messagingInstance.deleteToken();
            console.log('[Logout] ✓ Token deleted from Firebase');
        } catch (err) {
            console.warn('[Logout] Could not delete token from Firebase:', err.message);
        }

    } catch (error) {
        console.error('[Logout] Error during token unregistration:', error);
        // Don't throw - logout should proceed regardless
    }
}

/**
 * Actually perform the logout redirect
 */
function proceedWithLogout() {
    // console.log('[Logout] Proceeding with logout redirect...');
    // window.location.href = '/logout/';

    const form = document.createElement('form');
    form.method = 'POST';
    form.action = '/logout/';

    const csrfToken = getCSRFToken();
    if (csrfToken) {
        const csrfInput = document.createElement('input');
        csrfInput.type = 'hidden';
        csrfInput.name = 'csrfmiddlewaretoken';
        csrfInput.value = csrfToken;
        form.appendChild(csrfInput);
    }

    document.body.appendChild(form);
    form.submit();
}

$(".password-toggle").click(function () {

    var input = $($(this).data("target"));

    if (input.attr("type") === "password") {
        input.attr("type", "text");
    } else {
        input.attr("type", "password");
    }

});

function previewLogo(input) {
  if (input.files && input.files[0]) {
    var file = input.files[0];

    // Validate size (2MB)
    if (file.size > 2 * 1024 * 1024) {
      show_StatusModal("Logo size must be less than 2MB", false);
      input.value = "";
      return;
    }

    var reader = new FileReader();
    reader.onload = function (e) {
      var preview = document.getElementById("logoPreview");
      preview.src = e.target.result;
      preview.style.display = "inline-block";
    };
    reader.readAsDataURL(file);
  }
}

function openLogoModal(){
  resetForm('#changeLogoForm')
  $('#adminChangeLogoModal').modal("show")
}

function adminChangeLogoAction() {
  var formEle = '#changeLogoForm';

  if (validateForm(formEle)) {

    var logoForm = document.getElementById("changeLogoForm");
    var formData = new FormData(logoForm);

    $.ajax({
      url: baseUrlClient + 'tenant/updateLogo/',
      data: formData,
      cache: false,
      processData: false,
      contentType: false,
      type: 'PATCH',
      success: function (result) {
        if (apiResStatus(result.status)) {
          $('#adminChangeLogoModal').modal("hide");
          if (result.logo_url) {
            $('.org-logo-img').attr('src', result.logo_url);
          }
        }
        show_StatusModal(result.message, result.status);
      },
      error: errorCallBack
    });
  }
}
