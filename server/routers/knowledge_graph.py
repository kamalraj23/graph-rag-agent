from fastapi import APIRouter, HTTPException
from typing import Optional
import traceback
from services.kg_service import (
    get_knowledge_graph, 
    extract_kg_from_message, 
    get_chunks,
    get_shortest_path,
    get_one_two_hop_paths,
    get_common_neighbors,
    get_all_paths,
    get_entity_cycles,
    get_entity_influence,
    get_simplified_community,
)
from server_config.database import get_db_manager
from models.schemas import (ReasoningRequest, EntityData, EntityDeleteData, EntitySearchFilter, EntityUpdateData,
                            RelationData, RelationDeleteData, RelationSearchFilter, RelationUpdateData)

# Create router
router = APIRouter()


@router.get("/knowledge_graph")
async def knowledge_graph(limit: int = 100, query: Optional[str] = None):
    """
    Get knowledge graph data
    
    Args:
        limit: Node count limit
        query: Query condition (optional)
        
    Returns:
        Dict: Knowledge graph data, containing nodes and links
    """
    return get_knowledge_graph(limit, query)


@router.get("/knowledge_graph_from_message")
async def knowledge_graph_from_message(message: Optional[str] = None, query: Optional[str] = None):
    """
    Extract knowledge graph data from message text
    
    Args:
        message: Message text
        query: Query content (optional)
        
    Returns:
        Dict: Knowledge graph data, containing nodes and links
    """
    if not message:
        return {"nodes": [], "links": []}
    
    return extract_kg_from_message(message, query)

@router.get("/chunks")
async def chunks(limit: int = 10, offset: int = 0):
    """
    Get text chunks from database
    
    Args:
        limit: Return count limit
        offset: Offset
        
    Returns:
        Dict: Text chunk data and total count
    """
    return get_chunks(limit, offset)

@router.post("/kg_reasoning")
async def knowledge_graph_reasoning(request: ReasoningRequest):
    """
    Execute knowledge graph reasoning
    """
    try:
        # Get database connection
        db_manager = get_db_manager()
        driver = db_manager.get_driver()
        
        # Process parameters to ensure safe passing to Neo4j
        reasoning_type = request.reasoning_type
        entity_a = request.entity_a.strip()
        entity_b = request.entity_b.strip() if request.entity_b else None
        max_depth = min(max(1, request.max_depth), 5)  # Ensure within 1-5 range
        algorithm = request.algorithm
        
        print(f"Reasoning request: type={reasoning_type}, entityA={entity_a}, entityB={entity_b}, depth={max_depth}, algorithm={algorithm}")
        
        # Community detection system
        if reasoning_type == "entity_community":
            return await process_community_detection(entity_a, max_depth, algorithm)
            
        # Other reasoning types
        if reasoning_type == "shortest_path":
            if not entity_b:
                return {"error": "Shortest path query requires two entities", "nodes": [], "links": []}
            result = get_shortest_path(driver, entity_a, entity_b, max_depth)
        elif reasoning_type == "one_two_hop":
            if not entity_b:
                return {"error": "One-to-two hop relationship query requires two entities", "nodes": [], "links": []}
            result = get_one_two_hop_paths(driver, entity_a, entity_b)
        elif reasoning_type == "common_neighbors":
            if not entity_b:
                return {"error": "Common neighbors query requires two entities", "nodes": [], "links": []}
            result = get_common_neighbors(driver, entity_a, entity_b)
        elif reasoning_type == "all_paths":
            if not entity_b:
                return {"error": "Relationship path query requires two entities", "nodes": [], "links": []}
            result = get_all_paths(driver, entity_a, entity_b, max_depth)
        elif reasoning_type == "entity_cycles":
            result = get_entity_cycles(driver, entity_a, max_depth)
        elif reasoning_type == "entity_influence":
            result = get_entity_influence(driver, entity_a, max_depth)
        else:
            return {"error": "Unknown reasoning type", "nodes": [], "links": []}
        
        return result
    except Exception as e:
        print(f"Reasoning query exception: {str(e)}")
        traceback.print_exc()
        return {"error": str(e), "nodes": [], "links": []}

async def process_community_detection(entity_id: str, max_depth: int, algorithm: str):
    """Execute professional community detection process"""
    try:
        # First check if entity already exists in a community
        community_info = await get_entity_community_from_db(entity_id)
        if community_info and community_info.get("nodes") and community_info.get("links"):
            print(f"Entity {entity_id} already has community information, returning directly")
            return community_info
            
        # Entity has no community information, use simplified version to return query results
        print(f"Entity {entity_id} has no community information, using simplified version")
        db_manager = get_db_manager()
        driver = db_manager.get_driver()
        return get_simplified_community(driver, entity_id, max_depth)
    except Exception as e:
        print(f"Community detection processing failed: {str(e)}")
        traceback.print_exc()
        return {"error": str(e), "nodes": [], "links": []}

async def get_entity_community_from_db(entity_id: str):
    """Get entity's community information from database"""
    try:
        db_manager = get_db_manager()
        graph = db_manager.get_graph()
        
        # Query community that entity belongs to
        community_result = graph.query("""
        MATCH (e:__Entity__ {id: $entity_id})-[:IN_COMMUNITY]->(c:__Community__)
        RETURN c.id AS community_id
        LIMIT 1
        """, params={"entity_id": entity_id})
        
        if not community_result:
            return None
            
        community_id = community_result[0].get("community_id")
        if not community_id:
            return None
            
        # Get all nodes and relationships in this community
        community_data = graph.query("""
        // Get all entities in the community
        MATCH (c:__Community__ {id: $community_id})<-[:IN_COMMUNITY]-(e:__Entity__)
        WITH c, collect({
            id: e.id,
            description: e.description,
            labels: labels(e)
        }) AS entities
        
        // Get community summary
        OPTIONAL MATCH (c)
        WHERE c.summary IS NOT NULL
        
        // Get relationships between entities
        CALL {
            WITH c
            MATCH (c)<-[:IN_COMMUNITY]-(e1:__Entity__)-[r]->(e2:__Entity__)-[:IN_COMMUNITY]->(c)
            RETURN collect({
                source: e1.id,
                target: e2.id,
                type: type(r)
            }) AS relationships
        }
        
        // Return community information
        RETURN 
            c.id AS community_id,
            c.summary AS summary,
            entities,
            relationships
        """, params={"community_id": community_id})
        
        if not community_data:
            return None
            
        # Build visualization format
        nodes = []
        links = []
        community_summary = community_data[0].get("summary", "No community summary")
        
        # Process nodes
        for entity in community_data[0].get("entities", []):
            entity_labels = entity.get("labels", [])
            group = [label for label in entity_labels if label != "__Entity__"]
            group = group[0] if group else "Unknown"
            
            # Mark center entity
            if entity.get("id") == entity_id:
                group = "Center"
                
            nodes.append({
                "id": entity.get("id"),
                "label": entity.get("id"),
                "description": entity.get("description", ""),
                "group": group
            })
        
        # Process relationships
        for rel in community_data[0].get("relationships", []):
            links.append({
                "source": rel.get("source"),
                "target": rel.get("target"),
                "label": rel.get("type"),
                "weight": 1
            })
        
        # Get community statistics
        stats = {
            "id": community_id,
            "entity_count": len(nodes),
            "relation_count": len(links),
            "summary": community_summary
        }
        
        return {
            "nodes": nodes,
            "links": links,
            "community_info": stats
        }
            
    except Exception as e:
        print(f"Failed to get community information: {str(e)}")
        return None

@router.get("/entity_types")
def get_entity_types():
    db_manager = get_db_manager()
    try:
        # Query entity types
        result = db_manager.execute_query("""
        MATCH (e:__Entity__)
        RETURN DISTINCT
        CASE WHEN size(labels(e)) > 1 
             THEN [lbl IN labels(e) WHERE lbl <> '__Entity__'][0] 
             ELSE 'Unknown' 
        END AS entity_type
        ORDER BY entity_type
        """)
        
        # DataFrame processing
        entity_types = result['entity_type'].tolist() if 'entity_type' in result.columns else []
        
        return {"entity_types": entity_types}
    except Exception as e:
        print(e)
        traceback.print_exc()  # Print full stack trace
        raise HTTPException(status_code=500, detail=f"Failed to get entity types: {str(e)}")


@router.get("/relation_types")
def get_relation_types():
    db_manager = get_db_manager()
    try:
        # Query relation types
        result = db_manager.execute_query("""
        MATCH ()-[r]->()
        RETURN DISTINCT type(r) AS relation_type
        ORDER BY relation_type
        """)
        
        # DataFrame processing
        relation_types = result['relation_type'].tolist() if 'relation_type' in result.columns else []
        
        return {"relation_types": relation_types}
    except Exception as e:
        print(e)
        traceback.print_exc()  # Print full stack trace
        raise HTTPException(status_code=500, detail=f"Failed to get relation types: {str(e)}")


@router.post("/entities/search")
def search_entities(filters: EntitySearchFilter):
    db_manager = get_db_manager()
    try:
        # Build query conditions
        conditions = ["e:__Entity__"]
        params = {}
        
        if filters.type:
            conditions.append(f"e:{filters.type}")
        
        if filters.term:
            conditions.append("e.id CONTAINS $term")
            params["term"] = filters.term
        
        # Build complete query
        query = f"""
        MATCH (e)
        WHERE {' AND '.join(conditions)}
        RETURN e.id AS id,
               COALESCE(e.id, '') AS name,
               CASE WHEN size(labels(e)) > 1 
                    THEN [lbl IN labels(e) WHERE lbl <> '__Entity__'][0] 
                    ELSE 'Unknown' 
               END AS type,
               COALESCE(e.description, '') AS description
        LIMIT {filters.limit}
        """
        
        result = db_manager.execute_query(query, params)
        
        # Check if result is None
        if result is None:
            return {"entities": []}
            
        # DataFrame processing
        entities = []
        if not result.empty:
            for _, row in result.iterrows():
                entity = {
                    "id": row['id'] if 'id' in row and row['id'] is not None else '',
                    "name": row['name'] if 'name' in row and row['name'] is not None else '',
                    "type": row['type'] if 'type' in row and row['type'] is not None else 'Unknown',
                    "description": row['description'] if 'description' in row and row['description'] is not None else '',
                    "properties": {}
                }
                entities.append(entity)
        
        return {"entities": entities}
    except Exception as e:
        print(e)
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to search entities: {str(e)}")


@router.post("/relations/search")
def search_relations(filters: RelationSearchFilter):
    db_manager = get_db_manager()
    try:
        # Build query conditions
        conditions = []
        params = {}
        
        if filters.source:
            conditions.append("e1.id = $source")
            params["source"] = filters.source
        
        if filters.target:
            conditions.append("e2.id = $target")
            params["target"] = filters.target
        
        if filters.type:
            conditions.append("type(r) = $relType")
            params["relType"] = filters.type
        
        # Build complete query
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        
        query = f"""
        MATCH (e1:__Entity__)-[r]->(e2:__Entity__)
        {where_clause}
        RETURN e1.id AS source,
               type(r) AS type,
               e2.id AS target,
               COALESCE(r.description, '') AS description,
               COALESCE(r.weight, 0.5) AS weight
        LIMIT {filters.limit}
        """
        
        result = db_manager.execute_query(query, params)
        
        # DataFrame processing
        relations = []
        if not result.empty:
            for _, row in result.iterrows():
                relation = {
                    "source": row['source'] if 'source' in row else None,
                    "type": row['type'] if 'type' in row else None,
                    "target": row['target'] if 'target' in row else None,
                    "description": row['description'] if 'description' in row else '',
                    "weight": row['weight'] if 'weight' in row else 0.5,
                    "properties": {}
                }
                relations.append(relation)
        
        return {"relations": relations}
    except Exception as e:
        print(e)
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to search relations: {str(e)}")


@router.post("/entity/create")
def create_entity(entity_data: EntityData):
    db_manager = get_db_manager()
    try:
        # Check if entity already exists
        check_query = """
        MATCH (e:__Entity__ {id: $id})
        RETURN count(e) AS count
        """
        
        check_result = db_manager.execute_query(check_query, {"id": entity_data.id})
        
        if not check_result.empty and check_result.iloc[0]['count'] > 0:
            return {"success": False, "message": f"Entity ID '{entity_data.id}' already exists"}
        
        # Create entity, set basic properties
        create_query = f"""
        CREATE (e:__Entity__:{entity_data.type} {{
            id: $id,
            name: $name,
            description: $description
        }})
        RETURN e.id AS id
        """
        
        params = {
            "id": entity_data.id,
            "name": entity_data.name,
            "description": entity_data.description
        }
        
        result = db_manager.execute_query(create_query, params)
        
        if not result.empty:
            return {"success": True, "id": result.iloc[0]['id']}
        else:
            return {"success": False, "message": "Failed to create entity: Could not get return result"}
    except Exception as e:
        print(e)
        traceback.print_exc()
        return {"success": False, "message": f"Failed to create entity: {str(e)}"}


@router.post("/entity/update")
def update_entity(entity_data: EntityUpdateData):
    db_manager = get_db_manager()
    try:
        # Check if entity exists
        check_query = """
        MATCH (e:__Entity__ {id: $id})
        RETURN count(e) AS count
        """
        
        check_result = db_manager.execute_query(check_query, {"id": entity_data.id})
        
        if check_result.empty or check_result.iloc[0]['count'] == 0:
            return {"success": False, "message": f"Entity ID '{entity_data.id}' does not exist"}
        
        # Build update parameters
        params = {"id": entity_data.id}
        set_clauses = []
        
        if entity_data.name is not None:
            set_clauses.append("e.name = $name")
            params["name"] = entity_data.name
        
        if entity_data.description is not None:
            set_clauses.append("e.description = $description")
            params["description"] = entity_data.description
        
        # If type needs to be updated, first remove old labels, then add new labels
        if entity_data.type is not None:
            # Get current entity labels
            labels_query = """
            MATCH (e:__Entity__ {id: $id})
            RETURN labels(e) AS labels
            """
            
            labels_result = db_manager.execute_query(labels_query, {"id": entity_data.id})
            
            if not labels_result.empty:
                current_labels = labels_result.iloc[0]['labels']
                
                # Remove labels that are not __Entity__
                remove_labels = [label for label in current_labels if label != "__Entity__"]
                
                # Execute update
                update_type_query = f"""
                MATCH (e:__Entity__ {{id: $id}})
                {' '.join(f'REMOVE e:{label}' for label in remove_labels)}
                SET e:{entity_data.type}
                RETURN e.id as id
                """
                
                db_manager.execute_query(update_type_query, {"id": entity_data.id})
        
        # Execute update
        if set_clauses:
            update_query = f"""
            MATCH (e:__Entity__ {{id: $id}})
            SET {', '.join(set_clauses)}
            RETURN e.id as id
            """
            
            db_manager.execute_query(update_query, params)
        
        return {"success": True}
    except Exception as e:
        print(e)
        traceback.print_exc()
        return {"success": False, "message": f"Failed to update entity: {str(e)}"}


@router.post("/entity/delete")
def delete_entity(entity_data: EntityDeleteData):
    db_manager = get_db_manager()
    try:
        # Check if entity exists
        check_query = """
        MATCH (e:__Entity__ {id: $id})
        RETURN count(e) AS count
        """
        
        check_result = db_manager.execute_query(check_query, {"id": entity_data.id})
        
        # Check if result is None
        if check_result is None:
            return {"success": False, "message": "Failed to check entity existence: Query returned empty"}
            
        # Check if count result exists
        if check_result.empty:
            return {"success": False, "message": f"Entity ID '{entity_data.id}' does not exist: Query result is empty"}
            
        # Safely access count value
        count_value = 0
        if 'count' in check_result.columns:
            count_value = check_result.iloc[0]['count']
            
        if count_value == 0:
            return {"success": False, "message": f"Entity ID '{entity_data.id}' does not exist"}
        
        # Delete all relationships of the entity
        delete_rels_query = """
        MATCH (e:__Entity__ {id: $id})-[r]-()
        DELETE r
        """
        
        db_manager.execute_query(delete_rels_query, {"id": entity_data.id})
        
        # Delete entity
        delete_query = """
        MATCH (e:__Entity__ {id: $id})
        DELETE e
        """
        
        db_manager.execute_query(delete_query, {"id": entity_data.id})
        
        return {"success": True}
    except Exception as e:
        print(e)
        traceback.print_exc()
        return {"success": False, "message": f"Failed to delete entity: {str(e)}"}


@router.post("/relation/create")
def create_relation(relation_data: RelationData):
    db_manager = get_db_manager()
    try:
        # Check if source and target entities exist
        check_query = """
        MATCH (e1:__Entity__ {id: $source})
        MATCH (e2:__Entity__ {id: $target})
        RETURN count(e1) AS source_count, count(e2) AS target_count
        """
        
        check_result = db_manager.execute_query(check_query, {
            "source": relation_data.source,
            "target": relation_data.target
        })
        
        if not check_result.empty:
            if check_result.iloc[0]['source_count'] == 0:
                return {"success": False, "message": f"Source entity '{relation_data.source}' does not exist"}
            
            if check_result.iloc[0]['target_count'] == 0:
                return {"success": False, "message": f"Target entity '{relation_data.target}' does not exist"}
        else:
            return {"success": False, "message": "Unable to verify entity existence"}
        
        # Check if relation already exists
        rel_check_query = """
        MATCH (e1:__Entity__ {id: $source})-[r]->(e2:__Entity__ {id: $target})
        WHERE type(r) = $relType
        RETURN count(r) AS rel_count
        """
        
        rel_check_result = db_manager.execute_query(rel_check_query, {
            "source": relation_data.source,
            "target": relation_data.target,
            "relType": relation_data.type
        })
        
        if not rel_check_result.empty and rel_check_result.iloc[0]['rel_count'] > 0:
            return {"success": False, "message": f"Relation '{relation_data.source} -[{relation_data.type}]-> {relation_data.target}' already exists"}
        
        # Create relation, only use basic properties
        create_query = f"""
        MATCH (e1:__Entity__ {{id: $source}})
        MATCH (e2:__Entity__ {{id: $target}})
        CREATE (e1)-[r:{relation_data.type} {{
            description: $description,
            weight: $weight
        }}]->(e2)
        RETURN type(r) AS type
        """
        
        params = {
            "source": relation_data.source,
            "target": relation_data.target,
            "description": relation_data.description,
            "weight": relation_data.weight
        }
        
        result = db_manager.execute_query(create_query, params)
        
        if not result.empty:
            return {"success": True, "type": result.iloc[0]['type']}
        else:
            return {"success": False, "message": "Failed to create relation: Could not get return result"}
    except Exception as e:
        print(e)
        traceback.print_exc()
        return {"success": False, "message": f"Failed to create relation: {str(e)}"}


@router.post("/relation/update")
def update_relation(relation_data: RelationUpdateData):
    db_manager = get_db_manager()
    try:
        # Check if relation exists
        check_query = """
        MATCH (e1:__Entity__ {id: $source})-[r]->(e2:__Entity__ {id: $target})
        WHERE type(r) = $relType
        RETURN count(r) AS count
        """
        
        check_result = db_manager.execute_query(check_query, {
            "source": relation_data.source,
            "target": relation_data.target,
            "relType": relation_data.original_type
        })
        
        if check_result.empty or check_result.iloc[0]['count'] == 0:
            return {"success": False, "message": f"Relation '{relation_data.source} -[{relation_data.original_type}]-> {relation_data.target}' does not exist"}
        
        # If relation type needs to be changed, delete old relation and create new one
        if relation_data.new_type and relation_data.new_type != relation_data.original_type:
            # Get all properties of current relation
            get_props_query = """
            MATCH (e1:__Entity__ {id: $source})-[r]->(e2:__Entity__ {id: $target})
            WHERE type(r) = $relType
            RETURN r.description AS description,
                   r.weight AS weight
            """
            
            props_result = db_manager.execute_query(get_props_query, {
                "source": relation_data.source,
                "target": relation_data.target,
                "relType": relation_data.original_type
            })
            
            # Delete old relation
            delete_query = """
            MATCH (e1:__Entity__ {id: $source})-[r]->(e2:__Entity__ {id: $target})
            WHERE type(r) = $relType
            DELETE r
            """
            
            db_manager.execute_query(delete_query, {
                "source": relation_data.source,
                "target": relation_data.target,
                "relType": relation_data.original_type
            })
            
            # Prepare new relation properties
            if not props_result.empty:
                props = props_result.iloc[0]
                
                description = relation_data.description if relation_data.description is not None else props['description'] if 'description' in props else ''
                weight = relation_data.weight if relation_data.weight is not None else props['weight'] if 'weight' in props else 0.5
                
                # Create new relation
                create_query = f"""
                MATCH (e1:__Entity__ {{id: $source}})
                MATCH (e2:__Entity__ {{id: $target}})
                CREATE (e1)-[r:{relation_data.new_type} {{
                    description: $description,
                    weight: $weight
                }}]->(e2)
                RETURN type(r) AS type
                """
                
                db_manager.execute_query(create_query, {
                    "source": relation_data.source,
                    "target": relation_data.target,
                    "description": description,
                    "weight": weight
                })
            else:
                # If original properties were not retrieved, use default values
                create_query = f"""
                MATCH (e1:__Entity__ {{id: $source}})
                MATCH (e2:__Entity__ {{id: $target}})
                CREATE (e1)-[r:{relation_data.new_type} {{
                    description: $description,
                    weight: $weight
                }}]->(e2)
                RETURN type(r) AS type
                """
                
                db_manager.execute_query(create_query, {
                    "source": relation_data.source,
                    "target": relation_data.target,
                    "description": relation_data.description or '',
                    "weight": relation_data.weight or 0.5
                })
        else:
            # Build update parameters
            params = {
                "source": relation_data.source,
                "target": relation_data.target,
                "relType": relation_data.original_type
            }
            set_clauses = []
            
            if relation_data.description is not None:
                set_clauses.append("r.description = $description")
                params["description"] = relation_data.description
            
            if relation_data.weight is not None:
                set_clauses.append("r.weight = $weight")
                params["weight"] = relation_data.weight
            
            # Execute update
            if set_clauses:
                update_query = f"""
                MATCH (e1:__Entity__ {{id: $source}})-[r]->(e2:__Entity__ {{id: $target}})
                WHERE type(r) = $relType
                SET {', '.join(set_clauses)}
                RETURN type(r) as type
                """
                
                db_manager.execute_query(update_query, params)
        
        return {"success": True}
    except Exception as e:
        print(e)
        traceback.print_exc()
        return {"success": False, "message": f"Failed to update relation: {str(e)}"}


@router.post("/relation/delete")
def delete_relation(relation_data: RelationDeleteData):
    db_manager = get_db_manager()
    try:
        # Check if relation exists
        check_query = """
        MATCH (e1:__Entity__ {id: $source})-[r]->(e2:__Entity__ {id: $target})
        WHERE type(r) = $relType
        RETURN count(r) AS count
        """
        
        check_result = db_manager.execute_query(check_query, {
            "source": relation_data.source,
            "target": relation_data.target,
            "relType": relation_data.type
        })
        
        if check_result.empty or check_result.iloc[0]['count'] == 0:
            return {"success": False, "message": f"Relation '{relation_data.source} -[{relation_data.type}]-> {relation_data.target}' does not exist"}
        
        # Delete relation
        delete_query = """
        MATCH (e1:__Entity__ {id: $source})-[r]->(e2:__Entity__ {id: $target})
        WHERE type(r) = $relType
        DELETE r
        """
        
        db_manager.execute_query(delete_query, {
            "source": relation_data.source,
            "target": relation_data.target,
            "relType": relation_data.type
        })
        
        return {"success": True}
    except Exception as e:
        print(e)
        traceback.print_exc()
        return {"success": False, "message": f"Failed to delete relation: {str(e)}"}