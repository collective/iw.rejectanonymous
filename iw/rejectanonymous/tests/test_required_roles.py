# -*- coding: utf-8 -*-
"""Unit tests for the access check, roles required to authenticated users
included. They need Zope only, not a Plone site.
"""
import unittest

from AccessControl.SecurityManagement import newSecurityManager
from AccessControl.SecurityManagement import noSecurityManager
from AccessControl.SpecialUsers import nobody
from AccessControl.users import SimpleUser
from OFS.Folder import Folder
from Testing.makerequest import makerequest
from zExceptions import Unauthorized

import iw.rejectanonymous
from iw.rejectanonymous import rejectAnonymous
from iw.rejectanonymous import utils


class RejectAnonymousTests(unittest.TestCase):

    def setUp(self):
        self._saved_ids = iw.rejectanonymous.valid_ids_authenticated
        root = Folder('')
        root._setObject('plone', Folder('plone'))
        self.app = makerequest(root)
        self.portal = self.app.plone
        self.request = self.app.REQUEST

    def tearDown(self):
        iw.rejectanonymous.valid_ids_authenticated = self._saved_ids
        noSecurityManager()

    def login(self, roles=(), name='bob'):
        newSecurityManager(None, SimpleUser(name, '', list(roles), []))

    def check(self, path, method='GET'):
        """Run the hook on http://nohost/plone/<path>; True if published."""
        self.request.other['URL'] = 'http://nohost/plone/' + path
        self.request.environ['REQUEST_METHOD'] = method
        try:
            rejectAnonymous(self.portal, self.request)
        except Unauthorized:
            return False
        return True

    # Anonymous users: behaviour unchanged

    def test_anonymous_rejected(self):
        newSecurityManager(None, nobody)
        self.assertFalse(self.check('news'))
        self.assertFalse(self.check('news/index_html'))

    def test_anonymous_login_resources_published(self):
        newSecurityManager(None, nobody)
        self.assertTrue(self.check('login_form'))
        self.assertTrue(self.check('login_form/index_html'))
        self.assertTrue(self.check('portal_css/some.css'))
        self.assertTrue(self.check('++plone++static/plone.js'))

    def test_anonymous_cannot_reach_insufficient_privileges(self):
        newSecurityManager(None, nobody)
        self.assertFalse(self.check('insufficient-privileges'))

    def test_options_never_rejected(self):
        newSecurityManager(None, nobody)
        self.assertTrue(self.check('news', method='OPTIONS'))

    # Authenticated users

    def test_no_required_roles_accepts_any_authenticated(self):
        self.login()
        self.assertTrue(self.check('news'))

    def test_user_with_required_role_accepted(self):
        utils.set_required_roles(self.portal, ['Reviewer', 'Editor'])
        self.login(['Editor'])
        self.assertTrue(self.check('news'))

    def test_user_without_required_role_rejected(self):
        utils.set_required_roles(self.portal, ['Reviewer'])
        self.login(['Member'])
        self.assertFalse(self.check('news'))
        self.assertFalse(self.check('news/index_html'))

    def test_user_without_required_role_can_log_out(self):
        utils.set_required_roles(self.portal, ['Reviewer'])
        self.login(['Member'])
        for path in ('insufficient-privileges', '@@insufficient-privileges',
                     'insufficient_privileges', 'logout', '@@logout',
                     'logged-out', 'login', 'require_login',
                     '++plone++static/plone.js'):
            self.assertTrue(self.check(path), path)

    def test_bypass_roles_accepted(self):
        utils.set_required_roles(self.portal, ['Reviewer'])
        self.login(['Manager'])
        self.assertTrue(self.check('news'))
        self.login(['Site Administrator'])
        self.assertTrue(self.check('news'))

    def test_local_role_on_portal_accepted(self):
        utils.set_required_roles(self.portal, ['Reviewer'])
        self.portal.manage_setLocalRoles('bob', ['Reviewer'])
        self.login(['Member'], name='bob')
        self.assertTrue(self.check('news'))
        self.login(['Member'], name='alice')
        self.assertFalse(self.check('news'))

    def test_add_valid_authenticated_ids(self):
        utils.set_required_roles(self.portal, ['Reviewer'])
        self.login(['Member'])
        self.assertFalse(self.check('help'))
        iw.rejectanonymous.addValidAuthenticatedIds('help')
        self.assertTrue(self.check('help'))
        # still not published to anonymous users
        newSecurityManager(None, nobody)
        self.assertFalse(self.check('help'))

    # Configuration

    def test_required_roles_property(self):
        self.assertEqual(utils.get_required_roles(self.portal), ())
        utils.set_required_roles(self.portal, ['Reviewer', '', 'Editor'])
        self.assertEqual(utils.get_required_roles(self.portal),
                         ('Reviewer', 'Editor'))
        self.assertEqual(self.portal.getPropertyType(
            iw.rejectanonymous.REQUIRED_ROLES_PROPERTY), 'lines')
        utils.set_required_roles(self.portal, [])
        self.assertEqual(utils.get_required_roles(self.portal), ())

    def test_required_roles_not_acquired(self):
        root = self.portal.aq_parent
        utils.set_required_roles(root, ['Reviewer'])
        self.assertEqual(utils.get_required_roles(self.portal), ())


def test_suite():
    return unittest.defaultTestLoader.loadTestsFromName(__name__)
