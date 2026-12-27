from django.db.models import Count, Q

from .models import Chama

MIN_MEMBERS = 1            # members needed to finish the "members" step
REQUIRED_OFFICIALS = 3     # e.g. chairperson, secretary, treasurer

def onboarding_steps(members, officials):
    return {
        "created": True,
        "members": members >= MIN_MEMBERS,
        "officials": officials >= REQUIRED_OFFICIALS,
    }

def onboarding_percentage(members, officials):
    steps = onboarding_steps(members, officials)
    return round(100 * sum(steps.values()) / len(steps))   # 33, 67 or 100

def pending_only(queryset):
    """Onboarding chamas that still lack members or officials."""
    unfinished = (
        Chama.objects.filter(status=Chama.Status.ONBOARDING)
        .annotate(
            n_members=Count("members", filter=Q(members__is_active=True), distinct=True),
            n_officials=Count("officials", filter=Q(officials__ended_on__isnull=True),
                              distinct=True),
        )
        .filter(Q(n_members__lt=MIN_MEMBERS) | Q(n_officials__lt=REQUIRED_OFFICIALS))
        .values("pk")
    )
    return queryset.filter(pk__in=unfinished)
