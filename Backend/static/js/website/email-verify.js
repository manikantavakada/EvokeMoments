var verifyState = {
    email: null,
    signupId: null,
    currentStage: 'email',
    otpTimer: null,
    otpExpiryTime: null,
    resendCooldownTimer: null,
    resendCooldownExpiryTime: null
};

$(function () {
    setupEventListeners();
    initializeFlowState();
});

// ================= INITIALIZE FLOW STATE ================= 
function initializeFlowState() {
    
}

// ================= SETUP EVENT LISTENERS ================= 
function setupEventListeners() {
    $('#emailForm').on('submit', function (e) {
        e.preventDefault();
        sendOtpToEmail();
    });

    $('#otpForm').on('submit', function (e) {
        e.preventDefault();
        verifyOtp();
    });

    $('#email').on('blur change input', function () {
        validateEmail($(this));
    });

    $('#otp').on('input', function () {
        $(this).val($(this).val().replace(/[^0-9]/g, ''));
        validateOtp($(this));
    });
}

// ================= VALIDATE EMAIL ================= 
function validateEmail(field) {
    var email = field.val().trim();
    var emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    var feedback = field.closest('.form-group-ev').find('.field-feedback-ev');

    if (email === '') {
        field.removeClass('is-valid is-invalid');
        feedback.removeClass('success error').text('');
        return false;
    }

    if (!emailRegex.test(email)) {
        field.addClass('is-invalid').removeClass('is-valid');
        feedback.addClass('error').removeClass('success').text('Invalid email');
        return false;
    }

    field.addClass('is-valid').removeClass('is-invalid');
    feedback.addClass('success').removeClass('error').text('✓');
    return true;
}

// ================= VALIDATE OTP ================= 
function validateOtp(field) {
    var otp = field.val().trim();
    var feedback = field.closest('.form-group-ev').find('.field-feedback-ev');

    if (otp === '') {
        field.removeClass('is-valid is-invalid');
        feedback.removeClass('success error').text('');
        return false;
    }

    if (!/^\d{6}$/.test(otp)) {
        field.addClass('is-invalid').removeClass('is-valid');
        feedback.addClass('error').removeClass('success').text('6 digits required');
        return false;
    }

    field.addClass('is-valid').removeClass('is-invalid');
    feedback.addClass('success').removeClass('error').text('✓');
    return true;
}

// ================= SEND OTP TO EMAIL ================= 
function sendOtpToEmail() {
    var email = $('#email').val().trim();

    if (!validateEmail($('#email'))) {
        return;
    }

    var btn = $('#emailForm button[type="submit"]');
    btn.prop('disabled', true);
    btn.find('.btn-text-ev').text('Sending OTP...');

    var formData = new FormData();
    formData.append('email', email);

    $.ajax({
        url: baseUrl + 'frontendpackages/send-otp/',
        type: 'POST',
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                var data = result.data;
                verifyState.email = email;
                verifyState.signupId = data.signup_id;

                

                // Store signup_id in sessionStorage
                sessionStorage.setItem('signup_id', data.signup_id);
                sessionStorage.setItem('signup_email', email);

                // Show OTP screen
                showOtpStage();
            } else {
                show_StatusModal(result.message || 'Failed to send OTP', result.status);
                btn.prop('disabled', false);
                btn.find('.btn-text-ev').text('Continue');
            }
        },
        error: function (xhr, status, error) {
            show_StatusModal('Error sending OTP. Please try again.', 'error');
            btn.prop('disabled', false);
            btn.find('.btn-text-ev').text('Continue');
        }
    });
}

// ================= SHOW OTP STAGE ================= 
function showOtpStage() {
    verifyState.currentStage = 'otp';

    $('#stage-email').fadeOut(function () {
        $(this).hide();
    });

    $('#displayEmail').text(verifyState.email);
    $('#otpTimer').text('Expires in 10:00');
    
    $('#stage-otp').fadeIn(function () {
        $(this).show();
    });

    startOtpTimer();
    updateProgress(1);

    
}

// ================= VERIFY OTP ================= 
function verifyOtp() {
    var otp = $('#otp').val().trim();

    if (!validateOtp($('#otp'))) {
        return;
    }

    var btn = $('#otpForm button[type="submit"]');
    btn.prop('disabled', true);
    btn.find('.btn-text-ev').text('Verifying...');

    var formData = new FormData();
    formData.append('email', verifyState.email);
    formData.append('otp', parseInt(otp));

    $.ajax({
        url: baseUrl + 'frontendpackages/verify-otp/',
        type: 'POST',
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                var data = result.data;

                // Store tokens and data in sessionStorage
                if (data.access && data.refresh) {
                    setAuthTokens(data.access, data.refresh);
                }

                sessionStorage.setItem('signup_id', data.signup_id);
                sessionStorage.setItem('signup_email', verifyState.email);

                

                if (verifyState.otpTimer) {
                    clearInterval(verifyState.otpTimer);
                }

                // Redirect to Package Selection screen
                setTimeout(function () {
                    window.location.href = '/mainadmin/package-selection/';
                }, 1000);
            }
        },
        error: function (xhr, status, error) {
            try {
                var result = JSON.parse(xhr.responseText);
                
                // Handle API errors with error status in response
                if (result.status === 'error' && result.message) {
                    show_StatusModal(result.message, 'error');
                    btn.prop('disabled', false);
                    btn.find('.btn-text-ev').text('Verify OTP');
                    $('#otp').val('').removeClass('is-valid is-invalid');
                    $('#otp').closest('.form-group-ev').find('.field-feedback-ev').text('');
                    return;
                }
            } catch (e) {
                // If JSON parse fails, continue to generic error
            }

            // Generic error
            show_StatusModal('An error occurred. Please try again.', 'error');
            btn.prop('disabled', false);
            btn.find('.btn-text-ev').text('Verify OTP');
        }
    });
}

// ================= START OTP TIMER ================= 
function startOtpTimer() {
    var expiryTime = Date.now() + (10 * 60 * 1000);
    verifyState.otpExpiryTime = expiryTime;

    if (verifyState.otpTimer) {
        clearInterval(verifyState.otpTimer);
    }

    verifyState.otpTimer = setInterval(function () {
        var remaining = Math.max(0, expiryTime - Date.now());
        var minutes = Math.floor(remaining / 60000);
        var seconds = Math.floor((remaining % 60000) / 1000);

        var timerText = minutes + ':' + (seconds < 10 ? '0' : '') + seconds;
        $('#otpTimer').text('Expires in ' + timerText);

        if (remaining <= 0) {
            clearInterval(verifyState.otpTimer);
            $('#otpTimer').text('⚠️ OTP Expired').addClass('expired');
            $('#otpForm button[type="submit"]').prop('disabled', true);
            show_StatusModal('OTP expired. Please request a new one.', 'error');
        }
    }, 1000);

    
}

// ================= RESEND OTP ================= 
function resendOtp() {
    var btn = $('#otpForm .link-resend-ev').first();
    
    if (btn.prop('disabled')) {
        return;
    }

    btn.prop('disabled', true);

    var formData = new FormData();
    formData.append('email', verifyState.email);

    $.ajax({
        url: baseUrl + 'frontendpackages/send-otp/',
        type: 'POST',
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                
                show_StatusModal('New OTP sent to your email', 'success');

                startOtpTimer();
                $('#otp').val('').removeClass('is-valid is-invalid');
                $('#otp').closest('.form-group-ev').find('.field-feedback-ev').text('');

                startResendCooldown();
            } else {
                show_StatusModal(result.message, 'error');
                btn.prop('disabled', false);
            }
        },
        error: function (xhr, status, error) {
            errorCallBack(xhr, status, error);
            btn.prop('disabled', false);
        }
    });
}

// ================= START RESEND COOLDOWN ================= 
function startResendCooldown() {
    var btn = $('#otpForm .link-resend-ev').first();
    var cooldownElement = '#resendCooldown';
    
    var cooldownTime = 60;
    var endTime = Date.now() + (cooldownTime * 1000);

    if (verifyState.resendCooldownTimer) {
        clearInterval(verifyState.resendCooldownTimer);
    }

    verifyState.resendCooldownTimer = setInterval(function () {
        var remaining = Math.ceil((endTime - Date.now()) / 1000);

        if (remaining > 0) {
            $(cooldownElement).text(' (' + remaining + 's)').show();
        } else {
            clearInterval(verifyState.resendCooldownTimer);
            $(cooldownElement).text('').hide();
            btn.prop('disabled', false);
            
        }
    }, 1000);

    
}

// ================= UPDATE PROGRESS ================= 
function updateProgress(stepNumber) {
    $('.progress-step-ev').removeClass('active completed');
    
    for (var i = 0; i < stepNumber; i++) {
        $('.progress-step-ev').eq(i).addClass(i < stepNumber - 1 ? 'completed' : 'active');
    }
    if (stepNumber > 0) {
        $('.progress-step-ev').eq(stepNumber - 1).addClass('active');
    }

    var percentage = (stepNumber / 4) * 100;
    $('.progress-bar-fill-ev').css('width', percentage + '%');
}

// ================= UTILITY FALLBACKS ================= 
if (typeof apiResStatus === 'undefined') {
    function apiResStatus(status) {
        return status === 'success' || status === 'SC';
    }
}

if (typeof show_StatusModal === 'undefined') {
    function show_StatusModal(message, status) {
        var alertType = apiResStatus(status) ? 'success' : 'danger';
        var alertClass = 'alert-' + alertType;
        var alertHtml = `
            <div class="alert ${alertClass} alert-dismissible fade show" role="alert" style="position: fixed; top: 80px; right: 20px; z-index: 9999; min-width: 300px;">
                ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        $('body').append(alertHtml);

        setTimeout(function () {
            $('.alert').fadeOut(function () {
                $(this).remove();
            });
        }, 4000);
    }
}

if (typeof errorCallBack === 'undefined') {
    function errorCallBack(xhr, status, error) {
        
        show_StatusModal('An error occurred. Please try again.', 'error');
    }
}