from django.db import models


class RAGQuery(models.Model):
    question = models.TextField()
    answer = models.TextField()
    sources = models.JSONField(default=list)
    response_time = models.FloatField()
    num_results = models.IntegerField(default=0)
    language = models.CharField(max_length=10, default='unknown')
    confidence = models.CharField(max_length=10, default='unknown')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.question[:50]} — {self.created_at.date()}'
