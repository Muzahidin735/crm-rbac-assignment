
from permissions.models import TemplateAssignment, TemplatePermission


def has_permission(membership, permission_key):
    """
    Check whether a member has a specific permission.

    Organisation owners automatically have full access.
    Member permissions are loaded from the database on every call.
    """

    if membership.is_owner:
        return True

    try:
        assignment = TemplateAssignment.objects.select_related(
            "template"
        ).get(membership=membership)
    except TemplateAssignment.DoesNotExist:
        return False

    return TemplatePermission.objects.filter(
        template=assignment.template,
        permission_key=permission_key,
        allowed=True,
    ).exists()
