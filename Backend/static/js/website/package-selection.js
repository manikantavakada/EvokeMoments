var packagesData = null;
var currentPackageData = null;
var selectedPackageData = null;
var userType = 'new'; // 'new' or 'old'

$(function () {
    initializeFlowState();
    checkUserTypeAndLoadPackages();
});

// ================= INITIALIZE FLOW STATE ================= 
function initializeFlowState() {
    var signupId = sessionStorage.getItem('signup_id');
    var signupEmail = sessionStorage.getItem('signup_email');
    
    if (!signupId || !signupEmail) {
        show_StatusModal('Session expired. Please verify email again.', 'error');
        setTimeout(function () {
            window.location.href = '/mainadmin/email-verify/';
        }, 1500);
        return;
    }
}

// ================= CHECK USER TYPE AND LOAD PACKAGES ================= 
function checkUserTypeAndLoadPackages() {
    var signupId = sessionStorage.getItem('signup_id');

    if (!signupId) {
        userType = 'new';
        updateContentSubtitle('new');
        loadAllPackages();
        return;
    }

    $.ajax({
        url: baseUrl + 'frontendpackages/get-subscription-packages/',
        type: 'GET',
        headers: getAuthHeader(),
        dataType: 'json',
 
        // ✅ IMPORTANT FIX
        data: {
            signup_id: signupId
        },
 
        success: function (result) {
            if (apiResStatus(result.status)) {
                var subscriptions = result.data;
 
                if (subscriptions && subscriptions.length > 0) {
                    userType = 'old';
                    currentPackageData = subscriptions[0];
                    displayCurrentPackageCard(currentPackageData);
                    updateContentSubtitle('old');
                } else {
                    userType = 'new';
                    updateContentSubtitle('new');
                }
 
                loadAllPackages();
            } else {
                userType = 'new';
                loadAllPackages();
            }
        },
 
        error: function (xhr) {
            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }
            userType = 'new';
            loadAllPackages();
        }
    });

    // $.ajax({
    //     url: baseUrl + 'frontendpackages/get-tenant-signup/',
    //     type: 'GET',
    //     headers: getAuthHeader(),
    //     dataType: 'json',
    //     data: {
    //         id: signupId
    //     },
    //     success: function (result) {
            
    //         if (apiResStatus(result.status)) {
    //             var signupData = result.data;
                
    //             // Check if user has tenant and subscriptions (old user)
    //             if (signupData.tenant && signupData.tenant.subscriptions && signupData.tenant.subscriptions.length > 0) {
    //                 userType = 'old';
    //                 // Get latest subscription
    //                 var latestSubscription = signupData.tenant.subscriptions[0];
    //                 currentPackageData = latestSubscription;
                    
    //                 displayCurrentPackageCard(currentPackageData);
    //                 updateContentSubtitle('old');
    //             } else {
    //                 userType = 'new';
    //                 updateContentSubtitle('new');
    //             }
    //         } else {
    //             userType = 'new';
    //             updateContentSubtitle('new');
    //         }
            
    //         // Load all packages
    //         loadAllPackages();
    //     },
    //     error: function (xhr) {
            
    //         if (xhr.status === 401) {
    //             handleTokenExpiry();
    //             return;
    //         }
            
    //         userType = 'new';
    //         updateContentSubtitle('new');
    //         loadAllPackages();
    //     }
    // });
}

// ================= UPDATE CONTENT SUBTITLE ================= 
function updateContentSubtitle(type) {
    var subtitle = $('#contentSubtitle');
    if (type === 'old') {
        subtitle.text('Your current plan is highlighted below. Choose to upgrade or renew.');
    } else {
        subtitle.text('Choose a plan to get started');
    }
}

// ================= DISPLAY CURRENT PACKAGE CARD ================= 
// ================= DISPLAY CURRENT PACKAGE CARD ================= 
function displayCurrentPackageCard(subscription) {
    var card = $('#currentPackageCard');
    
    if (!subscription || !subscription.package) {
        card.hide();
        return;
    }

    var pckg = subscription.package;
    var snapshot = subscription.snapshot;
    var statusText = subscription.status || 'Active';
    var startDate = new Date(subscription.start_date).toLocaleDateString('en-IN');
    var endDate = new Date(subscription.end_date).toLocaleDateString('en-IN');
    
    $('#currentPackageName').text(pckg.pckg_name);
    $('#currentPackagePrice').html(`${pckg.pckg_currency} ${parseInt(pckg.pckg_price).toLocaleString('en-IN')} <span style="font-size: 0.7em; color: var(--text-secondary-ps);">per month</span>`);
    $('#currentPackageStatus').text(statusText);
    
    // Add details section
    var detailsHtml = `
        <div class="current-package-details-section">
            <div class="detail-item">
                <span class="detail-label"><i class="bi bi-calendar-event"></i> Events</span>
                <span class="detail-value">${snapshot.max_events || '-'}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label"><i class="bi bi-images"></i> Photos</span>
                <span class="detail-value">${parseInt(snapshot.max_photos || 0).toLocaleString('en-IN')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label"><i class="bi bi-hdd"></i> Storage</span>
                <span class="detail-value">${parseInt(snapshot.max_storage_gb || 0)} GB</span>
            </div>
            <div class="detail-item">
                <span class="detail-label"><i class="bi bi-people"></i> Users/Event</span>
                <span class="detail-value">${snapshot.max_users_per_event || '-'}</span>
            </div>
            <div class="detail-item full-width">
                <span class="detail-label"><i class="bi bi-calendar2-check"></i> Valid Until</span>
                <span class="detail-value">${endDate}</span>
            </div>
        </div>
    `;
    
    // Insert details after price
    $('#currentPackageDetails').html(detailsHtml);
    
    card.fadeIn();

}

// ================= LOAD ALL PACKAGES ================= 
function loadAllPackages() {
    $.ajax({
        url: baseUrl + 'frontendpackages/get-package/',
        type: 'GET',
        dataType: 'json',
        success: function (result) {
            if (apiResStatus(result.status)) {
                packagesData = result.data;
                renderPackages(packagesData);
            } else {
                show_StatusModal(result.message, result.status);
            }
        },
        error: errorCallBack
    });
}

// ================= RENDER PACKAGES ================= 
function renderPackages(data) {
    var container = $('#packagesContainer');
    var loadingState = $('#loadingStatePackages');

    // Hide loading state
    loadingState.fadeOut(function () {
        $(this).css('display', 'none');
    });

    container.empty();

    if (!data || data.length === 0) {
        container.html('<p class="text-center text-secondary">No packages available</p>');
        container.show();
        return;
    }

    $.each(data, function (index, pckg) {
        var isFeatured = index === data.length - 1;
        var featuredClass = isFeatured ? 'featured' : '';
        var badge = isFeatured ? '<span class="pricing-badge-ps">Most Popular</span>' : '';
        
        // ✅ REMOVED: isCurrentPackage logic - don't match or highlight current package
        var limits = pckg.limits && pckg.limits.length > 0 ? pckg.limits[0] : {};

        var buttonText = 'Select Plan';
        var buttonIcon = 'bi-arrow-right';
        
        if (userType === 'old' && !isFeatured) {
            // Determine if upgrade or renew based on comparison
            if (currentPackageData && currentPackageData.package) {
                var currentPrice = parseFloat(currentPackageData.package.pckg_price);
                var newPrice = parseFloat(pckg.pckg_price);
                if (newPrice > currentPrice) {
                    buttonText = 'Upgrade to this Plan';
                    buttonIcon = 'bi-arrow-up';
                } else if (newPrice < currentPrice) {
                    buttonText = 'Downgrade to this Plan';
                    buttonIcon = 'bi-arrow-down';
                } else {
                    buttonText = 'Renew with this Plan';
                    buttonIcon = 'bi-arrow-clockwise';
                }
            }
        }

        var card = `
            <div class="pricing-card-ps ${featuredClass}">
                ${badge}
                <h3 class="pricing-name-ps">${pckg.pckg_name}</h3>
                <p class="pricing-description-ps">${pckg.pckg_description || ''}</p>

                <div class="pricing-price-ps">
                    <span class="price-currency-ps">${pckg.pckg_currency}</span>
                    <span class="price-amount-ps">${parseInt(pckg.pckg_price).toLocaleString('en-IN')}</span>
                    <div class="price-period-ps">per month</div>
                </div>

                <div class="pricing-features-ps">
                    <div class="pricing-feature-ps">
                        <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                        <span><strong>${limits.pcgl_max_events || '-'}</strong> Event${limits.pcgl_max_events > 1 ? 's' : ''}</span>
                    </div>
                    <div class="pricing-feature-ps">
                        <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                        <span><strong>${limits.pcgl_validity_months || '-'}</strong> Month Validity</span>
                    </div>
                    <div class="pricing-feature-ps">
                        <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                        <span><strong>${parseInt(limits.pcgl_max_storage_gb || 0).toLocaleString('en-IN')} GB</strong> Storage</span>
                    </div>
                    <div class="pricing-feature-ps">
                        <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                        <span><strong>${parseInt(limits.pcgl_max_photos || 0).toLocaleString('en-IN')}</strong> Photos</span>
                    </div>
                    <div class="pricing-feature-ps">
                        <span class="pricing-feature-check"><i class="bi bi-check-lg"></i></span>
                        <span><strong>${limits.pcgl_max_users_per_event || '-'}</strong> Users Per Event</span>
                    </div>
                </div>

                <button class="btn btn-ps pricing-cta-ps rounded-3" 
                        onclick="selectPackage(this, ${pckg.pckg_id})">
                    ${buttonText}
                    <i class="bi ${buttonIcon} ms-2"></i>
                </button>
            </div>
        `;

        container.append(card);
    });

    // Show container
    container.css('display', 'grid').hide().fadeIn();
    
    setupScrollAnimations();
}

// ================= SELECT PACKAGE ================= 
function selectPackage(ele, packageId) {
    var selectedPkg = $.grep(packagesData, function (obj) {
        return obj.pckg_id == packageId;
    })[0];

    if (!selectedPkg) {
        show_StatusModal('Package not found', 'error');
        return;
    }

    // Store selected package in sessionStorage
    sessionStorage.setItem('selectedPackageId', packageId);
    sessionStorage.setItem('selectedPackageData', JSON.stringify({
        packageId: packageId,
        packageData: selectedPkg
    }));
    
    // Go to signup screen
    setTimeout(function () {
        window.location.href = '/mainadmin/signup/';
    }, 500);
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

    $('.pricing-card-ps').each(function () {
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
