KG_INTERACTION_SCRIPT = """
<script>
    // Global variables for storing graph state
    var originalNodes = [];
    var originalEdges = [];
    var isFiltered = false;
    var lastSelectedNode = null;
    var nodeHistory = [];
    
    // Wait for network initialization to complete
    document.addEventListener('DOMContentLoaded', function() {
        // Save original graph data
        setTimeout(function() {
            try {
                originalNodes = new vis.DataSet(network.body.data.nodes.get());
                originalEdges = new vis.DataSet(network.body.data.edges.get());
                console.log("Graph data saved:", originalNodes.length, "nodes,", originalEdges.length, "relationships");
            } catch(e) {
                console.error("Error saving graph data:", e);
            }
        }, 500);
    });
    
    // Make nodes have a slight animation effect on initial load
    setTimeout(function() {
        try {
            network.once("stabilizationIterationsDone", function() {
                network.setOptions({ 
                    physics: { 
                        stabilization: false,
                        barnesHut: {
                            gravitationalConstant: -2000,  
                            springConstant: 0.04,
                            damping: 0.2,
                        }
                    } 
                });
            });
            network.stabilize(200);
        } catch(e) {
            console.error("Error setting up physics engine:", e);
        }
    }, 1000);
    
    // Create floating control panel
    setTimeout(createControlPanel, 800);
    
    // Add basic event handlers
    try {
        // Add mouse hover effect
        network.on("hoverNode", function(params) {
            document.body.style.cursor = 'pointer';
        });
        
        network.on("blurNode", function(params) {
            document.body.style.cursor = 'default';
        });
        
        // Handle node double-click event - Neo4j-style neighbor viewing
        network.on("doubleClick", function(params) {
            if (params.nodes.length > 0) {
                var nodeId = params.nodes[0];
                focusOnNode(nodeId);
            }
        });
        
        // Add click background event - restore full graph
        network.on("click", function(params) {
            if (params.nodes.length === 0 && params.edges.length === 0) {
                resetGraph();
            }
        });
        
        // Add right-click menu functionality
        network.on("oncontext", function(params) {
            params.event.preventDefault();
            var nodeId = network.getNodeAt(params.pointer.DOM);
            
            if (nodeId) {
                showContextMenu(nodeId, params);
            }
        });
    } catch(e) {
        console.error("Error adding event handlers:", e);
    }
    
    // Create floating control panel function
    function createControlPanel() {
        try {
            // Create control panel container
            var controlPanel = document.createElement('div');
            controlPanel.id = 'graph-control-panel';
            controlPanel.className = 'graph-control-panel';
            
            // Add control panel title
            var panelTitle = document.createElement('div');
            panelTitle.style.fontWeight = 'bold';
            panelTitle.style.marginBottom = '8px';
            panelTitle.style.borderBottom = '1px solid #eee';
            panelTitle.style.paddingBottom = '5px';
            panelTitle.textContent = 'Graph Control';
            controlPanel.appendChild(panelTitle);
            
            // Add reset button
            var resetButton = document.createElement('button');
            resetButton.textContent = 'Reset Graph';
            resetButton.className = 'graph-control-button';
            resetButton.onclick = resetGraph;
            controlPanel.appendChild(resetButton);
            
            // Add back button
            var backButton = document.createElement('button');
            backButton.textContent = 'Go Back';
            backButton.className = 'graph-control-button';
            backButton.onclick = goBack;
            controlPanel.appendChild(backButton);
            
            // Add information display area
            var infoDiv = document.createElement('div');
            infoDiv.id = 'graph-info';
            infoDiv.className = 'graph-info';
            controlPanel.appendChild(infoDiv);
            
            // Add control panel to document
            var networkContainer = document.querySelector('.vis-network');
            if (networkContainer && networkContainer.parentNode) {
                networkContainer.parentNode.appendChild(controlPanel);
                console.log("Control panel created");
            } else {
                console.error("Network container not found");
            }
        } catch(e) {
            console.error("Error creating control panel:", e);
        }
    }
    
    // Display right-click menu
    function showContextMenu(nodeId, params) {
        try {
            // Get node information
            var nodeInfo = network.body.data.nodes.get(nodeId);
            
            // Create or get context menu
            var contextMenu = document.getElementById('node-context-menu');
            if (!contextMenu) {
                contextMenu = document.createElement('div');
                contextMenu.id = 'node-context-menu';
                contextMenu.className = 'node-context-menu';
                document.body.appendChild(contextMenu);
                
                // Click elsewhere to close menu
                document.addEventListener('click', function() {
                    if (contextMenu) contextMenu.style.display = 'none';
                });
            }
            
            // Set menu position
            var canvasRect = params.event.srcElement.getBoundingClientRect();
            contextMenu.style.left = (canvasRect.left + params.pointer.DOM.x) + 'px';
            contextMenu.style.top = (canvasRect.top + params.pointer.DOM.y) + 'px';
            
            // Set menu content
            var label = nodeInfo.label || nodeId;
            var group = nodeInfo.group || "Unknown Type";
            
            contextMenu.innerHTML = `
                <div class="node-context-menu-header">
                    ${label}
                </div>
                <div class="node-context-menu-item" id="focus-node">
                    🔍 Focus on this node
                </div>
                <div class="node-context-menu-item" id="hide-node">
                    🚫 Hide this node
                </div>
                <div class="node-context-menu-item" id="show-info">
                    ℹ️ View details
                </div>
                <div class="node-context-menu-header" style="margin-top:5px;font-size:11px;color:#666;border-bottom:none;">
                    Type: ${group}
                </div>
            `;
            
            // Display menu
            contextMenu.style.display = 'block';
            
            // Add menu item click events
            document.getElementById('focus-node').onclick = function(e) {
                e.stopPropagation();
                focusOnNode(nodeId);
                contextMenu.style.display = 'none';
            };
            
            document.getElementById('hide-node').onclick = function(e) {
                e.stopPropagation();
                // Remove node from current view
                network.body.data.nodes.remove(nodeId);
                contextMenu.style.display = 'none';
            };
            
            document.getElementById('show-info').onclick = function(e) {
                e.stopPropagation();
                showNodeDetails(nodeId);
                contextMenu.style.display = 'none';
            };
        } catch(e) {
            console.error("Error displaying context menu:", e);
        }
    }
    
    // Display node detailed information
    function showNodeDetails(nodeId) {
        try {
            var node = network.body.data.nodes.get(nodeId);
            if (!node) return;
            
            // Format information
            var details = '';
            details += `<div style="font-weight:bold;margin-bottom:5px;">Node ID: ${node.id}</div>`;
            details += `<div style="margin-bottom:5px;">Label: ${node.label || 'None'}</div>`;
            details += `<div style="margin-bottom:5px;">Type: ${node.group || 'Unknown'}</div>`;
            details += `<div>Description: ${node.description || 'No description'}</div>`;
            
            // Find connected edges and nodes
            var connectedNodes = [];
            var connectedEdges = [];
            
            var edges = network.body.data.edges.get();
            edges.forEach(function(edge) {
                if (edge.from === nodeId || edge.to === nodeId) {
                    connectedEdges.push(edge);
                    var connectedNodeId = edge.from === nodeId ? edge.to : edge.from;
                    if (!connectedNodes.includes(connectedNodeId)) {
                        connectedNodes.push(connectedNodeId);
                    }
                }
            });
            
            // Add connection information
            details += `<div style="margin-top:10px;"><strong>Connected Nodes:</strong> ${connectedNodes.length}</div>`;
            details += `<div><strong>Relationship Count:</strong> ${connectedEdges.length}</div>`;
            
            // Create or update information display area
            var infoDiv = document.getElementById('graph-info');
            if (infoDiv) {
                infoDiv.innerHTML = details;
            }
            
            // Highlight selected node
            network.body.data.nodes.update([{
                id: nodeId,
                borderWidth: 3,
                borderColor: '#FF5733',
                size: 35
            }]);
        } catch(e) {
            console.error("Error displaying node details:", e);
        }
    }
    
    // Function to get connected nodes and edges
    function getConnectedNodes(nodeId) {
        try {
            var connectedNodes = [nodeId];
            var connectedEdges = [];
            
            // Get all edges connected to current node
            var edges = network.body.data.edges.get();
            for (var i = 0; i < edges.length; i++) {
                var edge = edges[i];
                if (edge.from === nodeId || edge.to === nodeId) {
                    connectedEdges.push(edge.id);
                    
                    // Add node at other end of edge
                    var connectedNodeId = edge.from === nodeId ? edge.to : edge.from;
                    if (!connectedNodes.includes(connectedNodeId)) {
                        connectedNodes.push(connectedNodeId);
                    }
                }
            }
            
            return {
                nodes: connectedNodes,
                edges: connectedEdges
            };
        } catch(e) {
            console.error("Error getting connected nodes:", e);
            return { nodes: [nodeId], edges: [] };
        }
    }
    
    // Function to focus on node
    function focusOnNode(nodeId) {
        try {
            // Save history state
            if (lastSelectedNode !== nodeId) {
                nodeHistory.push({
                    nodeId: lastSelectedNode,
                    isFiltered: isFiltered
                });
            }
            
            // Update node state
            lastSelectedNode = nodeId;
            isFiltered = true;
            
            // Get node information
            var nodeInfo = network.body.data.nodes.get(nodeId);
            var nodeLabel = nodeInfo.label || nodeId;
            
            // Get nodes and edges connected to selected node
            var connected = getConnectedNodes(nodeId);
            
            // Update graph to show only connected nodes and edges
            var connectedNodes = network.body.data.nodes.get(connected.nodes);
            var connectedEdges = network.body.data.edges.get(connected.edges);
            
            network.body.data.nodes.clear();
            network.body.data.edges.clear();
            
            network.body.data.nodes.add(connectedNodes);
            network.body.data.edges.add(connectedEdges);
            
            // Update info panel
            updateInfoPanel(nodeLabel, connected.nodes.length - 1, connected.edges.length);
            
            // Highlight selected node
            network.body.data.nodes.update([{
                id: nodeId,
                borderWidth: 3,
                borderColor: '#FF5733',
                size: 35
            }]);
            
            // Focus and fit view
            network.focus(nodeId, {
                scale: 1.2,
                animation: true
            });
            
            console.log("Focused on node:", nodeId);
        } catch(e) {
            console.error("Error focusing on node:", e);
        }
    }
    
    // Function to reset graph
    function resetGraph() {
        try {
            if (!isFiltered || !originalNodes || originalNodes.length === 0) return;
            
            // Clear history
            nodeHistory = [];
            lastSelectedNode = null;
            isFiltered = false;
            
            // Restore original data
            network.body.data.nodes.clear();
            network.body.data.edges.clear();
            
            network.body.data.nodes.add(originalNodes.get());
            network.body.data.edges.add(originalEdges.get());
            
            // Reset view
            network.fit({
                animation: true
            });
            
            // Clear info panel
            var infoDiv = document.getElementById('graph-info');
            if (infoDiv) infoDiv.innerHTML = '';
            
            console.log("Graph reset");
        } catch(e) {
            console.error("Error resetting graph:", e);
        }
    }
    
    // Function to go back
    function goBack() {
        try {
            if (nodeHistory.length === 0) {
                // If no history, reset graph
                resetGraph();
                return;
            }
            
            // Get previous state
            var prevState = nodeHistory.pop();
            
            if (prevState.isFiltered && prevState.nodeId !== null) {
                // If previous state was filtered, focus on that node
                focusOnNode(prevState.nodeId);
                // Remove just added state
                nodeHistory.pop();
            } else {
                // If previous state was not filtered, reset graph
                resetGraph();
            }
            
            console.log("Going back");
        } catch(e) {
            console.error("Error going back:", e);
        }
    }
    
    // Update info panel
    function updateInfoPanel(nodeLabel, connectedCount, edgesCount) {
        try {
            var infoDiv = document.getElementById('graph-info');
            if (!infoDiv) return;
            
            infoDiv.innerHTML = `
                <div style="margin-bottom:5px;"><strong>Current Node:</strong> ${nodeLabel}</div>
                <div><strong>Connected Nodes:</strong> ${connectedCount}</div>
                <div><strong>Relationship Count:</strong> ${edgesCount}</div>
                <div style="margin-top:8px;font-style:italic;font-size:11px;">Double-click node to view its connections</div>
                <div style="font-style:italic;font-size:11px;">Click blank space to reset graph</div>
            `;
        } catch(e) {
            console.error("Error updating info panel:", e);
        }
    }
</script>
"""