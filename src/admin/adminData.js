export const ADMIN_NAV_ITEMS = [
  {
    key: 'dashboard',
    label: 'Dashboard',
    description: 'Platform overview and system health',
  },
  {
    key: 'accounts',
    label: 'Accounts',
    description: 'Tenant domains, schemas, and subscriptions',
  },
  {
    key: 'packages',
    label: 'Packages',
    description: 'Subscription plans and feature visibility',
  },
  {
    key: 'signupleads',
    label: 'Signup Leads',
    description: 'Pipeline monitoring for incoming signups',
  },
  {
    key: 'users',
    label: 'Users',
    description: 'Main admin users and permission coverage',
  },
];

export const STATUS_COLORS = {
  ACTIVE: 'success',
  AC: 'success',
  PAYMENT_PENDING: 'warning',
  INITIATED: 'warning',
  SCHEDULED: 'info',
  CREATED: 'info',
  FAILED: 'danger',
  EXPIRED: 'danger',
  CANCELLED: 'muted',
  DL: 'muted',
  NA: 'muted',
  SUCCESS: 'success',
};
