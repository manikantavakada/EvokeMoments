import { useEffect, useState } from 'react';
import { clientApi } from '../api';

const DAY_MS = 24 * 60 * 60 * 1000;

const RANGE_PRESETS = [
  { key: '7d', label: 'Last 7 Days', days: 7 },
  { key: '30d', label: 'Last 30 Days', days: 30 },
  { key: '90d', label: 'Last 90 Days', days: 90 },
  { key: '365d', label: 'Last 12 Months', days: 365 },
];

const CARD_META = {
  events: {
    label: 'Events',
    description: 'Total number of events created in your account.',
    action: 'View events',
    route: 'events',
    icon: 'EV',
  },
  photos: {
    label: 'Photos',
    description: 'Total photos uploaded across all events.',
    action: 'View photos',
    route: 'photos',
    icon: 'PH',
  },
  admin_users: {
    label: 'Admin Users',
    description: 'Total administrators managing events.',
    action: 'Manage admins',
    route: 'users',
    icon: 'AU',
  },
  registered_users: {
    label: 'Registered Users',
    description: 'Total users registered across events.',
    action: 'View users',
    route: 'registeredusers',
    icon: 'RU',
  },
  storage: {
    label: 'Storage Used',
    description: 'Current tenant storage consumption.',
    action: 'View subscriptions',
    route: 'subscriptions',
    icon: 'ST',
    unit: 'GB',
  },
};

function formatDateInput(date) {
  return date.toISOString().slice(0, 10);
}

function buildRange(days) {
  const end = new Date();
  const start = new Date(end.getTime() - (days - 1) * DAY_MS);

  return {
    preset: `${days}d`,
    start: formatDateInput(start),
    end: formatDateInput(end),
  };
}

function formatNumber(value) {
  return new Intl.NumberFormat('en-IN').format(Number(value || 0));
}

function formatCompactDate(dateString) {
  if (!dateString) return '-';

  return new Intl.DateTimeFormat('en-IN', {
    month: 'short',
    day: 'numeric',
  }).format(new Date(dateString));
}

function formatDateTime(dateString) {
  if (!dateString) return '-';

  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(dateString));
}

function formatRelativeTime(dateString) {
  if (!dateString) return '-';

  const diffMs = new Date(dateString).getTime() - Date.now();
  const minutes = Math.round(diffMs / (60 * 1000));

  if (Math.abs(minutes) < 60) {
    return new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(
      minutes,
      'minute'
    );
  }

  const hours = Math.round(minutes / 60);
  if (Math.abs(hours) < 24) {
    return new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(hours, 'hour');
  }

  const days = Math.round(hours / 24);
  return new Intl.RelativeTimeFormat('en', { numeric: 'auto' }).format(days, 'day');
}

function getRangeDays(start, end) {
  const startDate = new Date(start);
  const endDate = new Date(end);
  const diff = Math.round((endDate.getTime() - startDate.getTime()) / DAY_MS) + 1;

  if (!Number.isFinite(diff) || diff < 1) {
    return 1;
  }

  return Math.min(diff, 365);
}

function buildLineChartPath(points, width, height) {
  if (!points.length) return '';

  const maxValue = Math.max(...points.map((point) => point.total_downloads), 1);
  const stepX = points.length === 1 ? 0 : width / (points.length - 1);

  return points
    .map((point, index) => {
      const x = index * stepX;
      const y = height - (point.total_downloads / maxValue) * height;
      return `${index === 0 ? 'M' : 'L'} ${x} ${y}`;
    })
    .join(' ');
}

function buildAreaChartPath(points, width, height) {
  if (!points.length) return '';

  const linePath = buildLineChartPath(points, width, height);
  return `${linePath} L ${width} ${height} L 0 ${height} Z`;
}

function DashboardCard({ card, onNavigate }) {
  const meta = CARD_META[card.card_type] || {
    label: card.label,
    description: 'Dashboard metric',
    action: 'Open',
    route: 'dashboard',
    icon: 'EM',
  };

  const unit = card.unit || meta.unit || '';
  const count =
    typeof card.count === 'number' ? formatNumber(card.count) : String(card.count || 0);

  return (
    <button
      type="button"
      className="tenant-card-shell admin-reveal tenant-card-button"
      onClick={() => onNavigate?.(meta.route || 'dashboard')}
    >
      <div className="tenant-card-core">
        <div className="tenant-card-head">
          <div>
            <span className="tenant-card-icon">{meta.icon}</span>
            <h3>{meta.label}</h3>
          </div>
          <strong>
            {count}
            {unit ? <small>{unit}</small> : null}
          </strong>
        </div>
        <p>{meta.description}</p>
        <span className="tenant-card-link">{meta.action}</span>
      </div>
    </button>
  );
}

function DailyDownloadsChart({ points }) {
  const chartPoints = points.slice(-14);
  const width = 640;
  const height = 220;
  const path = buildLineChartPath(chartPoints, width, height);
  const areaPath = buildAreaChartPath(chartPoints, width, height);
  const maxValue = Math.max(...chartPoints.map((point) => point.total_downloads), 1);

  return (
    <section className="chart-panel admin-reveal">
      <div className="chart-panel-head">
        <div>
          <div className="page-eyebrow">Photo Downloads</div>
          <h3>Day Wise Trend</h3>
        </div>
        <span>{formatNumber(maxValue)} peak</span>
      </div>

      {chartPoints.length ? (
        <>
          <svg
            className="chart-canvas"
            viewBox={`0 0 ${width} ${height + 28}`}
            role="img"
            aria-label="Daily download trend"
          >
            <defs>
              <linearGradient id="dailyDownloadsFill" x1="0" x2="0" y1="0" y2="1">
                <stop offset="0%" stopColor="rgba(187, 90, 52, 0.32)" />
                <stop offset="100%" stopColor="rgba(187, 90, 52, 0.04)" />
              </linearGradient>
            </defs>
            <path d={areaPath} fill="url(#dailyDownloadsFill)" />
            <path d={path} fill="none" stroke="#bb5a34" strokeWidth="4" strokeLinecap="round" />
            {chartPoints.map((point, index) => {
              const x = chartPoints.length === 1 ? width / 2 : (index * width) / (chartPoints.length - 1);
              const y = height - (point.total_downloads / maxValue) * height;

              return (
                <g key={point.date}>
                  <circle cx={x} cy={y} r="5" fill="#fffaf4" stroke="#bb5a34" strokeWidth="3" />
                  <text x={x} y={height + 22} textAnchor="middle">
                    {formatCompactDate(point.date)}
                  </text>
                </g>
              );
            })}
          </svg>

          <div className="chart-footnote">
            Showing the latest {chartPoints.length} points from the selected range.
          </div>
        </>
      ) : (
        <div className="chart-empty">No download activity recorded for this period.</div>
      )}
    </section>
  );
}

function EventDownloadsChart({ points }) {
  const topEvents = [...points]
    .sort((left, right) => right.total_downloads - left.total_downloads)
    .slice(0, 8);
  const maxValue = Math.max(...topEvents.map((point) => point.total_downloads), 1);

  return (
    <section className="chart-panel admin-reveal">
      <div className="chart-panel-head">
        <div>
          <div className="page-eyebrow">Photo Downloads</div>
          <h3>Event Wise Ranking</h3>
        </div>
        <span>Top {topEvents.length || 0}</span>
      </div>

      {topEvents.length ? (
        <div className="event-bars">
          {topEvents.map((event) => (
            <div className="event-bar-row" key={`${event.event_id}-${event.event_name}`}>
              <div className="event-bar-copy">
                <strong>{event.event_name}</strong>
                <span>{formatNumber(event.total_photos || 0)} photos</span>
              </div>
              <div className="event-bar-track">
                <div
                  className="event-bar-fill"
                  style={{
                    width: `${Math.max((event.total_downloads / maxValue) * 100, 8)}%`,
                  }}
                />
              </div>
              <strong className="event-bar-value">{formatNumber(event.total_downloads)}</strong>
            </div>
          ))}
        </div>
      ) : (
        <div className="chart-empty">No event download analytics are available yet.</div>
      )}
    </section>
  );
}

export default function DashboardPage({ onNavigate }) {
  const [range, setRange] = useState(() => buildRange(30));
  const [reloadToken, setReloadToken] = useState(0);
  const [state, setState] = useState({
    loading: true,
    refreshing: false,
    error: '',
    counts: null,
    detail: null,
  });

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      const params = {
        fromDate: range.start,
        toDate: range.end,
        days: getRangeDays(range.start, range.end),
      };

      setState((current) => ({
        ...current,
        loading: current.counts === null,
        refreshing: current.counts !== null,
        error: '',
      }));

      try {
        const [countsResponse, detailResponse] = await Promise.all([
          clientApi.getDashboardCounts(params),
          clientApi.getDashboardDetail(params),
        ]);

        if (!active) return;

        setState({
          loading: false,
          refreshing: false,
          error: '',
          counts: countsResponse?.data || null,
          detail: detailResponse?.data || null,
        });
      } catch (error) {
        if (!active) return;

        setState((current) => ({
          ...current,
          loading: false,
          refreshing: false,
          error: error.message || 'Unable to load the dashboard.',
        }));
      }
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, [range.end, range.start, reloadToken]);

  const cards = state.counts?.cards || state.detail?.cards || [];
  const lastUpdated = state.counts?.last_updated || state.detail?.last_updated;
  const dailyDownloads = state.detail?.daily_downloads || [];
  const eventDownloads = state.detail?.event_downloads || [];

  const totalDownloads = dailyDownloads.reduce(
    (sum, entry) => sum + Number(entry.total_downloads || 0),
    0
  );
  const avgDownloads = dailyDownloads.length
    ? Math.round(totalDownloads / dailyDownloads.length)
    : 0;
  const peakDay = dailyDownloads.reduce(
    (best, entry) =>
      !best || entry.total_downloads > best.total_downloads ? entry : best,
    null
  );
  const topEvent = eventDownloads.reduce(
    (best, entry) =>
      !best || entry.total_downloads > best.total_downloads ? entry : best,
    null
  );

  const handlePresetChange = (preset) => {
    const selected = RANGE_PRESETS.find((item) => item.key === preset);
    if (!selected) return;
    setRange(buildRange(selected.days));
  };

  const handleDateChange = (key, value) => {
    setRange((current) => ({
      ...current,
      preset: 'custom',
      [key]: value,
    }));
  };

  return (
    <div className="page-stack tenant-dashboard-stack">
      <section className="tenant-page-head admin-reveal">
        <h1>Dashboard</h1>
        <button
          type="button"
          className="tenant-refresh-button"
          onClick={() => setReloadToken((value) => value + 1)}
          disabled={state.loading || state.refreshing}
        >
          {state.refreshing ? 'Refreshing...' : 'Refresh'}
        </button>
      </section>

      {state.error ? <div className="error-banner">{state.error}</div> : null}

      <section className="tenant-filter-shell admin-reveal">
        <div className="tenant-filter-core">
          <div className="tenant-filter-topline">
            <div>
              <div className="page-eyebrow">Date Range</div>
              <h3>Filter dashboard activity</h3>
            </div>
            <div className="tenant-last-updated">
              <strong>Last updated</strong>
              <span>
                {lastUpdated
                  ? `${formatRelativeTime(lastUpdated)} · ${formatDateTime(lastUpdated)}`
                  : 'Waiting for live data'}
              </span>
            </div>
          </div>

          <div className="tenant-preset-row">
            {RANGE_PRESETS.map((preset) => (
              <button
                key={preset.key}
                type="button"
                className={`tenant-preset-chip${range.preset === preset.key ? ' active' : ''}`}
                onClick={() => handlePresetChange(preset.key)}
              >
                {preset.label}
              </button>
            ))}
          </div>

          <div className="tenant-date-grid">
            <label className="filter-field">
              <span>Start date</span>
              <input
                type="date"
                value={range.start}
                max={range.end}
                onChange={(event) => handleDateChange('start', event.target.value)}
              />
            </label>
            <label className="filter-field">
              <span>End date</span>
              <input
                type="date"
                value={range.end}
                min={range.start}
                max={formatDateInput(new Date())}
                onChange={(event) => handleDateChange('end', event.target.value)}
              />
            </label>
          </div>
        </div>
      </section>

      <div className="tenant-card-grid">
        {cards.map((card) => (
          <DashboardCard key={card.card_type} card={card} onNavigate={onNavigate} />
        ))}
      </div>

      <div className="tenant-chart-grid">
        <DailyDownloadsChart points={dailyDownloads} />
        <EventDownloadsChart points={eventDownloads} />
      </div>

      <section className="tenant-summary-shell admin-reveal">
        <div className="tenant-summary-core">
          <div className="tenant-summary-head">
            <div className="page-eyebrow">Summary Statistics</div>
            <h3>Performance at a glance</h3>
          </div>

          <div className="tenant-summary-grid">
            <article>
              <span>Total Downloads</span>
              <strong>{state.loading ? '...' : formatNumber(totalDownloads)}</strong>
            </article>
            <article>
              <span>Avg Downloads / Day</span>
              <strong>{state.loading ? '...' : formatNumber(avgDownloads)}</strong>
            </article>
            <article>
              <span>Peak Day</span>
              <strong>
                {peakDay
                  ? `${formatCompactDate(peakDay.date)} (${formatNumber(peakDay.total_downloads)})`
                  : '-'}
              </strong>
            </article>
            <article>
              <span>Most Downloaded Event</span>
              <strong>{topEvent?.event_name || '-'}</strong>
            </article>
          </div>
        </div>
      </section>
    </div>
  );
}
