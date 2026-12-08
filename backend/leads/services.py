
from leads.models import Lead
from permissions.models import TemplateAssignment


def get_visible_leads(membership):
    """
    Return only the leads that a membership is allowed to see.

    Owners can see all leads in their organisation.
    Members can see all or only their assigned leads,
    depending on their assigned template.
    """

    leads = Lead.objects.filter(
        organization=membership.organization
    )

    if membership.is_owner:
        return leads

    try:
        assignment = TemplateAssignment.objects.select_related(
            "template"
        ).get(membership=membership)
    except TemplateAssignment.DoesNotExist:
        return leads.none()

    if assignment.template.lead_visibility == "assigned_only":
        return leads.filter(assigned_to=membership.user)

    if assignment.template.lead_visibility == "all":
        return leads

    return leads.none()
