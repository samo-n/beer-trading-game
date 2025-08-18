from django.urls import path
from . import views

app_name = 'trading'

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('trading/', views.trading_view, name='trading'),
    path('trading/<int:beer_type_id>/', views.trading_view, name='trading_with_beer'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    
    # API endpoints
    path('api/place-order/', views.place_order, name='place_order'),
    path('api/cancel-order/', views.cancel_order, name='cancel_order'),
    path('api/burn-beer/', views.burn_beer, name='burn_beer'),
    path('api/order-book/<int:beer_type_id>/', views.order_book_api, name='order_book_api'),
    path('api/portfolio/', views.portfolio_api, name='portfolio_api'),
    path('api/market-data/<int:beer_type_id>/', views.market_data_api, name='market_data_api'),
] 