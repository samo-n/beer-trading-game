from django.core.management.base import BaseCommand
from trading.models import BeerType, OrderBook


class Command(BaseCommand):
    help = 'Initialize beer types in the database'

    def handle(self, *args, **options):
        beer_types = [
            {'name': 'Lager', 'description': 'Light, crisp, and refreshing beer'},
            {'name': 'IPA', 'description': 'India Pale Ale with hoppy flavor'},
            {'name': 'NA', 'description': 'Non-Alcoholic beer option'},
        ]
        
        for beer_data in beer_types:
            beer_type, created = BeerType.objects.get_or_create(
                name=beer_data['name'],
                defaults={'description': beer_data['description']}
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created beer type: {beer_type.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Beer type already exists: {beer_type.name}')
                )
            
            # Create OrderBook for this beer type
            order_book, order_book_created = OrderBook.objects.get_or_create(
                beer_type=beer_type
            )
            
            if order_book_created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created order book for: {beer_type.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Order book already exists for: {beer_type.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS('Beer types and order books initialization completed!')
        ) 