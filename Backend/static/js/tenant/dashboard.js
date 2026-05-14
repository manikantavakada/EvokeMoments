
// $(function () {
// registerFCMTokenAfterLogin();
// sendWebNotification();
// })

$(async function () {

    if (sessionStorage.getItem("just_logged_in") == "true") {

        console.log("[Dashboard] First load after login");

        const token = await registerFCMServiceWorker();
        console.log('[Dashboard] FCM token registration result:', token);
        if (token) {
            await sendWebNotification();
        }

        // Remove flag so refresh won't trigger again
        sessionStorage.removeItem("just_logged_in");
    }

});


function sendWebNotification() {
	
    $.ajax({
        url:  baseUrlClient + 'clientadmin/send-login-notification/',  // new endpoint you create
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


const DASHBOARD_CONFIG = {
	API_ENDPOINT_BASE: '/clientdashboard',
	API_GET_COUNTS: 'clientdashboard/get-dashboard-counts/',
	API_GET_DETAIL: 'clientdashboard/get-dashboard-detail/',
	API_DAILY_DOWNLOADS: 'clientdashboard/get-daily-downloads/',
	API_EVENT_DOWNLOADS: 'clientdashboard/get-event-downloads/',
	API_DASHBOARD_GRAPHS: 'clientdashboard/get-dashboard-graphs/',
	API_REFRESH: 'clientdashboard/refresh-dashboard/',

	// Caching
	CACHE_TTL: 5 * 60 * 1000, // 5 minutes
	
	// UI
	ANIMATION_SPEED: 300,
	
	// Chart colors
	COLORS: {
		primary: '#434ce8',
		success: '#10b981',
		warning: '#f59e0b',
		danger: '#ef4444',
		accent1: '#8b5cf6',
		accent2: '#06b6d4',
		accent3: '#ec4899',
	}
};

let dashboardState = {
	startDate: moment().subtract(30, 'days'),
	endDate: moment(),
	data: null,
	charts: {
		daily: null,
		events: null
	},
	loading: false,
	cache: {}
};

$(function () {
	initDashboard();
});

function initDashboard() {
	setupDatePicker();
	setupEventListeners();
	loadDashboardData();
}

function setupDatePicker() {
	function updateDateDisplay(start, end) {
		$('#reportrange span').html(
			start.format('MMM D, YYYY') + ' - ' + end.format('MMM D, YYYY')
		);
	}

	$('#reportrange').daterangepicker(
		{
			startDate: dashboardState.startDate,
			endDate: dashboardState.endDate,
			opens: 'left',
			maxDate: moment(),
			ranges: {
				'Today': [moment(), moment()],
				'Last 7 Days': [moment().subtract(7, 'days'), moment()],
				'Last 30 Days': [moment().subtract(30, 'days'), moment()],
				'Last 90 Days': [moment().subtract(90, 'days'), moment()],
				'This Month': [moment().startOf('month'), moment().endOf('month')],
				'Last Month': [
					moment().subtract(1, 'month').startOf('month'),
					moment().subtract(1, 'month').endOf('month')
				]
			}
		},
		updateDateDisplay
	);

	updateDateDisplay(dashboardState.startDate, dashboardState.endDate);

	// Handle date range change
	$('#reportrange').on('apply.daterangepicker', function(ev, picker) {
		dashboardState.startDate = picker.startDate;
		dashboardState.endDate = picker.endDate;
		clearCache();
		loadDashboardData();
	});
}

function setupEventListeners() {
	$('#refreshBtn').on('click', function() {
		clearCache();
		loadDashboardData();
	});
	$('.card.clickable').on('click', function() {
		const cardType = $(this).data('card');
		handleCardClick(cardType);
	});
}

function loadDashboardData() {
	if (dashboardState.loading) return;
	
	dashboardState.loading = true;
	showLoadingState();
	hideError();

	Promise.all([
		fetchDashboardCounts(),
		fetchDashboardDetail()
	])
	.then(([homeData, detailData]) => {
		updateDashboard(homeData, detailData);
		dashboardState.loading = false;
		hideLoadingState();
	})
	.catch((error) => {
		console.error('Dashboard error:', error);
		showError(error.message || 'Failed to load dashboard data');
		dashboardState.loading = false;
		hideLoadingState();
	});
}

function fetchDashboardCounts() {
	const cacheKey = 'dashboard:counts';
	const cached = getFromCache(cacheKey);
	
	if (cached) {
		console.log('Using cached dashboard counts');
		return Promise.resolve(cached);
	}

	return $.ajax({
		url: baseUrlClient+DASHBOARD_CONFIG.API_GET_COUNTS,
		type: 'GET',
		dataType: 'json'
	})
	.then(function(response) {
		console.log('Dashboard counts response:', response);
		
		// Handle the response structure from your API
		if (response.status === 'success' && response.data) {
			setCache(cacheKey, response.data);
			return response.data;
		} else {
			throw new Error(response.message || 'Invalid response format');
		}
	})
	.fail(function(jqXHR) {
		console.error('Error fetching dashboard counts:', jqXHR);
		throw new Error('Failed to fetch dashboard counts');
	});
}

function fetchDashboardDetail() {
	const days = Math.ceil(
		dashboardState.endDate.diff(dashboardState.startDate, 'days')
	) || 30;
	
	const cacheKey = `dashboard:detail:${days}`;
	const cached = getFromCache(cacheKey);
	
	if (cached) {
		console.log('Using cached dashboard detail');
		return Promise.resolve(cached);
	}

	return $.ajax({
		url: baseUrlClient+DASHBOARD_CONFIG.API_GET_DETAIL,
		type: 'GET',
		data: { days: days },
		dataType: 'json'
	})
	.then(function(response) {
		console.log('Dashboard detail response:', response);
		
		// Handle the response structure from your API
		if (response.status === 'success' && response.data) {
			setCache(cacheKey, response.data);
			return response.data;
		} else {
			throw new Error(response.message || 'Invalid response format');
		}
	})
	.fail(function(jqXHR) {
		console.error('Error fetching dashboard detail:', jqXHR);
		throw new Error('Failed to fetch dashboard detail');
	});
}

function fetchDailyDownloads() {
	const days = Math.ceil(
		dashboardState.endDate.diff(dashboardState.startDate, 'days')
	) || 30;

	return $.ajax({
		url: baseUrlClient+DASHBOARD_CONFIG.API_DAILY_DOWNLOADS,
		type: 'GET',
		data: { days: days },
		dataType: 'json'
	})
	.then(function(response) {
		console.log('Daily downloads response:', response);
		
		if (response.status === 'success' && response.data) {
			return response.data;
		} else {
			throw new Error(response.message || 'Invalid response format');
		}
	})
	.fail(function(jqXHR) {
		console.error('Error fetching daily downloads:', jqXHR);
		throw new Error('Failed to fetch daily downloads');
	});
}

function fetchEventDownloads() {
	return $.ajax({
		url: baseUrlClient+DASHBOARD_CONFIG.API_EVENT_DOWNLOADS,
		type: 'GET',
		dataType: 'json'
	})
	.then(function(response) {
		console.log('Event downloads response:', response);
		
		if (response.status === 'success' && response.data) {
			return response.data;
		} else {
			throw new Error(response.message || 'Invalid response format');
		}
	})
	.fail(function(jqXHR) {
		console.error('Error fetching event downloads:', jqXHR);
		throw new Error('Failed to fetch event downloads');
	});
}

function updateDashboard(homeData, detailData) {
 
	console.log('Updating dashboard with data:', { homeData, detailData });
	
	if (!homeData || !homeData.cards) {
		showError('Invalid dashboard data received');
		return;
	}

	// Update cards with data from API response
	updateDashboardCards(homeData.cards);
	
	// Update last updated timestamp
	updateLastUpdated(homeData.last_updated);
	
	// Update charts if data available
	if (detailData && detailData.daily_downloads) {
		updateDailyDownloadsChart(detailData.daily_downloads);
	}
	
	if (detailData && detailData.event_downloads) {
		updateEventDownloadsChart(detailData.event_downloads);
		updateSummaryStats(detailData);
	}

	// Cache the data
	dashboardState.data = {
		home: homeData,
		detail: detailData
	};
}

function updateDashboardCards(cards) {
	console.log('Updating cards:', cards);
	
	if (!cards || !Array.isArray(cards)) return;

	cards.forEach(card => {
		const value = formatCardValue(card);
		
		switch(card.card_type) {
			case 'events':
				$('.events').text(value);
				break;
			case 'photos':
				$('.all_event_photots').text(value);
				break;
			case 'admin_users':
				$('.admin_users').text(value);
				break;
			case 'registered_users':
				$('.registered_users').text(value);
				break;
			case 'storage':
				$('.storage_used').text(value);
				break;
		}
	});
}

function formatCardValue(card) {
	const count = card.count;
	
	if (card.card_type === 'storage') {
		return typeof count === 'number' ? count.toFixed(2) : count;
	}
	
	if (typeof count === 'number') {
		return count.toLocaleString();
	}
	
	return count;
}

function updateLastUpdated(timestamp) {
	if (!timestamp) return;
	
	const date = moment(timestamp);
	const timeAgo = date.fromNow();
	const formatted = date.format('MMM D, YYYY HH:mm:ss');
	
	$('#lastUpdated').html(
		`<i class="fa fa-check-circle" style="color: #10b981; margin-right: 0.5rem;"></i>` +
		`Last updated ${timeAgo} (${formatted})`
	);
}

function updateDailyDownloadsChart(data) {
	console.log('Updating daily downloads chart:', data);
	
	if (!data || data.length === 0) {
		console.warn('No daily downloads data');
		return;
	}

	const ctx = document.getElementById('dailyDownloadsChart');
	if (!ctx) return;

	// Prepare data
	const labels = data.map(d => moment(d.date).format('MMM D'));
	const values = data.map(d => d.total_downloads);

	// Destroy old chart
	if (dashboardState.charts.daily) {
		dashboardState.charts.daily.destroy();
	}

	// Create new chart
	dashboardState.charts.daily = new Chart(ctx, {
		type: 'line',
		data: {
			labels: labels,
			datasets: [{
				label: 'Daily Downloads',
				data: values,
				borderColor: DASHBOARD_CONFIG.COLORS.primary,
				backgroundColor: `${DASHBOARD_CONFIG.COLORS.primary}15`,
				borderWidth: 2,
				fill: true,
				tension: 0.4,
				pointRadius: 3,
				pointBackgroundColor: DASHBOARD_CONFIG.COLORS.primary,
				pointBorderColor: '#fff',
				pointBorderWidth: 2,
				pointHoverRadius: 5,
			}]
		},
		options: {
			responsive: true,
			maintainAspectRatio: false,
			plugins: {
				legend: {
					display: true,
					position: 'top'
				},
				tooltip: {
					backgroundColor: 'rgba(0, 0, 0, 0.8)',
					padding: 12,
					titleFont: { size: 14, weight: 'bold' },
					bodyFont: { size: 13 },
					callbacks: {
						label: function(context) {
							return `Downloads: ${context.raw.toLocaleString()}`;
						}
					}
				}
			},
			scales: {
				y: {
					beginAtZero: true,
					ticks: {
						callback: function(value) {
							return value.toLocaleString();
						}
					}
				}
			}
		}
	});
}

function updateEventDownloadsChart(data) {
	console.log('Updating event downloads chart:', data);
	
	if (!data || data.length === 0) {
		console.warn('No event downloads data');
		return;
	}

	const ctx = document.getElementById('eventDownloadsChart');
	if (!ctx) return;

	// Sort by downloads descending and take top 10
	const topEvents = data
		.sort((a, b) => b.total_downloads - a.total_downloads)
		.slice(0, 10);

	// Prepare data
	const labels = topEvents.map(e => truncateEventName(e.event_name, 15));
	const downloads = topEvents.map(d => d.total_downloads);

	// Generate colors
	const colors = [
		DASHBOARD_CONFIG.COLORS.primary,
		DASHBOARD_CONFIG.COLORS.success,
		DASHBOARD_CONFIG.COLORS.accent1,
		DASHBOARD_CONFIG.COLORS.accent2,
		DASHBOARD_CONFIG.COLORS.accent3,
		DASHBOARD_CONFIG.COLORS.warning,
		DASHBOARD_CONFIG.COLORS.danger,
		'#06b6d4', '#8b5cf6', '#ec4899'
	];

	// Destroy old chart
	if (dashboardState.charts.events) {
		dashboardState.charts.events.destroy();
	}

	// Create new chart
	dashboardState.charts.events = new Chart(ctx, {
		type: 'bar',
		data: {
			labels: labels,
			datasets: [
				{
					label: 'Downloads',
					data: downloads,
					backgroundColor: colors.slice(0, topEvents.length),
					borderColor: colors.slice(0, topEvents.length),
					borderWidth: 1
				}
			]
		},
		options: {
			responsive: true,
			maintainAspectRatio: false,
			indexAxis: 'y',
			plugins: {
				legend: {
					display: true,
					position: 'top'
				},
				tooltip: {
					backgroundColor: 'rgba(0, 0, 0, 0.8)',
					padding: 12,
					callbacks: {
						label: function(context) {
							return `Downloads: ${context.raw.toLocaleString()}`;
						}
					}
				}
			},
			scales: {
				x: {
					beginAtZero: true,
					ticks: {
						callback: function(value) {
							return value.toLocaleString();
						}
					}
				}
			}
		}
	});
}

function truncateEventName(name, length) {
	if (!name) return 'Unknown';
	return name.length > length ? name.substring(0, length) + '...' : name;
}

function updateSummaryStats(data) {
	console.log('Updating summary stats:', data);
	
	if (!data || !data.daily_downloads || !data.event_downloads) return;

	const dailyData = data.daily_downloads;
	const eventData = data.event_downloads;

	// Total downloads
	const totalDownloads = dailyData.reduce((sum, d) => sum + (d.total_downloads || 0), 0);
	
    $('#totalDownloads').text(totalDownloads.toLocaleString());

	// Average downloads per day
	const avgDownloads = dailyData.length > 0 
		? Math.round(totalDownloads / dailyData.length) 
		: 0;
	$('#avgDownloads').text(avgDownloads.toLocaleString());

	// Peak day
	const peakDay = dailyData.length > 0
		? dailyData.reduce((max, d) => 
			d.total_downloads > max.total_downloads ? d : max
		)
		: null;
	
	if (peakDay) {
		$('#peakDay').text(
			moment(peakDay.date).format('MMM D') + 
			' (' + peakDay.total_downloads.toLocaleString() + ')'
		);
	}

	// Top event
	const topEvent = eventData.length > 0
		? eventData.reduce((max, e) => 
			e.total_downloads > max.total_downloads ? e : max
		)
		: null;
	
	if (topEvent) {
		$('#topEvent').text(truncateEventName(topEvent.event_name, 30));
	}
}

function handleCardClick(cardType) {
	console.log('Card clicked:', cardType);
	
	// Highlight the card
	$('.card').removeClass('active');
	$(`[data-card="${cardType}"]`).addClass('active');
	
	// Scroll to charts
	$('html, body').animate({
		scrollTop: $('.charts-container').offset().top - 100
	}, 500);
}

function showLoadingState() {
   
	// Show spinners on chart titles
	$('#dailyChartLoading, #eventChartLoading').show();
	
	// Disable refresh button
	$('#refreshBtn').prop('disabled', true).css('opacity', 0.6);
}

function hideLoadingState() {
	// Hide spinners
	$('#dailyChartLoading, #eventChartLoading').hide();
	
	// Enable refresh button
	$('#refreshBtn').prop('disabled', false).css('opacity', 1);
}

function showError(message) {
	console.error('Showing error:', message);
	$('#errorText').text(message);
	$('#errorMessage').addClass('show');
	
	// Auto-hide after 5 seconds
	setTimeout(() => {
		hideError();
	}, 5000);
}

function hideError() {
	$('#errorMessage').removeClass('show');
}

function getFromCache(key) {
	const cached = dashboardState.cache[key];
	
	if (!cached) return null;
	
	// Check if cache is expired
	if (Date.now() - cached.timestamp > DASHBOARD_CONFIG.CACHE_TTL) {
		delete dashboardState.cache[key];
		return null;
	}
	
	return cached.data;
}

function setCache(key, data) {
	dashboardState.cache[key] = {
		data: data,
		timestamp: Date.now()
	};
}

function clearCache() {
	dashboardState.cache = {};
}

function formatNumber(num) {
	if (typeof num !== 'number') return num;
	return num.toLocaleString();
}

function formatStorage(bytes) {
	if (typeof bytes !== 'number') return bytes;
	const gb = bytes / (1024 ** 3);
	return gb.toFixed(2);
}

function formatPercent(value, total) {
	if (total === 0) return '0%';
	return ((value / total) * 100).toFixed(1) + '%';
}

$(document).ajaxError(function(event, jqxhr, settings, thrownError) {
	console.error('AJAX Error:', {
		url: settings.url,
		error: thrownError,
		status: jqxhr.status,
		response: jqxhr.responseText
	});
	
	let errorMessage = 'An error occurred loading dashboard data';
	
	if (jqxhr.status === 401) {
		errorMessage = 'Authentication failed. Please log in again.';
	} else if (jqxhr.status === 403) {
		errorMessage = 'You do not have permission to view this dashboard.';
	} else if (jqxhr.status === 404) {
		errorMessage = 'Dashboard API endpoint not found. Check your configuration.';
	} else if (jqxhr.status === 500) {
		errorMessage = 'Server error. Please try again later.';
	}
	
	showError(errorMessage);
});

window.DashboardAPI = {
	refresh: () => {
		clearCache();
		loadDashboardData();
	},
	loadData: loadDashboardData,
	getState: () => dashboardState,
	updateDateRange: (start, end) => {
		dashboardState.startDate = moment(start);
		dashboardState.endDate = moment(end);
		clearCache();
		loadDashboardData();
	}
};