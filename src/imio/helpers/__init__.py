# -*- coding: utf-8 -*-
from datetime import date
from datetime import datetime
from imio.helpers.cache import get_cachekey_volatile
from plone import api
from plone.memoize import ram as pmram
from plone.memoize import volatile
from Products.PlonePAS.plugins.role import GroupAwareRoleManager
from Products.PlonePAS.tools.groups import GroupsTool
from Products.PluggableAuthService.PluggableAuthService import PluggableAuthService
from zope.annotation.interfaces import IAnnotations
from zope.globalrequest import getRequest
from zope.i18nmessageid import MessageFactory

import logging
import os


try:
    from importlib.metadata import distribution
    from importlib.metadata import PackageNotFoundError
except ImportError:  # Python 2
    from pkg_resources import DistributionNotFound as PackageNotFoundError
    from pkg_resources import get_distribution as distribution

try:
    from urlparse import urlparse
except ImportError:
    from urllib.parse import urlparse


_ = MessageFactory("imio.helpers")
logger = logging.getLogger("imio.helpers")

HAS_PLONE_4 = api.env.plone_version().startswith("4")
HAS_PLONE_5 = api.env.plone_version().startswith("5")
HAS_PLONE_5_1 = api.env.plone_version() > "5.1"
HAS_PLONE_5_2 = api.env.plone_version() > "5.2"
HAS_PLONE_5_AND_MORE = int(api.env.plone_version()[0]) >= 5
HAS_PLONE_6_AND_MORE = int(api.env.plone_version()[0]) >= 6
PLONE_MAJOR_VERSION = int(api.env.plone_version()[0])

EMPTY_TITLE = "No value"
EMPTY_STRING = "__empty_string__"
EMPTY_DATE = date(1950, 1, 1)
EMPTY_DATE_IN_SOLR = datetime(1950, 1, 1, 0, 0)
EMPTY_DATETIME = datetime(1950, 1, 1, 12, 0)

# keycloak auth token configuration
# attribute name on the portal to store keycloak auth token
AUTH_INFOS_ATTR = "keycloak_auth_infos"
SSO_APPS_URL = os.getenv('SSO_APPS_URL', '')
SSO_APPS_CLIENT_ID = os.getenv('SSO_APPS_CLIENT_ID')
SSO_APPS_CLIENT_SECRET = os.getenv('SSO_APPS_CLIENT_SECRET')
SSO_APPS_USER_USERNAME = os.getenv('SSO_APPS_USER_USERNAME')
SSO_APPS_USER_PASSWORD = os.getenv('SSO_APPS_USER_PASSWORD')

sso_apps_realm = (urlparse(SSO_APPS_URL).path.split('/')[2]
                  if SSO_APPS_URL and len(urlparse(SSO_APPS_URL).path.split('/')) > 2 else 'sso-apps')
SSO_APPS_REALM_URL = urlparse(SSO_APPS_URL)._replace(path='/realms/{}'.format(sso_apps_realm)).geturl()
SSO_APPS_TOKEN_URL = urlparse(SSO_APPS_URL)._replace(
    path='/realms/{}/protocol/openid-connect/token'.format(sso_apps_realm)).geturl()
SSO_APPS_CERTS_URL = urlparse(SSO_APPS_URL)._replace(
    path='/realms/{}/protocol/openid-connect/certs'.format(sso_apps_realm)).geturl()
SSO_APPS_AUDIENCE = os.getenv('SSO_APPS_AUDIENCE', 'account')
SSO_APPS_ALGORITHM = os.getenv('SSO_APPS_ALGORITHM', 'RS256')


def has_distribution(name):
    """Tell if the distribution is installed."""
    try:
        distribution(name)
    except PackageNotFoundError:
        return False
    return True


HAS_FTW_LABELS = has_distribution("ftw.labels")


if HAS_FTW_LABELS:

    from ftw.labels import indexer as ftw_indexer
    from ftw.labels.interfaces import ILabelSupport
    from plone.indexer.decorator import indexer

    ftw_indexer.__old_labels = ftw_indexer.labels

    @indexer(ILabelSupport)
    def labels(obj):
        original_labels = ftw_indexer.__old_labels(obj)()
        # add EMPTY_STRING if no selected global labels
        # ftw.labels returns ['_'] when no global/personal labels at all
        # personal labels are indexed as ["pers-label", "username:pers-label"]
        pers_labels = [ol.split(':')[1] for ol in original_labels if ':' in ol]
        if original_labels == ['_'] or \
           not [ol for ol in original_labels
                if ':' not in ol and ol not in pers_labels]:
            original_labels.append(EMPTY_STRING)
        return original_labels

    ftw_indexer.labels = labels

# Update collective.documentviewer convertable types
try:
    from collective.documentviewer import config
    from collective.documentviewer.interfaces import IGlobalDocumentViewerSettings
    from zope.schema.vocabulary import SimpleTerm
    from zope.schema.vocabulary import SimpleVocabulary

    # modify in place: other modules already hold references to these dicts
    new_conv_types = config.CONVERTABLE_TYPES
    new_conv_types["word"] = config.DocType(u"Word Document", ("docx",))
    new_conv_types["word_old"] = config.DocType(u"Old Word Document", ("doc", "dot", "wiz"))
    new_conv_types["odt"] = config.DocType(u"Libre Office Document", ("odt",))
    new_conv_types["odt_old"] = config.DocType(u"Old Libre Office Document", ("sxw", "wpd", "vor", "sdw"))
    new_conv_types["excel"] = config.DocType(u"Excel File", ("xlsx",))
    new_conv_types["excel_old"] = config.DocType(u"Old Excel File", ("xls", "xlt"))
    new_conv_types["ods"] = config.DocType(u"Libre Office Sheet", ("ods", "csv"))
    new_conv_types["ods_old"] = config.DocType(u"Old Libre Office Sheet", ("wks",))
    new_conv_types["ppt"] = config.DocType(u"Powerpoint", ("pptx",))
    new_conv_types["ppt_old"] = config.DocType(u"Old Powerpoint", ("ppt", "pps", "ppa", "pwz"))
    new_conv_types["odp"] = config.DocType(u"Libre Office Presentation", ("odp",))
    new_conv_types["odp_old"] = config.DocType(u"Old Libre Office Presentation", ("sxi",))
    config.EXTENSION_TO_ID_MAPPING.clear()
    for type_id, doc in new_conv_types.items():
        for ext in doc.extensions:
            config.EXTENSION_TO_ID_MAPPING[ext] = type_id
    # vocabulary was built at import time with the old types
    IGlobalDocumentViewerSettings["auto_layout_file_types"].value_type.vocabulary = SimpleVocabulary(
        [SimpleTerm(tid, tid, doc.name) for tid, doc in new_conv_types.items()])
except ImportError:
    pass


def GroupsTool__getGroupsForPrincipal_cachekey(method, self, principal):
    req = getRequest()
    if req is None:
        raise pmram.DontCache
    date = get_cachekey_volatile("_users_groups_value")
    return date, principal and principal.getId()


def GroupAwareRoleManager__getRolesForPrincipal_cachekey(method, self, principal, request=None):
    req = request or getRequest()
    # if req is None:
    #     raise pmram.DontCache
    date = get_cachekey_volatile("_users_groups_value")
    return (
        date,
        principal and principal.getId(),
        repr(req),
        req and (req.get("__ignore_direct_roles__", False), req.get("__ignore_group_roles__", False)) or (None, None),
    )


def PluggableAuthService__getGroupsForPrincipal_cachekey(method, self, principal, request=None, **kwargs):
    req = request or getRequest()
    if req is None:
        raise pmram.DontCache
    try:
        date = get_cachekey_volatile("_users_groups_value")
    except api.portal.CannotGetPortalError:
        raise pmram.DontCache
    return date, principal and principal.getId()


def PluggableAuthService__findUser_cachekey(method, self, plugins, user_id, name=None, request=None):
    req = request or getRequest()
    if req is None:
        raise pmram.DontCache
    try:
        date = get_cachekey_volatile("_users_groups_value")
    except api.portal.CannotGetPortalError:
        raise pmram.DontCache
    return date, repr(plugins), user_id, name, str(req and req._debug or "")


def PluggableAuthService__verifyUser_cachekey(method, self, plugins, user_id=None, login=None):
    req = getRequest()
    if req is None:
        raise pmram.DontCache

    date = get_cachekey_volatile("_users_groups_value")
    return date, repr(plugins), user_id, login


def GroupsTool_getGroupById_cachekey(method, self, group_id):
    req = getRequest()
    if req is None:
        raise pmram.DontCache

    date = get_cachekey_volatile("_users_groups_value")
    return date, group_id


def store_in_request(method, *args, **kwargs):
    """Cache storage living as long as the request, for objects bound to its ZODB connection."""
    return IAnnotations(getRequest())


if os.getenv("decorate_acl_methods", "Nope") in ("True", "true"):
    logger.info("DECORATING various acl related methods with cache")
    decorator = pmram.cache(GroupsTool__getGroupsForPrincipal_cachekey)
    GroupsTool.getGroupsForPrincipal = decorator(GroupsTool.getGroupsForPrincipal)
    decorator = pmram.cache(GroupAwareRoleManager__getRolesForPrincipal_cachekey)
    GroupAwareRoleManager.getRolesForPrincipal = decorator(GroupAwareRoleManager.getRolesForPrincipal)
    decorator = pmram.cache(PluggableAuthService__getGroupsForPrincipal_cachekey)
    PluggableAuthService._getGroupsForPrincipal = decorator(PluggableAuthService._getGroupsForPrincipal)
    # decorator = pmram.cache(PluggableAuthService__findUser_cachekey)
    # beware _findUser is now in imio.dms.mail.overrides (the following will not decorate the right method if applied !)
    # PluggableAuthService._findUser = decorator(PluggableAuthService._findUser)
    # decorator = pmram.cache(PluggableAuthService__verifyUser_cachekey)
    # PluggableAuthService._verifyUser = decorator(PluggableAuthService._verifyUser)
    decorator = volatile.cache(GroupsTool_getGroupById_cachekey, get_cache=store_in_request)
    GroupsTool.getGroupById = decorator(GroupsTool.getGroupById)
