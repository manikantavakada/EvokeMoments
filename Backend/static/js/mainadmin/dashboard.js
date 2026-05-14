// Initialize date variables
let start = moment().subtract(1, 'months'); 
let end = moment(); 

// Chart instances
let packageChart = null;
let gatewayChart = null;

// $(function () {
//     initializeDashboard();
// });

$(async function () {
    initializeDashboard();
    if (sessionStorage.getItem("just_logged_in") != "true") {
        sessionStorage.removeItem("just_logged_in");  // remove early to prevent double-trigger on error

        console.log("[Dashboard] First load after login — registering FCM token...");

        try {
            // Step 1: Register service worker
            const swRegistration = await navigator.serviceWorker.register(
                '/firebase-messaging-sw.js', { scope: '/' }
            );
            await navigator.serviceWorker.ready;
            
            // Step 5: NOW send notification — token is guaranteed in DB
            // await sendWebNotification();

            setTimeout(async () => {
                await sendWebNotification();
                console.log('[FCM] Welcome notification sent ✓');
            }, 3000);

            console.log('[FCM] Welcome notification sent ✓');

        } catch (err) {
            console.warn('[FCM] Error (non-blocking):', err);
        }
    }
});

// $(async function () {
//     initializeDashboard();
//     console.log("Dashboard initialized", sessionStorage.getItem("just_logged_in") != "true");
//     if (sessionStorage.getItem("just_logged_in") == "true") {

//         console.log("[Dashboard] First load after login");
//         // await sendWebNotification();
//         const token = await registerFCMServiceWorker();
//         console.log('[Dashboard] FCM token registration result:', token);
//         if (token) {
//             await sendWebNotification();
//         }

//         // Remove flag so refresh won't trigger again
//         sessionStorage.removeItem("just_logged_in");
//     }

// });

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

async function registerFCMServiceWorker() {
    try {
        console.log('[Service Worker] Checking support...');

        if (!('serviceWorker' in navigator)) {
            console.warn('[Service Worker] Not supported in this browser');
            return null;
        }

        console.log('[Service Worker] Registering...');

        const swRegistration = await navigator.serviceWorker.register(
            '/firebase-messaging-sw.js',
            { scope: '/' }
        );

        console.log('[Service Worker] Registered:', swRegistration);

        // Wait until active
        await navigator.serviceWorker.ready;

        console.log('[Service Worker] Active and ready');

        return swRegistration;

    } catch (error) {
        console.error('[Service Worker] Registration failed:', error);
        return null;
    }
}


function initializeDashboard() {
    setDatePicker();
    getDashboardCounts();
}

function setDatePicker() {
    function cb(start, end) {
        $('#reportrange span').html(start.format('MMMM D, YYYY') + ' - ' + end.format('MMMM D, YYYY'));
    }
    
    $('#reportrange').daterangepicker({
        startDate: start,
        endDate: end,
        opens: 'left',
        ranges: {
            'Today': [moment(), moment()],
            'Yesterday': [moment().subtract(1, 'days'), moment().subtract(1, 'days')],
            'Last 7 Days': [moment().subtract(6, 'days'), moment()],
            'Last 30 Days': [moment().subtract(29, 'days'), moment()],
            'This Month': [moment().startOf('month'), moment().endOf('month')],
            'Last Month': [moment().subtract(1, 'month').startOf('month'), moment().subtract(1, 'month').endOf('month')],
            'Last 3 Months': [moment().subtract(3, 'months').startOf('month'), moment().endOf('month')],
            'Last 6 Months': [moment().subtract(6, 'months').startOf('month'), moment().endOf('month')],
            'This Year': [moment().startOf('year'), moment().endOf('year')],
            'All Time': [moment('2020-01-01'), moment()]
        }
    }, cb);
    
    cb(start, end);
    
    // Event handler for date range change
    $('#reportrange').on('apply.daterangepicker', function(ev, picker) {
        start = picker.startDate;
        end = picker.endDate;
        
        console.log("Selected date range:", {
            from: start.format('YYYY-MM-DD'),
            to: end.format('YYYY-MM-DD')
        });
        
        getDashboardCounts();
    });
}

function getDashboardCounts() {
    // Show loading
    showLoading();
    
    // Build query params
    var params = {};
    if (start && end) {
        params.from_date = start.format('YYYY-MM-DD');
        params.to_date = end.format('YYYY-MM-DD');
    }
    
    console.log("Fetching dashboard data with params:", params);
    
    $.ajax({
        url: baseUrl + 'dashboard/get-dashboard-counts/',
        type: 'GET',
        data: params,
        success: function (response) {
            hideLoading();
            
            if (apiResStatus(response.status)) {
                console.log("Dashboard data received:", response.data);
                updateDashboardCards(response.data);
                renderCharts(response.data);
            } else {
                showError('Failed to load dashboard data');
            }
        },
        error: function(xhr, status, error) {
            hideLoading();
            console.error("Dashboard API error:", error);
            showError('Error loading dashboard data: ' + error);
        }
    });
}

function updateDashboardCards(data) {
    // Primary Metrics
    $('.tenants_count').text(formatNumber(data.tenants_count || 0));
    $('.domains_count').text(formatNumber(data.domains_count || 0));
    $('.global_users_count').text(formatNumber(data.global_users || 0));
    $('.admin_users_count').text(formatNumber(data.admin_users_count || 0));
    
    // Users Details
    if (data.users) {
        $('.avg_admin_per_tenant').text(data.users.avg_admin_per_tenant || 0);
    }
    
    // Packages
    if (data.packages) {
        $('.packages_total').text(formatNumber(data.packages.total || 0));
        $('.packages_active').text(formatNumber(data.packages.active || 0));
    }
    
    // Subscriptions
    if (data.subscriptions) {
        $('.subscriptions_total').text(formatNumber(data.subscriptions.total || 0));
        $('.subscriptions_active').text(formatNumber(data.subscriptions.active || 0));
        $('.subscriptions_expired').text(formatNumber(data.subscriptions.expired || 0));
        $('.subscriptions_cancelled').text(formatNumber(data.subscriptions.cancelled || 0));
        $('.subscriptions_scheduled').text(formatNumber(data.subscriptions.scheduled || 0));
    }
    
    // Signups
    if (data.signups) {
        $('.signups_total').text(formatNumber(data.signups.total || 0));
        $('.signups_active').text(formatNumber(data.signups.active || 0));
        $('.signups_initiated').text(formatNumber(data.signups.initiated || 0));
        $('.signups_failed').text(formatNumber(data.signups.failed || 0));
        $('.signups_expired').text(formatNumber(data.signups.expired || 0));
        
        // Calculate pending (initiated + payment_pending)
        let pending = (data.signups.initiated || 0) + (data.signups.payment_pending || 0);
        $('.signups_pending').text(formatNumber(pending));
        
        // Conversion rate
        $('.conversion_rate').text(data.conversion_rate || 0);
    }
    
    // Payments
    if (data.payments) {
        $('.payments_total').text(formatNumber(data.payments.total || 0));
        $('.payments_successful').text(formatNumber(data.payments.successful || 0));
        $('.payments_failed').text(formatNumber(data.payments.failed || 0));
        $('.payments_pending').text(formatNumber(data.payments.pending || 0));
        $('.payments_refunded').text(formatNumber(data.payments.refunded || 0));
    }
    
    // Revenue
    if (data.revenue) {
        $('.total_revenue').text(formatCurrency(data.revenue.total || 0));
    }
    
    // System
    if (data.system) {
        $('.active_gateways').text(formatNumber(data.system.active_payment_gateways || 0));
        $('.active_bank_accounts').text(formatNumber(data.system.active_bank_accounts || 0));
    }
}

function renderCharts(data) {
    // Package Popularity Chart
    if (data.subscriptions_by_package && data.subscriptions_by_package.length > 0) {
        renderPackageChart(data.subscriptions_by_package);
    } else {
        $('#packagePopularityChart').parent().html('<p class="text-center text-muted">No package data available</p>');
    }
    
    // Gateway Revenue Chart
    if (data.revenue && data.revenue.by_gateway && data.revenue.by_gateway.length > 0) {
        renderGatewayChart(data.revenue.by_gateway);
    } else {
        $('#gatewayRevenueChart').parent().html('<p class="text-center text-muted">No revenue data available</p>');
    }
}

function renderPackageChart(packageData) {
    const ctx = document.getElementById('packagePopularityChart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (packageChart) {
        packageChart.destroy();
    }
    
    // Prepare data
    const labels = packageData.map(item => item.package__pckg_name || 'Unknown');
    const counts = packageData.map(item => item.count || 0);
    
    // Generate colors
    const colors = generateColors(labels.length);
    
    packageChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Number of Subscriptions',
                data: counts,
                backgroundColor: colors.background,
                borderColor: colors.border,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                },
                title: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return 'Subscriptions: ' + formatNumber(context.parsed.y);
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    });
}

function renderGatewayChart(gatewayData) {
    const ctx = document.getElementById('gatewayRevenueChart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (gatewayChart) {
        gatewayChart.destroy();
    }
    
    // Prepare data
    const labels = gatewayData.map(item => item.gateway || 'Unknown');
    const revenues = gatewayData.map(item => parseFloat(item.total) || 0);
    const counts = gatewayData.map(item => item.count || 0);
    
    // Generate colors
    const colors = generateColors(labels.length);
    
    gatewayChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                label: 'Revenue',
                data: revenues,
                backgroundColor: colors.background,
                borderColor: colors.border,
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        font: {
                            size: 12
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const count = counts[context.dataIndex] || 0;
                            return [
                                label,
                                'Revenue: ₹' + formatCurrency(value),
                                'Transactions: ' + formatNumber(count)
                            ];
                        }
                    }
                }
            }
        }
    });
}

// Utility Functions
function formatNumber(num) {
    if (num === null || num === undefined) return '0';
    return num.toLocaleString('en-IN');
}

function formatCurrency(amount) {
    if (amount === null || amount === undefined) return '0.00';
    return parseFloat(amount).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function generateColors(count) {
    const baseColors = [
        { bg: 'rgba(54, 162, 235, 0.6)', border: 'rgba(54, 162, 235, 1)' },
        { bg: 'rgba(255, 99, 132, 0.6)', border: 'rgba(255, 99, 132, 1)' },
        { bg: 'rgba(255, 206, 86, 0.6)', border: 'rgba(255, 206, 86, 1)' },
        { bg: 'rgba(75, 192, 192, 0.6)', border: 'rgba(75, 192, 192, 1)' },
        { bg: 'rgba(153, 102, 255, 0.6)', border: 'rgba(153, 102, 255, 1)' },
        { bg: 'rgba(255, 159, 64, 0.6)', border: 'rgba(255, 159, 64, 1)' },
        { bg: 'rgba(199, 199, 199, 0.6)', border: 'rgba(199, 199, 199, 1)' },
        { bg: 'rgba(83, 102, 255, 0.6)', border: 'rgba(83, 102, 255, 1)' }
    ];
    
    const background = [];
    const border = [];
    
    for (let i = 0; i < count; i++) {
        const color = baseColors[i % baseColors.length];
        background.push(color.bg);
        border.push(color.border);
    }
    
    return { background, border };
}

function showLoading() {
    $('.loading-overlay').fadeIn(200);
}

function hideLoading() {
    $('.loading-overlay').fadeOut(200);
}

function showError(message) {
    // You can implement your own error notification here
    console.error(message);
    alert(message);
}

// Check if apiResStatus function exists, if not create it
if (typeof apiResStatus !== 'function') {
    function apiResStatus(status) {
        return status === 'success' || status === 'Success' || status === 'SUCCESS';
    }
}