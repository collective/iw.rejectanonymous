from iw.rejectanonymous import IPrivateSite
from iw.rejectanonymous import REQUIRED_ROLES_PROPERTY
from iw.rejectanonymous import getRequiredRoles
from zope.interface import alsoProvides
from zope.interface import noLongerProvides


def get_private_site(portal):
    return IPrivateSite.providedBy(portal)


def set_private_site(portal, value):
    operator = value and alsoProvides or noLongerProvides
    operator(portal, IPrivateSite)


def get_required_roles(portal):
    return getRequiredRoles(portal)


def set_required_roles(portal, roles):
    """Set the roles an authenticated user needs (any of them) to access the
    private site. An empty sequence accepts any authenticated user.
    """
    roles = tuple(role for role in roles if role)
    if portal.hasProperty(REQUIRED_ROLES_PROPERTY):
        portal._updateProperty(REQUIRED_ROLES_PROPERTY, roles)
    else:
        portal._setProperty(REQUIRED_ROLES_PROPERTY, roles, 'lines')
