# -*- coding: utf-8 -*-
# Copyright (C)2007 Ingeniweb

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.

# You should have received a copy of the GNU General Public License
# along with this program; see the file COPYING. If not, write to the
# Free Software Foundation, Inc., 675 Mass Ave, Cambridge, MA 02139, USA.
"""rejectanonymous initialization"""
from AccessControl import getSecurityManager
from Acquisition import aq_base
from Acquisition import aq_get
from zExceptions import Unauthorized
from zope.interface import Interface

try:
    from plone import restapi

    HAS_RESTAPI = True
except ImportError:
    HAS_RESTAPI = False


class IPrivateSite(Interface):
    """Marker for sites requiring login"""


valid_ids = frozenset((
    'login', 'login_form', 'require_login',
    'mail_password_form', 'mail_password', 'contact-info', 'pwreset_form', 'pwreset_finish',
    'login.js', 'config.js', 'plonejsi18n', 'less-variables.js',
    'favicon.ico', 'logo.jpg', 'logo.png', 'spinner.gif',
    'custom.css',
    '@@login', '@@login_form', '@@ok',
))

if HAS_RESTAPI:
    valid_ids = valid_ids.union(('reset-password', '@login', '@login-renew', '@logout'))

valid_subparts = frozenset((
    'portal_css', 'portal_javascripts', 'passwordreset', 'portal_kss'
))

valid_subpart_prefixes = frozenset(('++resource++', '++theme++', '++plone++',
    '++unique++', '++webresource++',
))

# Name of the ``lines`` property of the portal holding the roles required to
# authenticated users. Empty or missing: any authenticated user is accepted.
REQUIRED_ROLES_PROPERTY = 'rejectanonymous_required_roles'

# Roles that are always accepted when required roles are configured, so that
# site administrators cannot lock themselves out.
bypass_roles = frozenset(('Manager', 'Site Administrator'))

# Ids published to authenticated users lacking the required roles, in addition
# to ``valid_ids``: they must be able to see why they are rejected and to log
# out (Plone 4 skin names and Plone 5.2+ view names).
valid_ids_authenticated = frozenset((
    'insufficient_privileges', 'insufficient-privileges',
    '@@insufficient-privileges',
    'logout', '@@logout', 'logged_out', 'logged-out', '@@logged-out',
))


# Customization functions
def addValidIds(*new_ids):
    """A customized Plone site may need to publish other ids as resources
    of the login process. The policy or third party component just need to
    use this function for this to happen.

    :param new_ids: one or more ids
    """
    global valid_ids
    valid_ids |= set(new_ids)
    return


def addValidSubparts(*new_subparts):
    """A customized Plone site may need to publish other subparts for resources
    of the login process. The policy or third party component just need to
    use this function for this to happen.

    :param new_subparts: one or more traversal ids
    """
    global valid_subparts
    valid_subparts |= set(new_subparts)
    return


def addValidSubpartPrefixes(*new_prefixes):
    """A customized Plone site may need to publish other subpart prefixes for
    resources of the login process. The policy or third party component just
    need to use this function for this to happen.

    :param new_subparts: one or more traversal ids
    """
    global valid_subpart_prefixes
    valid_subpart_prefixes |= set(new_prefixes)


def addValidAuthenticatedIds(*new_ids):
    """Ids published to authenticated users that lack the required roles,
    in addition to the ids published to anonymous users.

    :param new_ids: one or more ids
    """
    global valid_ids_authenticated
    valid_ids_authenticated |= set(new_ids)


# Utilities
def isAnonymousUser():
    u = getSecurityManager().getUser()
    return (u is None or u.getUserName() == 'Anonymous User')


def getPortalLogoId(portal):
    props = aq_get(portal, 'base_properties', None)
    return props is not None and props.getProperty('logoName', '') or ''


def getRequiredRoles(portal):
    """Roles an authenticated user needs (any of them) to access the site.
    Read without acquisition, so that only the portal's own property counts.
    """
    roles = getattr(aq_base(portal), REQUIRED_ROLES_PROPERTY, None) or ()
    return tuple(role for role in roles if role)


def hasRequiredRole(portal):
    """True if no role is required, or if the current user has one of the
    required roles (or a bypass role) on the portal: global roles, roles
    granted through groups and local roles on the portal all count.
    """
    required = getRequiredRoles(portal)
    if not required:
        return True
    user = getSecurityManager().getUser()
    return bool(user.has_role(required + tuple(bypass_roles), portal))


def isPublishedToAll(portal, request, extra_ids=()):
    """True if the requested resource is part of the login process and
    must be published to users that are otherwise rejected.
    """
    url = request.physicalPathFromURL(request['URL'])
    if url and url[-1] == 'index_html':
        url.pop()
    if not url:
        return True
    item_id = url[-1]
    return (
        item_id in valid_ids
        or item_id in extra_ids
        or item_id == getPortalLogoId(portal)
        or any(path in valid_subparts for path in url)
        or any(path.startswith(prefix)
               for path in url for prefix in valid_subpart_prefixes)
    )


def rejectAnonymous(portal, request):
    if request['REQUEST_METHOD'] == 'OPTIONS':
        return
    if isAnonymousUser():
        if not isPublishedToAll(portal, request):
            raise Unauthorized("Anonymous rejected")
    elif not hasRequiredRole(portal):
        if not isPublishedToAll(portal, request, valid_ids_authenticated):
            raise Unauthorized("Required role missing")


def insertRejectAnonymousHook(portal, event):
    """ """
    try:
        event.request.post_traverse(rejectAnonymous, (portal, event.request))
    except RuntimeError:
        # Make this work in a testrunner
        pass


try:
    import plone.app.controlpanel
except ImportError:
    pass
else:
    import plonecontrolpanel
