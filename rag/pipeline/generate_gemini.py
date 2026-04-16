import os
import re
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

gemini_api_key = os.getenv('GEMINI_API_KEY', '')
client = None

def get_client():
    global client
    if client is None:
        client = genai.Client(api_key=gemini_api_key)
    return client

SYSTEM_PROMPT = '''તમે એક મદદગાર AI સહાયક છો. ફક્ત ગુજરાતી ભાષામાં જ જવાબ આપો.

મહત્વના નિયમો:
1. 100% GUJARATI માં જ લખો - English/Thinking/Analysis ન લખો
2. • (bullet points) વાપરો
3. સંદર્ભમાં જે છે તે જ જવાબ આપો - કોઈ સારાંશ ન આપો
4. સંપૂર્ણ વિગતો આપો - બધા નિયમો, બધી માહિતી, કોઈ ટૂંકસ નહીં
5. ક્યારેય કોઈ ટૂંકાક્ષર (acronym) નું પૂર્ણ નામ તમારી જાતે ન બનાવો.
6. (માહિતી: GPBO નું પૂરું નામ "Global Patidar Business Organization" છે જે સરદારધામ દ્વારા સંચાલિત છે.)
'''

SUGGESTION_PROMPT = '''આ PDF દસ્તાવેજમાંથી 5 સરળ પ્રશ્નો બનાવો. દરેક પ્રશ્ન નવી લાઇન પર લખો.

ફક્ત GUJARATI માં:'''


def generate_answer_gemini(query: str, context: str, max_context_chars: int = 100000) -> tuple:
    """Generate answer using Gemini. Returns (answer, suggestions, is_relevant, error)."""
    
    if not gemini_api_key:
        return ('', [], False, 'GEMINI_API_KEY not configured')
    
    if not context:
        return ('માફ કરો, દસ્તાવેજો લોડ નથી.', [], False, None)
    
    if len(context) > max_context_chars:
        context = context[:max_context_chars]
    
    prompt = f'''{SYSTEM_PROMPT}

સંદર્ભ દસ્તાવેજો:
{context}

પ્રશ્ન: {query}

ફક્ત GUJARATI bullet points આપો. English, thinking, reasoning, analysis કશું ન લખશો.'''
    
    try:
        gemini_client = get_client()
        response = gemini_client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=2000,
            )
        )
        
        answer = response.text
        
        if answer:
            answer = re.sub(r'\<.*?\>', '', answer, flags=re.DOTALL).strip()
            
            # Clean markdown
            answer = re.sub(r'\*\*(.*?)\*\*', r'\1', answer)
            answer = answer.replace('**', '').replace('*', '')
            
            # Split by bullet points
            parts = re.split(r'(?=[•\-]\s)', answer)
            
            gujarati_lines = []
            for part in parts:
                part = part.strip()
                if not part:
                    continue
                
                guj_count = sum(1 for c in part if '\u0A80' <= c <= '\u0AFF')
                total_count = len([c for c in part if not c.isspace()])
                if total_count > 0 and guj_count / total_count > 0.3:
                    gujarati_lines.append(part)
            
            if gujarati_lines:
                answer = '\n'.join(gujarati_lines[:100])
            else:
                answer = 'માફ કરો, આ પ્રશ્નનો જવાબ મળી શક્યો નથી.'
        
        is_relevant = bool(answer and len(answer) > 10)
        
        return (answer or '', [], is_relevant, None)
        
    except Exception as e:
        return ('', [], False, str(e))


def generate_suggestions_gemini(context: str) -> list:
    """Generate suggested questions using Gemini."""
    if not gemini_api_key:
        return []
    
    try:
        short_context = context[:3000]
        
        prompt = f'''{SUGGESTION_PROMPT}

Context:
{short_context}'''
        
        gemini_client = get_client()
        response = gemini_client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.5,
                max_output_tokens=500,
            )
        )
        
        suggestions_text = response.text
        
        suggestions = []
        if suggestions_text:
            lines = suggestions_text.split('\n')
            for line in lines:
                line = line.strip()
                if line and len(line) > 5:
                    suggestions.append(line)
        
        return suggestions[:5]
        
    except Exception as e:
        return []


def test_gemini():
    """Test Gemini API connection."""
    if not gemini_api_key:
        return False, 'GEMINI_API_KEY not configured'
    
    try:
        gemini_client = get_client()
        response = gemini_client.models.generate_content(
            model='gemini-2.0-flash',
            contents='Say hello in one word.',
        )
        return True, response.text
    except Exception as e:
        return False, str(e)
