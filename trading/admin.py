from django.contrib import admin
from .models import BeerType, Player, Order, Trade, BeerInventory, BeerConsumption, OrderBook


@admin.register(BeerType)
class BeerTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']
    ordering = ['name']


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ['user', 'usd_balance', 'created_at', 'last_active']
    list_filter = ['created_at', 'last_active']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'last_active']
    ordering = ['-created_at']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['player', 'beer_type', 'order_type', 'price', 'quantity', 'filled_quantity', 'status', 'created_at']
    list_filter = ['order_type', 'status', 'beer_type', 'created_at']
    search_fields = ['player__user__username', 'beer_type__name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('player__user', 'beer_type')


@admin.register(Trade)
class TradeAdmin(admin.ModelAdmin):
    list_display = ['buyer', 'seller', 'beer_type', 'quantity', 'price_per_unit', 'total_amount', 'executed_at']
    list_filter = ['beer_type', 'executed_at']
    search_fields = ['buyer__user__username', 'seller__user__username', 'beer_type__name']
    readonly_fields = ['executed_at']
    ordering = ['-executed_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('buyer__user', 'seller__user', 'beer_type')


@admin.register(BeerInventory)
class BeerInventoryAdmin(admin.ModelAdmin):
    list_display = ['player', 'beer_type', 'acquired_at']
    list_filter = ['beer_type', 'acquired_at']
    search_fields = ['player__user__username', 'beer_type__name']
    readonly_fields = ['acquired_at']
    ordering = ['-acquired_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('player__user', 'beer_type')


@admin.register(BeerConsumption)
class BeerConsumptionAdmin(admin.ModelAdmin):
    list_display = ['player', 'beer_type', 'consumed_at']
    list_filter = ['beer_type', 'consumed_at']
    search_fields = ['player__user__username', 'beer_type__name']
    readonly_fields = ['consumed_at']
    ordering = ['-consumed_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('player__user', 'beer_type')


@admin.register(OrderBook)
class OrderBookAdmin(admin.ModelAdmin):
    list_display = ['beer_type', 'get_best_buy_price', 'get_best_sell_price', 'get_spread']
    search_fields = ['beer_type__name']
    ordering = ['beer_type__name']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('beer_type')
