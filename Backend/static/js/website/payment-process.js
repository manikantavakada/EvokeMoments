var paymentOrderData = null;
var selectedGateway = null;
var signupId = null;

$(function () {
    // Initialize
    verifySessionData();
});

// ================= VERIFY SESSION DATA ================= 
function verifySessionData() {
    signupId = sessionStorage.getItem('signup_id');
    selectedGateway = sessionStorage.getItem('selectedGateway');

    if (!signupId || !selectedGateway) {
        show_StatusModal('Missing payment information. Redirecting...', 'error');
        setTimeout(function () {
            window.location.href = '/mainadmin/payment-gateway/';
        }, 1500);
        return false;
    }

    console.log('%c✓ Session Data Verified:', 'color: #10b981; font-weight: bold;', {
        signup_id: signupId,
        gateway: selectedGateway
    });

    return true;
}

// ================= CREATE PAYMENT ORDER ================= 
function createPaymentOrder() {
    var btn = $('#paymentBtn');
    btn.prop('disabled', true);
    btn.find('.btn-text').html('<span class="spinner-border spinner-border-sm me-2"></span>Processing...');

    var formData = new FormData();
    formData.append('signup_id', signupId);
    formData.append('gateway', selectedGateway);

    $.ajax({
        url: baseUrl + 'frontendpackages/create-payment-order/',
        type: 'POST',
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                paymentOrderData = result.data;
                console.log('%c✓ Payment Order Created:', 'color: #10b981; font-weight: bold;', paymentOrderData);
                displayOrderSummary();
                triggerPayment();  // ← TRIGGER PAYMENT NOW
            } else {
                show_StatusModal(result.message, result.status);
                btn.prop('disabled', false);
                btn.find('.btn-text').html('Continue to Payment');
            }
        },
        error: function(xhr, status, error) {
            errorCallBack(xhr, status, error);
            btn.prop('disabled', false);
            btn.find('.btn-text').html('Continue to Payment');
        }
    });
}

// ================= DISPLAY ORDER SUMMARY ================= 
function displayOrderSummary() {
    // This will be called AFTER createPaymentOrder succeeds
    if (!paymentOrderData) return;

    var amount = paymentOrderData.amount;
    var currency = paymentOrderData.currency;
    var gateway = paymentOrderData.gateway;
    var orderId = paymentOrderData.order_id;

    // Update summary
    $('#summaryAmount').text(`${currency} ${amount.toLocaleString('en-IN')}`);
    $('#summaryGateway').text(gateway);
    $('#summaryOrderId').text(orderId);
    $('#summaryTotal').text(`${currency} ${amount.toLocaleString('en-IN')}`);

    console.log('%c✓ Order Summary Displayed:', 'color: #10b981; font-weight: bold;', {
        amount: amount,
        currency: currency,
        gateway: gateway,
        orderId: orderId
    });
}

// ================= PREPARE PAYMENT BUTTON ================= 
function preparePaymentButton() {
    var loadingState = $('#loadingStatePayment');
    var paymentContent = $('#paymentContentPP');

    // Hide loading, show payment content
    loadingState.fadeOut(function () {
        $(this).css('display', 'none');
        paymentContent.fadeIn();
    });

    // Setup payment button click
    $('#paymentBtn').off('click').on('click', function () {
        createPaymentOrder();  // ← CHANGE TO THIS (create order THEN trigger payment)
    });
}

// ================= TRIGGER PAYMENT ================= 
function triggerPayment() {
    if (!paymentOrderData) {
        show_StatusModal('Payment data not ready. Please refresh.', 'error');
        return;
    }

    switch (selectedGateway) {
        case 'RAZORPAY':
            triggerRazorpayPayment();
            break;
        case 'CASHFREE':
            triggerCashfreePayment();
            break;
        case 'PHONEPE':
            triggerPhonepePayment();
            break;
        default:
            show_StatusModal('Unknown payment gateway', 'error');
    }
}

// ================= RAZORPAY PAYMENT ================= 
function triggerRazorpayPayment() {
    console.log('%c🔐 Initiating Razorpay Payment', 'color: #3b82f6; font-weight: bold;');

    var options = {
        key: paymentOrderData.public_key,
        amount: paymentOrderData.amount * 100, // Convert to paise
        currency: paymentOrderData.currency,
        order_id: paymentOrderData.order_id,
        name: 'EvomomentsFrame',
        description: 'Event Photo Discovery Package',
        image: '/logo.png',
        handler: function (response) {
            console.log('%c✓ Razorpay Payment Success:', 'color: #10b981; font-weight: bold;', response);
            handlePaymentSuccess({
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_order_id: response.razorpay_order_id,
                razorpay_signature: response.razorpay_signature
            });
        },
        prefill: {
            name: 'Customer',
            email: 'customer@evomomentsframe.com',
            contact: '9876543210'
        },
        theme: {
            color: '#9333ea'
        },
        modal: {
            ondismiss: function () {
                console.log('%c✗ Razorpay Payment Cancelled', 'color: #ef4444; font-weight: bold;');
                show_StatusModal('Payment cancelled by user', 'error');
            }
        }
    };

    var rzp = new Razorpay(options);
    rzp.open();
}

// ================= CASHFREE PAYMENT ================= 
function triggerCashfreePayment() {
    console.log('%c🔐 Initiating Cashfree Payment', 'color: #3b82f6; font-weight: bold;');

    // For Cashfree, you would integrate their SDK
    // This is a placeholder - actual implementation depends on Cashfree docs
    show_StatusModal('Cashfree payment gateway is being initialized...', 'success');

    setTimeout(function () {
        // Simulate payment success for testing
        handlePaymentSuccess({
            cf_payment_id: 'test_' + Math.random().toString(36).substr(2, 9),
            order_id: paymentOrderData.order_id
        });
    }, 2000);
}

// ================= PHONEPE PAYMENT ================= 
function triggerPhonepePayment() {
    console.log('%c🔐 Initiating PhonePe Payment', 'color: #3b82f6; font-weight: bold;');

    // For PhonePe, you would integrate their SDK
    // This is a placeholder - actual implementation depends on PhonePe docs
    show_StatusModal('PhonePe payment gateway is being initialized...', 'success');

    setTimeout(function () {
        // Simulate payment success for testing
        handlePaymentSuccess({
            phonepe_transaction_id: 'T' + Math.random().toString(36).substr(2, 9),
            order_id: paymentOrderData.order_id
        });
    }, 2000);
}

// ================= HANDLE PAYMENT SUCCESS ================= 
function handlePaymentSuccess(paymentResponse) {
    console.log('%c✓ Payment Response Received:', 'color: #10b981; font-weight: bold;', paymentResponse);

    // Show success state
    var paymentContent = $('#paymentContentPP');
    var successState = $('#successStatePP');

    paymentContent.fadeOut(function () {
        $(this).css('display', 'none');
        successState.fadeIn();
    });

    // Verify payment with backend
    verifyPayment(paymentResponse);
}

// ================= VERIFY PAYMENT ================= 
function verifyPayment(paymentResponse) {
    var formData = new FormData();
    formData.append('payment_id', paymentOrderData.payment_id);
    formData.append('gateway', selectedGateway);

    // Add gateway-specific payload
    var gatewayPayload = {};

    if (selectedGateway === 'RAZORPAY') {
        gatewayPayload = {
            razorpay_payment_id: paymentResponse.razorpay_payment_id,
            razorpay_order_id: paymentResponse.razorpay_order_id,
            razorpay_signature: paymentResponse.razorpay_signature
        };
    } else if (selectedGateway === 'CASHFREE') {
        gatewayPayload = {
            cf_payment_id: paymentResponse.cf_payment_id,
            order_id: paymentResponse.order_id
        };
    } else if (selectedGateway === 'PHONEPE') {
        gatewayPayload = {
            phonepe_transaction_id: paymentResponse.phonepe_transaction_id,
            order_id: paymentResponse.order_id
        };
    }

    formData.append('gateway_payload', JSON.stringify(gatewayPayload));

    console.log('%c✓ Verifying Payment:', 'color: #10b981; font-weight: bold;', {
        payment_id: paymentOrderData.payment_id,
        gateway: selectedGateway,
        payload: gatewayPayload
    });

    $.ajax({
        url: baseUrl + 'frontendpackages/verify-payment/',
        type: 'POST',
        data: formData,
        processData: false,
        contentType: false,
        cache: false,
        success: function (result) {
            if (apiResStatus(result.status)) {
                console.log('%c✓ Payment Verified Successfully:', 'color: #10b981; font-weight: bold;', result.data);
                
                // Store verification data
                sessionStorage.setItem('payment_verification', JSON.stringify(result.data));

                // Redirect to success page after delay
                setTimeout(function () {
                    window.location.href = '/mainadmin/success/';
                }, 2000);
            } else {
                showError(result.message);
            }
        },
        error: errorCallBack
    });
}

// ================= SHOW ERROR ================= 
function showError(message) {
    var paymentContent = $('#paymentContentPP');
    var errorState = $('#errorStatePP');
    var errorMessage = $('#errorMessage');

    paymentContent.fadeOut(function () {
        $(this).css('display', 'none');
        errorMessage.text(message);
        errorState.fadeIn();
    });

    show_StatusModal(message, 'error');
}

// ================= RETRY PAYMENT ================= 
function retryPayment() {
    location.reload();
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
        console.error('Error:', error);
        showError('An error occurred during payment. Please try again.');
    }
}