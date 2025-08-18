from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Player, BeerType, Order, Trade, BeerInventory, OrderBook
import random
from django.db import models
from django.utils import timezone


class TradingEngine:
    """Service class for handling all trading operations"""
    
    def __init__(self):
        self.INITIAL_USD = Decimal('100.00')
        self.INITIAL_BEERS = 10
    
    def initialize_player(self, user):
        """Initialize a new player with starting inventory"""
        with transaction.atomic():
            # Create player
            player, created = Player.objects.get_or_create(
                user=user,
                defaults={'usd_balance': self.INITIAL_USD}
            )
            
            if created:
                # Add initial beers
                beer_types = list(BeerType.objects.all())
                if not beer_types:
                    raise ValidationError("No beer types available in the system")
                
                for _ in range(self.INITIAL_BEERS):
                    beer_type = random.choice(beer_types)
                    player.add_beer(beer_type)
                
                # Create order book if it doesn't exist
                for beer_type in beer_types:
                    OrderBook.objects.get_or_create(beer_type=beer_type)
            
            return player
    
    def _get_available_usd(self, player):
        """Get available USD balance (total balance minus reserved amounts from pending buy orders)"""
        total_reserved = sum(
            order.price * order.remaining_quantity 
            for order in Order.objects.filter(
                player=player, 
                order_type='buy', 
                status='pending'
            )
        )
        return player.usd_balance - total_reserved
    
    def _check_negative_spread(self, beer_type, order_type, price):
        """Check if placing this order would create a negative spread"""
        try:
            order_book = OrderBook.objects.get(beer_type=beer_type)
            
            if order_type == 'buy':
                # For buy orders, check if price is higher than best sell price
                best_sell = order_book.get_best_sell_price()
                if best_sell and price >= best_sell:
                    return True  # This would create a negative spread
            elif order_type == 'sell':
                # For sell orders, check if price is lower than best buy price
                best_buy = order_book.get_best_buy_price()
                if best_buy and price <= best_buy:
                    return True  # This would create a negative spread
            
            return False
        except OrderBook.DoesNotExist:
            return False  # No order book yet, so no spread to worry about
    
    def place_order(self, player, beer_type, order_type, price, quantity, order_style='limit'):
        """Place a new order and attempt to match it"""
        with transaction.atomic():
            # Validate inputs
            if quantity <= 0:
                raise ValidationError("Quantity must be positive")
            
            # Add reasonable limits to prevent overflow
            if quantity > 1000000:  # 1 million max
                raise ValidationError("Quantity cannot exceed 1,000,000")
            
            if order_style == 'limit' and (price is None or price <= 0):
                raise ValidationError("Price must be positive for limit orders")
            
            if order_style == 'limit' and price > 99999999:  # 99,999,999 max
                raise ValidationError("Price cannot exceed $99,999,999")
            
            # Enforce $1 tick size
            if order_style == 'limit' and price != int(price):
                raise ValidationError("Price must be in whole USD increments ($1 tick size)")
            
            # Check for negative spread (buy orders must be below best sell, sell orders must be above best buy)
            if order_style == 'limit' and self._check_negative_spread(beer_type, order_type, price):
                if order_type == 'buy':
                    order_book = OrderBook.objects.get(beer_type=beer_type)
                    best_sell = order_book.get_best_sell_price()
                    raise ValidationError(f"Buy order price ${price} cannot be >= best sell price ${best_sell}. This would create a negative spread.")
                else:
                    order_book = OrderBook.objects.get(beer_type=beer_type)
                    best_buy = order_book.get_best_buy_price()
                    raise ValidationError(f"Sell order price ${price} cannot be <= best buy price ${best_buy}. This would create a negative spread.")
            
            # For market orders, check if best opposite price is from the same user (self-trading prevention)
            if order_style == 'market':
                order_book = OrderBook.objects.get(beer_type=beer_type)
                if order_type == 'buy':
                    best_sell = order_book.get_best_sell_price()
                    if best_sell:
                        best_sell_order = order_book.get_sell_orders().first()
                        if best_sell_order and best_sell_order.player == player:
                            raise ValidationError(f"Cannot place market buy order when your sell order is the best price (${best_sell}). This would cause self-trading.")
                else:  # market sell
                    best_buy = order_book.get_best_buy_price()
                    if best_buy:
                        best_buy_order = order_book.get_buy_orders().first()
                        if best_buy_order and best_buy_order.player == player:
                            raise ValidationError(f"Cannot place market sell order when your buy order is the best price (${best_buy}). This would cause self-trading.")
            
            # For sell orders, check if player has enough available beers
            if order_type == 'sell':
                available_inventory = player.get_available_beer_inventory()
                beer_name = beer_type.name
                
                if beer_name not in available_inventory or available_inventory[beer_name]['available'] < quantity:
                    raise ValidationError(f"Insufficient available {beer_type.name} beers. You have {available_inventory.get(beer_name, {}).get('available', 0)} available.")
                
                # Don't remove beers from inventory yet - they'll be removed when the order is filled
                # The beers are considered "reserved" for this order
            
            # For buy orders, check available USD (including reserved amounts)
            if order_type == 'buy':
                if order_style == 'limit':
                    # Check for potential overflow in total cost calculation
                    if price > 0 and quantity > 0:
                        try:
                            total_cost = price * quantity
                            # Additional safety check for extremely large total costs
                            if total_cost > 999999999999:  # 1 trillion max
                                raise ValidationError("Total order value cannot exceed $999,999,999,999")
                        except OverflowError:
                            raise ValidationError("Order value is too large and would cause overflow")
                    
                    available_usd = self._get_available_usd(player)
                    if total_cost > available_usd:
                        raise ValidationError(f"Insufficient USD. Need ${total_cost}, have ${available_usd} available (${player.usd_balance} total)")
                else:  # market order
                    # For market orders, we'll check USD during matching
                    pass
            
            # For market orders, we need to determine the price from the order book
            if order_style == 'market':
                if order_type == 'buy':
                    # Market buy - use best sell price
                    order_book = OrderBook.objects.get(beer_type=beer_type)
                    best_sell = order_book.get_best_sell_price()
                    if not best_sell:
                        raise ValidationError("No sell orders available for market buy")
                    price = best_sell
                else:
                    # Market sell - use best buy price
                    order_book = OrderBook.objects.get(beer_type=beer_type)
                    best_buy = order_book.get_best_buy_price()
                    if not best_buy:
                        raise ValidationError("No buy orders available for market sell")
                    price = best_buy
            
            # Create the order
            order = Order.objects.create(
                player=player,
                beer_type=beer_type,
                order_type=order_type,
                price=price,
                quantity=quantity
            )
            
            # Try to match the order
            trades = self._match_order(order, order_style)
            
            return order, trades
    
    def _match_order(self, order, order_style='limit'):
        """Attempt to match an order with existing orders"""
        trades = []
        
        if order.order_type == 'buy':
            trades = self._match_buy_order(order, order_style)
        else:
            trades = self._match_sell_order(order, order_style)
        
        # Update order status
        if order.is_filled:
            order.status = 'filled'
        elif order.is_partial:
            order.status = 'partial'
        order.save()
        
        return trades
    
    def _match_buy_order(self, buy_order, order_style='limit'):
        """Match a buy order with existing sell orders"""
        trades = []
        order_book = OrderBook.objects.get(beer_type=buy_order.beer_type)
        sell_orders = order_book.get_sell_orders()
        
        for sell_order in sell_orders:
            if buy_order.remaining_quantity <= 0:
                break
                
            # Prevent self-trading
            if sell_order.player == buy_order.player:
                continue
                
            # For limit orders, check price
            if order_style == 'limit' and sell_order.price > buy_order.price:
                break  # Price too high
                
            # Calculate trade quantity
            trade_quantity = min(
                buy_order.remaining_quantity,
                sell_order.remaining_quantity
            )
            
            # Check if buyer has enough USD
            total_cost = trade_quantity * sell_order.price
            if not buy_order.player.has_sufficient_usd(total_cost):
                break
            
            # Execute the trade
            trade = self._execute_trade(buy_order, sell_order, trade_quantity, sell_order.price)
            trades.append(trade)
            
            # Update order quantities
            buy_order.filled_quantity += trade_quantity
            sell_order.filled_quantity += trade_quantity
            
            buy_order.save()
            sell_order.save()
            
            # Update sell order status
            if sell_order.is_filled:
                sell_order.status = 'filled'
            elif sell_order.is_partial:
                sell_order.status = 'partial'
            sell_order.save()
            
            # For market orders, continue matching until fully filled
            # (removed break to allow partial fills to work correctly)
        
        return trades
    
    def _match_sell_order(self, sell_order, order_style='limit'):
        """Match a sell order with existing buy orders"""
        trades = []
        order_book = OrderBook.objects.get(beer_type=sell_order.beer_type)
        buy_orders = order_book.get_buy_orders()
        
        for buy_order in buy_orders:
            if sell_order.remaining_quantity <= 0:
                break
                
            # Prevent self-trading
            if buy_order.player == sell_order.player:
                continue
                
            # For limit orders, check price
            if order_style == 'limit' and buy_order.price < sell_order.price:
                break  # Price too low
                
            # Calculate trade quantity
            trade_quantity = min(
                sell_order.remaining_quantity,
                buy_order.remaining_quantity
            )
            
            # Check if buyer has enough USD
            total_cost = trade_quantity * sell_order.price
            if not buy_order.player.has_sufficient_usd(total_cost):
                continue
            
            # Execute the trade
            trade = self._execute_trade(buy_order, sell_order, trade_quantity, sell_order.price)
            trades.append(trade)
            
            # Update order quantities
            buy_order.filled_quantity += trade_quantity
            sell_order.filled_quantity += trade_quantity
            
            buy_order.save()
            sell_order.save()
            
            # Update buy order status
            if buy_order.is_filled:
                buy_order.status = 'filled'
            elif buy_order.is_partial:
                buy_order.status = 'partial'
            buy_order.save()
            
            # For market orders, continue matching until fully filled
            # (removed break to allow partial fills to work correctly)
        
        return trades
    
    def _execute_trade(self, buy_order, sell_order, quantity, price):
        """Execute a trade between two orders"""
        total_amount = quantity * price
        
        # Transfer USD from buyer to seller
        buy_order.player.usd_balance -= total_amount
        sell_order.player.usd_balance += total_amount
        
        buy_order.player.save()
        sell_order.player.save()
        
        # Transfer beers from seller to buyer
        for _ in range(quantity):
            sell_order.player.remove_beer(sell_order.beer_type)
            buy_order.player.add_beer(sell_order.beer_type)
        
        # Create trade record
        trade = Trade.objects.create(
            buyer=buy_order.player,
            seller=sell_order.player,
            beer_type=buy_order.beer_type,
            quantity=quantity,
            price_per_unit=price,
            total_amount=total_amount
        )
        
        return trade
    
    def cancel_order(self, player, order_id):
        """Cancel a pending order"""
        with transaction.atomic():
            try:
                order = Order.objects.get(
                    id=order_id,
                    player=player,
                    status='pending'
                )
            except Order.DoesNotExist:
                raise ValidationError("Order not found or cannot be cancelled")
            
            # For sell orders, no need to return beers since they weren't removed when placing the order
            # The beers are already in inventory, just "reserved" for the order
            
            order.status = 'cancelled'
            order.save()
            
            return order
    
    def get_order_book(self, beer_type):
        """Get the order book for a specific beer type"""
        try:
            order_book = OrderBook.objects.get(beer_type=beer_type)
            return {
                'buy_orders': order_book.get_buy_orders(),
                'sell_orders': order_book.get_sell_orders(),
                'best_buy': order_book.get_best_buy_price(),
                'best_sell': order_book.get_best_sell_price(),
                'spread': order_book.get_spread()
            }
        except OrderBook.DoesNotExist:
            return None
    
    def get_player_portfolio(self, player):
        """Get complete portfolio information for a player"""
        return {
            'usd_balance': player.usd_balance,
            'available_usd': self._get_available_usd(player),
            'beer_inventory': player.get_available_beer_inventory(),
            'pending_orders': Order.objects.filter(
                player=player,
                status='pending'
            ),
            'recent_trades': Trade.objects.filter(
                models.Q(buyer=player) | models.Q(seller=player)
            ).order_by('-executed_at')[:10]
        }
    
    def get_market_data(self, beer_type):
        """Get market data for a specific beer type"""
        trades = Trade.objects.filter(beer_type=beer_type).order_by('-executed_at')
        
        if not trades.exists():
            return None
        
        latest_trade = trades.first()
        volume_24h = trades.filter(
            executed_at__gte=timezone.now() - timezone.timedelta(days=1)
        ).aggregate(
            total_volume=models.Sum('quantity'),
            total_value=models.Sum('total_amount')
        )
        
        return {
            'latest_price': latest_trade.price_per_unit,
            'volume_24h': volume_24h['total_volume'] or 0,
            'value_24h': volume_24h['total_value'] or Decimal('0.00'),
            'recent_trades': trades[:10]
        } 