
$(function () {
    formSubmit = true;
    
    console.log('[Page Load] Initializing Firebase...');
    initializeFirebase().catch(err => {
        console.warn('[Firebase] Non-blocking init error:', err);
    });
})

// ==================== EXISTING LOGIN CODE ====================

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

// ==================== UPDATED LOGIN WITH FCM TOKEN ====================

function loginBtnAction(e) {
    $('#loginForm').addClass('was-validated');

    $('#loginForm').off('submit').submit(function (e) {
        e.preventDefault();
        var formEle = '#loginForm'

        if (validateForm(formEle)) {
            var loginForm = document.getElementById("loginForm");
            var formData = new FormData(loginForm);

            // Encrypt password as before
            formData.set('password', rsa_encrypt.encrypt(formData.get('password')));
            
            // Submit login
            $.ajax({
                url: baseUrl + 'backendadmin/login/',
                data: formData,
                cache: false,
                processData: false,
                contentType: false,
                type: 'POST',
                success: function (result) {
                    if (apiResStatus(result.status)) {
                        addAdminUserSession(result.user);
                        sessionStorage.setItem("just_logged_in", "true");
                        // Register FCM token AFTER successful login
                        console.log('[Login] ✓ Login successful, registering FCM token...');
                        registerFCMTokenAfterLogin()  // saves token to DB
                            .then(async () => {
                                // ✅ Token is in DB NOW — safe to send notification
                                // await sendWebNotification();
                            })
                            .catch((err) => {
                                console.warn('[Login] FCM failed:', err);
                            })
                            .finally(() => {
                                // ✅ Redirect AFTER everything — no sessionStorage flag needed
                                window.location.href = result.redirect_url;
                            });
                    } else {
                        show_StatusModal(result.message, result.status)
                    }
                },
                error: errorCallBack
            });
        }
    })
}

function sendWebNotification() {
    $.ajax({
        url: baseUrl + 'backendadmin/send-login-notification/',  // new endpoint you create
        type: 'POST',
        headers: { 'X-CSRFToken': getCsrfToken() },
        xhrFields: { withCredentials: true },
        success: function(res) {
            console.log('[Welcome Push] Backend triggered:', res);
        },
        error: errorCallBack
    });
}

// ==================== FCM TOKEN REGISTRATION ====================

/**
 * Register FCM token after successful login
 * Returns a Promise that resolves when token is registered or after timeout
 */
async function registerFCMTokenAfterLogin() {
    return new Promise(async (resolve, reject) => {
        try {
            console.log('[FCM] Starting token registration...');

            // Step 1: Request notification permission
            console.log('[Notifications] Requesting permission...');
            const permission = await Notification.requestPermission();
            console.log('[Notifications] Permission result:', permission);
            if (permission !== 'granted') {
                console.log('[Notifications] User denied notification permission');
                resolve();
                return;
            }
            console.log('[Notifications] ✓ Permission granted');

            // Step 2: Register Service Worker
            console.log('[Service Worker] Registering...');
            let swRegistration = null;
            try {
                swRegistration = await navigator.serviceWorker.register(
                    '/firebase-messaging-sw.js',
                    { scope: '/' }
                );
                console.log('[Service Worker] ✓ Registered, state:', swRegistration.active?.state);
            } catch (error) {
                console.warn('[Service Worker] ✗ Registration failed:', error);
                resolve();
                return;
            }

            // Step 3: Wait for Service Worker to become ACTIVE
            console.log('[Service Worker] Waiting for activation...');
            await navigator.serviceWorker.ready;
            console.log('[Service Worker] ✓ Active and ready');

            // Step 4: Get Firebase Messaging instance
            console.log('[Firebase Messaging] Getting instance...');
            const messagingInstance = await getMessagingInstance();
            if (!messagingInstance) {
                console.warn('[Firebase Messaging] Could not get messaging instance');
                resolve();
                return;
            }

            // Step 5: Get FCM token
            console.log('[FCM Token] Requesting from Firebase...');
            let token = null;
            try {
                token = await messagingInstance.getToken({
                    vapidKey: VAPID_KEY,
                    serviceWorkerRegistration: swRegistration
                });
            } catch (error) {
                console.warn('[FCM Token] ✗ Error getting token:', error);
                resolve();
                return;
            }

            if (!token) {
                console.warn('[FCM Token] No token available');
                resolve();
                return;
            }

            console.log('[FCM Token] ✓ Obtained:', token.substring(0, 30) + '...');

            // Step 6: Register token with backend
            console.log('[Backend] Registering token with server...');
            await registerTokenWithBackend(token);

            console.log('[FCM] ✓ Token registration complete');
            resolve();

        } catch (error) {
            console.error('[FCM] Error during token registration:', error);
            resolve();
        }
    });
}

/**
 * Send FCM token to backend
 */
function registerTokenWithBackend(token) {
    return new Promise((resolve, reject) => {
        // Get CSRF token from the page
        const csrfToken = document.querySelector('[name="csrfmiddlewaretoken"]')?.value 
                         || getCsrfToken();
        
        if (!csrfToken) {
            console.warn('[Backend] CSRF token not found');
            resolve();
            return;
        }
        
        const deviceInfo = getDeviceInfo();
        
        console.log('[Backend] Making request with credentials...');
        console.log('[Backend] CSRF Token present: ' + (csrfToken ? '✓' : '✗'));
        console.log('[Backend] Current cookies:', document.cookie);
        
        $.ajax({
            url: baseUrl + 'firebase/register-token/',
            type: 'POST',
            contentType: 'application/json',
            headers: {
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest'
            },
            data: JSON.stringify({
                token: token,
                device_type: 'web',
                device_name: deviceInfo
            }),
            
            // ⭐ CRITICAL: These lines enable session cookies
            xhrFields: {
                withCredentials: true  // Send cookies with request
            },
            crossDomain: false,  // Same origin
            
            success: function (response) {
                
                if (response.status === 'success' || response.status === 'OK') {
                    console.log('[Backend] ✓ Token registered successfully');
                    resolve();
                } else {
                    console.warn('[Backend] Unexpected status:', response.status);
                    resolve();
                }
            },
            error: function (jqXHR, textStatus, errorThrown) {
                console.error('[Backend] ✗ Request failed!');
                console.error('[Backend] Status Code:', jqXHR.status);
                console.error('[Backend] Status Text:', jqXHR.statusText);
                console.error('[Backend] Response Headers:', jqXHR.getAllResponseHeaders());
                
                try {
                    const response = JSON.parse(jqXHR.responseText);
                    console.error('[Backend] Error response:', response);
                } catch(e) {
                    console.error('[Backend] Response Text:', jqXHR.responseText);
                }
                
                resolve();  // Don't block login even on error
            },
            timeout: 10000  // 10 second timeout
        });
    });
}

/**
 * Get device information for token registration
 */
function getDeviceInfo() {
    const ua = navigator.userAgent;
    let device = 'Web Device';
    
    // Detect browser
    if (ua.indexOf('Chrome') > -1 && ua.indexOf('Chromium') === -1) {
        device = 'Chrome';
    } else if (ua.indexOf('Safari') > -1 && ua.indexOf('Chrome') === -1) {
        device = 'Safari';
    } else if (ua.indexOf('Firefox') > -1) {
        device = 'Firefox';
    } else if (ua.indexOf('Edge') > -1 || ua.indexOf('Edg') > -1) {
        device = 'Edge';
    } else if (ua.indexOf('Opera') > -1 || ua.indexOf('OPR') > -1) {
        device = 'Opera';
    }
    
    // Detect OS
    if (ua.indexOf('Windows') > -1) {
        device += ' on Windows';
    } else if (ua.indexOf('Mac') > -1) {
        device += ' on MacOS';
    } else if (ua.indexOf('Linux') > -1) {
        device += ' on Linux';
    } else if (ua.indexOf('Android') > -1) {
        device = 'Android Browser';
    } else if (ua.indexOf('iPhone') > -1 || ua.indexOf('iPad') > -1) {
        device = 'Safari on iOS';
    }
    
    return device;
}

// ==================== REST OF EXISTING CODE ====================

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

function sendResetLink() {
    var formEle = '#forgotForm';
    console.log('sendResetLink called');

    if (!validateForm(formEle)) {
        return;
    }

    var payload = {
        email: $('#forgotEmail').val()
    };

    $.ajax({
        url: baseUrl + 'password_reset/',
        type: "POST",
        contentType: "application/json",
        dataType: 'json',
        data: JSON.stringify(payload),
        success: function (result) {
            if (djangoApiResStatus(result.status) && result.status == "OK") {
                show_StatusModal(
                    "Password reset link sent to your email.", 'success');
                container.classList.remove('right-panel-active');
                resetForm(formEle)
            } else {
                show_StatusModal(result.message, statusEnum.error);
            }
        },
        error: function (jqXHR) {
            let errorMsg = "A System Error occurred. Please try again.";
            
            if (jqXHR.responseJSON) {
                let res = jqXHR.responseJSON;
                if (res.email && Array.isArray(res.email)) {
                    errorMsg = res.email[0];
                } else if (res.message) {
                    errorMsg = res.message;
                }
            }
            show_StatusModal(errorMsg, statusEnum.error);
        }
    });
}

function togglePasswordVisibility(inputId, iconElement) {
    const input = document.getElementById(inputId);
    if (input.type === 'password') {
        input.type = 'text';
        iconElement.classList.remove('fa-eye');
        iconElement.classList.add('fa-eye-slash');
    } else {
        input.type = 'password';
        iconElement.classList.remove('fa-eye-slash');
        iconElement.classList.add('fa-eye');
    }
}