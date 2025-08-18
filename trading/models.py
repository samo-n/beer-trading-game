from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
import random
from decimal import Decimal


class BeerType(models.Model):
    """Model representing different types of beer"""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.name


class Player(models.Model):
    """Model representing a player in the trading game"""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    usd_balance = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=100.00,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_active = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} (${self.usd_balance})"
    
    def get_beer_inventory(self):
        """Get current beer inventory for this player"""
        inventory = {}
        for beer_type in BeerType.objects.all():
            count = self.beer_inventory.filter(beer_type=beer_type).count()
            inventory[beer_type.name] = count
        return inventory
    
    def get_available_beer_inventory(self):
        """Get available beer inventory (excluding beers in pending sell orders)"""
        from .models import Order
        
        inventory = {}
        for beer_type in BeerType.objects.all():
            total_count = self.beer_inventory.filter(beer_type=beer_type).count()
            
            # Count beers in pending sell orders
            pending_sell_quantity = sum(
                order.remaining_quantity 
                for order in Order.objects.filter(
                    player=self,
                    beer_type=beer_type,
                    order_type='sell',
                    status='pending'
                )
            )
            
            available_count = total_count - pending_sell_quantity
            inventory[beer_type.name] = {
                'total': total_count,
                'available': max(0, available_count),  # Ensure non-negative
                'in_orders': pending_sell_quantity
            }
        return inventory
    
    def add_beer(self, beer_type):
        """Add a beer to player's inventory"""
        BeerInventory.objects.create(player=self, beer_type=beer_type)
    
    def remove_beer(self, beer_type):
        """Remove a beer from player's inventory"""
        beer = self.beer_inventory.filter(beer_type=beer_type).first()
        if beer:
            beer.delete()
            return True
        return False
    
    def has_sufficient_beers(self, beer_type, quantity):
        """Check if player has sufficient beers of a type"""
        return self.beer_inventory.filter(beer_type=beer_type).count() >= quantity
    
    def has_sufficient_usd(self, amount):
        """Check if player has sufficient USD"""
        return self.usd_balance >= amount
    
    def burn_beer(self, beer_type, quantity=1):
        """Burn/consume beer from player's inventory"""
        # Check if player has sufficient available beers (not in pending orders)
        available_inventory = self.get_available_beer_inventory()
        beer_name = beer_type.name
        
        if beer_name in available_inventory and available_inventory[beer_name]['available'] >= quantity:
            # Remove beers from inventory
            beers_to_remove = self.beer_inventory.filter(beer_type=beer_type)[:quantity]
            for beer in beers_to_remove:
                beer.delete()
            
            # Record consumption
            for _ in range(quantity):
                BeerConsumption.objects.create(player=self, beer_type=beer_type)
            
            return True
        return False
    
    def get_consumption_history(self):
        """Get player's beer consumption history"""
        return self.beer_consumption.all()


class BeerInventory(models.Model):
    """Model representing individual beers in player inventory"""
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='beer_inventory')
    beer_type = models.ForeignKey(BeerType, on_delete=models.CASCADE)
    acquired_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['player', 'beer_type', 'acquired_at']
    
    def __str__(self):
        return f"{self.player.user.username} - {self.beer_type.name}"


class Order(models.Model):
    """Model representing buy/sell orders"""
    ORDER_TYPES = [
        ('buy', 'Buy'),
        ('sell', 'Sell'),
    ]
    
    ORDER_STATUS = [
        ('pending', 'Pending'),
        ('filled', 'Filled'),
        ('cancelled', 'Cancelled'),
        ('partial', 'Partially Filled'),
    ]
    
    player = models.ForeignKey(Player, on_delete=models.CASCADE)
    beer_type = models.ForeignKey(BeerType, on_delete=models.CASCADE)
    order_type = models.CharField(max_length=4, choices=ORDER_TYPES)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    quantity = models.PositiveIntegerField()
    filled_quantity = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=ORDER_STATUS, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.player.user.username} {self.order_type} {self.quantity} {self.beer_type.name} @ ${self.price}"
    
    @property
    def remaining_quantity(self):
        return self.quantity - self.filled_quantity
    
    @property
    def is_filled(self):
        return self.filled_quantity >= self.quantity
    
    @property
    def is_partial(self):
        return 0 < self.filled_quantity < self.quantity


class Trade(models.Model):
    """Model representing completed trades"""
    buyer = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='trades_as_buyer')
    seller = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='trades_as_seller')
    beer_type = models.ForeignKey(BeerType, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    executed_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.buyer.user.username} bought {self.quantity} {self.beer_type.name} from {self.seller.user.username} @ ${self.price_per_unit}"
    
    def save(self, *args, **kwargs):
        if not self.total_amount:
            self.total_amount = self.quantity * self.price_per_unit
        super().save(*args, **kwargs)


class BeerConsumption(models.Model):
    """Model representing beer consumption/burning by players"""
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='beer_consumption')
    beer_type = models.ForeignKey(BeerType, on_delete=models.CASCADE)
    consumed_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.player.user.username} consumed {self.beer_type.name} at {self.consumed_at}"
    
    class Meta:
        ordering = ['-consumed_at']


class OrderBook(models.Model):
    """Model representing the order book for a specific beer type"""
    beer_type = models.OneToOneField(BeerType, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"Order Book - {self.beer_type.name}"
    
    def get_buy_orders(self):
        """Get all pending buy orders sorted by price (highest first)"""
        return Order.objects.filter(
            beer_type=self.beer_type,
            order_type='buy',
            status='pending'
        ).order_by('-price', 'created_at')
    
    def get_sell_orders(self):
        """Get all pending sell orders sorted by price (lowest first)"""
        return Order.objects.filter(
            beer_type=self.beer_type,
            order_type='sell',
            status='pending'
        ).order_by('price', 'created_at')
    
    def get_best_buy_price(self):
        """Get the highest buy price"""
        best_buy = self.get_buy_orders().first()
        return best_buy.price if best_buy else None
    
    def get_best_sell_price(self):
        """Get the lowest sell price"""
        best_sell = self.get_sell_orders().first()
        return best_sell.price if best_sell else None
    
    def get_spread(self):
        """Get the bid-ask spread"""
        best_buy = self.get_best_buy_price()
        best_sell = self.get_best_sell_price()
        if best_buy and best_sell:
            return best_sell - best_buy
        return None
