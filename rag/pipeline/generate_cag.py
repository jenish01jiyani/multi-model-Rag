import os
import re
from dotenv import load_dotenv
from rag.pipeline.vector_db import vector_db
from rag.pipeline import generate_gemini

load_dotenv()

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

sarvam_client = None

def get_sarvam_client():
    global sarvam_client
    if sarvam_client is None:
        from sarvamai import SarvamAI
        api_key = os.getenv('SARVAM_API_KEY', '')
        sarvam_client = SarvamAI(api_subscription_key=api_key)
    return sarvam_client


def generate_answer_cag(query: str, max_context_chars: int = 100000) -> tuple:
    """Generate answer using Vector DB with Gemini-first and Sarvam fallback.
    Returns (answer, suggestions, is_relevant, model_used)."""
    
    # Search Vector DB for top 5 relevant paragraphs ONLY (Saves 95% tokens)
    context = vector_db.search(query, top_k=5)
    
    if not context:
        return ('માફ કરો, દસ્તાવેજો ડેટાબેઝમાં લોડ નથી. (No documents found in Vector DB).', [], False, 'none')
    
    gemini_api_key = os.getenv('GEMINI_API_KEY', '')
    
    if gemini_api_key:
        answer, suggestions, is_relevant, error = generate_gemini.generate_answer_gemini(
            query, context, max_context_chars
        )
        
        if not error and answer:
            return (answer, suggestions, is_relevant, 'gemini')
        else:
            print(f"Gemini failed, falling back to Sarvam. Error: {error}")
    
    return _generate_answer_sarvam(query, context, 2000)


def _generate_answer_sarvam(query: str, context: str, max_context_chars: int = 750) -> tuple:
    """Generate answer using Sarvam AI (fallback)."""
    
    if len(context) > max_context_chars:
        context = context[:max_context_chars]
    
    prompt = f'''{SYSTEM_PROMPT}

સંદર્ભ દસ્તાવેજો:
{context}

પ્રશ્ન: {query}

ફક્ત GUJARATI bullet points આપો. English, thinking, reasoning, analysis કશું ન લખશો. 
ખાસ સૂચના: જો સંદર્ભ દસ્તાવેજમાં પ્રશ્નનો સ્પષ્ટ જવાબ ન હોય, તો કૃપા કરીને લખો કે "આ માહિતી પૂરી પાડવામાં આવેલ PDF માં નથી". તમારી જાતે કોઈ માહિતી ઉમેરશો નહીં.'''
    
    try:
        client = get_sarvam_client()
        response = client.chat.completions(
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant. Answer in GUJARATI only. Use bullet points. STRICTLY answer ONLY from the provided context. If the answer is not in the context, say so. Do not guess."},
                {"role": "user", "content": prompt}
            ],
            model="sarvam-m",
            temperature=0.1,
            max_tokens=2000 # Increased tokens limit to prevent cutoff for non-Latin text
        )
        answer = response.choices[0].message.content
        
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
                
                # Check if line is primarily Gujarati (majority Gujarati chars)
                guj_count = sum(1 for c in part if '\u0A80' <= c <= '\u0AFF')
                total_count = len([c for c in part if not c.isspace()])
                if total_count > 0 and guj_count / total_count > 0.3:
                    gujarati_lines.append(part)
            
            if gujarati_lines:
                answer = '\n'.join(gujarati_lines[:100])
            else:
                answer = 'માફ કરો, આ પ્રશ્નનો જવાબ મળી શક્યો નથી.'
        
        is_relevant = bool(answer and len(answer) > 10)
        
        return (answer or '', [], is_relevant, 'sarvam')
        
    except Exception as e:
        return (f'Error: {str(e)}', [], False, 'sarvam-error')


def generate_suggestions(context: str = "") -> list:
    """Generate suggested questions using Vector DB sample context."""
    
    # If no context provided, fetch a sample from Vector DB
    if not context:
        context = vector_db.search("ગુજરાતી માહિતી સવાલ", top_k=3)
        
    gemini_api_key = os.getenv('GEMINI_API_KEY', '')
    
    if gemini_api_key:
        suggestions = generate_gemini.generate_suggestions_gemini(context)
        if suggestions:
            return suggestions
    
    return _generate_suggestions_sarvam(context[:3000])


def _generate_suggestions_sarvam(context: str) -> list:
    """Generate suggestions using Sarvam (fallback)."""
    try:
        client = get_sarvam_client()
        
        response = client.chat.completions(
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Generate 5 simple questions in GUJARATI from the context."},
                {"role": "user", "content": f"{SUGGESTION_PROMPT}\n\nContext:\n{context}"}
            ],
            model="sarvam-m",
            temperature=0.5,
            max_tokens=300
        )
        
        suggestions_text = response.choices[0].message.content
        
        suggestions = []
        if suggestions_text:
            import re
            # Filter out the <think> reasoning block that Sarvam generates
            suggestions_text = re.sub(r'\<think\>.*?\<\/think\>', '', suggestions_text, flags=re.DOTALL).strip()
            
            lines = suggestions_text.split('\n')
            for line in lines:
                line = line.strip()
                # Clean up bullet points or numbers
                line = re.sub(r'^[\d\.\-\*•]+\s*', '', line)
                if line and len(line) > 5 and '?' in line:
                    suggestions.append(line)
        
        return suggestions[:5]
        
    except Exception as e:
        print(f"Suggestions error: {e}")
        return []
