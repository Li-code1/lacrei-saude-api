from rest_framework.routers import SimpleRouter

from apps.professionals.views import ProfessionalViewSet

router = SimpleRouter()
router.register("professionals", ProfessionalViewSet, basename="professional")

urlpatterns = router.urls
