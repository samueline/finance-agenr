from django.contrib import admin
from django.urls import path, include
from rest_framework import routers
from core.views import SavingsBoxViewSet, TransactionViewSet, RentabilityHistoryViewSet
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

router = routers.DefaultRouter()
router.register(r'savings-boxes', SavingsBoxViewSet)
router.register(r'transactions', TransactionViewSet)
router.register(r'rentability', RentabilityHistoryViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
