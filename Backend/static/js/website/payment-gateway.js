var paymentGatewaysData = null;
var selectedGateway = null;

// ================= CHECK IF RETURNING FROM PAYMENT ================= 
function checkAndVerifyPaymentReturn() {
    var paymentOrderData = sessionStorage.getItem('paymentOrderData');
    var gateway = sessionStorage.getItem('selectedGateway');
    
    if (!paymentOrderData || !gateway) return;
    
    var parsedData = JSON.parse(paymentOrderData);
    
    // If Cashfree or PhonePe, they come back to this page after payment
    // Auto-verify without checking URL params
    if (gateway === 'CASHFREE' || gateway === 'PHONEPE') {
        
        verifyPaymentAndRedirect({
            order_id: parsedData.order_id
        });
    }
}

$(function () {
    // Initialize
    checkAndVerifyPaymentReturn();
    verifySignupId();
    loadPaymentGateways();
    setupGatewaySelection();
});

// ================= VERIFY SIGNUP ID ================= 
function verifySignupId() {
    var signupId = sessionStorage.getItem('signup_id');
    
    if (!signupId) {
        show_StatusModal('No signup found. Redirecting to signup...', 'error');
        setTimeout(function () {
            window.location.href = '/mainadmin/signup/';
        }, 1500);
        return false;
    }

    
    return true;
}

// ================= LOAD PAYMENT GATEWAYS ================= 
function loadPaymentGateways() {
    $.ajax({
        url: baseUrl + 'frontendpackages/get-active-payment-gateway/',
        type: 'GET',
        headers: getAuthHeader(),
        dataType: 'json',
        success: function (result) {
            if (apiResStatus(result.status)) {
                paymentGatewaysData = result.data;
                renderPaymentGateways(paymentGatewaysData);
            } else {
                show_StatusModal(result.message, result.status);
            }
        },
        error: function (xhr, status, error) {
            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }
        }
    });
}

// ================= RENDER PAYMENT GATEWAYS ================= 
function renderPaymentGateways(gateways) {
    var container = $('#gatewaysContainer');
    var loadingState = $('#loadingState');

    // Hide loading state
    loadingState.fadeOut(function () {
        $(this).css('display', 'none');
    });

    // Clear container
    container.empty();

    if (!gateways || gateways.length === 0) {
        show_StatusModal('No payment gateways available', 'error');
        return;
    }

    // Define gateway details
    var gatewayDetails = {
        'RAZORPAY': {
            name: 'Razorpay',
            description: 'Fast, secure payments via Razorpay',
            features: ['Instant Settlement', 'Multiple Methods', 'Low Fees'],
            icon: '💳'
        },
        'CASHFREE': {
            name: 'Cashfree',
            description: 'Flexible payment gateway with great support',
            features: ['Easy Setup', 'Multiple Currencies', 'Best Support'],
            icon: '💰'
        },
        'PHONEPE': {
            name: 'PhonePe',
            description: 'Quick UPI and digital payments',
            features: ['UPI Support', 'Instant Payments', 'Mobile First'],
            icon: '📱'
        }
    };

    // Render each gateway
    $.each(gateways, function (index, gateway) {
        var details = gatewayDetails[gateway.gateway_name] || {
            name: gateway.gateway_name,
            description: 'Payment gateway option',
            features: [],
            icon: '💳'
        };

        var featuresHtml = '';
        $.each(details.features, function (i, feature) {
            featuresHtml += `<span class="gateway-feature-badge">${feature}</span>`;
        });

        var card = `
            <label class="gateway-card">
                <input type="radio" name="payment_gateway" value="${gateway.gateway_name}" 
                       data-gateway-id="${gateway.id}" style="display: none;">
                <div class="gateway-option">
                    <div class="gateway-radio">
                        <input type="radio" name="payment_gateway_display" value="${gateway.gateway_name}" 
                               disabled style="pointer-events: none;">
                    </div>
                    <div class="gateway-icon">${details.icon}</div>
                    <div class="gateway-info">
                        <div class="gateway-name">${details.name}</div>
                        <div class="gateway-description">${details.description}</div>
                        <div class="gateway-features">
                            ${featuresHtml}
                        </div>
                    </div>
                </div>
            </label>
        `;

        container.append(card);
    });

    // Show container with animation
    container.css('display', 'block').hide().fadeIn();

    // Show action button
    showActionButton();
};

// ================= SETUP GATEWAY SELECTION ================= 
function setupGatewaySelection() {
    $(document).on('change', 'input[name="payment_gateway"]', function () {
        selectedGateway = $(this).val();
        

        // Update display radio for UI
        $('input[name="payment_gateway_display"]').prop('checked', false);
        $(this).siblings('input[name="payment_gateway_display"]').prop('checked', true);

        // Enable proceed button if gateway selected
        updateButtonState();
    });
}

// ================= SHOW ACTION BUTTON ================= 
function showActionButton() {
    var buttonHtml = `
        <div class="gateway-action-button" style="display: block; animation: fade-in-up-pg 0.6s ease-out 0.4s both;">
            <button class="btn-proceed-payment" id="proceedPaymentBtn" onclick="proceedToPayment()" disabled>
                <span class="btn-text">Continue to Payment</span>
                <i class="bi bi-arrow-right"></i>
            </button>
        </div>
    `;

    $('#gatewaysContainer').after(buttonHtml);
}

// ================= UPDATE BUTTON STATE ================= 
function updateButtonState() {
    var btn = $('#proceedPaymentBtn');
    if (selectedGateway) {
        btn.prop('disabled', false);
    } else {
        btn.prop('disabled', true);
    }
}

// ================= PROCEED TO PAYMENT ================= 
function proceedToPayment() {
    if (!selectedGateway) {
        show_StatusModal('Please select a payment gateway', 'error');
        return;
    }

    // Store selected gateway
    sessionStorage.setItem('selectedGateway', selectedGateway.toUpperCase());

    

    // Create payment order and open gateway immediately
    createPaymentOrderAndOpen();
}

// ================= CREATE PAYMENT ORDER AND OPEN ================= 
function createPaymentOrderAndOpen() {
    var btn = $('#proceedPaymentBtn');
    btn.prop('disabled', true);
    btn.find('.btn-text').html('<span class="spinner-border spinner-border-sm me-2"></span>Opening Payment...');

    var signupId = sessionStorage.getItem('signup_id');
    var gateway = sessionStorage.getItem('selectedGateway');

    var formData = new FormData();
    formData.append('signup_id', signupId);
    formData.append('gateway', gateway);
    formData.append('package_id', JSON.parse(sessionStorage.getItem('selectedPackageData')).packageId);

    $.ajax({
        url: baseUrl + 'frontendpackages/create-payment-order/',
        type: 'POST',
        headers: getAuthHeader(),
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                var paymentData = result.data;
                
                
                // Store payment data for verification later
                sessionStorage.setItem('paymentOrderData', JSON.stringify(paymentData));

                sessionStorage.setItem('selectedPackageName', JSON.parse(sessionStorage.getItem('selectedPackageData')).packageData.pckg_name);
                sessionStorage.setItem('selectedPackageAmount', JSON.parse(sessionStorage.getItem('selectedPackageData')).packageData.pckg_price);
                
                // Open payment gateway
                openPaymentGateway(paymentData, gateway);
            } else {
                show_StatusModal(result.message, result.status);
                btn.prop('disabled', false);
                btn.find('.btn-text').text('Continue to Payment');
            }
        },
        error: function (xhr, status, error) {
            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }
            btn.prop('disabled', false);
            btn.find('.btn-text').text('Continue to Payment');
        }
    });
}

// ================= OPEN PAYMENT GATEWAY ================= 
function openPaymentGateway(paymentData, gateway) {
    switch(gateway) {
        case 'RAZORPAY':
            openRazorpay(paymentData);
            break;
        case 'CASHFREE':
            openCashfree(paymentData);
            break;
        case 'PHONEPE':
            openPhonepe(paymentData);
            break;
        default:
            show_StatusModal('Unknown gateway', 'error');
    }
}

// ================= RAZORPAY PAYMENT ================= 
function openRazorpay(paymentData) {
    

    var options = {
        key: paymentData.public_key,
        amount: paymentData.amount * 100,
        currency: paymentData.currency,
        order_id: paymentData.order_id,
        name: 'EvomomentsFrame',
        description: 'Event Photo Discovery Package',
        handler: function (response) {
            
            verifyPaymentAndRedirect({
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_order_id: response.razorpay_order_id,
                razorpay_signature: response.razorpay_signature
            });
        },
        prefill: {
            name: 'Customer',
            email: sessionStorage.getItem('signup_email') || 'customer@evomomentsframe.com'
        },
        theme: {
            color: '#9333ea'
        },
        modal: {
            ondismiss: function () {
                
                show_StatusModal('Payment cancelled. Try again.', 'error');
            }
        }
    };

    var rzp = new Razorpay(options);
    rzp.open();
}

// ================= CASHFREE PAYMENT ================= 
function openCashfree(paymentData) {
    

    var sessionId = paymentData.payment_session_id;

    if (!sessionId) {
        show_StatusModal('Cashfree session ID not available', 'error');
        return;
    }

    // Initialize Cashfree Checkout
    var cashfree = new Cashfree({
        mode: 'sandbox' // Change to 'production' for live
    });

    cashfree.checkout({
        paymentSessionId: sessionId,
        returnUrl: window.location.href,
        onError: function (error) {
            
            show_StatusModal('Payment failed. Please try again.', 'error');
        },
        onSuccess: function (data) {
            
            verifyPaymentAndRedirect({
                order_id: paymentData.order_id
            });
        }
    });
}

// ================= PHONEPE PAYMENT ================= 
function openPhonepe(paymentData) {
    
    
    // PhonePe redirects to their payment page
    if (paymentData.redirect_url) {
        
        window.location.href = paymentData.redirect_url;
    } else {
        show_StatusModal('PhonePe redirect URL not available', 'error');
    }
}

// ================= VERIFY PAYMENT AND REDIRECT ================= 
function verifyPaymentAndRedirect(paymentResponse) {
    var paymentData = JSON.parse(sessionStorage.getItem('paymentOrderData'));
    var gateway = sessionStorage.getItem('selectedGateway');

    
    
    var formData = new FormData();
    formData.append('payment_id', paymentData.payment_id);
    formData.append('gateway', gateway);

    var gatewayPayload = {};
    
    if (gateway === 'RAZORPAY') {
        // Razorpay: Send all signature details
        gatewayPayload = {
            razorpay_payment_id: paymentResponse.razorpay_payment_id,
            razorpay_order_id: paymentResponse.razorpay_order_id,
            razorpay_signature: paymentResponse.razorpay_signature
        };
    } else if (gateway === 'CASHFREE') {
        // Cashfree: Send only order_id
        gatewayPayload = {
            order_id: paymentResponse.order_id
        };
    } else if (gateway === 'PHONEPE') {
        // PhonePe: Send only order_id
        gatewayPayload = {
            order_id: paymentResponse.order_id
        };
    }

    formData.append('gateway_payload', JSON.stringify(gatewayPayload));

    

    $.ajax({
        url: baseUrl + 'frontendpackages/verify-payment/',
        type: 'PUT',
        headers: getAuthHeader(),
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                
                sessionStorage.setItem('payment_verification', JSON.stringify(result.data));
                
                // Redirect to success
                setTimeout(function () {
                    window.location.href = '/mainadmin/success/';
                }, 1000);
            } else {
                show_StatusModal(result.message, 'error');
            }
        },
        error: function (xhr, status, error) {
            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }
        }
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