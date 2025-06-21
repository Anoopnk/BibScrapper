import os
import json
import re
import time
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from dotenv import load_dotenv
import openai
from habanero import Crossref
import tempfile
import zipfile
from datetime import datetime
from functools import wraps

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Initialize CrossRef API with timeout settings
crossref = Crossref(timeout=30)  # 30 second timeout

def rate_limit(delay=1.0):
    """Decorator to add rate limiting between API calls"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            time.sleep(delay)
            return func(*args, **kwargs)
        return wrapper
    return decorator

def retry_on_timeout(max_retries=3, delay=2.0):
    """Decorator to retry function calls on timeout"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if "timeout" in str(e).lower() or "timed out" in str(e).lower():
                        if attempt < max_retries - 1:
                            print(f"Timeout on attempt {attempt + 1}, retrying in {delay} seconds...")
                            time.sleep(delay * (attempt + 1))  # Exponential backoff
                            continue
                    raise e
            return None
        return wrapper
    return decorator

class BibliographyValidator:
    def __init__(self):
        self.client = openai.OpenAI(
            api_key=os.getenv('OPENAI_API_KEY'),
            base_url=os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
        )
        self.model = os.getenv('LLM_MODEL', 'gpt-3.5-turbo')
    
    def parse_bibliography(self, bibliography_text):
        """Parse bibliography text using OpenAI LLM"""
        try:
            prompt = f"""
            Parse the following bibliography and extract individual references. 
            For each reference, extract the following fields with these exact lowercase keys:
            - title (string)
            - authors (array of strings)
            - year (number)
            - journal (string - for journal name, conference name, or book publisher)
            - doi (string, if available)
            - volume (string, if available)
            - issue (string, if available)
            - pages (string, if available)
            
            Return ONLY a valid JSON array where each reference is an object with the above lowercase field names.
            If a field is not available, use null.
            Do not include any markdown formatting or explanatory text.
            
            Bibliography:
            {bibliography_text}
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a bibliography parsing assistant. Return only valid JSON with lowercase field names. No markdown, no explanations."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith('```'):
                content = re.sub(r'^```(?:json)?\n?', '', content)
                content = re.sub(r'\n?```$', '', content)
            
            # Extract JSON from the response
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                parsed_refs = json.loads(json_match.group())
            else:
                # Fallback: try to parse the entire content as JSON
                parsed_refs = json.loads(content)
            
            # Normalize field names to lowercase
            normalized_refs = []
            for ref in parsed_refs:
                normalized_ref = {}
                for key, value in ref.items():
                    # Convert key to lowercase and handle common variations
                    normalized_key = key.lower()
                    if normalized_key in ['journal/conference/book', 'journal_conference_book', 'publication']:
                        normalized_key = 'journal'
                    elif normalized_key in ['volume/issue/pages', 'volume_issue_pages']:
                        # Split volume/issue/pages if combined
                        if value and isinstance(value, str):
                            # Try to extract volume, issue, pages from combined string
                            volume_match = re.search(r'(\d+)\((\d+)\),?\s*(\d+-\d+)', value)
                            if volume_match:
                                normalized_ref['volume'] = volume_match.group(1)
                                normalized_ref['issue'] = volume_match.group(2)
                                normalized_ref['pages'] = volume_match.group(3)
                                continue
                    
                    normalized_ref[normalized_key] = value
                
                normalized_refs.append(normalized_ref)
            
            return normalized_refs
                
        except Exception as e:
            print(f"Error parsing bibliography: {e}")
            print(f"Raw LLM response: {content if 'content' in locals() else 'No response'}")
            return []
    
    def validate_reference(self, reference):
        """Validate a single reference using CrossRef API with timeout handling"""
        validation_result = {
            'original': reference,
            'crossref_match': None,
            'validation_status': 'not_found',
            'confidence_score': 0,
            'issues': []
        }
        
        try:
            # Search by title first
            if reference.get('title'):
                works = self._search_crossref_with_retry(reference['title'])
                
                if works and 'message' in works and 'items' in works['message']:
                    items = works['message']['items']
                    
                    for item in items:
                        match_score = self._calculate_match_score(reference, item)
                        if match_score > validation_result['confidence_score']:
                            validation_result['crossref_match'] = item
                            validation_result['confidence_score'] = match_score
                            
                            if match_score > 0.8:
                                validation_result['validation_status'] = 'validated'
                            elif match_score > 0.5:
                                validation_result['validation_status'] = 'partial_match'
                            else:
                                validation_result['validation_status'] = 'low_confidence'
            
            # Check for common issues
            validation_result['issues'] = self._identify_issues(reference, validation_result['crossref_match'])
            
        except Exception as e:
            error_msg = str(e)
            if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
                validation_result['issues'].append("CrossRef API timeout - try again later")
            else:
                validation_result['issues'].append(f"CrossRef API error: {error_msg}")
            validation_result['validation_status'] = 'error'
        
        return validation_result
    
    @retry_on_timeout(max_retries=3, delay=1.5)
    @rate_limit(delay=0.5)  # 500ms delay between requests
    def _search_crossref_with_retry(self, title):
        """Search CrossRef with retry logic and rate limiting"""
        try:
            # Clean the title for better search results
            clean_title = self._clean_title_for_search(title)
            print(f"Searching CrossRef for: {clean_title[:50]}...")
            
            # Use a shorter, more focused search
            works = crossref.works(query=clean_title, limit=3)
            return works
        except Exception as e:
            print(f"CrossRef search error: {e}")
            raise e
    
    def _clean_title_for_search(self, title):
        """Clean title for better CrossRef search results"""
        if not title:
            return ""
        
        # Remove common prefixes and suffixes that might interfere
        title = title.strip()
        
        # Remove leading numbers (like "1. ", "2. ")
        title = re.sub(r'^\d+\.\s*', '', title)
        
        # Remove extra whitespace
        title = re.sub(r'\s+', ' ', title)
        
        # Limit length to avoid overly long queries
        if len(title) > 100:
            title = title[:100].rsplit(' ', 1)[0]  # Cut at word boundary
        
        return title
    
    def _calculate_match_score(self, reference, crossref_item):
        """Calculate similarity score between reference and CrossRef item"""
        score = 0
        total_weight = 0
        
        # Title comparison (weight: 0.4)
        if reference.get('title') and crossref_item.get('title'):
            title_similarity = self._text_similarity(
                reference['title'].lower(),
                ' '.join(crossref_item['title']).lower() if isinstance(crossref_item['title'], list) else crossref_item['title'][0].lower()
            )
            score += title_similarity * 0.4
            total_weight += 0.4
        
        # Year comparison (weight: 0.2)
        if reference.get('year') and crossref_item.get('published-print'):
            ref_year = str(reference['year'])
            crossref_year = str(crossref_item['published-print']['date-parts'][0][0])
            if ref_year == crossref_year:
                score += 0.2
            total_weight += 0.2
        
        # Author comparison (weight: 0.3)
        if reference.get('authors') and crossref_item.get('author'):
            author_score = self._compare_authors(reference['authors'], crossref_item['author'])
            score += author_score * 0.3
            total_weight += 0.3
        
        # Journal comparison (weight: 0.1)
        if reference.get('journal') and crossref_item.get('container-title'):
            journal_similarity = self._text_similarity(
                reference['journal'].lower(),
                crossref_item['container-title'][0].lower() if crossref_item['container-title'] else ""
            )
            score += journal_similarity * 0.1
            total_weight += 0.1
        
        return score / total_weight if total_weight > 0 else 0
    
    def _text_similarity(self, text1, text2):
        """Simple text similarity calculation"""
        words1 = set(text1.split())
        words2 = set(text2.split())
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        return len(intersection) / len(union) if union else 0
    
    def _compare_authors(self, ref_authors, crossref_authors):
        """Compare author lists"""
        if not ref_authors or not crossref_authors:
            return 0
        
        ref_author_names = [author.lower() if isinstance(author, str) else str(author).lower() for author in ref_authors]
        crossref_author_names = []
        
        for author in crossref_authors:
            if isinstance(author, dict):
                name_parts = []
                if 'given' in author:
                    name_parts.append(author['given'])
                if 'family' in author:
                    name_parts.append(author['family'])
                crossref_author_names.append(' '.join(name_parts).lower())
        
        matches = 0
        for ref_author in ref_author_names:
            for crossref_author in crossref_author_names:
                if self._text_similarity(ref_author, crossref_author) > 0.7:
                    matches += 1
                    break
        
        return matches / max(len(ref_author_names), len(crossref_author_names))
    
    def _identify_issues(self, reference, crossref_match):
        """Identify potential issues with the reference"""
        issues = []
        
        if not reference.get('title'):
            issues.append("Missing title")
        
        if not reference.get('authors'):
            issues.append("Missing authors")
        
        if not reference.get('year'):
            issues.append("Missing publication year")
        
        if not reference.get('journal') and not reference.get('conference') and not reference.get('book'):
            issues.append("Missing publication venue")
        
        if crossref_match:
            # Check for year mismatch
            if reference.get('year') and crossref_match.get('published-print'):
                ref_year = str(reference['year'])
                crossref_year = str(crossref_match['published-print']['date-parts'][0][0])
                if ref_year != crossref_year:
                    issues.append(f"Year mismatch: {ref_year} vs {crossref_year}")
        
        return issues

validator = BibliographyValidator()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/validate', methods=['POST'])
def validate_bibliography():
    try:
        data = request.get_json()
        bibliography_text = data.get('bibliography', '')
        
        if not bibliography_text.strip():
            return jsonify({'error': 'No bibliography text provided'}), 400
        
        # Parse bibliography using LLM
        parsed_references = validator.parse_bibliography(bibliography_text)
        
        # Validate each reference with progress tracking
        validation_results = []
        total_refs = len(parsed_references)
        
        for i, reference in enumerate(parsed_references, 1):
            print(f"Validating reference {i}/{total_refs}...")
            result = validator.validate_reference(reference)
            validation_results.append(result)
            
            # Add a small delay between validations to be respectful to CrossRef
            if i < total_refs:
                time.sleep(0.2)
        
        return jsonify({
            'success': True,
            'total_references': len(parsed_references),
            'results': validation_results
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download', methods=['POST'])
def download_results():
    try:
        data = request.get_json()
        results = data.get('results', [])
        filename = data.get('filename', 'bibliography_validation')
        
        # Create a temporary file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        
        # Prepare the download data
        download_data = {
            'validation_date': datetime.now().isoformat(),
            'total_references': len(results),
            'summary': {
                'validated': len([r for r in results if r['validation_status'] == 'validated']),
                'partial_match': len([r for r in results if r['validation_status'] == 'partial_match']),
                'not_found': len([r for r in results if r['validation_status'] == 'not_found']),
                'errors': len([r for r in results if r['validation_status'] == 'error'])
            },
            'results': results
        }
        
        json.dump(download_data, temp_file, indent=2)
        temp_file.close()
        
        # Get Downloads directory
        downloads_dir = Path.home() / 'Downloads'
        final_path = downloads_dir / f"{filename}.json"
        
        # Move file to Downloads directory
        import shutil
        shutil.move(temp_file.name, final_path)
        
        return jsonify({
            'success': True,
            'message': f'File saved to {final_path}',
            'path': str(final_path)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)