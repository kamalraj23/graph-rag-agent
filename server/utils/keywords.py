import re
import shutup
shutup.please()
import jieba
import jieba.analyse


def extract_smart_keywords(query):
    """
    Use jieba to intelligently extract Chinese keywords
    
    Args:
        query: User query text
        
    Returns:
        list: Extracted keyword list
    """
    if not query:
        return []
        
    try:        
        # Common stop words
        stop_words = ['what', 'between', 'happen', 'relationship', 'of', 'and', 'have', 'is', 'in', 'le', 'ma',
                     'why', 'how', 'how', 'how', 'please', 'tell', 'I', 'you', 'he', 'she', 'it',
                     'men', 'this', 'that', 'these', 'those', 'one', 'some', 'once', 'de', 'de', 'zhe']
        
        # Use TF-IDF to extract keywords
        tfidf_keywords = jieba.analyse.extract_tags(query, topK=3)
        
        # Use TextRank to extract keywords
        textrank_keywords = jieba.analyse.textrank(query, topK=3)
        
        # Use precise mode word segmentation to extract words with 2+ characters
        seg_list = jieba.cut(query, cut_all=False)
        seg_words = [word for word in seg_list if len(word) >= 2 and word not in stop_words]
        
        # Merge keywords and deduplicate
        all_keywords = list(set(tfidf_keywords + textrank_keywords + seg_words))
        
        # Sort by length, prioritize longer words
        all_keywords.sort(key=len, reverse=True)
        
        # If keywords exceed 5, only take top 5
        result = all_keywords[:5] if len(all_keywords) > 5 else all_keywords
        
        # If no keywords extracted, try to directly extract entity names
        if not result:
            # Match entity names
            entity_names = re.findall(r'[\u4e00-\u9fa5]{2,}', query)
            result = [name for name in entity_names if name not in stop_words]
        
        return result
        
    except ImportError:
        print("jieba library not installed, using simple word segmentation")
        # Fall back to simple regex matching
        words = re.findall(r'[\u4e00-\u9fa5]{2,}|[a-zA-Z]{2,}', query)
        stop_words = ['what', 'between', 'happen', 'relationship', 'of', 'and', 'have', 'is', 'in', 'le', 'ma']
        return [w for w in words if w not in stop_words]
    except Exception as e:
        print(f"Keyword extraction failed: {e}")
        # Final fallback to direct split
        return [query]