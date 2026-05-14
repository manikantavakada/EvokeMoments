$(function () {
    const urlParams = new URLSearchParams(window.location.search);
    const token = urlParams.get('token');

    if (!isInvalidString(token)) {
        $('#token').val(token);

        $.ajax({
            url: baseUrl + 'password_reset/validate_token/',
            type: "POST",
            contentType: "application/json",
            data: JSON.stringify({ token: token }),
            error: function () {
                show_StatusModal('Invalid or expired reset link.', 'error');
                $('#submitBtn').prop('disabled', true);
                window.location.href = '/password-reset/expired/';
            }
        });
    } else {
        show_StatusModal('Invalid or missing reset link. Please request a new one.', 'error');
        $('#submitBtn').prop('disabled', true);
    }

    // Real-time password validation
    $('#new_password').on('input', function() {
        validatePasswordStrength($(this).val());
    });

    // Optional: also check on confirm field input
    $('#confirm_password').on('input', function() {
        checkPasswordsMatch();
    });
    
});

function togglePassword(fieldId) {
    const field = document.getElementById(fieldId);
    const isPassword = field.type === 'password';
    field.type = isPassword ? 'text' : 'password';
}

function validatePasswordStrength(password) {
    const feedbackEl = $('#password-feedback');
    feedbackEl.removeClass('good bad').empty();

    if (!password) {
        feedbackEl.html('<span class="bad">Please enter a password</span>');
        return false;
    }

    let errors = [];
    let met = 0;

    if (password.length < 8) {
        errors.push("At least 8 characters long");
    } else met++;

    if (!/[A-Z]/.test(password)) {
        errors.push("At least 1 uppercase letter");
    } else met++;

    if (!/[a-z]/.test(password)) {
        errors.push("At least 1 lowercase letter");
    } else met++;

    if (!/[0-9]/.test(password)) {
        errors.push("At least 1 number");
    } else met++;

    if (!/[!@#$%^&*(),.?":{}|<>]/.test(password)) {  // you can adjust allowed chars
        errors.push("At least 1 special character");
    } else met++;

    let html = '<ul>';
    const rules = [
        "8+ characters long",
        "1 Uppercase (A-Z)",
        "1 Lowercase (a-z)",
        "1 Number (0-9)",
        "1 Special char (!@#$%^&*)"
    ];

    rules.forEach((rule, i) => {
        const isMet = i < 5 ? met > i : false; // rough mapping — improve if needed
        html += `<li class="${isMet ? 'met' : ''}">${rule}</li>`;
    });
    html += '</ul>';

    if (met === 5) {
        feedbackEl.addClass('good').html(html);
        return true;
    } else {
        feedbackEl.addClass('bad').html(html);
        return false;
    }
}

function checkPasswordsMatch() {
    const p1 = $('#new_password').val();
    const p2 = $('#confirm_password').val();
    
    if (p2 && p1 !== p2) {
        $('#confirm_password').addClass('is-invalid');
        // You can also show message under confirm field if you want
    } else {
        $('#confirm_password').removeClass('is-invalid');
    }
}

function changePassword() {
    const formEle = '#resetPasswordForm';

    // First check format rules
    const passwordValid = validatePasswordStrength($('#new_password').val());
    
    if (!passwordValid) {
        show_StatusModal("Password doesn't meet the requirements.", statusEnum.error);
        return;
    }

    // Then check if passwords match
    const new_password = $('#new_password').val();
    const confirm_password = $('#confirm_password').val();

    if (new_password !== confirm_password) {
        show_StatusModal("Passwords do not match.", statusEnum.error);
        $('#confirm_password').addClass('is-invalid');
        return;
    }

    // remove error style if they match now
    $('#confirm_password').removeClass('is-invalid');

    if (validateForm(formEle)) {
        var token = $('#token').val();
        var payload = {
            password: new_password,
            token: token
        };

        $.ajax({
            url: baseUrl + 'password_reset/confirm/',
            type: "POST",
            contentType: "application/json",
            dataType: 'json',
            data: JSON.stringify(payload),
            success: function (result) {
                if (djangoApiResStatus(result.status) && result.status == "OK") {
                    show_StatusModal("Password changed successfully.", 'success');
                    setTimeout(function() {
                        window.location.href = '/mainadmin/';
                    }, 3000); // ← reduced from 30s to 3s (better UX)
                } else {
                    show_StatusModal('Invalid or expired token.', statusEnum.error);
                }
            },
            error: function () {
                show_StatusModal('Invalid or expired token.', statusEnum.error);
            }
        });
    }
}