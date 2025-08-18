from django.core.management.base import BaseCommand
from django.db import transaction
from trading.models import Player, BeerInventory, Order, Trade, BeerType
import random


class Command(BaseCommand):
    help = 'Reset the game state: reset balances to $100, clear all beers, and give each user 10 beers of each type'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm that you want to reset the game state',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                self.style.WARNING(
                    'This will reset ALL game data (balances, beers, orders, trades). '
                    'Users will remain but will lose all their progress.\n'
                    'Run with --confirm to proceed.'
                )
            )
            return

        with transaction.atomic():
            # Get all beer types
            beer_types = list(BeerType.objects.all())
            if not beer_types:
                self.stdout.write(
                    self.style.ERROR('No beer types found. Please run init_beer_types first.')
                )
                return

            # Get all players
            players = Player.objects.all()
            if not players:
                self.stdout.write(
                    self.style.WARNING('No players found to reset.')
                )
                return

            self.stdout.write(f'Found {players.count()} players to reset...')

            # Delete all orders and trades
            orders_deleted = Order.objects.all().delete()[0]
            trades_deleted = Trade.objects.all().delete()[0]
            
            self.stdout.write(f'Deleted {orders_deleted} orders and {trades_deleted} trades')

            # Reset each player
            for player in players:
                # Reset USD balance to $100
                player.usd_balance = 100.00
                player.save()

                # Delete all existing beers
                BeerInventory.objects.filter(player=player).delete()

                # Add exactly 10 beers of each type
                for beer_type in beer_types:
                    for _ in range(10):
                        player.add_beer(beer_type)

                self.stdout.write(
                    self.style.SUCCESS(
                        f'Reset {player.user.username}: $100 USD, 10 beers of each type'
                    )
                )

            self.stdout.write(
                self.style.SUCCESS(
                    f'\nGame reset complete! {players.count()} players have been reset to initial state.'
                )
            ) 