// ================= GLOBAL CONFIG ================= 
if (typeof baseUrl === 'undefined') {
    var baseUrl = '/api/';
}

// ================= COMMON NAVBAR SCROLL EFFECT ================= 
$(window).on('scroll', function () {
    var navbar = $('.navbar-common');
    if ($(this).scrollTop() > 50) {
        navbar.addClass('scrolled');
    } else {
        navbar.removeClass('scrolled');
    }
});

// ================= COMMON SMOOTH SCROLL ================= 
$(document).on('click', '[href^="#"]', function (e) {
    var href = $(this).attr('href');
    if (href === '#' || !$(href).length) return;
    
    e.preventDefault();
    $('html, body').animate({
        scrollTop: $(href).offset().top - 80
    }, 600);
});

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
            <div class="alert ${alertClass} alert-dismissible fade show" role="alert" style="position: fixed; top: 80px; right: 20px; z-index: 9999; min-width: 300px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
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



// ================= JWT TOKEN MANAGEMENT ================= 
function setAuthTokens(accessToken, refreshToken) {
    sessionStorage.setItem('access_token', accessToken);
    sessionStorage.setItem('refresh_token', refreshToken);
}

function getAccessToken() {
    return sessionStorage.getItem('access_token');
}

function getAuthHeader() {
    var token = getAccessToken();
    if (token) {
        return { 'Authorization': `Bearer ${token}` };
    }
    return {};
}

function clearAuthTokens() {
    sessionStorage.removeItem('access_token');
    sessionStorage.removeItem('refresh_token');
}

function handleTokenExpiry() {
    clearAuthTokens();
    show_StatusModal('Session expired. Please verify email again.', 'error');
    setTimeout(function () {
        window.location.href = '/mainadmin/email-verify/';
    }, 1500);
}
