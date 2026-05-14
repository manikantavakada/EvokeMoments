var packagesData = null;

$(function () {
    fill_Packages();
    setupScrollAnimations();
});

// ================= LOAD PACKAGES ================= 
function fill_Packages() {
    $.ajax({
        url: baseUrl + 'frontendpackages/get-package/',
        type: 'GET',
        dataType: 'json',
        success: function (result) {
            if (apiResStatus(result.status)) {
                packagesData = result.data;
                renderPricingCards(packagesData);
            } else {
                show_StatusModal(result.message, result.status);
            }
        },
        error: errorCallBack
    });
}

// ================= RENDER PRICING CARDS V2 ================= 
function renderPricingCards(data) {
    var container = $('#packagesContainer-v2');
    container.empty();

    $.each(data, function (index, pckg) {
        var isFeatured = index === data.length - 1;
        var featuredClass = isFeatured ? 'featured' : '';
        var badge = isFeatured ? '<span class="pricing-badge-v2">Most Popular</span>' : '';

        var limits = pckg.limits && pckg.limits.length > 0 ? pckg.limits[0] : {};

        var card = `
            <div class="col-lg-4 col-md-6">
                <div class="pricing-card-v2 ${featuredClass}">
                    ${badge}
                    <h3 class="pricing-name-v2">${pckg.pckg_name}</h3>
                    <p class="pricing-description-v2">${pckg.pckg_description || ''}</p>

                    <div class="pricing-price-v2">
                        <span class="price-currency-v2">${pckg.pckg_currency}</span>
                        <span class="price-amount-v2">${parseInt(pckg.pckg_price).toLocaleString('en-IN')}</span>
                        <div class="price-period-v2">per month</div>
                    </div>

                    <div class="pricing-features-v2">
                        <div class="pricing-feature-v2">
                            <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                            <span><strong>${limits.pcgl_max_events || '-'}</strong> Event${limits.pcgl_max_events > 1 ? 's' : ''}</span>
                        </div>
                        <div class="pricing-feature-v2">
                            <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                            <span><strong>${limits.pcgl_validity_months || '-'}</strong> Month Validity</span>
                        </div>
                        <div class="pricing-feature-v2">
                            <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                            <span><strong>${parseInt(limits.pcgl_max_storage_gb || 0).toLocaleString('en-IN')} GB</strong> Storage</span>
                        </div>
                        <div class="pricing-feature-v2">
                            <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                            <span><strong>${parseInt(limits.pcgl_max_photos || 0).toLocaleString('en-IN')}</strong> Photos</span>
                        </div>
                        <div class="pricing-feature-v2">
                            <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                            <span><strong>${limits.pcgl_max_users_per_event || '-'}</strong> Users Per Event</span>
                        </div>
                    </div>

                    <button class="btn btn-v2 pricing-cta-v2 rounded-3" 
                            onclick="proceedToEmailVerify()">
                        Get Started
                        <i class="bi bi-arrow-right ms-2"></i>
                    </button>
                </div>
            </div>
        `;

        container.append(card);
    });

    setupScrollAnimations();
}

// ================= PROCEED TO EMAIL VERIFY ================= 
function proceedToEmailVerify() {
    window.location.href = '/mainadmin/email-verify/';
}

// ================= SCROLL ANIMATIONS ================= 
function setupScrollAnimations() {
    var observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                $(entry.target).css({
                    'opacity': '1',
                    'transform': 'translateY(0)'
                });
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);

    $('.feature-card-v2, .pricing-card-v2, .step-card-v2, .about-item-v2').each(function () {
        $(this).css({
            'opacity': '0',
            'transform': 'translateY(20px)',
            'transition': 'opacity 0.6s ease, transform 0.6s ease'
        });
        observer.observe(this);
    });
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
