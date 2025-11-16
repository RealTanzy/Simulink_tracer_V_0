"""
Line Follower - The "Brain" (Navigation System)
Uses networkx to build graph and trace paths from inputs to outputs
Enhanced with robust graph cleaning, validation, and multi-path support
"""

from collections import deque, defaultdict
from typing import List, Dict, Set, Tuple, Optional
import networkx as nx


def build_graph(nodes: List[Dict], connections: List[Dict]) -> nx.DiGraph:
    """
    Build a directed graph from nodes and connections with enhanced validation.
    
    Args:
        nodes: List of node dictionaries with 'name' and 'type'
        connections: List of connection dictionaries with 'from' and 'to'
        
    Returns:
        NetworkX directed graph with cleaned and validated structure
    """
    G = nx.DiGraph()
    
    # Add all nodes with their type attribute
    node_names = set()
    for node in nodes:
        name = node['name']
        if name and name.strip():  # Only add non-empty node names
            node_names.add(name)
            G.add_node(name, 
                      type=node['type'],
                      x=node.get('x', 0),
                      y=node.get('y', 0))
    
    # Add edges with validation and deduplication
    edge_count = defaultdict(int)
    for conn in connections:
        from_node = conn['from']
        to_node = conn['to']
        
        # Validate both nodes exist and are different
        if (from_node in node_names and to_node in node_names and 
            from_node != to_node):
            
            # Track edge frequency (for debugging duplicate connections)
            edge_key = (from_node, to_node)
            edge_count[edge_key] += 1
            
            # Add edge with weight based on frequency
            if not G.has_edge(from_node, to_node):
                G.add_edge(from_node, to_node, weight=1)
            else:
                # Increment weight for duplicate connections
                G[from_node][to_node]['weight'] += 1
    
    return G


def clean_graph(G: nx.DiGraph) -> nx.DiGraph:
    """
    Clean the graph by removing problematic structures.
    
    - Remove self-loops
    - Remove isolated intermediate nodes
    - Optionally simplify chains of intermediate nodes
    
    Args:
        G: Input directed graph
        
    Returns:
        Cleaned directed graph
    """
    G_clean = G.copy()
    
    # Remove self-loops
    self_loops = list(nx.selfloop_edges(G_clean))
    G_clean.remove_edges_from(self_loops)
    
    # Remove isolated intermediate nodes (not connected to inputs or outputs)
    inputs = {n for n, data in G_clean.nodes(data=True) if data.get('type') == 'input'}
    outputs = {n for n, data in G_clean.nodes(data=True) if data.get('type') == 'output'}
    intermediates = {n for n, data in G_clean.nodes(data=True) if data.get('type') == 'intermediate'}
    
    # Find intermediate nodes that are isolated
    nodes_to_remove = []
    for node in intermediates:
        if G_clean.degree(node) == 0:
            nodes_to_remove.append(node)
    
    G_clean.remove_nodes_from(nodes_to_remove)
    
    return G_clean


def trace_paths(G: nx.DiGraph, max_depth: int = 50) -> List[Dict]:
    """
    Trace all paths from input nodes to output nodes using enhanced BFS.
    Handles complex graphs with multiple paths, cycles, and dead ends.
    
    Args:
        G: NetworkX directed graph
        max_depth: Maximum path depth to prevent infinite loops
        
    Returns:
        List of mappings: [{'Input': str, 'Output': str, 'Path': List[str], 
                           'IntermediateCount': int, 'PathLength': int}, ...]
    """
    # Get all input and output nodes
    inputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'input'}
    outputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'output'}
    
    # Handle edge case: no inputs or outputs
    if not inputs or not outputs:
        return []
    
    all_mappings = []
    
    # Trace from each input node
    for start_node in inputs:
        # Track the best path to each output from this input
        output_paths = {}
        
        # BFS with path tracking
        # Queue stores: (current_node, path_so_far, depth)
        queue = deque([(start_node, [start_node], 0)])
        visited = defaultdict(int)  # Track visit count to avoid infinite loops
        
        while queue:
            current_node, path, depth = queue.popleft()
            
            # Depth limit check
            if depth > max_depth:
                continue
            
            # Track visits to prevent loops
            path_key = (current_node, tuple(path[:-1]))  # Node + parent path
            visited[path_key] += 1
            if visited[path_key] > 3:  # Allow some revisiting for alternate paths
                continue
            
            # If we reached an output node, record the mapping
            if current_node in outputs:
                # Count intermediate nodes
                intermediate_count = sum(1 for node in path 
                                       if G.nodes[node].get('type') == 'intermediate')
                
                mapping = {
                    'Input': start_node,
                    'Output': current_node,
                    'Path': path.copy(),
                    'PathLength': len(path),
                    'IntermediateCount': intermediate_count
                }
                
                # Keep shortest path for each output
                if current_node not in output_paths or len(path) < output_paths[current_node]['PathLength']:
                    output_paths[current_node] = mapping
                
                # Don't continue from output nodes
                continue
            
            # Explore all neighbors (pass-through logic)
            neighbors = list(G.neighbors(current_node))
            
            # Sort neighbors by type priority (prefer direct connections to outputs)
            def neighbor_priority(n):
                node_type = G.nodes[n].get('type', 'intermediate')
                if node_type == 'output':
                    return 0  # Highest priority
                elif node_type == 'intermediate':
                    return 1
                else:
                    return 2
            
            neighbors.sort(key=neighbor_priority)
            
            for neighbor in neighbors:
                # Avoid immediate cycles (visiting the same node twice in a row)
                if neighbor not in path[-2:]:  # Check last 2 nodes
                    new_path = path + [neighbor]
                    queue.append((neighbor, new_path, depth + 1))
        
        # Add all found paths for this input
        all_mappings.extend(output_paths.values())
    
    return all_mappings


def find_direct_connections(G: nx.DiGraph) -> List[Dict]:
    """
    Find direct connections between inputs and outputs (bypassing intermediates).
    Useful for identifying simple signal paths.
    
    Args:
        G: NetworkX directed graph
        
    Returns:
        List of direct mappings
    """
    inputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'input'}
    outputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'output'}
    
    direct_mappings = []
    
    for input_node in inputs:
        for output_node in outputs:
            # Check if there's a direct edge
            if G.has_edge(input_node, output_node):
                direct_mappings.append({
                    'Input': input_node,
                    'Output': output_node,
                    'Path': [input_node, output_node],
                    'PathLength': 2,
                    'IntermediateCount': 0,
                    'Direct': True
                })
    
    return direct_mappings


def find_unreachable_nodes(G: nx.DiGraph) -> Dict[str, List[str]]:
    """
    Identify nodes that cannot be reached from inputs or cannot reach outputs.
    
    Args:
        G: NetworkX directed graph
        
    Returns:
        Dictionary with 'unreachable_from_inputs' and 'cannot_reach_outputs'
    """
    inputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'input'}
    outputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'output'}
    
    # Find all nodes reachable from any input
    reachable_from_inputs = set()
    for input_node in inputs:
        reachable_from_inputs.update(nx.descendants(G, input_node))
        reachable_from_inputs.add(input_node)
    
    # Find all nodes that can reach any output (reverse graph)
    G_reverse = G.reverse()
    can_reach_outputs = set()
    for output_node in outputs:
        can_reach_outputs.update(nx.descendants(G_reverse, output_node))
        can_reach_outputs.add(output_node)
    
    all_nodes = set(G.nodes())
    
    return {
        'unreachable_from_inputs': list(all_nodes - reachable_from_inputs),
        'cannot_reach_outputs': list(all_nodes - can_reach_outputs),
        'dead_ends': list((all_nodes - reachable_from_inputs) | (all_nodes - can_reach_outputs))
    }


def get_graph_statistics(G: nx.DiGraph) -> Dict:
    """
    Get comprehensive statistics about the graph structure and connectivity.
    
    Args:
        G: NetworkX directed graph
        
    Returns:
        Dictionary with detailed statistics
    """
    node_types = {}
    for n, data in G.nodes(data=True):
        node_type = data.get('type', 'unknown')
        node_types[node_type] = node_types.get(node_type, 0) + 1
    
    # Get connectivity statistics
    inputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'input'}
    outputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'output'}
    
    # Count nodes with different connectivity patterns
    source_nodes = [n for n in G.nodes() if G.in_degree(n) == 0]
    sink_nodes = [n for n in G.nodes() if G.out_degree(n) == 0]
    
    stats = {
        'total_nodes': G.number_of_nodes(),
        'total_edges': G.number_of_edges(),
        'input_nodes': node_types.get('input', 0),
        'output_nodes': node_types.get('output', 0),
        'intermediate_nodes': node_types.get('intermediate', 0),
        'isolated_nodes': len(list(nx.isolates(G))),
        'source_nodes': len(source_nodes),
        'sink_nodes': len(sink_nodes),
        'avg_in_degree': sum(dict(G.in_degree()).values()) / max(G.number_of_nodes(), 1),
        'avg_out_degree': sum(dict(G.out_degree()).values()) / max(G.number_of_nodes(), 1),
    }
    
    # Add connectivity information
    if inputs and outputs:
        # Check if any input can reach any output
        has_paths = False
        for inp in inputs:
            for out in outputs:
                if nx.has_path(G, inp, out):
                    has_paths = True
                    break
            if has_paths:
                break
        stats['has_valid_paths'] = has_paths
    else:
        stats['has_valid_paths'] = False
    
    # Check for cycles
    try:
        stats['is_dag'] = nx.is_directed_acyclic_graph(G)
        stats['number_of_cycles'] = 0 if stats['is_dag'] else len(list(nx.simple_cycles(G)))
    except:
        stats['is_dag'] = False
        stats['number_of_cycles'] = 0
    
    return stats


def analyze_path_complexity(mappings: List[Dict]) -> Dict:
    """
    Analyze the complexity of found paths.
    
    Args:
        mappings: List of path mappings
        
    Returns:
        Dictionary with path analysis metrics
    """
    if not mappings:
        return {
            'total_mappings': 0,
            'avg_path_length': 0,
            'min_path_length': 0,
            'max_path_length': 0,
            'avg_intermediates': 0,
            'direct_connections': 0
        }
    
    path_lengths = [m['PathLength'] for m in mappings if 'PathLength' in m]
    intermediate_counts = [m['IntermediateCount'] for m in mappings if 'IntermediateCount' in m]
    direct = sum(1 for m in mappings if m.get('Direct', False))
    
    return {
        'total_mappings': len(mappings),
        'avg_path_length': sum(path_lengths) / len(path_lengths) if path_lengths else 0,
        'min_path_length': min(path_lengths) if path_lengths else 0,
        'max_path_length': max(path_lengths) if path_lengths else 0,
        'avg_intermediates': sum(intermediate_counts) / len(intermediate_counts) if intermediate_counts else 0,
        'direct_connections': direct,
        'unique_inputs': len(set(m['Input'] for m in mappings)),
        'unique_outputs': len(set(m['Output'] for m in mappings))
    }


def find_all_paths_networkx(G: nx.DiGraph, max_path_length: int = 50, 
                           find_all: bool = False) -> List[Dict]:
    """
    Enhanced implementation using NetworkX's all_simple_paths.
    More comprehensive but potentially slower on large graphs.
    
    Args:
        G: NetworkX directed graph
        max_path_length: Maximum path length to search
        find_all: If True, finds all paths; if False, finds shortest path only
        
    Returns:
        List of mappings: [{'Input': str, 'Output': str, 'Path': List[str], ...}, ...]
    """
    # Get all input and output nodes
    inputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'input'}
    outputs = {n for n, data in G.nodes(data=True) if data.get('type') == 'output'}
    
    if not inputs or not outputs:
        return []
    
    all_mappings = []
    pair_shortest_paths = {}  # Track shortest path for each (input, output) pair
    
    # Find paths from each input to each output
    for start_node in inputs:
        for end_node in outputs:
            try:
                if find_all:
                    # Find all simple paths
                    paths = list(nx.all_simple_paths(G, start_node, end_node, 
                                                     cutoff=max_path_length))
                    
                    for path in paths[:10]:  # Limit to 10 paths per pair to avoid explosion
                        intermediate_count = sum(1 for node in path 
                                               if G.nodes[node].get('type') == 'intermediate')
                        
                        all_mappings.append({
                            'Input': start_node,
                            'Output': end_node,
                            'Path': path,
                            'PathLength': len(path),
                            'IntermediateCount': intermediate_count
                        })
                else:
                    # Find shortest path only
                    try:
                        path = nx.shortest_path(G, start_node, end_node)
                        intermediate_count = sum(1 for node in path 
                                               if G.nodes[node].get('type') == 'intermediate')
                        
                        mapping = {
                            'Input': start_node,
                            'Output': end_node,
                            'Path': path,
                            'PathLength': len(path),
                            'IntermediateCount': intermediate_count
                        }
                        
                        pair = (start_node, end_node)
                        if pair not in pair_shortest_paths:
                            pair_shortest_paths[pair] = mapping
                            all_mappings.append(mapping)
                    except nx.NetworkXNoPath:
                        continue
                        
            except nx.NetworkXNoPath:
                continue
            except Exception:
                # Skip problematic paths
                continue
    
    return all_mappings


def merge_parallel_paths(mappings: List[Dict]) -> List[Dict]:
    """
    Merge multiple paths between the same input-output pair into a summary.
    
    Args:
        mappings: List of path mappings (may contain duplicates)
        
    Returns:
        Deduplicated list with path alternatives noted
    """
    # Group by (Input, Output) pair
    pair_groups = defaultdict(list)
    for mapping in mappings:
        pair = (mapping['Input'], mapping['Output'])
        pair_groups[pair].append(mapping)
    
    # For each pair, keep the shortest path and note alternatives
    merged = []
    for pair, path_list in pair_groups.items():
        # Sort by path length
        path_list.sort(key=lambda m: m.get('PathLength', float('inf')))
        
        # Take the shortest path
        best = path_list[0].copy()
        best['AlternativePaths'] = len(path_list) - 1
        merged.append(best)
    
    return merged
