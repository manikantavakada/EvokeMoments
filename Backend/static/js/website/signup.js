var signupData = null;
var selectedPackageData = null;
var signupId = null;
var userType = 'new'; // 'new' or 'old'
var hasExistingSignupDetails = false;

$(function () {
    initializeFlowState();
    loadPackageInfo();
    checkAndLoadSignupDetails();
});

// ================= INITIALIZE FLOW STATE ================= 
function initializeFlowState() {
    var signup_id = sessionStorage.getItem('signup_id');
    var signup_email = sessionStorage.getItem('signup_email');
    var selectedPackage = sessionStorage.getItem('selectedPackageData');
    
    if (!signup_id || !signup_email || !selectedPackage) {
        
        show_StatusModal('Session expired. Please verify email again.', 'error');
        setTimeout(function () {
            window.location.href = '/mainadmin/email-verify/';
        }, 1500);
        return;
    }
    
    signupId = signup_id;
    selectedPackageData = JSON.parse(selectedPackage);
    
    // Fill email from sessionStorage
    $('#email').val(signup_email);
    
    
}

// ================= LOAD PACKAGE INFO ================= 
function loadPackageInfo() {
    if (!selectedPackageData || !selectedPackageData.packageData) {
        return;
    }

    var pckg = selectedPackageData.packageData;
    var limits = pckg.limits && pckg.limits.length > 0 ? pckg.limits[0] : {};

    $('#packageName').text(pckg.pckg_name);
    $('#packagePrice').html(`${pckg.pckg_currency} ${parseInt(pckg.pckg_price).toLocaleString('en-IN')} <span style="font-size: 0.75em;">/month</span>`);
    $('#infoEvents').text(`${limits.pcgl_max_events || '-'} Events`);
    $('#infoStorage').text(`${parseInt(limits.pcgl_max_storage_gb || 0)} GB Storage`);
    $('#infoPhotos').text(`${parseInt(limits.pcgl_max_photos || 0).toLocaleString('en-IN')} Photos`);

    
}

// ================= CHECK AND LOAD SIGNUP DETAILS ================= 
function checkAndLoadSignupDetails() {
    var loadingState = $('#loadingStateForm');
    var form = $('#signupForm');

    $.ajax({
        url: baseUrl + 'frontendpackages/get-tenant-signup/?id=' + signupId,
        type: 'GET',
        headers: getAuthHeader(),
        dataType: 'json',
        success: function (result) {
            

            if (apiResStatus(result.status)) {
                signupData = result.data;

                // Check if user has tenant (old user)
                if (signupData.tenant) {
                    userType = 'old';
                    
                    displaySignupDetails(true); // true = readonly
                    updateFormSubtitle('old');
                } else {
                    // Check if signup details already exist (new user with existing details)
                    if (signupData.phone || signupData.company_name || signupData.subdomain) {
                        hasExistingSignupDetails = true;
                        
                        displaySignupDetails(false); // false = editable
                        updateFormSubtitle('new-existing');
                    } else {
                        userType = 'new';
                        
                        displaySignupDetails(false); // false = editable
                        updateFormSubtitle('new');
                    }
                }
            } else {
                // No signup found, treat as new user
                userType = 'new';
                displaySignupDetails(false);
                updateFormSubtitle('new');
            }

            // Hide loading, show form
            loadingState.fadeOut(function () {
                $(this).css('display', 'none');
                form.fadeIn();
            });

            setupEventListeners();
        },
        error: function (xhr) {
            

            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }

            // Treat as new user on error
            userType = 'new';
            displaySignupDetails(false);
            updateFormSubtitle('new');

            loadingState.fadeOut(function () {
                $(this).css('display', 'none');
                form.fadeIn();
            });

            setupEventListeners();
        }
    });
}

// ================= UPDATE FORM SUBTITLE ================= 
function updateFormSubtitle(type) {
    var subtitle = $('#formSubtitle');
    if (type === 'old') {
        subtitle.text('Your account information is displayed below (read-only)');
    } else if (type === 'new-existing') {
        subtitle.text('Update your information or continue with existing details');
    } else {
        subtitle.text('Fill in your details to get started');
    }
}

// ================= DISPLAY SIGNUP DETAILS ================= 
function displaySignupDetails(readonly) {
    if (!signupData) return;

    $('#phone').val(signupData.phone || '');
    $('#companyName').val(signupData.company_name || '');
    $('#subdomain').val(signupData.subdomain || '');

    if (readonly) {
        // Make all fields readonly for old users
        $('#phone').prop('readonly', true).addClass('readonly-field');
        $('#companyName').prop('readonly', true).addClass('readonly-field');
        $('#subdomain').prop('readonly', true).addClass('readonly-field');

        // Change button text
        $('button[type="submit"]').html(`
            <span class="btn-text-su">Continue to Payment</span>
            <i class="bi bi-arrow-right ms-2"></i>
        `);
    }

    
}

// ================= SETUP EVENT LISTENERS ================= 
function setupEventListeners() {
    $('#signupForm').on('submit', function (e) {
        e.preventDefault();
        submitSignupForm();
    });

    // Validation on blur
    $('#phone, #companyName, #subdomain').on('blur', function () {
        validateField($(this));
    });

    // Real-time validation for subdomain
    $('#subdomain').on('input', function () {
        $(this).val($(this).val().toLowerCase());
    });
}

// ================= VALIDATE FIELD ================= 
function validateField(field) {
    var value = field.val().trim();
    var feedback = field.closest('.form-group-su').find('.field-feedback-su');
    var isValid = true;
    var errorMsg = '';

    if (value === '') {
        field.removeClass('is-valid is-invalid');
        feedback.removeClass('success error').text('');
        return;
    }

    var fieldId = field.attr('id');

    if (fieldId === 'phone') {
        var phoneRegex = /^[0-9+\-\s()]{10,}$/;
        isValid = phoneRegex.test(value);
        errorMsg = 'Invalid phone number';
    } else if (fieldId === 'companyName') {
        isValid = value.length >= 2;
        errorMsg = 'Company name must be at least 2 characters';
    } else if (fieldId === 'subdomain') {
        var subdomainRegex = /^[a-z0-9]([a-z0-9-\.]{0,61}[a-z0-9])?$/i;
        isValid = subdomainRegex.test(value);
        errorMsg = 'Invalid subdomain format';
    }

    if (isValid) {
        field.addClass('is-valid').removeClass('is-invalid');
        feedback.addClass('success').removeClass('error').text('✓');
    } else {
        field.addClass('is-invalid').removeClass('is-valid');
        feedback.addClass('error').removeClass('success').text(errorMsg);
    }
}

// ================= SUBMIT SIGNUP FORM ================= 
function submitSignupForm() {
    // For old users, just redirect to payment (no API call needed)
    if (userType === 'old') {
        
        setTimeout(function () {
            window.location.href = '/mainadmin/payment-gateway/';
        }, 500);
        return;
    }

    // For new users, validate and save
    var phone = $('#phone').val().trim();
    var companyName = $('#companyName').val().trim();
    var subdomain = $('#subdomain').val().trim();

    if (!phone || !companyName || !subdomain) {
        show_StatusModal('Please fill in all required fields', 'error');
        return;
    }

    // Validate fields
    if (!validateFieldValue(phone, 'phone') || !validateFieldValue(companyName, 'company') || !validateFieldValue(subdomain, 'subdomain')) {
        show_StatusModal('Please correct the errors in the form', 'error');
        return;
    }

    var btn = $('button[type="submit"]');
    btn.prop('disabled', true);
    btn.find('.btn-text-su').html('<span class="spinner-border spinner-border-sm me-2"></span>Processing...');

    var formData = new FormData();
    formData.append('email', $('#email').val());
    formData.append('phone', phone);
    formData.append('company_name', companyName);
    formData.append('subdomain', subdomain);

    var url, method;

    // Determine which API call to use
    if (hasExistingSignupDetails) {
        // New user with existing details - use PUT
        url = baseUrl + 'frontendpackages/update-tenant-signup/';
        method = 'PUT';
        formData.append('id', signupId);
        
    } else {
        // New user - use POST
        url = baseUrl + 'frontendpackages/tenant-signup/';
        method = 'POST';
        formData.append('package_id', selectedPackageData.packageId);
        
    }

    $.ajax({
        url: url,
        type: method,
        headers: getAuthHeader(),
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                var data = result.data;
                
                // Update signupId in sessionStorage (in case it changed)
                sessionStorage.setItem('signup_id', data.id || signupId);

                
                show_StatusModal('Profile saved successfully!', 'success');

                // Redirect to payment gateway
                setTimeout(function () {
                    window.location.href = '/mainadmin/payment-gateway/';
                }, 1500);
            } else {
                show_StatusModal(result.message || 'Error saving signup details', result.status);
                btn.prop('disabled', false);
                btn.find('.btn-text-su').text('Continue to Payment');
            }
        },
        error: function (xhr, status, error) {
            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }

            
            show_StatusModal('Error saving your information. Please try again.', 'error');
            btn.prop('disabled', false);
            btn.find('.btn-text-su').text('Continue to Payment');
        }
    });
}

// ================= VALIDATE FIELD VALUE ================= 
function validateFieldValue(value, type) {
    if (!value) return false;

    if (type === 'phone') {
        return /^[0-9+\-\s()]{10,}$/.test(value);
    } else if (type === 'company') {
        return value.length >= 2;
    } else if (type === 'subdomain') {
        return /^[a-z0-9]([a-z0-9-\.]{0,61}[a-z0-9])?$/i.test(value);
    }

    return true;
}

// ================= GO BACK TO PACKAGE SELECTION ================= 
function goBackToPackageSelection() {
    
    window.location.href = '/mainadmin/package-selection/';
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
            <div class="alert ${alertClass} alert-dismissible fade show" role="alert" 
                 style="position: fixed; top: 80px; right: 20px; z-index: 9999; min-width: 300px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
                <strong>${alertType === 'success' ? '✓ Success' : '✗ Error'}:</strong> ${message}
                <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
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

if (typeof getAuthHeader === 'undefined') {
    function getAuthHeader() {
        var token = sessionStorage.getItem('access_token');
        if (token) {
            return { 'Authorization': `Bearer ${token}` };
        }
        return {};
    }
}

if (typeof handleTokenExpiry === 'undefined') {
    function handleTokenExpiry() {
        
        sessionStorage.clear();
        show_StatusModal('Session expired. Please verify email again.', 'error');
        setTimeout(function () {
            window.location.href = '/mainadmin/email-verify/';
        }, 1500);
    }
}
