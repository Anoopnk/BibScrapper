#!/usr/bin/env python3
"""
Test script to verify CrossRef API functionality
"""

from habanero import Crossref
import json

def test_crossref_api():
    """Test basic CrossRef API functionality"""
    print("🧪 Testing CrossRef API...")
    
    try:
        # Initialize CrossRef API
        crossref = Crossref()
        
        # Test search with a well-known paper
        print("🔍 Searching for 'machine learning' papers...")
        works = crossref.works(query="machine learning", limit=3)
        
        if works and 'message' in works and 'items' in works['message']:
            items = works['message']['items']
            print(f"✅ Found {len(items)} results")
            
            for i, item in enumerate(items, 1):
                title = item.get('title', ['Unknown'])[0] if item.get('title') else 'Unknown'
                doi = item.get('DOI', 'No DOI')
                year = 'Unknown'
                
                if item.get('published-print'):
                    year = item['published-print']['date-parts'][0][0]
                elif item.get('published-online'):
                    year = item['published-online']['date-parts'][0][0]
                
                print(f"  {i}. {title[:80]}...")
                print(f"     DOI: {doi}")
                print(f"     Year: {year}")
                print()
            
            return True
        else:
            print("❌ No results found")
            return False
            
    except Exception as e:
        print(f"❌ CrossRef API test failed: {e}")
        return False

def test_specific_doi():
    """Test fetching a specific DOI"""
    print("🧪 Testing specific DOI lookup...")
    
    try:
        crossref = Crossref()
        
        # Test with a known DOI
        test_doi = "10.1038/nature14539"
        print(f"🔍 Looking up DOI: {test_doi}")
        
        work = crossref.works(ids=test_doi)
        
        if work and 'message' in work:
            item = work['message']
            title = item.get('title', ['Unknown'])[0] if item.get('title') else 'Unknown'
            authors = []
            
            if item.get('author'):
                for author in item['author'][:3]:  # First 3 authors
                    name_parts = []
                    if 'given' in author:
                        name_parts.append(author['given'])
                    if 'family' in author:
                        name_parts.append(author['family'])
                    authors.append(' '.join(name_parts))
            
            print(f"✅ Found paper:")
            print(f"   Title: {title}")
            print(f"   Authors: {', '.join(authors)}")
            print(f"   DOI: {item.get('DOI', 'No DOI')}")
            
            return True
        else:
            print("❌ DOI not found")
            return False
            
    except Exception as e:
        print(f"❌ DOI lookup test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 CrossRef API Test Suite")
    print("=" * 40)
    
    test1_passed = test_crossref_api()
    print("-" * 40)
    test2_passed = test_specific_doi()
    
    print("=" * 40)
    if test1_passed and test2_passed:
        print("✅ All CrossRef API tests passed!")
        print("🎉 The bibliography validator should work correctly")
    else:
        print("❌ Some tests failed")
        print("🔧 Check your internet connection and try again")

if __name__ == '__main__':
    main()