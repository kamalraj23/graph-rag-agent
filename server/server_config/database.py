from graphrag_agent.config.neo4jdb import get_db_manager as original_get_db_manager

class DatabaseManager:
    """Neo4j database management class"""
    def __init__(self):
        self.driver = None

    def close(self):
        """Close database connection"""
        if self.driver:
            self.driver.close()


def get_db_manager():
    return original_get_db_manager()