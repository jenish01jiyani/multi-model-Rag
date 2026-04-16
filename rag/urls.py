from django.urls import path
from rag.views import AskView, StatusView, HistoryView, ClearHistoryView, LoadDocsView, SuggestionsView

urlpatterns = [
    path('ask/', AskView.as_view(), name='rag-ask'),
    path('status/', StatusView.as_view(), name='rag-status'),
    path('load/', LoadDocsView.as_view(), name='rag-load'),
    path('suggestions/', SuggestionsView.as_view(), name='rag-suggestions'),
    path('history/', HistoryView.as_view(), name='rag-history'),
    path('clear/', ClearHistoryView.as_view(), name='rag-clear'),
]
