# apps/console/constants.py

DEFAULT_ADMIN_MENU = [
    {
        'code': 'DASHBOARD',
        'name': 'Dashboard',
        'link': 'dashboard',
        'icon': 'dashboard.png',
        'inct_icon' : 'dashboard_inct.png'
    },
    {
        'code': 'SIGNUPLEADS',
        'name': 'Signup Leads',
        'link': 'signupleads',
        'icon': 'signupleads.png',
        'inct_icon' : 'signupleads_intv.png'
    },
    {
        'code': 'MASTERENTRY',
        'name': 'Master Entry',
        'link': 'masterentry',
        'icon': 'masterentry_inct.png',
        'inct_icon' : 'masterentry.png',
        'subMenu': [
            {
                'code': 'PACKAGES', 
                'name': 'Packages', 
                'link': 'packages'
            }
        ]
    },
    {
        'code': 'SECURITY',
        'name': 'Security',
        'link': 'security',
        'icon': 'security',
        'icon': 'security_inct.png',
        'inct_icon' : 'security.png',
        'subMenu': [
            
            {
                'code': 'ACCOUNTS', 
                'name': 'Accounts', 
                'link': 'accounts',
                'icon': 'accounts.png',
                'inct_icon' : 'accounts_inct.png'
            },
            {
                'code': 'USERS',
                'name': 'Users',
                'link': 'users',
                'icon': 'security.png',
                'inct_icon' : 'security_inct.png'
            },
        ]
    }
]

DEFAULT_TANENT_MENU = [
    {
        'code': 'DASHBOARD',
        'name': 'Dashboard',
        'link': 'dashboard',
        'icon': 'dashboard_inct.png',
        'inct_icon' : 'dashboard.png'
    },
    {
        'code': 'EVENTS',
        'name': 'Events',
        'link': 'events',
        'icon': 'events_intv.png',
        'inct_icon' : 'events.png'
    },
    {
        'code': 'PHOTOS',
        'name': 'Photos',
        'link': 'photos',
        'icon': 'photos_intv.png',
        'inct_icon' : 'photos.png'
    },
    {
        'code': 'REGISTEREDUSERS',
        'name': 'Registered Users',
        'link': 'registeredusers',
        'icon': 'registeredusers_intv.png',
        'inct_icon' : 'registeredusers.png'
    },
    {
        'code': 'SUBSCRIPTIONS',
        'name': 'Subscriptions',
        'link': 'subscriptions',
        'icon': 'subscriptions_intv.png',
        'inct_icon' : 'subscriptions.png'
    },
    {
        'code': 'NOTIFICATIONS',
        'name': 'Notifications',
        'link': 'notifications',
        'icon': 'notifications_intv.png',
        'inct_icon' : 'notifications.png'
    },
    {
        'code': 'MASTERENTRY',
        'name': 'Master Entry',
        'link': 'master_entry',
        'icon': 'master_entry_inct.png',
        'inct_icon' : 'master_entry.png',
        'subMenu': [
            {
                'code': 'PHOTOCATEGORIES',
                'name': 'Photo Categories',
                'link': 'photo_categories',
                'icon': 'photo_categories_intv.png',
                'inct_icon' : 'photo_categories.png'
            }]
    },
    {
        'code': 'SECURITY',
        'name': 'Security',
        'link': 'security',
        'icon': 'security',
        'icon': 'security_inct.png',
        'inct_icon' : 'security.png',
        'subMenu': [
            {
                'code': 'USERS',
                'name': 'Users',
                'link': 'users',
                'icon': 'security.png',
                'inct_icon' : 'security_inct.png'
            }]
    },
    

]
