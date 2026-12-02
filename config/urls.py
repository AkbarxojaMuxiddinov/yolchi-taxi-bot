"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from customers import webapp_api
from orders import webapp_api as orders_api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', webapp_api.webapp_index),
    path('api/me/', webapp_api.me),
    path('api/register/', webapp_api.register),
    path('api/tariffs/', orders_api.tariffs),
    path('api/orders/', orders_api.orders),
    path('api/route/', orders_api.route),
    path('api/orders/create/', orders_api.create_order),
    path('api/orders/<int:order_id>/cancel/', orders_api.cancel_order),
]
