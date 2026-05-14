var verificationData = null;
var selectedPackageData = null;
var signupData = null;
var loginUrl = null;
var upgradeType = null;  // ← NEW: Track upgrade/renew/new

$(function () {
    initializeFlowState();
    loadActivationData();
    startConfetti();
});

// ================= INITIALIZE FLOW STATE ================= 
function initializeFlowState() {
    var signupId = sessionStorage.getItem('signup_id');
    var signupEmail = sessionStorage.getItem('signup_email');
    
    // Industry standard: If no signup session, redirect to email verify
    if (!signupId || !signupEmail) {
        show_StatusModal('Session expired. Please start over.', 'error');
        setTimeout(function () {
            window.location.href = '/mainadmin/email-verify/';
        }, 1500);
        return;
    }
    
    // ✅ NEW: Detect upgrade type
    upgradeType = sessionStorage.getItem('upgradeType') || 'new';
    sessionStorage.setItem('currentFlowStep', 'activation');
}

// ================= RENDER PAGE CONTENT ================= 
function renderPageContent() {
    
    // Change title and subtitle based on flow type
    if (upgradeType === 'upgrade') {
        $('.success-title').text('Plan Upgraded Successfully!');
        $('.success-subtitle').text('Your plan has been upgraded. You now have access to premium features.');
        setupUpgradeUI();
    } else if (upgradeType === 'renew') {
        $('.success-title').text('Subscription Renewed Successfully!');
        $('.success-subtitle').text('Your subscription has been renewed. Enjoy continued access to EvomomentsFrame.');
        setupRenewUI();
    } else {
        // New user (default)
        $('.success-title').text('Account Activated Successfully!');
        $('.success-subtitle').text('Your EvomomentsFrame account is ready to use');
        setupNewSignupUI();
    }
}


// ================= LOAD ACTIVATION DATA ================= 
function loadActivationData() {
    var signupId = sessionStorage.getItem('signup_id');
    
    if (!signupId) {
        verificationData = {
            signup_id: 'Demo-' + Math.random().toString(36).substr(2, 9),
            payment_id: 'PAY-' + Math.random().toString(36).substr(2, 9),
            gateway_payment_id: 'GW-' + Math.random().toString(36).substr(2, 9)
        };
        selectedPackageData = {
            packageData: {
                pckg_name: 'Premium Plan',
                pckg_price: '2499',
                pckg_currency: 'INR'
            }
        };
        displayCredentials();
        displayPackageInfo();
        displayOrderSummary();
        detectUpgradeType();  // ← ADD THIS LINE
        renderPageContent();
        return;
    }

    $.ajax({
        url: baseUrl + 'frontendpackages/get-tenant-signup/?id=' + signupId,
        type: 'GET',
        headers: getAuthHeader(),
        dataType: 'json',
        success: function (result) {
            if (apiResStatus(result.status)) {
                signupData = result.data;
                loginUrl = result.loginurl;
                selectedPackageData = { packageData: signupData.package };
                verificationData = { signup_id: signupData.id };
                displayCredentials();
                displayPackageInfo();
                displayOrderSummary();
                detectUpgradeType();  // ← ADD THIS LINE
                renderPageContent();
            } else {
                show_StatusModal(result.message, result.status);
                useActivationFallbackData();
            }
        },
        error: function(xhr, status, error) {
            if (xhr.status === 401) {
                handleTokenExpiry();
                return;
            }
            
            
            
            show_StatusModal('Error loading activation data. Using fallback.', 'error');
            useActivationFallbackData();
        }
    });
}

// ================= USE FALLBACK DATA ================= 
function useActivationFallbackData() {
    verificationData = {
        signup_id: 'Demo-' + Math.random().toString(36).substr(2, 9),
        payment_id: 'PAY-' + Math.random().toString(36).substr(2, 9),
        gateway_payment_id: 'GW-' + Math.random().toString(36).substr(2, 9)
    };
    selectedPackageData = {
        packageData: {
            pckg_name: 'Premium Plan',
            pckg_price: '2499',
            pckg_currency: 'INR'
        }
    };
    displayCredentials();
    displayPackageInfo();
    displayOrderSummary();
    detectUpgradeType();  // ← ADD THIS LINE
    renderPageContent();
}


// ================= DETECT UPGRADE/RENEW TYPE ================= 
function detectUpgradeType() {
    // If old user (has tenant)
    if (signupData && signupData.tenant) {
        var oldPrice = parseFloat(signupData.tenant.subscriptions[0].package.pckg_price);
        var newPrice = parseFloat(sessionStorage.getItem('selectedPackageAmount'));
        
        if (newPrice > oldPrice) {
            upgradeType = 'upgrade';
        } else {
            upgradeType = 'renew';
        }
    } else {
        // New user
        upgradeType = 'new';
    }
    
    
}

// ================= SETUP NEW SIGNUP UI ================= 
function setupNewSignupUI() {
    
    
    // Show all default elements - everything stays as is
    $('.success-credentials-section').show();
    $('.success-steps-section').show();
    $('.next-steps-card').show();
    $('.support-card').show();
}

// ================= SETUP UPGRADE UI ================= 
function setupUpgradeUI() {
    
    
    // Keep everything visible, just add upgrade button
    $('.success-credentials-section').show();
    $('.success-steps-section').show();
    $('.next-steps-card').show();
    $('.support-card').show();
    
    // Add upgrade button after download credentials
    var upgradeButtonHtml = `
        <div class="upgrade-action-container" style="margin-top: 1.5rem;">
            <button class="btn btn-upgrade-primary" onclick="goUpgrade()" style="width: 100%; padding: 1rem; background: linear-gradient(135deg, #9333ea 0%, #6b21a8 100%); color: white; border: none; border-radius: 12px; font-weight: 700; font-size: 1rem; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 0.75rem; box-shadow: 0 4px 15px rgba(147, 51, 234, 0.3); transition: all 0.3s ease;">
                <i class="bi bi-arrow-up"></i> Upgrade to New Plan
            </button>
        </div>
    `;
    $('.btn-download-credentials').after(upgradeButtonHtml);
}

// ================= SETUP RENEW UI ================= 
function setupRenewUI() {
    
    
    // Keep everything visible, just add renew button
    $('.success-credentials-section').show();
    $('.success-steps-section').show();
    $('.next-steps-card').show();
    $('.support-card').show();
    
    // Add renew button after download credentials
    var renewButtonHtml = `
        <div class="renew-action-container" style="margin-top: 1.5rem;">
            <button class="btn btn-renew-primary" onclick="goRenew()" style="width: 100%; padding: 1rem; background: linear-gradient(135deg, #3b82f6 0%, #1e40af 100%); color: white; border: none; border-radius: 12px; font-weight: 700; font-size: 1rem; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 0.75rem; box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3); transition: all 0.3s ease;">
                <i class="bi bi-arrow-clockwise"></i> Renew Subscription
            </button>
        </div>
    `;
    $('.btn-download-credentials').after(renewButtonHtml);
}

// ================= GO UPGRADE ================= 
function goUpgrade() {
    
    sessionStorage.setItem('upgradeType', 'upgrade');
    window.location.href = '/mainadmin/landing/#pricing';
}

// ================= GO RENEW ================= 
function goRenew() {
    
    sessionStorage.setItem('upgradeType', 'renew');
    window.location.href = '/mainadmin/landing/#pricing';
}


// ================= DISPLAY CREDENTIALS ================= 
function displayCredentials() {
    var email = signupData ? signupData.email : sessionStorage.getItem('signup_email') || 'account@evomomentsframe.com';
    var subdomain = signupData ? signupData.subdomain : sessionStorage.getItem('signup_subdomain') || 'your-company';

    $('#emailInput').val(email);
    $('#subdomainInput').val(subdomain);
    $('#subdomainDisplay').text(subdomain);

    if (loginUrl) {
        $('.btn-login-success').attr('href', loginUrl);
    }

    
}

// ================= DISPLAY PACKAGE INFO ================= 
function displayPackageInfo() {
    if (!signupData) return;

    var pckg = null;
    
    // For old users: get from tenant subscriptions (their NEW package they're upgrading to)
    if (sessionStorage.getItem('selectedPackageName')) {
        pckg = {
            pckg_name: sessionStorage.getItem('selectedPackageName'),
            pckg_price: sessionStorage.getItem('selectedPackageAmount')
        };
    }
    // Fallback
    else if (signupData.package) {
        pckg = signupData.package;
    }
    
    if (!pckg) return;
    
    var titleSuffix = '';
    
    // Update title based on flow type
    if (upgradeType === 'upgrade') {
        titleSuffix = ' (Upgraded)';
    } else if (upgradeType === 'renew') {
        titleSuffix = ' (Renewed)';
    }

    $('#packageNameSuccess').text(pckg.pckg_name + titleSuffix);
}

// ================= DISPLAY ORDER SUMMARY ================= 
function displayOrderSummary() {
    // Get package data from sessionStorage (set during payment)
    var packageName = sessionStorage.getItem('selectedPackageName');
    var packageAmount = sessionStorage.getItem('selectedPackageAmount');
    var currency = 'INR';
    
    // If we have sessionStorage data, use it
    if (packageName && packageAmount) {
        $('#packageNameSuccess').text(packageName);
        $('#packageAmountSuccess').text(`${currency} ${parseInt(packageAmount).toLocaleString('en-IN')}`);
    } 
    // Fallback to signupData
    else if (signupData) {
        var pckg = null;
        
        // For old users: get from tenant subscriptions
        if (signupData.tenant && signupData.tenant.subscriptions && signupData.tenant.subscriptions.length > 0) {
            pckg = signupData.tenant.subscriptions[0].package;
        }
        // For new users: get from package
        else if (signupData.package) {
            pckg = signupData.package;
        }
        
        if (pckg) {
            currency = pckg.pckg_currency || 'INR';
            $('#packageNameSuccess').text(pckg.pckg_name);
            $('#packageAmountSuccess').text(`${currency} ${parseInt(pckg.pckg_price).toLocaleString('en-IN')}`);
        }
    }

    
}

// ================= COPY CREDENTIAL ================= 
function copyCredential(fieldId) {
    var field = document.getElementById(fieldId);
    
    if (!field) return;

    field.select();
    document.execCommand('copy');

    var btn = event.currentTarget;
    var originalHtml = btn.innerHTML;
    btn.innerHTML = '<i class="bi bi-check-lg"></i>';
    btn.style.backgroundColor = '#10b981';
    btn.style.color = 'white';

    setTimeout(function () {
        btn.innerHTML = originalHtml;
        btn.style.backgroundColor = '';
        btn.style.color = '';
    }, 2000);

    show_StatusModal('Copied to clipboard!', 'success');
}

// ================= COPY ALL CREDENTIALS ================= 
function copyAllCredentials() {
    var email = $('#emailInput').val();
    var subdomain = $('#subdomainInput').val();
    var url = `https://${subdomain}.evomomentsframe.io`;

    var allCredentials = `
EvomomentsFrame Account Details
============================

Email: ${email}
Subdomain: ${subdomain}
Portal URL: ${url}

Important: A temporary password has been sent to your email. 
Change it after your first login for security.

Visit the portal: ${url}
    `.trim();

    var textarea = document.createElement('textarea');
    textarea.value = allCredentials;
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand('copy');
    document.body.removeChild(textarea);

    show_StatusModal('All credentials copied!', 'success');
}

// ================= DOWNLOAD CREDENTIALS ================= 
function downloadCredentials() {
    var email = $('#emailInput').val();
    var subdomain = $('#subdomainInput').val();
    var url = `https://${subdomain}.evomomentsframe.io`;

    var content = `EvomomentsFrame Account Credentials
================================

Created: ${new Date().toLocaleString()}

Email Address: ${email}
Subdomain: ${subdomain}
Portal URL: ${url}

IMPORTANT SECURITY NOTES:
1. A temporary password has been sent to your email
2. Change your password after first login
3. Keep these credentials secure
4. Do not share your password with anyone

NEXT STEPS:
1. Verify your email address
2. Login to your dashboard: ${url}
3. Set up your first event
4. Upload photos and configure face matching
5. Invite attendees to start discovering their photos

SUPPORT:
If you need help, contact: support@evomomentsframe.io
Documentation: https://docs.evomomentsframe.io

Thank you for using EvomomentsFrame!`;

    var blob = new Blob([content], { type: 'text/plain' });
    var link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `evomomentsframe-credentials-${subdomain}.txt`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    show_StatusModal('Credentials downloaded!', 'success');
}

// ================= CONFETTI ANIMATION ================= 
function startConfetti() {
    var canvas = document.getElementById('confettiCanvas');
    if (!canvas) return;

    var ctx = canvas.getContext('2d');
    var width = canvas.width = window.innerWidth;
    var height = canvas.height = window.innerHeight;

    var particles = [];
    var particleCount = 80;
    var colors = ['#10b981', '#9333ea', '#f59e0b', '#3b82f6', '#ec4899'];

    for (var i = 0; i < particleCount; i++) {
        particles.push({
            x: Math.random() * width,
            y: Math.random() * height - height,
            size: Math.random() * 3 + 2,
            speedX: Math.random() * 3 - 1.5,
            speedY: Math.random() * 3 + 2,
            color: colors[Math.floor(Math.random() * colors.length)],
            rotation: Math.random() * 360,
            rotationSpeed: Math.random() * 10 - 5,
            opacity: 1
        });
    }

    function animate() {
        ctx.clearRect(0, 0, width, height);

        for (var i = 0; i < particles.length; i++) {
            var p = particles[i];

            p.x += p.speedX;
            p.y += p.speedY;
            p.rotation += p.rotationSpeed;
            p.speedY += 0.1;
            p.opacity -= 0.01;

            ctx.save();
            ctx.globalAlpha = p.opacity;
            ctx.fillStyle = p.color;
            ctx.translate(p.x, p.y);
            ctx.rotate((p.rotation * Math.PI) / 180);
            ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
            ctx.restore();

            if (p.y > height || p.opacity <= 0) {
                particles.splice(i, 1);
                i--;
            }
        }

        if (particles.length > 0) {
            requestAnimationFrame(animate);
        }
    }

    animate();

    window.addEventListener('resize', function () {
        width = canvas.width = window.innerWidth;
        height = canvas.height = window.innerHeight;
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