# -*- coding: utf-8 -*-

from imio.helpers import _
from imio.helpers import HAS_PLONE_6_AND_MORE
from plone import api
from plone.namedfile.file import NamedBlobImage
from plone.rfc822.interfaces import IPrimaryFieldInfo
from zope.interface import Invalid

import hashlib
import json


def create_image_content(container, title, id, data, filename=None, portal_type="Image"):
    if HAS_PLONE_6_AND_MORE:
        obj = api.content.create(
            container=container,
            type=portal_type,
            id=id,
            title=title,
        )
        filename = filename or id
        obj.image = NamedBlobImage(**{"filename": filename, "data": data})
    else:
        obj = api.content.create(
            container=container,
            type=portal_type,
            id=id,
            title=title,
            file=data,
        )
    return obj


def is_valid_json(value):
    if value:
        try:
            json.loads(value)
        except:  # NOQA: E722
            raise Invalid(_(u"Invalid JSON."))
    return True


def is_pdf(obj):
    """Check if given obj file is PDF."""
    file_field_name = IPrimaryFieldInfo(obj).fieldname
    file_obj = getattr(obj, file_field_name)
    return file_obj.contentType == 'application/pdf'


def get_nbf_md5(nbf):
    """Return the md5 hex digest of a named file content, read by chunks for a blob.

    :param nbf: NamedBlobFile or NamedFile
    :return: the md5 hex digest, None when there is no file or it is empty
    """
    if nbf is None or not nbf.getSize():
        return None
    md5 = hashlib.md5()
    if not hasattr(nbf, "open"):  # NamedFile, not stored in a blob
        md5.update(nbf.data)
        return md5.hexdigest()
    with nbf.open() as fil:
        for chunk in iter(lambda: fil.read(1 << 20), b""):  # 1 Mo
            md5.update(chunk)
    return md5.hexdigest()
