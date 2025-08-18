from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.exceptions import ValidationError
from .models import Player, BeerType, Order, Trade, BeerConsumption
from .services import TradingEngine
import json


def home(request):
    """Home page with login/register options"""
    if request.user.is_authenticated:
        return redirect('trading:dashboard')
    return render(request, 'trading/home.html')


def register(request):
    """User registration view"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Initialize player with starting inventory
            engine = TradingEngine()
            engine.initialize_player(user)
            
            # Log the user in
            login(request, user)
            messages.success(request, 'Account created successfully! Welcome to the Beer Trading Game!')
            return redirect('trading:dashboard')
    else:
        form = UserCreationForm()
    
    return render(request, 'trading/register.html', {'form': form})


@login_required
def dashboard(request):
    """Main dashboard for authenticated users"""
    try:
        player = Player.objects.get(user=request.user)
    except Player.DoesNotExist:
        # Initialize player if they don't exist
        engine = TradingEngine()
        player = engine.initialize_player(request.user)
    
    engine = TradingEngine()
    portfolio = engine.get_player_portfolio(player)
    beer_types = BeerType.objects.all()
    
    context = {
        'player': player,
        'portfolio': portfolio,
        'beer_types': beer_types,
    }
    
    return render(request, 'trading/dashboard.html', context)


@login_required
def trading_view(request, beer_type_id=None):
    """Trading interface for a specific beer type"""
    player = get_object_or_404(Player, user=request.user)
    beer_types = BeerType.objects.all()
    
    if beer_type_id:
        selected_beer = get_object_or_404(BeerType, id=beer_type_id)
    else:
        selected_beer = beer_types.first()
    
    engine = TradingEngine()
    order_book = engine.get_order_book(selected_beer)
    market_data = engine.get_market_data(selected_beer)
    
    engine = TradingEngine()
    portfolio = engine.get_player_portfolio(player)
    
    context = {
        'player': player,
        'portfolio': portfolio,
        'beer_types': beer_types,
        'selected_beer': selected_beer,
        'order_book': order_book,
        'market_data': market_data,
    }
    
    return render(request, 'trading/trading.html', context)


@login_required
@require_http_methods(["POST"])
def place_order(request):
    """API endpoint for placing orders"""
    try:
        data = json.loads(request.body)
        beer_type_id = data.get('beer_type_id')
        order_type = data.get('order_type')
        order_style = data.get('order_style', 'limit')
        price = data.get('price')
        quantity = data.get('quantity')
        
        # Validate inputs
        if not all([beer_type_id, order_type, quantity]):
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        if order_type not in ['buy', 'sell']:
            return JsonResponse({'error': 'Invalid order type'}, status=400)
        
        if order_style not in ['limit', 'market']:
            return JsonResponse({'error': 'Invalid order style'}, status=400)
        
        try:
            quantity = int(quantity)
            if quantity <= 0:
                return JsonResponse({'error': 'Quantity must be positive'}, status=400)
            # Add reasonable limit for quantity to prevent overflow
            if quantity > 1000000:  # 1 million max
                return JsonResponse({'error': 'Quantity cannot exceed 1,000,000'}, status=400)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid quantity'}, status=400)
        
        # Handle price validation
        if order_style == 'limit':
            if not price:
                return JsonResponse({'error': 'Price is required for limit orders'}, status=400)
            try:
                price = float(price)
                if price <= 0:
                    return JsonResponse({'error': 'Price must be positive'}, status=400)
                # Add reasonable limit for price to prevent decimal overflow
                # max_digits=10, decimal_places=2 means max is 99,999,999.99
                if price > 99999999:
                    return JsonResponse({'error': 'Price cannot exceed $99,999,999'}, status=400)
                
                # Enforce $1 tick size
                if price != int(price):
                    return JsonResponse({'error': 'Price must be in whole USD increments ($1 tick size)'}, status=400)
                
                # Check for potential overflow in total cost calculation
                try:
                    total_cost = price * quantity
                    if total_cost > 999999999999:  # 1 trillion max
                        return JsonResponse({'error': 'Total order value cannot exceed $999,999,999,999'}, status=400)
                except OverflowError:
                    return JsonResponse({'error': 'Order value is too large and would cause overflow'}, status=400)
            except (ValueError, TypeError):
                return JsonResponse({'error': 'Invalid price'}, status=400)
        else:
            # Market order - price will be determined by the trading engine
            price = None
        
        player = get_object_or_404(Player, user=request.user)
        beer_type = get_object_or_404(BeerType, id=beer_type_id)
        
        engine = TradingEngine()
        # For market orders, pass None as price (will be determined by trading engine)
        order_price = price if price is not None else None
        order, trades = engine.place_order(player, beer_type, order_type, order_price, quantity, order_style)
        
        return JsonResponse({
            'success': True,
            'order_id': order.id,
            'trades': [str(trade) for trade in trades],
            'message': f'Order placed successfully. {len(trades)} trades executed.'
        })
        
    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'error': 'An error occurred while placing the order'}, status=500)


@login_required
@require_http_methods(["POST"])
def cancel_order(request):
    """API endpoint for cancelling orders"""
    try:
        data = json.loads(request.body)
        order_id = data.get('order_id')
        
        if not order_id:
            return JsonResponse({'error': 'Order ID is required'}, status=400)
        
        player = get_object_or_404(Player, user=request.user)
        engine = TradingEngine()
        cancelled_order = engine.cancel_order(player, order_id)
        
        return JsonResponse({
            'success': True,
            'message': f'Order {order_id} cancelled successfully'
        })
        
    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'error': 'An error occurred while cancelling the order'}, status=500)


@login_required
def order_book_api(request, beer_type_id):
    """API endpoint for getting order book data"""
    beer_type = get_object_or_404(BeerType, id=beer_type_id)
    engine = TradingEngine()
    order_book = engine.get_order_book(beer_type)
    
    if not order_book:
        return JsonResponse({'error': 'Order book not found'}, status=404)
    
    # Serialize order book data
    buy_orders = []
    for order in order_book['buy_orders']:
        buy_orders.append({
            'id': order.id,
            'price': float(order.price),
            'quantity': order.quantity,
            'remaining_quantity': order.remaining_quantity,
            'player': order.player.user.username,
            'created_at': order.created_at.isoformat()
        })
    
    sell_orders = []
    for order in order_book['sell_orders']:
        sell_orders.append({
            'id': order.id,
            'price': float(order.price),
            'quantity': order.quantity,
            'remaining_quantity': order.remaining_quantity,
            'player': order.player.user.username,
            'created_at': order.created_at.isoformat()
        })
    
    return JsonResponse({
        'buy_orders': buy_orders,
        'sell_orders': sell_orders,
        'best_buy': float(order_book['best_buy']) if order_book['best_buy'] else None,
        'best_sell': float(order_book['best_sell']) if order_book['best_sell'] else None,
        'spread': float(order_book['spread']) if order_book['spread'] else None
    })


@login_required
def portfolio_api(request):
    """API endpoint for getting player portfolio"""
    player = get_object_or_404(Player, user=request.user)
    engine = TradingEngine()
    portfolio = engine.get_player_portfolio(player)
    
    # Serialize portfolio data
    pending_orders = []
    for order in portfolio['pending_orders']:
        pending_orders.append({
            'id': order.id,
            'beer_type': order.beer_type.name,
            'order_type': order.order_type,
            'price': float(order.price),
            'quantity': order.quantity,
            'remaining_quantity': order.remaining_quantity,
            'status': order.status,
            'created_at': order.created_at.isoformat()
        })
    
    recent_trades = []
    for trade in portfolio['recent_trades']:
        recent_trades.append({
            'id': trade.id,
            'beer_type': trade.beer_type.name,
            'quantity': trade.quantity,
            'price_per_unit': float(trade.price_per_unit),
            'total_amount': float(trade.total_amount),
            'buyer': trade.buyer.user.username,
            'seller': trade.seller.user.username,
            'executed_at': trade.executed_at.isoformat()
        })
    
    return JsonResponse({
        'usd_balance': float(portfolio['usd_balance']),
        'available_usd': float(portfolio['available_usd']),
        'beer_inventory': portfolio['beer_inventory'],
        'pending_orders': pending_orders,
        'recent_trades': recent_trades
    })


@login_required
def market_data_api(request, beer_type_id):
    """API endpoint for getting market data"""
    beer_type = get_object_or_404(BeerType, id=beer_type_id)
    engine = TradingEngine()
    market_data = engine.get_market_data(beer_type)
    
    # Get timeframe parameter
    timeframe = request.GET.get('timeframe', '5min')  # Default to 5 minutes
    
    # Generate OHLC data from recent trades
    ohlc_data = []
    if market_data and market_data['recent_trades']:
        # Group trades by timeframe and calculate OHLC
        from django.utils import timezone
        from datetime import timedelta
        import pandas as pd
        
        trades_data = []
        for trade in market_data['recent_trades']:
            trades_data.append({
                'timestamp': trade.executed_at,
                'price': float(trade.price_per_unit),
                'quantity': trade.quantity
            })
        
        if trades_data:
            df = pd.DataFrame(trades_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df.set_index('timestamp', inplace=True)
            
            # Resample based on timeframe
            if timeframe == '1min':
                resample_rule = '1min'  # 1 minute
            elif timeframe == '5min':
                resample_rule = '5min'  # 5 minutes
            elif timeframe == '15min':
                resample_rule = '15min'  # 15 minutes
            elif timeframe == '1h':
                resample_rule = '1h'   # 1 hour
            elif timeframe == '4h':
                resample_rule = '4h'   # 4 hours
            elif timeframe == '1d':
                resample_rule = '1d'   # 1 day
            else:  # Default to 5 minutes
                resample_rule = '5min'
            
            # Resample price data for OHLC
            ohlc = df['price'].resample(resample_rule).ohlc()
            
            # Resample volume data
            volume = df['quantity'].resample(resample_rule).sum()
            
            # Combine OHLC and volume data
            combined_data = pd.concat([ohlc, volume], axis=1)
            combined_data.columns = ['open', 'high', 'low', 'close', 'volume']
            combined_data = combined_data.dropna()
            
            # Convert to list of dictionaries for JSON
            for timestamp, row in combined_data.iterrows():
                ohlc_data.append({
                    'timestamp': timestamp.isoformat(),
                    'open': float(row['open']),
                    'high': float(row['high']),
                    'low': float(row['low']),
                    'close': float(row['close']),
                    'volume': int(row['volume'])
                })
    
    recent_trades = []
    if market_data:
        for trade in market_data['recent_trades']:
            recent_trades.append({
                'price': float(trade.price_per_unit),
                'quantity': trade.quantity,
                'total_amount': float(trade.total_amount),
                'buyer': trade.buyer.user.username,
                'seller': trade.seller.user.username,
                'executed_at': trade.executed_at.isoformat()
            })
    
    return JsonResponse({
        'latest_price': float(market_data['latest_price']) if market_data else None,
        'volume_24h': market_data['volume_24h'] if market_data else 0,
        'value_24h': float(market_data['value_24h']) if market_data else 0.0,
        'recent_trades': recent_trades,
        'ohlc_data': ohlc_data
    })


@login_required
@require_http_methods(["POST"])
def burn_beer(request):
    """API endpoint for burning/consuming beer"""
    try:
        data = json.loads(request.body)
        beer_type_id = data.get('beer_type_id')
        quantity = data.get('quantity', 1)
        
        if not beer_type_id:
            return JsonResponse({'error': 'Beer type ID is required'}, status=400)
        
        try:
            quantity = int(quantity)
            if quantity <= 0:
                return JsonResponse({'error': 'Quantity must be positive'}, status=400)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid quantity'}, status=400)
        
        player = get_object_or_404(Player, user=request.user)
        beer_type = get_object_or_404(BeerType, id=beer_type_id)
        
        if player.burn_beer(beer_type, quantity):
            return JsonResponse({
                'success': True,
                'message': f'Successfully consumed {quantity} {beer_type.name}! 🍺'
            })
        else:
            return JsonResponse({
                'error': f'Not enough {beer_type.name} in inventory'
            }, status=400)
        
    except Exception as e:
        return JsonResponse({'error': 'An error occurred while consuming beer'}, status=500)


@login_required
def leaderboard(request):
    """Leaderboard showing top players by total portfolio value and beer consumption"""
    from django.db.models import Sum, F, Q, Count
    from decimal import Decimal
    
    # Get all players with their beer inventory and latest market prices
    players = []
    for player in Player.objects.all():
        total_beer_value = Decimal('0.00')
        available_beer_inventory = player.get_available_beer_inventory()
        
        # Calculate beer value based on latest market prices (using available beers)
        for beer_type_name, beer_data in available_beer_inventory.items():
            beer_type = BeerType.objects.get(name=beer_type_name)
            # Get latest trade price for this beer type
            latest_trade = Trade.objects.filter(beer_type=beer_type).order_by('-executed_at').first()
            if latest_trade:
                beer_value = latest_trade.price_per_unit * beer_data['available']
                total_beer_value += beer_value
        
        # Total portfolio value = USD balance + available beer value
        total_portfolio_value = player.usd_balance + total_beer_value
        
        players.append({
            'player': player,
            'total_portfolio_value': total_portfolio_value,
            'beer_inventory': available_beer_inventory,
            'total_beers': sum(beer_data['available'] for beer_data in available_beer_inventory.values()),
            'beer_value': total_beer_value
        })
    
    # Sort by total portfolio value (descending)
    players.sort(key=lambda x: x['total_portfolio_value'], reverse=True)
    
    # Take top 20
    players = players[:20]
    
    # Get consumption data for all players
    consumption_players = []
    for player in Player.objects.all():
        # Get total consumption count
        total_consumed = player.beer_consumption.count()
        
        # Get consumption by beer type
        consumption_by_type = {}
        for beer_type in BeerType.objects.all():
            count = player.beer_consumption.filter(beer_type=beer_type).count()
            consumption_by_type[beer_type.name] = count
        
        # Get last consumption
        last_consumption = player.beer_consumption.order_by('-consumed_at').first()
        
        consumption_players.append({
            'player': player,
            'total_consumed': total_consumed,
            'consumption_by_type': consumption_by_type,
            'last_consumption': last_consumption
        })
    
    # Sort by total consumption (descending)
    consumption_players.sort(key=lambda x: x['total_consumed'], reverse=True)
    
    # Take top 20
    consumption_players = consumption_players[:20]
    
    context = {
        'players': players,
        'consumption_players': consumption_players
    }
    
    return render(request, 'trading/leaderboard.html', context)
