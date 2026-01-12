import time
import functools


def measure_performance(endpoint_name):
    """
    Performance measurement decorator
    
    Args:
        endpoint_name: API endpoint name
        
    Returns:
        Decorated function
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                
                # Record performance
                duration = time.time() - start_time
                print(f"API Performance - {endpoint_name}: {duration:.4f}s")
                
                return result
            except Exception as e:
                # Record exception and performance
                duration = time.time() - start_time
                print(f"API Exception - {endpoint_name}: {str(e)} ({duration:.4f}s)")
                raise
                
        return wrapper
    return decorator