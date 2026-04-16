from django.core.management.base import BaseCommand
import os


class Command(BaseCommand):
    help = 'Ingest PDF files into ChromaDB (Deprecated - using CAG now)'

    def add_arguments(self, parser):
        parser.add_argument('pdf_dir', type=str, help='Directory containing PDF files')

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING(
            'This command is deprecated. PDFs are now loaded automatically using CAG. '
            'Just add PDFs to the pdfs/ folder and restart the server.'
        ))
