import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, 'D:/broccode/ChatPDF-main')

import os
os.environ['DJANGO_SETTINGS_MODULE'] = 'gujarati_rag.settings'
import django
django.setup()

from rag.pipeline.cag import cag_loader
from rag.pipeline.generate_cag import _generate_answer_sarvam

cag_loader.load_all_pdfs()

# Use more context
context = cag_loader.get_context()[:15000]

print('Testing Sarvam with fresh code...')
answer, _, _, model = _generate_answer_sarvam('GPBO વિશે માહિતી આપો', context)
print(f'Model: {model}')
print(f'Answer length: {len(answer)} chars')
print()
print('=== ANSWER ===')
print(answer)
