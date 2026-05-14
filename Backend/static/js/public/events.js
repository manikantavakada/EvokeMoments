$(function () {
  loadEvents();
});

function loadEvents() {

  const grid = $('#eventsGrid');
  grid.html('<div class="events-empty">Loading your events…</div>');

  $.ajax({
    url: baseUrlClient + 'events/events_tabledata/?datatable=true',
    type: 'POST',
    headers: {
      'X-CSRFToken': getCsrfToken()
    },
    data: {
      draw: 1,
      start: 0,
      length: 50
    },
    success: function (res) {

      const events = res.data || [];
      grid.empty();

      if (!events.length) {
        grid.html(`
          <div class="events-empty">
            📸 No events yet.<br>
            Your memories will appear here.
          </div>
        `);
        return;
      }

      events.forEach(renderEventCard);
    },
    error: eventUserErrorCallBack
  });
}

function renderEventCard(ev) {

  const hasBanner = ev.evnt_banner && ev.evnt_banner.length;
  const bgClass = hasBanner ? '' : 'fallback';
  const bgStyle = hasBanner
    ? `style="background-image:url('${ev.evnt_banner}')"`
    : '';

  const card = `
    <div class="event-card" data-id="${ev.evnt_id}" role="gridcell">
      <div class="event-image ${bgClass}" ${bgStyle}>
        <div class="event-date-badge">
          ${formatDate(ev.evnt_start)}
          ${ev.evnt_end ? ` – ${formatDate(ev.evnt_end)}` : ''}
        </div>
      </div>
      <div class="event-content">
        <div class="event-name">${escapeHtml(ev.evnt_name)}</div>
        <div class="event-stats">
          <div class="stat-item">
            <svg class="stat-icon-svg" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
              <circle cx="12" cy="13" r="4"></circle>
            </svg>
            <span class="stat-text">${ev.photo_count || 0} Photos</span>
          </div>
        </div>
        <button class="event-cta-btn">View Photos</button>
      </div>
    </div>
  `;

  $('#eventsGrid').append(card);
}

$(document).on('click', '.event-card, .event-cta-btn', function (e) {
  e.stopPropagation();
  const eventId = $(this).closest('.event-card').data('id');
  localStorage.setItem('attendee_event_id', eventId);
  window.location.href = `/eventuser/attendeedevents/${eventId}/`;
});

/* Helpers */

function formatDate(dateStr) {
  if (!dateStr) return '';
  return new Date(dateStr).toDateString();
}

function escapeHtml(text) {
  return $('<div>').text(text).html();
}
