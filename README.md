# 🍺 Beer Trading Game

A real-time beer trading exchange built with Django where players can buy, sell, and trade different types of beers in a professional trading environment.

## ✨ Features

- **Real-time Trading**: Place buy/sell orders with live order book
- **Professional Charts**: OHLC charts with dark theme using Plotly
- **Multiple Beer Types**: Lager, IPA, and Non-Alcoholic options
- **Portfolio Management**: Track your beer inventory and USD balance
- **Order Book**: See all pending buy/sell orders with spreads
- **Trading History**: Complete record of all your trades
- **Leaderboards**: Compete with other traders

## 🎯 Game Rules

- **Starting Balance**: $100 USD
- **Starting Inventory**: 10 random beers of each type
- **Tick Size**: $1 USD increments only
- **No Negative Spreads**: Buy orders must be below best sell price
- **No Self-Trading**: Players cannot trade with themselves
- **Market & Limit Orders**: Support for both order types

## 🛠️ Technology Stack

- **Backend**: Django 5.2.4
- **Database**: SQLite (can be upgraded to PostgreSQL)
- **Charts**: Plotly.js for professional OHLC charts
- **Frontend**: Bootstrap 5 with custom CSS
- **Real-time**: AJAX-based updates every 30 seconds

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/beer-trading-game.git
cd beer-trading-game
```

2. **Create virtual environment**:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Run migrations**:
```bash
python manage.py migrate
```

5. **Initialize beer types**:
```bash
python manage.py init_beer_types
```

6. **Create sample data** (optional):
```bash
python manage.py create_sample_data
```

7. **Start the server**:
```bash
python manage.py runserver
```

8. **Open your browser**:
```
http://localhost:8000/
```

## 🖼️ Game Screenshots

> **Note**: The screenshots below show the actual game interface from the live application.

### 🏠 Homepage & Registration
![Beer Trading Game Homepage](images/homepage.png)
*Welcome to the Beer Trading Exchange - register and start trading!*

### 📊 Trading Dashboard
![Trading Dashboard](images/dashboard.png)
*Main dashboard showing portfolio summary, beer inventory, pending orders, and recent trades*

### 💹 Trading Interface
![Trading Interface](images/trading.png)
*Professional trading interface with order book, place order form, and real-time market data*

### 📈 Price Charts
![Price Charts](images/charts.png)
*OHLC price charts with dark theme, showing Lager beer price movements over time*

### 🏆 Leaderboard
![Leaderboard](images/leaderboard.png)
*Compete with other traders on portfolio value and beer consumption rankings*

## 🎮 How to Play

1. **Register an account** to get started
2. **Receive $100 USD** and 30 random beers (10 of each type)
3. **Place orders** in the trading interface:
   - **Buy Orders**: Set your maximum price
   - **Sell Orders**: Set your minimum price
   - **Market Orders**: Execute immediately at best available price
4. **Monitor your portfolio** in the dashboard
5. **Trade strategically** to maximize profits!

## 📊 Trading Interface

- **Order Book**: See all pending buy/sell orders
- **OHLC Charts**: Professional price charts with dark theme
- **Portfolio**: Track your USD and beer holdings
- **Order Management**: Cancel or modify pending orders
- **Trade History**: View all your completed trades

## 🔧 Customization

### Adding New Beer Types
```python
# In trading/management/commands/init_beer_types.py
beer_types = [
    {'name': 'Stout', 'description': 'Dark, rich beer'},
    {'name': 'Pilsner', 'description': 'Light, crisp lager'},
    # Add more here
]
```

### Changing Starting Balance
```python
# In trading/services.py
self.INITIAL_USD = Decimal('200.00')  # Change from $100 to $200
```

### Modifying Tick Size
```python
# In trading/services.py - update validation logic
if price != int(price * 2) / 2:  # For $0.50 tick size
    raise ValidationError("Price must be in $0.50 increments")
```

## 🌐 Deployment

### Heroku
1. Install Heroku CLI
2. Create `Procfile` (already included)
3. Deploy:
```bash
heroku create your-app-name
git push heroku main
```

### DigitalOcean/AWS
1. Set up server with Python 3.8+
2. Install dependencies
3. Configure nginx/gunicorn
4. Use `settings_production.py` for production settings

## 📁 Project Structure

```
beer_trading_game/
├── trading/                 # Main app
│   ├── models.py           # Database models
│   ├── views.py            # HTTP views and API endpoints
│   ├── services.py         # Trading engine logic
│   ├── admin.py            # Django admin interface
│   └── templates/          # HTML templates
├── management/             # Custom commands
│   └── commands/           # init_beer_types, create_sample_data
├── staticfiles/            # CSS, JS, images
├── requirements.txt        # Python dependencies
└── manage.py              # Django management script
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is open source and free to use, modify, and distribute as you wish.

## 🙏 Acknowledgments

- Built with Django framework
- Charts powered by Plotly.js
- UI components from Bootstrap 5
- Icons from Font Awesome

## 📞 Support

If you have questions or need help:
- Open an issue on GitHub
- Check the documentation
- Review the code comments

---

**Happy Trading! 🍺📈**

*May your beers be profitable and your spreads be tight!* 