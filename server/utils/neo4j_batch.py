from typing import List, Dict
import os
from neo4j import Result

class BatchProcessor:
    """Class for batch processing Neo4j queries"""
    
    @staticmethod
    def get_source_info_batch(source_ids: List[str], driver) -> Dict[str, Dict]:
        """
        Batch get source information
        
        Args:
            source_ids: Source ID list
            driver: Neo4j driver
            
        Returns:
            Dict: Mapping from source_id to information
        """
        if not source_ids:
            return {}
            
        # Create result container
        source_info = {}
        
        try:
            # Batch process different types of IDs
            chunk_ids = []
            community_ids = []
            
            # Classify IDs
            for source_id in source_ids:
                if not source_id:
                    source_info[source_id] = {"file_name": "Unknown file"}
                    continue
                    
                # Check ID type
                if len(source_id) == 40:  # SHA1 hash length, is Chunk ID
                    chunk_ids.append(source_id)
                else:
                    # Try to parse composite ID
                    id_parts = source_id.split(",")
                    
                    if len(id_parts) >= 2 and id_parts[0] == "2":
                        chunk_ids.append(id_parts[-1])
                    else:
                        community_id = id_parts[1] if len(id_parts) > 1 else source_id
                        community_ids.append(community_id)
            
            # If there are Chunk IDs, batch query
            if chunk_ids:
                chunk_query = """
                MATCH (n:__Chunk__) 
                WHERE n.id IN $ids 
                RETURN n.id AS id, n.fileName AS fileName
                """
                
                chunk_results = driver.execute_query(
                    chunk_query,
                    {"ids": chunk_ids},
                    result_transformer_=Result.to_df
                )
                
                if not chunk_results.empty:
                    for _, row in chunk_results.iterrows():
                        chunk_id = row['id']
                        file_name = row['fileName']
                        base_name = os.path.basename(file_name) if file_name else "Unknown file"
                        
                        # Find corresponding IDs in original request
                        for src_id in source_ids:
                            if chunk_id == src_id or (len(src_id.split(",")) >= 2 and src_id.split(",")[-1] == chunk_id):
                                source_info[src_id] = {"file_name": base_name}
            
            # If there are Community IDs, batch query
            if community_ids:
                community_query = """
                MATCH (n:__Community__) 
                WHERE n.id IN $ids 
                RETURN n.id AS id
                """
                
                community_results = driver.execute_query(
                    community_query,
                    {"ids": community_ids},
                    result_transformer_=Result.to_df
                )
                
                if not community_results.empty:
                    for _, row in community_results.iterrows():
                        community_id = row['id']
                        
                        # Find corresponding IDs in original request
                        for src_id in source_ids:
                            id_parts = src_id.split(",")
                            if (len(id_parts) > 1 and id_parts[1] == community_id) or src_id == community_id:
                                source_info[src_id] = {"file_name": "Community Summary"}
            
            # Add default information for IDs not found
            for source_id in source_ids:
                if source_id not in source_info:
                    source_info[source_id] = {"file_name": f"Source Text {source_id}"}
            
            return source_info
            
        except Exception as e:
            print(f"Failed to batch get source information: {e}")
            # Return default values
            return {sid: {"file_name": f"Source Text {sid}"} for sid in source_ids}
    
    @staticmethod
    def get_content_batch(chunk_ids: List[str], driver) -> Dict[str, Dict]:
        """
        Batch get content
        
        Args:
            chunk_ids: Chunk ID list
            driver: Neo4j driver
            
        Returns:
            Dict: Mapping from chunk_id to content
        """
        if not chunk_ids:
            return {}
            
        # Create result container
        chunk_content = {}
        
        try:
            # Batch process different types of IDs
            direct_chunk_ids = []
            community_ids = []
            
            # Classify IDs
            for chunk_id in chunk_ids:
                if not chunk_id:
                    chunk_content[chunk_id] = {"content": "No valid source ID provided"}
                    continue
                    
                # Check ID type
                if len(chunk_id) == 40:  # SHA1 hash length, is Chunk ID
                    direct_chunk_ids.append(chunk_id)
                else:
                    # Try to parse composite ID
                    id_parts = chunk_id.split(",")
                    
                    if len(id_parts) >= 2 and id_parts[0] == "2":
                        direct_chunk_ids.append(id_parts[-1])
                    else:
                        community_id = id_parts[1] if len(id_parts) > 1 else chunk_id
                        community_ids.append(community_id)
            
            # If there are direct Chunk IDs, batch query
            if direct_chunk_ids:
                chunk_query = """
                MATCH (n:__Chunk__) 
                WHERE n.id IN $ids 
                RETURN n.id AS id, n.fileName AS fileName, n.text AS text
                """
                
                chunk_results = driver.execute_query(
                    chunk_query,
                    {"ids": direct_chunk_ids},
                    result_transformer_=Result.to_df
                )
                
                if not chunk_results.empty:
                    for _, row in chunk_results.iterrows():
                        chunk_id = row['id']
                        file_name = row.get('fileName', 'Unknown file')
                        text = row.get('text', '')
                        content = f"File Name: {file_name}\n\n{text}"
                        
                        # Find corresponding IDs in original request
                        for original_id in chunk_ids:
                            if chunk_id == original_id or (len(original_id.split(",")) >= 2 and original_id.split(",")[-1] == chunk_id):
                                chunk_content[original_id] = {"content": content}
            
            # If there are Community IDs, batch query
            if community_ids:
                community_query = """
                MATCH (n:__Community__) 
                WHERE n.id IN $ids 
                RETURN n.id AS id, n.summary AS summary, n.full_content AS full_content
                """
                
                community_results = driver.execute_query(
                    community_query,
                    {"ids": community_ids},
                    result_transformer_=Result.to_df
                )
                
                if not community_results.empty:
                    for _, row in community_results.iterrows():
                        comm_id = row['id']
                        summary = row.get('summary', '')
                        full_content = row.get('full_content', '')
                        content = f"Summary:\n{summary}\n\nFull Text:\n{full_content}"
                        
                        # Find corresponding IDs in original request
                        for original_id in chunk_ids:
                            id_parts = original_id.split(",")
                            if (len(id_parts) > 1 and id_parts[1] == comm_id) or original_id == comm_id:
                                chunk_content[original_id] = {"content": content}
            
            # Add default information for IDs not found
            for chunk_id in chunk_ids:
                if chunk_id not in chunk_content:
                    chunk_content[chunk_id] = {"content": f"Related content not found: Source ID {chunk_id}"}
            
            return chunk_content
            
        except Exception as e:
            print(f"Failed to batch get content: {e}")
            # Return default values
            return {cid: {"content": f"Error occurred while retrieving source content: {str(e)}", "chunk_id": cid} for cid in chunk_ids}