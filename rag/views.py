from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rag.models import RAGQuery
from rag.pipeline.vector_db import vector_db
from rag.pipeline.generate_cag import generate_answer_cag
import logging
import time

logger = logging.getLogger(__name__)

# Verify Vector DB at startup
db_count = vector_db.get_count()
print(f"Vector DB initialized. Current chunks: {db_count}")


def detect_language(text):
    if any('\u0A80' <= c <= '\u0AFF' for c in text):
        return 'gu'
    return 'en'


class AskView(APIView):
    def post(self, request):
        query = request.data.get('question', '').strip()

        if not query:
            return Response(
                {'error': 'question field is required'},
                status=status.HTTP_400_BAD_REQUEST,
                content_type='application/json; charset=utf-8'
            )

        language = detect_language(query)
        start = time.time()
        
        try:
            answer, suggestions, is_relevant, model_used = generate_answer_cag(query)
            elapsed = round(time.time() - start, 2)
            
            confidence = 'high' if is_relevant else 'low'

            RAGQuery.objects.create(
                question=query,
                answer=answer,
                sources=[],
                response_time=elapsed,
                num_results=1 if is_relevant else 0,
                language=language,
                confidence=confidence
            )

            history = request.session.get('rag_history', [])
            history.append({'q': query, 'a': answer})
            history = history[-8:]
            request.session['rag_history'] = history

            logger.info(f'Q: {query[:50]} | Lang: {language} | Time: {elapsed}s | Model: {model_used}')

            return Response({
                'answer': answer,
                'suggestions': suggestions,
                'is_relevant': is_relevant,
                'sources': [],
                'response_time_seconds': elapsed,
                'confidence': confidence,
                'language': language,
                'model': model_used
            }, content_type='application/json; charset=utf-8')

        except Exception as e:
            logger.error(f'CAG error: {e}')
            return Response(
                {'error': f'Internal error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class StatusView(APIView):
    def get(self, request):
        db_count = vector_db.get_count()
        context_size = db_count * 500  # Estimate
        pdf_count = db_count  # Count of chunks rather than docs for now
        query_count = RAGQuery.objects.count()
        
        return Response({
            'status': 'ok',
            'pdfs_loaded': pdf_count,
            'context_size_chars': context_size,
            'total_queries': query_count
        })


class LoadDocsView(APIView):
    def post(self, request):
        try:
            vector_db.ingest_directory()
            return Response({
                'status': 'loaded',
                'pdfs': ['Ingested to Vector DB!'],
                'context_size': vector_db.get_count()
            })
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SuggestionsView(APIView):
    def get(self, request):
        from rag.pipeline.generate_cag import generate_suggestions
        suggestions = generate_suggestions("") # Let Vector DB fetch sample
        if suggestions:
            return Response({'suggestions': suggestions})
        return Response({'suggestions': []})


class HistoryView(APIView):
    def get(self, request):
        queries = RAGQuery.objects.all()[:50]
        return Response([{
            'question': q.question,
            'answer': q.answer,
            'language': q.language,
            'confidence': q.confidence,
            'created_at': q.created_at.isoformat()
        } for q in queries])


class ClearHistoryView(APIView):
    def post(self, request):
        request.session['rag_history'] = []
        return Response({'status': 'cleared'})
