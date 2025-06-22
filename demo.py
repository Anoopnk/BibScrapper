#!/usr/bin/env python3
"""
Demo script to test bibliography validation without the web interface
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv
from habanero import Crossref

# Load environment variables
load_dotenv()

class SimpleBibliographyValidator:
    def __init__(self):
        self.crossref = Crossref()
    
    def simple_parse_bibliography(self, bibliography_text):
        """Simple bibliography parsing without LLM"""
        references = []
        lines = bibliography_text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#') or len(line) < 20:
                continue
            
            # Simple parsing - extract basic info
            reference = {
                'title': None,
                'authors': None,
                'year': None,
                'journal': None,
                'raw_text': line
            }
            
            # Try to extract year (4 digits in parentheses)
            import re
            year_match = re.search(r'\((\d{4})\)', line)
            if year_match:
                reference['year'] = int(year_match.group(1))
            
            # Try to extract title (text after year and before journal)
            if year_match:
                after_year = line[year_match.end():].strip()
                if after_year.startswith('.'):
                    after_year = after_year[1:].strip()
                
                # Title is usually the first sentence
                title_match = re.search(r'^([^.]+)', after_year)
                if title_match:
                    reference['title'] = title_match.group(1).strip()
            
            references.append(reference)
        
        return references
    
    def validate_reference(self, reference):
        """Validate a single reference using CrossRef API"""
        validation_result = {
            'original': reference,
            'crossref_match': None,
            'validation_status': 'not_found',
            'confidence_score': 0,
            'issues': []
        }
        
        try:
            # Search by title if available
            if reference.get('title') and len(reference['title']) > 10:
                print(f"🔍 Searching for: {reference['title'][:50]}...")
                
                works = self.crossref.works(query=reference['title'], limit=3)
                
                if works and 'message' in works and 'items' in works['message']:
                    items = works['message']['items']
                    
                    if items:
                        best_match = items[0]  # Take the first result
                        validation_result['crossref_match'] = best_match
                        validation_result['confidence_score'] = 0.7  # Simple scoring
                        validation_result['validation_status'] = 'validated'
                        
                        print(f"✅ Found match: {best_match.get('title', ['Unknown'])[0][:50]}...")
                    else:
                        print("❌ No matches found")
                else:
                    print("❌ No results from CrossRef")
            else:
                validation_result['issues'].append("Title too short or missing for effective search")
                print("⚠️ Skipping - title too short or missing")
                
        except Exception as e:
            validation_result['issues'].append(f"CrossRef API error: {str(e)}")
            validation_result['validation_status'] = 'error'
            print(f"❌ Error: {e}")
        
        return validation_result

def main():
    """Demo the bibliography validation"""
    print("📚 Bibliography Validator Demo")
    print("=" * 50)
    
    # Load sample bibliography
    sample_file = Path('sample_bibliography.txt')
    if sample_file.exists():
        bibliography_text = sample_file.read_text()
        print(f"📖 Loaded sample bibliography from {sample_file}")
    else:
        bibliography_text = """
        LeCun, Y., Bengio, Y., & Hinton, G. (2015). Deep learning. Nature, 521(7553), 436-444.
        Goodfellow, I., Bengio, Y., & Courville, A. (2016). Deep Learning. MIT Press.
        """
        print("📖 Using built-in sample bibliography")
    
    print("\n🔍 Starting validation...")
    print("-" * 30)
    
    # Initialize validator
    validator = SimpleBibliographyValidator()
    
    # Parse bibliography
    references = validator.simple_parse_bibliography(bibliography_text)
    print(f"📄 Found {len(references)} references")
    
    # Validate each reference
    results = []
    for i, reference in enumerate(references, 1):
        print(f"\n{i}. Validating reference...")
        result = validator.validate_reference(reference)
        results.append(result)
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Validation Summary")
    print("=" * 50)
    
    validated = len([r for r in results if r['validation_status'] == 'validated'])
    not_found = len([r for r in results if r['validation_status'] == 'not_found'])
    errors = len([r for r in results if r['validation_status'] == 'error'])
    
    print(f"✅ Validated: {validated}")
    print(f"❌ Not Found: {not_found}")
    print(f"🚫 Errors: {errors}")
    print(f"📊 Total: {len(results)}")
    
    # Save results
    output_file = Path('demo_results.json')
    with open(output_file, 'w') as f:
        json.dump({
            'total_references': len(results),
            'summary': {
                'validated': validated,
                'not_found': not_found,
                'errors': errors
            },
            'results': results
        }, f, indent=2, default=str)
    
    print(f"\n💾 Results saved to {output_file}")
    print("\n🎉 Demo completed!")

if __name__ == '__main__':
    main()