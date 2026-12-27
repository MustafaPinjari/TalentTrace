from django.urls import path

from .views import BillingCheckoutBoundaryView, TenantBillingOverviewView

app_name = "billing"

urlpatterns = [
    path(
        "institutions/<uuid:institution_id>/billing/",
        TenantBillingOverviewView.as_view(),
        name="billing-overview",
    ),
    path(
        "institutions/<uuid:institution_id>/billing/checkout/",
        BillingCheckoutBoundaryView.as_view(),
        name="billing-checkout",
    ),
]
